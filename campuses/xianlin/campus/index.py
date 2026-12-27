"""Combine non-overlapping architectural indices and guard coordinate provenance."""
import argparse
from pathlib import Path
import json


def combine(vectors, files, out):
    src = json.loads(vectors.read_text())
    data = {k: src[k] for k in ('crs', 'origin', 'origin_id', 'license', 'attribution')}
    data.update(groups=[], cuts=[], context_skip=[])
    keys, ids, collections = set(), set(), set()
    available = {i['id'] for i in src['items'] if i['kind'] == 'building'}
    for path in files:
        parts = json.loads(path.read_text())
        if parts['origin'] != src['origin'] or parts['crs'] != src['crs']:
            raise ValueError(f'Mixed origins in {path}')
        for item in ('cuts', 'context_skip'):
            data[item].extend(parts.get(item, ()))
        for item in parts['groups']:
            key, name, uses = item['key'], item['collection'], set(item['ids'])
            if key in keys or name in collections or uses & ids or uses - available:
                raise ValueError(f'Invalid or duplicated architectural assignment {key} {uses & ids} {uses - available}')
            keys.add(key)
            collections.add(name)
            ids.update(uses)
            data['groups'].append(item)
    with out.open('x') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(len(keys), 'assemblies,', len(ids), 'reserved building source ids')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('vectors', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('files', nargs='+', type=Path)
    opt = p.parse_args()
    combine(opt.vectors, opt.files, opt.output)
