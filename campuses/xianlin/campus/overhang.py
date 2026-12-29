"""Detail the small rear-facing fittings and one near planter in the winter comparison.

GIS Python. Input from registration/uplights.py, in the unchanged south frame.
Housings, cable and winter planting are estimates from exterior envelopes.
"""

from pathlib import Path
import argparse
import json
import sys
from math import cos, sin
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ground import SOUTH
from mesh import Mesh
from botany import spray
from viola import stool


def lamps(survey, lights):
    w, h, d, k, z = (survey[q] for q in ('width_m', 'height_m', 'depth_m', 'incline', 'foot_m'))
    if not (
        0.35 < w < 0.56 and 0.131 < h < 0.35 and 0.05 < d < 0.21 and 0.12 < k < 0.6 and 0.088 <= z <= 0.15
    ):
        raise ValueError('Unexpected dimensions for the four uplights')
    anchors = np.array(survey['local_m'])
    if (
        anchors.shape != (4, 2)
        or np.max(abs(anchors[:, 0] - np.arange(-1.5, 2, 1.0) * 6.524)) > 0.3
        or np.max(abs(anchors[:, 1] + 4.51)) > 0.28
    ):
        raise ValueError('Check light anchors')
    for i, (x, y) in enumerate(anchors):

        def case(tag, u, v, s, a, b, t):
            lights.box(tag, x + u, y + v - k * s, z + s, a, b, t, lean=(0, -k * t))

        case('powder', 0, 0, 0.004, w - 0.067, d - 0.017, h - 0.018)
        case('powder', 0, 0.016, h - 0.023, w - 0.013, d - 0.025, 0.023)
        case('glass', 0, d * 0.5 - 0.003, 0.018, w - 0.093, 0.005, h - 0.058)
        # Fins, cast back, data sticker and side pivots.
        case('cast', 0, -d * 0.5 + 0.005, 0.082, w - 0.05, 0.016, 0.061)
        for j in range(28):
            case('rib', (j - 13.5) * (w - 0.072) / 28.0, -d * 0.5, 0.011, 0.0043, 0.018, 0.069)
        case('sticker', -0.073, -d * 0.5 - 0.004, 0.095, 0.038, 0.003, 0.019)
        for side in (-1.0, 1.0):
            case('powder', side * (w * 0.5 - 0.015), -0.003, 0.004, 0.013, d - 0.012, h - 0.029)
            lights.tube(
                'cast',
                (x + side * (w * 0.5 - 0.024), y - k * 0.112, z + 0.112),
                (x + side * w * 0.5, y - k * 0.112, z + 0.112),
                0.017,
                n=16,
            )
            lights.tube(
                'joint',
                (x + side * (w * 0.5 - 0.004), y - k * 0.112, z + 0.112),
                (x + side * (w * 0.5 + 0.004), y - k * 0.112, z + 0.112),
                0.008,
                n=6,
            )
            for height in (0.081, 0.121):
                lights.tube(
                    'joint',
                    (x + side * 0.126, y - k * height - d * 0.5 - 0.006, z + height),
                    (x + side * 0.126, y - k * height - d * 0.5, z + height),
                    0.0046,
                    n=8,
                )
        lights.box('rib', x, y - 0.001, 0.071, w - 0.012, 0.123, 0.035)
        # A light lead to the head, with a slack loop at the rear.
        points = [
            (x - 0.033, y - 0.052, z + 0.108),
            (x - 0.063, y - 0.088, 0.124),
            (x - 0.029, y - 0.111, 0.106),
            (x + 0.082, y - 0.106, 0.116),
            (x + 0.117, y - 0.04, 0.104),
            (x + 0.137, y + 0.26, 0.103),
        ]
        for a, b in zip(points, points[1:]):
            lights.tube('wire', a, b, 0.0067, n=7)
    # The slender green line follows the bed. No mounting or utility
    # assumptions outside the visible frontage.
    trail = [(u, -4.257 + 0.032 * cos(u * 2.0), 0.107) for u in np.linspace(-10.2, 10.9, 60)]
    for a, b in zip(trail, trail[1:]):
        lights.tube('hose', a, b, 0.0135, n=9)


