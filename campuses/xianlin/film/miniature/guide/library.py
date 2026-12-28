"""Connect the miniature's outdoor surface and the five Du Xia storeys.

The door and stairs stay in the campus GLB. Rebuild support from the triangles
actually retained at this LOD. Both sides of the interface have independent
clearance checks and an overlap in front of the first riser.
"""

from pathlib import Path
import argparse
import gzip
import json
import math
import sys
from tempfile import TemporaryDirectory
import numpy as np

here = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(here / 'library/interchange'), str(here / 'film/miniature')]
import footways as fw
import trails
from alignment import OFFSET, YAW
from plates import XY
from sheets import NOTES


def reader(glb):
    az = math.radians(YAW)
    co, si = math.cos(az), math.sin(az)
    tags = json.loads(glb.with_suffix('.json').read_bytes())
    for group, name, v, idx, trans in trails.primitive(glb, tags):
        part = group == 'library'
        name = name.removeprefix('xianlin_bld_duxia_01_')
        for tri in trails.transformed(v, idx, trans):
            if not part:
                # Include every obstacle near the threshold, also when it
                # belongs to another collection. Coarse rejection in ENU.
                v = (
                    (tri[:, :, 0].max(1) >= -10)
                    & (tri[:, :, 0].min(1) <= 7)
                    & (tri[:, :, 1].max(1) >= -37)
                    & (tri[:, :, 1].min(1) <= -27)
                )
                tri = tri[v]
                if not len(tri):
                    continue
            en = tri.copy()
            x, y = tri[:, :, 0] - OFFSET[0], tri[:, :, 1] - OFFSET[1]
            en[:, :, 0] = co * x + si * y
            en[:, :, 1] = -si * x + co * y
            if part:
                yield name, en
            else:
                near = (
                    (en[:, :, 0].max(1) > -12)
                    & (en[:, :, 0].min(1) < 2)
                    & (en[:, :, 1].max(1) > -40)
                    & (en[:, :, 1].min(1) < -36.5)
                )
                if near.any():
                    yield ('surface' if name.startswith('xl_Ground_') else 'obstacle'), en[near]


def support(name, tri):
    if name == 'surface':
        return tri
    if not (
        name.startswith(('deck_', 'switchback_f')) or name in ('plaza_steps', 'court', 'threshold_fittings')
    ):
        return None
    a, b, c = tri.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    keep = (normal[:, 2] > 0.00001) & (np.square(normal[:, :2]).sum(axis=1) < (0.185 * normal[:, 2]) ** 2)
    if name.startswith('deck_'):
        k = int(name.removeprefix('deck_')) - 1
        if k >= 5:
            return None
        keep &= np.max(abs(tri[:, :, 2] - fw.LEVEL[k]), axis=1) < 0.005
    if name.startswith('switchback_f'):
        keep &= normal[:, 2] > 0.2
    if name == 'plaza_steps':
        keep &= (normal[:, 2] > 0.2) & (a[:, 2] > 0.1) & (a[:, 2] < 4.82)
    if name == 'threshold_fittings':
        keep &= (a[:, 2] > 4.66) & (a[:, 2] < 4.82)
    if name == 'court':
        keep &= abs(a[:, 2]) < 0.09
    return tri[keep]


def create(parts):
    floor = np.full((5, fw.H, fw.W), -500.0, dtype='f')
    # Limit outdoor support to a short strip. Never let an unrelated
    # ground triangle substitute for a floor elsewhere in the library.
    outside = np.full((fw.H, fw.W), -500.0, dtype='f')
    flags = np.zeros_like(floor, dtype='u1')
    with TemporaryDirectory() as tmp:
        fn = trails.library(Path(tmp))
        trails.exercise(fn)
        for guard in [False, True]:
            count = 0
            for name, a in parts:
                t = a if guard else support(name, a)
                if t is None or len(t) == 0:
                    continue
                lo = t[:, :, 2].min()
                hi = t[:, :, 2].max()
                if name == 'surface' and not guard:
                    fn(fw.W, fw.H, fw.X0, fw.Y0, fw.STEP, outside, flags[0], t, len(t), 0, -0.08, 0.03)
                    continue
                count += len(t)
                for k, z in enumerate(fw.LEVEL[:-1]):
                    start, stop = z - 0.092, fw.LEVEL[k + 1] - 0.092
                    if guard:
                        start += 0.28
                        stop += 2.04
                    if hi < start or lo > stop:
                        continue
                    fn(
                        fw.W,
                        fw.H,
                        fw.X0,
                        fw.Y0,
                        fw.STEP,
                        floor[k],
                        flags[k],
                        t,
                        len(t),
                        3 if guard else 0,
                        start,
                        stop,
                    )
            if not guard:
                x = fw.X0 + fw.STEP * np.arange(fw.W)
                y = fw.Y0 + fw.STEP * np.arange(fw.H)
                path = (
                    (x[None, :] >= -11)
                    & (x[None, :] <= 1.5)
                    & (y[:, None] >= -39.65)
                    & (y[:, None] < -37.25)
                )
                floor[0][path] = outside[path]
            else:
                print('Checked', count, 'triangles for indoor and threshold clearance', flush=True)
    q = np.where(floor < -100, fw.VOID, np.rint(floor * 1000)).astype('<i2')
    return q, flags


