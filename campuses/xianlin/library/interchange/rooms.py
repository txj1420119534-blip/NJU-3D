"""Make a local floor atlas which can display one verified GLB without a web server.

The drawing is usable on its own. Meshes and PBR maps remain in DuXia.glb.
The viewer obtains that file from the user, never over a network connection.
"""

import argparse
from base64 import b64encode
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1] / 'campus')]
from plan import LEVEL
from sheets import NOTES
from alignment import OFFSET


def load(path):
    return json.loads(path.read_text())


def point(x):
    return [round(float(n), 6) for n in np.asarray(x) + OFFSET]


def photo(camera, key, title):
    c = camera[key]
    return dict(
        id='du_' + key,
        title=title,
        eye=point(c['eye']),
        aim=point(c['aim']),
        lens=c['lens'],
        sensor=c.get('sensor', 36.0),
        roll=c.get('roll_rad', 0),
        shift=[c.get('shift_x', 0.0), c.get('shift_y', 0.0)],
    )


def assemble(a):
    plates = load(a.plates / 'measurements.json')
    check = load(a.verified)
    cameras = load(a.assembly / 'buildings/library/library.json')['cameras']
    with a.glb.open('rb') as f:
        ident = hashlib.file_digest(f, 'sha256').hexdigest()
    if ident != check['sha256'] or ident != plates['glb_sha256'] or list(OFFSET) != plates['offset_m']:
        raise ValueError('Use the same GLB for the proof, plates and page')
    if sorted(d['floor'] for d in plates['floors']) != list(range(1, 6)):
        raise ValueError('Expected the five actual floor drawings')
    if plates.get('window_m') is None:
        raise ValueError('Regenerate the plates with projection window metadata')
    left, top, w, h = plates['window_m']
    camera_list = []
    for key, title in [
        ('air', '俯瞰外墙'),
        ('south', '南立面'),
        ('approach', '门前台阶'),
        ('front', '正门'),
        ('lake', '从湖岸望馆'),
        ('glass', '玻璃印字'),
        ('shield', '盾形纹样'),
        ('commons', '信息共享大厅'),
        ('circulation', '二层通道'),
        ('spines', '书架细部'),
    ]:
        camera_list.append(photo(cameras, key, title))
    pages = []
    for page in sorted(plates['floors'], key=lambda d: d['floor']):
        n = page['floor']
        with Image.open(a.plates / f'DX-{n}.png') as im:
            if im.size != (w * page['pixels_per_m'], h * page['pixels_per_m']):
                raise ValueError('Wrong projection dimensions')
            im.thumbnail((2600, 2600), Image.Resampling.LANCZOS)
            stream = BytesIO()
            im.save(stream, format='WEBP', quality=96, method=5)
        label, stations, notes = NOTES[n]
        stops = []
        for j, row in enumerate(page['controls']):
            if 'camera' in row:
                key, title = stations[j]
                if row['camera'] != 'du_' + key:
                    raise ValueError('Camera list changed')
                item = photo(cameras, key, title)
                if np.max(abs(np.asarray(item['eye']) - row['grid_eye_m'])) > 1.0e-5:
                    raise ValueError('Stale camera pose')
                camera_list.append(item)
                x, y, z = row['local_eye_m']
                mark = dict(title=title, key=item['id'], angle=row['drawing_angle'], elevation=z)
            else:
                x, y = row['local_stair_m']
                mark = dict(title=f'梯井 {j + 1}', key=None)
            mark.update(x=x, y=y, s=(x - left) / w, t=(top - y) / h)
            if not (0 <= mark['s'] <= 1 and 0 <= mark['t'] <= 1):
                raise ValueError('Off-sheet control')
            stops.append(mark)
        pages.append(
            dict(
                floor=n,
                label=label,
                notes=notes,
                z=page['z'],
                height=LEVEL[n] - page['z'],
                area=page['slab_area_m2'],
                stops=stops,
                img='data:image/webp;base64,' + b64encode(stream.getvalue()).decode(),
            )
        )
    data = dict(
        sha256=ident,
        file_bytes=a.glb.stat().st_size,
        images=check['binary']['counts']['images_sha256'],
        instances=check['placements'],
        faces=check['expanded'],
        pages=pages,
        cameras=camera_list,
        range=plates['window_m'],
        cut=plates['cut_above_floor'],
        angle=plates['azimuth_deg'],
    )
    if a.walk:
        import footways

        data['walk'] = footways.generate(a.glb, check, plates)
        print('Reachable cells', data['walk']['reach'], data['walk']['sha256'], flush=True)
    text = (HERE / 'rooms.html').read_text()
    for key, body in [
        ('/*CODE*/', (HERE / 'webgl.js').read_text()),
        ('/*GRID*/', (HERE / 'aisles.js').read_text() if a.walk else ''),
        ('/*TOUR*/', (HERE / 'walk.js').read_text() if a.walk else ''),
        (
            '/*DATA*/null',
            json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace(
                '<', '\\u003c'
            ),
        ),
    ]:
        if text.count(key) != 1:
            raise ValueError('Invalid template ' + key)
        text = text.replace(key, body, 1)
    with a.dest.open('x', encoding='utf8') as out:
        out.write(text)
    print(
        'Prepared',
        len(pages),
        'plates,',
        len(camera_list),
        'poses,',
        a.dest.stat().st_size,
        'bytes',
        flush=True,
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('assembly', 'glb', 'verified', 'plates', 'dest'):
        cli.add_argument(key, type=Path)
    cli.add_argument(
        '--walk', action='store_true', help='Add the five-storey clearance grid and camera controls'
    )
    assemble(cli.parse_args())
