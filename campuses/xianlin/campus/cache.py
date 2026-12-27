"""Fetch only the CC0 lighting and PBR images selected for the Blender assembly."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

MANIFEST = json.loads(Path(__file__).with_name('maps.json').read_text())


def verify(item):
    path, data, online = item
    if not path.is_file() and online:
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            p = Path(temp) / path.name
            subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location',
                            '--retry', '2', '--max-time', '120', '--proto', '=https',
                            '-A', 'NJU-3D Blender studies (https://github.com/txj1420119534-blip/NJU-3D)',
                            data['url'], '-o', str(p)], check=True)
            verify((p, data, False))
            if not path.exists():
                path.hardlink_to(p)
    if sha256(path.read_bytes()).hexdigest() != data['sha256']:
        raise ValueError('Unexpected media. Please preserve and inspect: '+str(path))
    return path.stat().st_size


def assets(path, online=False):
    path.mkdir(parents=True, exist_ok=True)
    jobs = [(path/name, data, online) for item in MANIFEST.values() for name, data in item['files'].items()]
    with ThreadPoolExecutor(3) as pool:
        size = sum(pool.map(verify, jobs))
    print(len(jobs), 'verified CC0 images,', size, 'bytes')


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('cache', type=Path)
    args.add_argument('--fetch', action='store_true')
    opt = args.parse_args()
    assets(opt.cache, opt.fetch)