def controls(source):
    doc = json.loads(source.read_bytes())
    if abs(doc['projected_azimuth_deg'] - YAW) > 1e-6:
        raise ValueError('Library orientation changed')
    floors = []
    for k in range(1, 6):
        controls = []
        for shot, _ in NOTES[k][1]:
            camera = doc['cameras'][shot]
            eye = XY @ camera['eye']
            dx, dy, _ = XY @ camera['aim'] - eye
            controls.append(
                dict(
                    camera='du_' + shot,
                    local_eye_m=eye.tolist(),
                    drawing_angle=math.degrees(math.atan2(dx, dy)),
                )
            )
        floors.append(dict(controls=controls, floor=k, z=fw.LEVEL[k - 1]))
    return dict(floors=floors)


def entry(g, data):
    # Resolve one shared *exact* XY position at the outdoor grid centre,
    # surrounded by both outdoor paving and library approach support.
    yaw = math.radians(YAW)
    cs, sn = math.cos(yaw), math.sin(yaw)
    x, y = -4.75, -38.63
    a, b = cs * x - sn * y + OFFSET[0], sn * x + cs * y + OFFSET[1]
    field = np.cumsum(
        np.frombuffer(gzip.decompress(data), '<i2').reshape(trails.H, trails.W), axis=1, dtype=np.int16
    )
    pitch = trails.STEP
    i, j = round((a - trails.X0) / pitch), round((b - trails.Y0) / pitch)
    candidates = []
    for v in range(j - 1, j + 2):
        for u in range(i - 2, i + 3):
            h = field[v, u]
            if (field[v - 1 : v + 2, u - 1 : u + 2] == trails.VOID).any():
                continue
            p, q = trails.X0 + pitch * u, trails.Y0 + pitch * v
            east, north = p - OFFSET[0], q - OFFSET[1]
            x1, y1 = cs * east + sn * north, -sn * east + cs * north
            if not -39.0 < y1 < -38.32:
                continue
            c = (x1 - fw.X0) / fw.STEP
            r = (y1 - fw.Y0) / fw.STEP
            ic, ir = round(c), round(r)
            z = g[0, ir, ic]
            neighbours = g[0, ir - 2 : ir + 3, ic - 2 : ic + 3].astype(int)
            if abs(int(z) - 10 * int(h)) > 8 or np.max(abs(neighbours - int(z))) > 10:
                continue
            candidates.append(
                (
                    math.hypot(x - x1, y - y1),
                    dict(
                        at=int(ir * fw.W + ic),
                        x=c,
                        y=r,
                        world=[p, q],
                        outdoor=[u, v],
                        delta_mm=abs(int(z) - 10 * int(h)),
                    ),
                )
            )
    if not candidates:
        raise ValueError('No verified two-grid approach to the library')
    return min(candidates, key=lambda p: p[0])[1]


def assemble(a):
    if a.dest.exists():
        raise FileExistsError(a.dest)
    trail = json.loads(a.walk.with_suffix('.json').read_bytes())
    model = json.loads(a.glb.with_suffix('.json').read_bytes())
    if trail['file'] != trails.digest(a.walk) or trail['glb'] != model['sha256']:
        raise ValueError('Use the matching outdoor support and GLB')
    parts = list(reader(a.glb))
    g, n = fw.main_component(fw.inset(*create(parts)))
    result = fw.package(g, controls(a.source), n)
    # At these four landings the same southward bearing can leave the
    # viewer staring at a mullion. Face the actual desk or shelf aisle,
    # without moving the shared stair or changing any reachability tests.
    for j, angle in enumerate((99, 110, 208, 244)):
        view = result['stops'][13 + j]
        if view['label'] != f'五层 · 楼梯 {1 + j}':
            raise ValueError('Review the landing viewpoints')
        view['bearing'] = angle
    result.update(
        glb=trail['glb'],
        walk=trail['file'],
        gate=entry(g, a.walk.read_bytes()),
        yaw=YAW,
        levels=fw.LEVEL[:-1],
    )
    print('Aisles', result['reach'], result['sha256'], 'gate', result['gate'], flush=True)
    with a.dest.open('x', encoding='utf-8') as out:
        json.dump(result, out, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('glb', 'walk', 'source', 'dest'):
        cli.add_argument(name, type=Path)
    assemble(cli.parse_args())
