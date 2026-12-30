"""Sun shower. All sounds synthesised here and in score.py.

A distant wash overlaps the cuts. The close microphone samples the drop
clock near the camera. It represents a small open patch at lake level,
without attempting to trace occlusion by individual leaves.
"""

from pathlib import Path
import sys
from math import floor, hypot
import numpy as np

sys.path[:0] = [
    str(Path(__file__).resolve().parents[1]),
    str(Path(__file__).resolve().parents[2] / 'campus'),
]
from score import HZ, TAU, bow, env, hz, noise, panmix, seconds, space, train, felt
from hydraulics import LEVEL


def porcelain(rng, note):
    """A short wooden striker followed by glass partials and a sympathetic pair."""
    t = seconds(4.7)
    root = hz(note + rng.uniform(-0.009, 0.009))
    y = np.zeros_like(t)
    n = round(0.041 * HZ)
    y[:n] = 0.046 * noise(rng, n, 1890, 3940) * np.exp(-t[:n] * 154)
    for a, ratio, decay in (
        (1, 1, 0.79),
        (0.236, 1.002, 1.18),
        (0.215, 2.76, 2.15),
        (0.123, 5.403, 4.11),
        (0.017, 8.931, 8.924),
    ):
        y += a * np.exp(-t * decay) * np.sin(TAU * root * ratio * t + rng.uniform(-0.48, 0.48))
    return env(t, 0.0039, 0.863) * y


def melody(rng, mix):
    # Let the raindrops supply the short notes between the glass tones.
    # Six rising arpeggios in D. Leave a space before the last two.
    for i, (low, third, answer) in enumerate(
        ((35, 54, 71), (31, 59, 74), (38, 57, 76), (40, 55, 66), (33, 52, 69), (38, 57, 62))
    ):
        bar = len(mix) / (6 * HZ)
        at = i * bar + 0.524
        lift = (0.732, 0.803, 0.951, 0.488, 0.743, 0.68)[i]
        panmix(mix, at, felt(rng, low, 0.035 * lift), -0.29)
        panmix(mix, at + 0.19 * bar, felt(rng, third, 0.023 * lift), 0.093)
        panmix(mix, at + 0.379 * bar, porcelain(rng, answer), 0.11, 0.0226 * lift)
        if i in (0, 1, 2, 4):
            panmix(mix, at + 0.612 * bar, porcelain(rng, answer - 5), -0.31, 0.014 * lift)
        if i in (1, 2, 5):
            panmix(mix, at + 0.062, porcelain(rng, third + 7), 0.32, 0.0117 * lift)
        # Slow bows change timbre across the cut, with different entry
        # times for the two players. The open fifth is left ringing
        # until the last D dies out.
        if i in (1, 2, 3, 4, 5):
            panmix(mix, at - 1.157, bow(rng, low + 12, bar + 0.027), -0.51, 0.0283 * lift)
            panmix(mix, at - 0.79, bow(rng, third, bar + 0.035), 0.483, 0.0214 * lift)
        if i in (2, 4, 5):
            panmix(mix, at - 0.361, bow(rng, answer, bar - 0.11), 0.164, 0.015 * lift)
        if i in (0, 1, 3, 4):
            panmix(mix, at + 0.75 * bar, felt(rng, answer - 12, 0.021 * lift), -0.322)
    space(rng, mix)


def bits(x):
    """Match stage.hpp's unsigned arithmetic, including negative grid indices."""
    x &= 0xFFFFFFFF
    x = ((x ^ (x >> 16)) * 0x7FEB352D) & 0xFFFFFFFF
    x = ((x ^ (x >> 15)) * 0x846CA68B) & 0xFFFFFFFF
    return x ^ (x >> 16)


def unit(x):
    return (bits(x) >> 8) / 16777216


