"""Bind a set of verified, rendered stations into an offline, portable HTML tour."""

from __future__ import annotations

import argparse
import base64
from html import escape
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render import read, verified


def plan(input_file):
    vectors = read(input_file)
    if vectors['crs'] != 'EPSG:32650' or vectors['origin_id'] != 'n1985941955':
        raise ValueError('Map and campus have different reference frames')
    layers = {k: [] for k in ('boundary', 'water', 'road', 'green', 'building', 'track', 'pitch')}
    for item in vectors['items']:
        kind = item['kind']
        if kind not in layers:
            continue
        data = item['geometry']
        if data['type'] == 'LineString':
            lines = [data['coordinates']]
        elif data['type'] == 'Polygon':
            lines = data['coordinates']
        else:
            raise ValueError('Unexpected plan geometry')
        layers[kind].append([np.round(line, 1).tolist() for line in lines])
    return layers


def project(point, w, h):
    """Screen-plane pixel centres to continuous equirectangular UV."""
    yaw, pitch, fov = np.radians([point['yaw'], point['pitch'], point['fov']])
    sin, cos = np.sin, np.cos
    f = np.array([sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), sin(pitch)])
    r = np.array([cos(yaw), -sin(yaw), 0])
    u = np.cross(r, f)
    y, x = np.mgrid[:h, :w]
    scale = np.tan(fov * 0.5) / max(w, h)
    d = f + ((2 * x + 1 - w) * scale)[:, :, None] * r + ((h - 2 * y - 1) * scale)[:, :, None] * u
    return np.stack(
        [
            0.5 + np.arctan2(d[:, :, 0], d[:, :, 1]) / (2 * np.pi),
            0.5 - np.arctan2(d[:, :, 2], np.linalg.norm(d[:, :, :2], axis=2)) / np.pi,
        ],
        axis=-1,
    )


def sample(image, uv):
    h, w, _ = image.shape
    px, py = np.moveaxis(uv * [w, h] - 0.5, 2, 0)
    py = np.clip(py, 0, h - 1)
    i, j = np.floor(px).astype(int), np.floor(py).astype(int)
    a, b = px - i, py - j
    i0, i1 = i % w, (i + 1) % w
    j1 = np.minimum(j + 1, h - 1)

    def lerp(x, y, f):
        return x * (1 - f[:, :, None]) + y * f[:, :, None]

    return np.rint(
        lerp(lerp(image[j, i0], image[j, i1], a), lerp(image[j1, i0], image[j1, i1], a), b)
    ).astype('u1')


def jpeg(array):
    image = Image.fromarray(array)
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=86, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False).replace(
        '<', '\\u003c'
    )


def make(args):
    items = read(args.root / 'stations.json')
    manifest = read(args.root / 'plan.json')
    total = manifest['width']
    width = args.width or total
    if not 256 <= width <= total or width % 2:
        raise ValueError('Choose an even width up to the original width')
    if args.select:
        chosen = set(args.select)
        if not chosen <= {p['number'] for p in items}:
            raise ValueError('Unknown station')
        items = [p for p in items if p['number'] in chosen]
    if not items:
        raise ValueError('Expected one or more stations')
    for p in items:
        n = p['number']
        if not verified(args.root, n):
            raise FileNotFoundError(f'Missing panorama {n:03d}')
        with Image.open(args.root / f'{n:03d}.webp') as pic:
            if pic.size != (total, total // 2):
                raise ValueError('Unexpected texture size')
            thumb = sample(np.asarray(pic), project(p, 216, 132))
            p['thumb'] = jpeg(thumb)
    data = dict(stops=items, width=width, map=plan(args.map))
    spec = (HERE / 'walk.html').read_text(encoding='utf8')
    if not all(spec.count(key) == 1 for key in ('/*DATA*/null', '<!--PICTURES-->', '<!--CREDITS-->')):
        raise ValueError('Missing or duplicated template slot')
    part, end = (
        spec.replace('/*DATA*/null', encode(data))
        .replace('<!--CREDITS-->', escape(args.notice.read_text()))
        .split('<!--PICTURES-->')
    )
    with args.output.open('x', encoding='utf8') as target:
        target.write(part)
        for p in items:
            n = p['number']
            file = args.root / f'{n:03d}.webp'
            if width == total:
                payload = file.read_bytes()
            else:
                with Image.open(file) as full:
                    out = io.BytesIO()
                    full.resize((width, width // 2), Image.Resampling.LANCZOS).save(
                        out, 'WEBP', quality=args.quality, method=4
                    )
                    payload = out.getvalue()
            target.write(f'<script type="application/octet-stream" id="source{n}">')
            target.write(base64.b64encode(payload).decode('ascii'))
            target.write('</script>\n')
        target.write(end)
    print(len(items), 'stations', args.output.stat().st_size, 'bytes')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('map', type=Path)
    cli.add_argument('notice', type=Path)
    cli.add_argument('output', type=Path)
    cli.add_argument('--width', type=int)
    cli.add_argument('--quality', type=int, default=84)
    cli.add_argument('--select', type=int, nargs='+')
    make(cli.parse_args())
