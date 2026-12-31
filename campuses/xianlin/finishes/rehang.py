"""Render the *imported* Xianlin GLB coupons in the original studio.

For a like-for-like comparison supply the width and samples from studio.py.
The two boards share the original camera and lighting formulas. Apart from
undoing the layout offset, no material or mesh from the GLB is changed.
"""

import argparse
from pathlib import Path
import json
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalogue
import studio


def rehang(folder, target, width, samples, threads):
    port = folder / 'Surfaces.glb'
    receipt = json.loads((folder / 'Transfer.json').read_text(encoding='utf8'))
    if catalogue.digest(port) != receipt['glb']:
        raise ValueError('Use the original transfer and receipt')
    if list(receipt['slots']) != list(studio.CHIPS):
        raise ValueError('Two complete boards are needed')
    if catalogue.examine(port, receipt['slots']) != receipt['images']:
        raise ValueError('Embedded map count changed')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = bpy.context.scene
    if bpy.ops.import_scene.gltf(filepath=str(port), import_shading='NORMALS') != {'FINISHED'}:
        raise RuntimeError('Failed to reopen GLB')
    chips = {obj.name: obj for obj in source.objects}
    if chips.keys() != studio.CHIPS.keys():
        raise ValueError('Changed geometry list')
    target.mkdir(parents=True, exist_ok=False)
    names = list(studio.CHIPS)
    for key, section, shift, columns in (
        ('Surfaces', names[:12], 0.316, 4),
        ('Architecture', names[12:], -0.474, 5),
    ):
        scene = bpy.data.scenes.new(key)
        tiles = []
        for role in section:
            obj = chips[role]
            if obj.active_material.name != role:
                raise ValueError('Unexpected material ' + role)
            obj.location.z -= shift
            scene.collection.objects.link(obj)
            tiles.append(obj)
        studio.board(scene, (), width, columns, imported=tiles)
        studio.sample(scene, tiles, target / (key + '.png'), samples, threads)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path, help='Directory from catalogue.py (no --only)')
    p.add_argument('out', type=Path)
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--width', type=int, default=1280)
    p.add_argument('--samples', type=int, default=8)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if not (320 <= a.width <= 8192 and 1 <= a.samples <= 4096 and 1 <= a.threads <= 256):
        p.error('Invalid render settings')
    rehang(a.folder.resolve(strict=True), a.out.resolve(), a.width, a.samples, a.threads)


if __name__ == '__main__':
    main()
