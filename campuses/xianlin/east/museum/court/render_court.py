"""Rehearse both west-side cameras against the assembled road and new court."""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
XL = HERE.parents[2]
sys.path[:0] = [str(HERE), str(XL / 'campus'), str(XL / 'library')]
import studio
import light
from match import Skies


def glow(scene, solar):
    light.select(scene, 'day', 0.13)
    sun = bpy.data.objects['xl_sun']
    sun.animation_data_clear()
    sun.rotation_euler = Vector(solar['direction']).to_track_quat('Z', 'Y').to_euler()
    sun.data.angle = 0.014
    sun.data.color = (1.0, 0.685, 0.281)
    sun.data.energy = 3.3
    bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Strength'].default_value = 0.48


def mesh(source, maps=None):
    tag = 'XingyunApproach'
    meta = json.loads((source / (tag + '.json')).read_text())
    mats = studio.Surfaces(maps) if maps else studio.Surfaces(None, fast=True)

    def sample(name):
        if name == 'gallery_frit':
            m = bpy.data.materials.new('xl_mat_gallery_frit')
            m.diffuse_color = (0.549, 0.336, 0.256, 1.0)
            m.roughness = 0.214
            m.metallic = 0.572
            m.use_nodes = True
            bs = m.node_tree.nodes['Principled BSDF']
            bs.inputs['Base Color'].default_value = m.diffuse_color
            bs.inputs['Metallic'].default_value = m.metallic
            bs.inputs['Roughness'].default_value = m.roughness
            bs.inputs['Coat Weight'].default_value = 0.37
            bs.inputs['Coat Roughness'].default_value = 0.083
            return m
        m = bpy.data.materials.get('xl_mat_' + name)
        return m if m and not m.library else mats(name)

    with np.load(source / (tag + '.npz'), allow_pickle=False) as data:
        ob = studio.new_mesh('xl_' + tag, data, sample, meta)
    if (
        ob.data.validate(verbose=True)
        or len(ob.data.polygons) != meta['triangles']
        or not ob.data.uv_layers.active
    ):
        raise ValueError('Review the approach tessellation')
    return ob


def run(a):
    import doors

    a.output.mkdir(parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    tag = 'xl_hero_conference'
    with bpy.data.libraries.load(str(a.library.resolve()), link=False) as (src, dest):
        if tag not in src.collections:
            raise ValueError(tag)
        dest.collections = [tag]
    fixture = bpy.data.objects.new('use_' + tag, None)
    fixture.instance_type = 'COLLECTION'
    fixture.instance_collection = dest.collections[0]
    fixture.location.z = -0.057
    scene.collection.objects.link(fixture)
    light.build(Skies(a.maps), scene, scene.collection)
    scene.collection.objects.link(mesh(a.court, a.maps))
    doors.release(bpy.data.objects[doors.BODY])
    doors.verify(bpy.data.objects[doors.BODY])
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = a.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.sample_clamp_indirect = 7
    scene.cycles.seed = 51
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 1
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    data = json.loads(a.cameras.read_text())
    doc = json.loads((a.court / 'court.json').read_text())
    for key in a.select:
        q = data[key].copy()
        q.pop('label')
        cam = studio.camera(scene.collection, 'Fit_' + key, **q)
        if key == 'WestStep':
            glow(scene, doc['solar'])
        else:
            light.select(scene, 'day', -0.3)
        scene.camera = cam
        scene.render.resolution_x = a.width
        scene.render.resolution_y = round(a.width / q['aspect'])
        scene.render.filepath = str((a.output / (key + '.png')).resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('library', 'court', 'maps', 'cameras', 'output'):
        p.add_argument(k, type=Path)
    p.add_argument('--width', type=int, default=800)
    p.add_argument('--samples', type=int, default=5)
    p.add_argument(
        '--select', nargs='+', default=['WestStep', 'Xingyun2025'], choices=['WestStep', 'Xingyun2025']
    )
    run(p.parse_args())
