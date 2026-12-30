"""Symmetric exposure correction within a shot, on 10-bit BT.709 video.

Align in both directions. Accept a contribution only where the motion
composes back to the current pixel and the luminance and colour agree.
There is no frame interpolation, accumulated history or borrowing across cuts.
"""

import cv2
import numpy as np


class Frame:
    def __init__(self, samples, width, height):
        n = width * height
        plane = np.frombuffer(samples, '<u2')
        if len(plane) != 3 * n // 2:
            raise ValueError('Truncated yuv420p10le frame')
        self.y = plane[:n].reshape(height, width).astype('f')
        self.uv = plane[n:].reshape(2, height // 2, width // 2).transpose(1, 2, 0).astype('f')
        self.proxy = cv2.convertScaleAbs(
            cv2.resize(self.y, (width // 2, height // 2), interpolation=cv2.INTER_AREA), alpha=0.25
        )
        self.edges = []


def encode(luma, chroma):
    def pack(plane):
        return np.clip(np.rint(plane), 0, 1023).astype('<u2').tobytes()

    return pack(luma) + pack(chroma.transpose(2, 0, 1))


def grid(width, height):
    return np.stack(np.meshgrid(np.arange(width, dtype='f'), np.arange(height, dtype='f')), axis=2)


def sample(data, field, kernel=cv2.INTER_LINEAR):
    return cv2.remap(data, field, None, kernel, borderMode=cv2.BORDER_REPLICATE)


def accept(error):
    x = error * error
    return 1 / (1 + x * x)


class Align:
    def __init__(self, width, height):
        self.low = grid(width // 2, height // 2)
        self.high = grid(width, height)
        self.size = width, height
        self.estimator = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        self.estimator.setFinestScale(0)
        self.estimator.setGradientDescentIterations(14)
        self.estimator.setVariationalRefinementIterations(3)

    def connect(self, a, b):
        ab = self.estimator.calc(a.proxy, b.proxy, None)
        ba = self.estimator.calc(b.proxy, a.proxy, None)
        a.edges.append((b, ab, ba))
        b.edges.append((a, ba, ab))

    def polish(self, c, strength):
        """Use up to two neighbours. Their predictions cannot affect a later frame."""
        y, u = c.y, c.uv
        yy = np.zeros_like(y)
        uu = np.zeros_like(u)
        wy = np.ones_like(y)
        wu = np.ones_like(u[:, :, 0])
        for ref, forward, back in c.edges:
            # Motion is in half-resolution pixels. A failed round trip or
            # crossing the field boundary indicates probable disocclusion.
            p = self.low + forward
            valid = (
                (p[:, :, 0] >= 1)
                & (p[:, :, 1] >= 1)
                & (p[:, :, 0] < p.shape[1] - 2)
                & (p[:, :, 1] < p.shape[0] - 2)
            )
            err = sample(back, p) + forward
            weight = valid * strength / (1 + 12 * (err[:, :, 0] ** 2 + err[:, :, 1] ** 2))
            q = self.high + cv2.resize(forward, self.size) * 2
            dy = sample(ref.y, q, cv2.INTER_CUBIC) - y
            local = cv2.blur(abs(dy), (5, 5))
            chroma = sample(ref.uv, p, cv2.INTER_CUBIC) - u
            disagreement = np.maximum(abs(chroma[:, :, 0]), abs(chroma[:, :, 1]))
            weight *= accept(disagreement / 23)
            trust = cv2.resize(weight, self.size) * accept(local / 30) * accept(dy / 47)
            yy += dy * trust
            wy += trust
            uvw = cv2.resize(trust, weight.shape[::-1], interpolation=cv2.INTER_AREA)
            uu += chroma * uvw[:, :, None]
            wu += uvw
        # Bound the total adjustment even if both neighbours agree.
        # Never feed the adjusted signal back into the flow estimator.
        c.edges.clear()
        return encode(y + np.clip(yy / wy, -13.0, 13.0), u + np.clip(uu / wu[:, :, None], -8.0, 8.0))


def process(stream, width, height, duration, strength=0.85):
    if duration < 1 or width % 2 or height % 2:
        raise ValueError('Expected one 4:2:0 shot')
    align = Align(width, height) if strength else None
    previous = None
    for _ in range(duration):
        buf = stream.read(width * height * 3)
        if len(buf) != width * height * 3:
            raise ValueError('Unexpected end of picture')
        if not strength:
            yield buf
            continue
        current = Frame(buf, width, height)
        if previous is not None:
            align.connect(previous, current)
            yield align.polish(previous, strength)
        previous = current
    if previous is not None:
        yield align.polish(previous, strength)
