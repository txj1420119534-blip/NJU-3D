"""Prepare a checked multi-district picture index for the offline Xianlin atlas.

Input is the portable tree containing Gallery/<key>.png and its render
receipt. This does not copy photos from any reference cache. The optional
study numbers in album.csv refer to the 48-pair private research edition.
"""

import argparse
import csv
import json
from pathlib import Path
import re
from io import BytesIO

from PIL import Image

HERE = Path(__file__).resolve().parent
LEADS = {
    'gate': (4, 'Inscription', 'Inscription Gold2 SouthVR Inscription_cool GateDec JinDaWalk'),
    'library': (
        11,
        'AxisToLibrary',
        'L10 du_fins du_scroll du_mezzanine du_mahogany du_studyline du_lending du_air L23R L23H du_dusk Twilight',
    ),
    'teach1': (23, 'Teach_S1', 'Sishan SishanWalk Teach_S3 Teach_S1 Teach_P27 Teach_court Axis'),
    'teach2': (26, 'StairsToLecture', 'Teach_S3 Teach_lecture Teach_lectern Teach_court'),
    'gym': (31, 'Gym2025', 'Gym2025 GymSW2025 Athletics'),
    'jingwen': (32, 'JingwenRise', 'JingwenRise JingwenAtrium JingwenTheatre Athletics'),
    'museum': (34, 'MuseumDetail', 'Museum MuseumHall'),
    'office': (36, 'OfficeWide', 'OfficeWide Xingyun2025'),
    'conference': (38, 'Xingyun2025', 'Xingyun2025 WestStep HotelSouth HotelEast OfficeWide'),
    'chemistry': (48, 'Science', 'ChemistryWest ChemistrySign CubeChem CubeStair Science'),
    'environment': (49, 'Science', 'EnvName EnvGlass CubeStair Science'),
    'observatory': (50, 'Astro', 'Observatory North_24'),
    'astronomy': (51, 'North_24', 'North_24 Observatory'),
    'chunpu': (71, 'FountainShore', 'Chunpu L23R L23H Mist LakeBlue'),
    'letters': (52, 'Humanities', 'Humanities All'),
    'archive': (52, 'Humanities', 'HuaianEntry HuaianWalk Humanities All'),
}
PICKS = (
    'Inscription L10 Gold2 du_scroll du_mahogany L23R Gym2025 JingwenRise West2013 XXH_Quay LakeBlue All'
)
PLACES = [
    ['藜照湖', [95, 14]],
    ['二源广场', [18, -133]],
    ['炜华体育场', [-223, -227]],
    ['香雪海', [-629, 544]],
    ['五二〇广场', [-134, -40]],
    ['第二运动场', [-689, 721]],
    ['紫云海', [-86, 767]],
]
SHORTCUTS = ['w194504452', 'r14737621', 'r2531861', 'w99814425', 'w99814435', 'r9602132']


def parse():
    with (HERE / 'album.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    keys = {s['key'] for s in rows}
    if not rows or len(rows) != len(keys):
        raise ValueError('Ambiguous picture keys')
    if sorted(int(r['study']) for r in rows if r['study']) != list(range(1, 49)):
        raise ValueError('Study references need exactly one matching picture per observation')
    for r in rows:
        if (
            None in r
            or not r['title']
            or not r['album']
            or not r['note']
            or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', r['key'])
        ):
            raise ValueError('Please check album.csv ' + str(r))
    for words in [PICKS, *(v[2] for v in LEADS.values())]:
        if not set(words.split()) <= keys:
            raise ValueError('Unknown picture in ' + words)
    return rows


def thumbnail(src, meta, output):
    # Keep the original render intact. Disallow path traversal through
    # stale receipts or symlinks when composing a portable release tree.
    for f in (src, src.with_suffix('.json'), output):
        if f.is_symlink():
            raise ValueError('No symlinks in the album')
    with Image.open(src) as im:
        if (
            im.format != 'PNG'
            or im.size != (meta['width'], meta['height'])
            or im.getexif().get(274, 1) != 1
        ):
            raise ValueError('Image and receipt disagree ' + src.name)
        im.thumbnail((562, 420), Image.Resampling.LANCZOS)
        im = im.convert('RGB')
        data = BytesIO()
        im.save(data, format='WEBP', quality=85, method=4)
    b = data.getvalue()
    if output.exists():
        if output.read_bytes() != b:
            raise ValueError('Stale thumbnail, choose another destination ' + output.name)
        return
    with output.open('xb') as f:
        f.write(b)


def build(args):
    root = args.root
    gallery = root / 'Gallery'
    if gallery.is_symlink() or not gallery.is_dir():
        raise ValueError('Please curate a Gallery folder first')
    movies = ['Walk.html', 'stations.json']
    walk = all((root / f).is_file() for f in movies)
    if args.study and not (root / 'Study.html').is_file():
        raise ValueError('Requested private study is missing')
    catalog = dict(
        model='Xianlin.blend',
        film='Xianlin.mp4',
        companion=True,
        images=[],
        groups={},
        places=PLACES,
        shortcuts=SHORTCUTS,
    )
    if walk:
        catalog.update(walk=movies[0], stations=movies[1])
    if args.study:
        catalog['study'] = 'Study.html'
    if (root / 'Campus.html').is_file() and (root / 'Locations.json').is_file():
        catalog.update(miniature='Campus.html', locations='Locations.json')
    for tag, path in [
        ('drawing', 'Plan.pdf'),
        ('guide', 'Guide.html'),
        ('stone', 'Stone.html'),
        ('reliefs', 'Letters.html'),
        ('visits', 'Ink.html'),
        ('gates', 'Gates.html'),
        ('solar', 'Sun.html'),
    ]:
        if (root / path).is_file():
            catalog[tag] = path
    table = parse()
    ids = {}
    for r in table:
        key = r['key']
        src = gallery / (key + '.png')
        receipt = src.with_suffix('.json')
        if args.partial and not src.exists() and not receipt.exists():
            continue
        meta = json.loads(receipt.read_text())
        expected = {'Inscription_cool': 'Inscription', 'L10_diffuse': 'L10'}.get(key, key)
        if (
            meta['view'] != expected
            or len(meta['eye']) != 3
            or len(meta['aim']) != 3
            or meta['width'] < 64
            or meta['height'] < 64
        ):
            raise ValueError('Check view or frame ' + key)
        output = src.with_suffix('.webp')
        thumbnail(src, meta, output)
        item = dict(
            file='Gallery/' + src.name,
            thumb='Gallery/' + output.name,
            album=r['album'],
            title=r['title'],
            note=r['note'],
        )
        if args.study and r['study']:
            item.update(observation=int(r['study']))
        ids[key] = len(ids)
        catalog['images'].append(item)
    if not ids:
        raise ValueError('No photos found')

    def select(words):
        return [ids[key] for key in words.split() if key in ids]

    catalog['picks'] = select(PICKS) or list(range(min(8, len(ids))))
    for key, (number, cut, words) in LEADS.items():
        lead = dict(reel=[cut, 0])
        if images := select(words):
            lead['shots'] = images
        if walk:
            lead['station'] = number
        catalog['groups'][key] = lead
    with args.catalogue.open('x', encoding='utf-8') as f:
        json.dump(catalog, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('Images', len(ids), 'links', len(catalog['groups']), 'stations', walk, 'study', args.study)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('catalogue', type=Path)
    cli.add_argument(
        '--partial', action='store_true', help='Allow a subset of album.csv for a test collection'
    )
    cli.add_argument(
        '--study', action='store_true', help='Link to the separately curated private comparison book'
    )
    build(cli.parse_args())