def planter(plant):
    # Use the second eastern bowl, at the exact existing pot rim. The high
    # branch in the ground photograph has no independently measured depth.
    rng = np.random.default_rng(2180420)
    origin = np.array([15.186 - 0.218, -13.687 - 1.94, 0.237])
    stem = origin + [0.005, 0.032, 0.51]
    top = stem + [-0.012, 0.008, 0.45]
    plant.tube('wood', origin, stem, 0.027, 0.022, n=10)
    plant.tube('wood', stem, top, 0.022, 0.011, n=9)
    shoots = []
    for j in range(14):
        theta = 2.39996 * j
        depth = rng.uniform(0.196, 0.288)
        u = stem + (top - stem) * (0.06 + 0.064 * j)
        v = top + [depth * cos(theta), depth * sin(theta), rng.uniform(0.046, 0.224)]
        a = u + 0.47 * (v - u) + [0, 0, 0.04]
        plant.tube('wood', u, a, 0.011, 0.005, n=7)
        plant.tube('wood', a, v, 0.005, 0.0018, n=6)
        shoots.append((a, v))
    # Low cluster, hanging across the observer's upper left view.
    for side in (-1.0, 1.0):
        origin2 = stem + (top - stem) * 0.764
        fork = origin2 + [0.044 * side, 0.177, 0.138]
        plant.tube('wood', origin2, fork, 0.009, 0.006, n=7)
        for j in range(5):
            delta = np.array(
                [side * rng.uniform(0.025, 0.197), rng.uniform(0.052, 0.177), rng.uniform(-0.149, 0.072)]
            )
            tip = fork + delta
            plant.tube('wood', fork, tip, 0.005, 0.0012, n=7)
            shoots.append((fork, tip))
    positions = []
    for j, (a, b) in enumerate(shoots):
        for k in range(9):
            t = 2.39996 * (k + 9 * j)
            start = a + (0.49 + 0.061 * k) * (b - a)
            rise = rng.uniform(-0.027, 0.064) if j < 14 else rng.uniform(-0.022, 0.056)
            tip = start + [0.076 * cos(t), 0.076 * sin(t), rise]
            plant.tube('twig', start, tip, 0.0021, 0.00087, n=5)
            for u in np.linspace(0.2, 1.0, 8):
                positions.append(start + (tip - start) * u)
    spray(plant, rng, positions, 0.043, ('green1', 'green2', 'green3', 'green4'), width=0.244)
    return len(positions)


