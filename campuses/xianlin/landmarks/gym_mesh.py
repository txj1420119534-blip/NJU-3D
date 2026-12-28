"""Rebuild only the structural mesh for the optional 2025 court study.

Leave the source collection and each of its lettering objects intact.
The caller copies the references and swaps just the large mesh in a copy.
"""

import argparse
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import Kit
import film
import gym_survey
import sports


def build(plates, out):
    data = json.loads(plates.read_bytes())
    info = next(row for row in data['index']['groups'] if row['key'] == 'gym')
    kit = Kit(data)
    kit.film = film
    batch = kit.begin(info)
    rows = [data['buildings'][i] for i in info['ids']]
    gym_survey.build(batch, rows, sports.hall, sports.north_wing, west_court=True)
    mesh = batch.mesh('gym_court')
    if not mesh.uv_layers or len(mesh.polygons) < 1000:
        raise ValueError('Incomplete hall')
    path = out / 'GymSkin.blend'
    if path.exists():
        raise FileExistsError(path)
    bpy.data.libraries.write(str(path.resolve()), {mesh}, fake_user=True, compress=True)
    print(mesh.name, len(mesh.vertices), len(mesh.polygons))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('plates', type=Path)
    cli.add_argument('court', type=Path)
    a = cli.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        build(a.plates, a.court)
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