def ripples(frame, t0, duration):
    """Arrival time, bearing and size of nearby drops. See rain.hpp."""
    spacing = 0.172
    cycle = 0.313
    x, y, z = frame['eye']
    right = np.subtract(frame['aim'], frame['eye'])[[1, 0]] * [1.0, -1.0]
    right /= np.linalg.norm(right)
    # Shift to the z=0 trajectory labels, then correct the arrival time.
    cx = x + LEVEL * 0.124
    cy = y - LEVEL * 0.052
    start = t0 + LEVEL / 5.18
    i, j, k = floor(cx / spacing), floor(cy / spacing), floor(start / cycle)
    for u in range(i - 6, i + 7):
        for v in range(j - 6, j + 7):
            for w in range(k, k + 2 + floor(duration / cycle)):
                seed = bits(u * 839429 + v * 591231 + w * 34932817)
                size = 0.38 + 0.62 * unit(seed + 29239) ** 2
                if size < 0.795:
                    continue
                hit = cycle * (w + unit(seed + 3779)) - start
                dx = spacing * (u + unit(seed)) - cx
                dy = spacing * (v + unit(seed + 177)) - cy
                r = hypot(dx, dy)
                if not (0 <= hit < duration and 0.025 < r < 0.92):
                    continue
                dist = hypot(r, z - LEVEL)
                pan = (dx * right[0] + dy * right[1]) / dist
                yield hit + dist / 343, pan, size / (0.616 + dist)


def plink(rng):
    t = seconds(0.089)
    tone = TAU * rng.uniform(1040, 3960) * t * (1.0 + rng.uniform(0.012, 0.105) * (1.0 - np.exp(-106 * t)))
    splash = 0.677 * noise(rng, len(t), 978, 7636) * np.exp(-t * 193)
    return (splash + rng.uniform(0.08, 0.83) * np.sin(tone) * np.exp(-t * rng.uniform(170, 297))) * env(
        t, 0.0011, 0.028
    )


def patter(rng, mix, doc):
    count = 0
    size = len(mix)
    fps = doc['fps']
    for k in (0, 1):
        mix[:, k] += 0.00158 * noise(rng, size, 63, 274) + 0.00183 * noise(rng, size, 724, 2751)
    for cut in doc['cuts']:
        a, b = cut['start'] - 1, cut['end']
        start = a / fps
        duration = (b - a) / fps
        frame = doc['frames'][(a + b) // 2]
        name = cut['name']
        water = name in {'Halo', 'Rainwater', 'Amber', 'Stream', 'Pluie', 'Oriel', 'Open'}
        rail = name in {'Train', 'Stations', 'Sunrise'}
        if water:
            for hit, pan, weight in ripples(frame, doc['frames'][a]['t'], duration):
                panmix(mix, start + hit, plink(rng), pan, 0.0101 * weight)
                count += 1
        if rail:
            train(rng, mix, start + 0.46, -16.6, 12.0, 0.0066)
        # Overlap the distant hiss and close, granular impacts of each space.
        t = seconds(duration + 1.0)
        for spread in (-0.782, 0.782):
            high = 3660 if rail else (7730 if water else 5722)
            roof = noise(rng, len(t), 193, 950)
            air = noise(rng, len(t), 1300, high)
            swell = 1.0 + 0.195 * np.sin(t * 3.1 + spread) + 0.071 * np.sin(t * 9.317)
            panmix(
                mix,
                start - 0.5,
                (0.65 * roof + air) * swell * env(t, 0.71, 0.71),
                spread,
                0.00414 if rail else 0.00295,
            )
        for s in rng.uniform(0, duration, round(duration * (17 if rail else 27))):
            t = seconds(0.114)
            sound = noise(rng, len(t), 721, 3691)
            pitch = rng.uniform(258, 815) if rail else rng.uniform(1326, 3493)
            partial = np.cos(TAU * pitch * t) * np.exp(-t * (34 if rail else 135))
            y = sound * np.exp(-t * rng.uniform(156, 495)) + 0.45 * partial
            panmix(
                mix,
                start + s,
                env(t, 0.00072, 0.025) * y,
                rng.uniform(-0.91, 0.91),
                rng.uniform(0.003, 0.0136),
            )
    print('Nearby lake impacts', count)
