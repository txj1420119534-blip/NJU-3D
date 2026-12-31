"""Compare the four rolls in feature order without re-rendering or changing the originals."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import album
import feature


def gather(sheet, roots, prints=(), pickup=()):
    if feature.plan(roots) != sheet:
        raise ValueError('The feature cut and source reels disagree')
    links = sheet['links']
    groups = {key: [] for key in links.values()}
    if len(groups) != len(roots):
        raise ValueError('Expected distinct camera rolls')

    def group(folders):
        sets = {key: [] for key in groups}
        for folder in folders:
            edit = feature.read(folder / 'stills.json')['edit']
            if edit not in sets:
                raise ValueError(f'Unknown roll for {folder}')
            sets[edit].append(folder)
        return sets

    large, replacements = group(prints), group(pickup)
    pairs = {}
    settings = set()
    for key, root in roots.items():
        rows, size, samples = album.pairs(
            root / 'edit/cut.json',
            root / 'control',
            root / 'stills',
            large[links[key]],
            replacements[links[key]],
        )
        settings.add((*size, samples))
        pairs[key] = rows
    if len(settings) != 1:
        raise ValueError('Match the size and sampling across all four rolls')
    ((width, height, samples),) = settings
    result = []
    for shot in sheet['cuts']:
        # One name (Magic) is in two different source edits. Use the roll
        # and exact in/out points as well as the name, including trimmed shots.
        a = shot['first']
        b = a + shot['end'] - shot['start']
        valid = [
            row for row in pairs[shot['reel']] if row['shot'] == shot['name'] and a <= row['frame'] <= b
        ]
        if not valid:
            raise ValueError(f'No matching still within {shot["reel"]} / {shot["name"]} {a}–{b}')
        entry = min(valid, key=lambda row: (abs(row['frame'] * 2 - (a + b)), row['frame']))
        start = shot['start']
        result.append(dict(entry, start=start, frame=start + entry['frame'] - a))
    return result, [width, height], samples


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('feature', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('source', nargs=4, type=Path, help='Four original rolls, in A B C D order')
    p.add_argument('--film', action='store_true', help='Include the complete feature film')
    p.add_argument('--prints', type=Path, action='append', default=[])
    p.add_argument('--pickup', type=Path, action='append', default=[])
    a = p.parse_args()
    cut = a.feature / 'cut.json'
    roots = dict(zip('ABCD', a.source, strict=True))
    film = a.feature / 'publish/Scope.mp4' if a.film else None
    if a.output.exists():
        raise FileExistsError(a.output)
    if film and not film.with_name('release.json').is_file():
        raise ValueError('Publish and check the feature film before including it')
    album.pack(cut, film, a.output, *gather(feature.read(cut), roots, a.prints, a.pickup))


if __name__ == '__main__':
    main()