def message(folder, path):
    """A replaceable study message on the existing 14.64 m display, +Z up."""
    from PIL import Image, ImageDraw, ImageFont

    text = path.read_text().strip()
    if len(text) != 19 or not all(0x4E00 <= ord(c) <= 0x9FFF or c == '、' for c in text):
        raise ValueError('Use the measured single row of nineteen CJK cells')
    face = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 90, index=2)
    image = Image.new('L', (100 * len(text), 100))
    w = ImageDraw.Draw(image)
    for i, char in enumerate(text):
        w.text((100 * i + 50, 82), char, fill=255, font=face, anchor='ms')
    pixels = np.asarray(image.resize((len(text) * 32, 32), Image.Resampling.BOX))
    mesh = Mesh()
    # Keep each diode slightly proud of its own amber diffuser. X pitch and
    # visible height are estimated from the lit span, not a product specification.
    for v, u in zip(*np.where(pixels >= 45)):
        a = (u + 0.5 - pixels.shape[1] * 0.5) * 0.02321
        b = (15.5 - v) * 0.0263
        tag = 'red_on' if pixels[v, u] > 159 else 'red_dim'
        mesh.patch(
            tag,
            [(a + i * 0.0106, -0.006, b + j * 0.01195) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
        )
    mesh.patch('halo', [(i * 7.17, -0.003, j * 0.446) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    mesh.save(
        folder, 'Board', 'AxisGardens', note='Temporary content from a single winter frame. 32-dot study.'
    )
    return int((pixels >= 45).sum())


def winter_poles(folder):
    """Cross-facing pennants on the flanks, stacked cap lights inside the road."""
    from street import lamp
    from math import pi

    root = lamp('mall_lamp')
    v, f, ids, smooth = root.arrays()
    labels = np.array(list(root.mats.keys()))
    keep = ~np.isin(labels[ids], ['satin', 'cloth_972529', 'alum'])
    # Leave the fixture and shaft intact. The old textile faced the pavement.
    # Only the middle section of the original pole loses its old brackets.
    keep |= np.min(v[f][:, :, 2], axis=1) > 4.0
    pole = Mesh()
    remap = np.array(
        [
            pole.id('shaft' if t not in ('lip', 'bulb', 'dark') else 'slate' if t != 'bulb' else 'diffuser')
            for t in labels
        ]
    )
    fv, rev = np.unique(f[keep].ravel(), return_inverse=True)
    pole.batch(remap[ids[keep]], v[fv], rev.reshape(-1, 3), smooth[keep])
    for side in (1.0, -1.0):
        for h in (1.871, 3.251):
            pole.tube('shaft', (0, 0, h), (side * 0.99, 0, h), 0.022, n=7)
        steps = 14
        for j in range(steps):
            verts = []
            for t in [j / steps, (j + 1) / steps]:
                for u in (0.126, 0.912):
                    sag = 0.032 * sin(pi * t)
                    y = -0.03 + sag * cos(8 * u + 4 * t) + 0.018 * sin(5 * t + 3 * u) * sin(pi * t)
                    verts.append((u * side, y, 1.889 + 1.37 * t))
            pole.poly('scarlet', verts, [(0, 1, 3, 2) if side > 0 else (2, 3, 1, 0)])
        for h in (1.925, 3.22):
            pole.box('hem', side * 0.517, -0.036, h, 0.786, 0.011, 0.016)
    pole.save(
        folder,
        'Standards',
        'PublicRealm',
        prototype=True,
        note='Longitudinal study, cloth without unresolved type',
    )
    gate = Mesh()
    gate.box('shaft', 0.0, 0.0, -0.08, 0.371, 0.371, 4.547)
    gate.box('slate', 0.0, 0.0, -0.21, 0.467, 0.467, 0.626)
    for j in range(11):
        gate.box('slate', 0.0, 0.0, 0.515 + j * 0.361, 0.383, 0.383, 0.032)
    gate.box('slate', 0.0, 0.0, 4.433, 0.446, 0.446, 0.194)
    gate.box('diffuser', 0.0, 0.0, 4.627, 0.417, 0.417, 0.59, taper=(2.246, 2.246))
    for x in (-1, 1):
        for y in (-1, 1):
            gate.tube('slate', (x * 0.201, y * 0.201, 4.59), (x * 0.468, y * 0.468, 5.229), 0.025, n=8)
    gate.box('shaft', 0.0, 0.0, 5.22, 1.013, 1.013, 0.113)
    gate.box('slate', 0.0, 0.0, 5.333, 0.93, 0.93, 0.17, taper=(0.46, 0.46))
    gate.save(
        folder, 'Pyramid', 'AxisGardens', prototype=True, note='Two tapered lanterns at the planted median'
    )


def build(survey, folder, caption=None):
    folder.mkdir(parents=True, exist_ok=False)
    lights, plant = Mesh(SOUTH, -4.43), Mesh(SOUTH, -4.43)
    lamps(survey, lights)
    leaves = planter(plant)
    a = lights.save(folder, 'Raking', 'South', bevel=0.0012, note='December resection, four uplights')
    b = plant.save(folder, 'Overhang', 'South', note='Near planter, artist estimate')
    for seed in range(4):
        clump = Mesh()
        rgb = stool(clump, seed)
        with (folder / ('Pigment%d.npy' % seed)).open('xb') as stream:
            np.save(stream, rgb, allow_pickle=False)
        clump.save(
            folder,
            'December%d' % seed,
            'Nursery',
            prototype=True,
            note='Study of five-petal winter bedding',
        )
        if clump.collapsed_at_storage:
            raise ValueError('Check the winter pansies')
    if lights.collapsed_at_storage or plant.collapsed_at_storage:
        raise ValueError('Collapsed geometry')
    winter_poles(folder)
    if caption:
        survey = dict(survey, diodes=message(folder, caption))
    with (folder / 'envelope.json').open('x') as out:
        json.dump(dict(**survey, leaves=leaves), out, indent=2, allow_nan=False)
    print(a, b, leaves)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('survey', type=Path)
    cli.add_argument('folder', type=Path)
    cli.add_argument(
        '--caption', type=Path, help='Optional nineteen-cell period transcript for internal study'
    )
    args = cli.parse_args()
    build(json.loads(args.survey.read_bytes()), args.folder, args.caption)
