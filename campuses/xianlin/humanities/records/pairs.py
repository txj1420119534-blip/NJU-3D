"""Reopen the same archive collection in both editions and compare from fixed photo stations."""

import argparse
from pathlib import Path
import json
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rebuild
import camera

sys.path.insert(0, str(rebuild.CAMPUS / 'campus'))
import edition


def compare(a):
    data = json.loads(a.measurement.read_text(encoding='utf-8'))['camera']
    result = {}
    refs = {}
    for tag, root in [('before', a.before), ('after', a.after)]:
        docs = json.loads((root / 'libraries.json').read_text(encoding='utf-8'))
        if tag == 'after' and docs['huaian']['calibration'] != edition.digest(a.measurement):
            raise ValueError('Use the calibration supplied when revising the model')
        path = (root / 'Libraries/humanities.blend').resolve(strict=True)
        if edition.digest(path) != docs['links'][path.name]['sha256']:
            raise ValueError('Humanities library differs from manifest')
        refs[tag] = path
    a.out.mkdir()
    for tag, path in refs.items():
        bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False, load_ui=False)
        bpy.context.view_layer.update()
        root = a.out / tag
        root.mkdir()
        scene = bpy.context.scene
        if bool(scene.get('records_revision')) != (tag == 'after'):
            raise ValueError('Use the original library first')
        origin = rebuild.datum(scene)
        result[tag] = camera.paint(scene, data, root, a.edge, a.samples, a.ev)
        if tag == 'before':
            original = origin.copy()
        elif original != origin:
            raise ValueError('Loss of campus registration')
    for key in data:
        x, y = result['before'][key], result['after'][key]
        if x['sha256'] == y['sha256'] or x['camera'] != y['camera'] or x['sun'] != y['sun']:
            raise ValueError('Inspect framing and lighting for ' + key)
    edition.write(a.out / 'pairs.json', dict(exposure=a.ev, samples=a.samples, **result))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('before', 'after', 'measurement', 'out'):
        cli.add_argument(key, type=Path)
    cli.add_argument('--edge', type=int, default=680)
    cli.add_argument('--samples', type=int, default=5)
    cli.add_argument('--ev', type=float, default=-0.18)
    args = cli.parse_args()
    if args.edge < 260 or args.samples < 1:
        cli.error('Positive sample count, long edge >=260')
    try:
        compare(args)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
