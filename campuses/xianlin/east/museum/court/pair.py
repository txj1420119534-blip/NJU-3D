"""Two complete and independent scenes in one local Xingyun study."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'campus')]
import studio
import render_court
import museum_set
import footfall
import doors


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def sample(scene, w, samples, threads):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.sample_clamp_indirect = 11.0
    scene.cycles.seed = 42
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.threads_mode = 'FIXED' if threads else 'AUTO'
    if threads:
        scene.render.threads = threads
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = w
    scene.render.resolution_y = round(w / scene.camera['aspect'])
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = '//Review/' + scene.camera.name[8:] + '/'


def assemble(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    first = bpy.context.scene
    first.name = '01 · 西阶 · 夕照'
    second = bpy.data.scenes.new('02 · 2022–23 · 冬展')
    tag = 'xl_hero_conference'
    with bpy.data.libraries.load(str(a.library.resolve()), link=False) as (src, dest):
        if tag not in src.collections:
            raise ValueError('Missing venue')
        dest.collections = [tag]
    fixture = bpy.data.objects.new('use_' + tag, None)
    fixture.instance_type = 'COLLECTION'
    fixture.instance_collection = dest.collections[0]
    fixture.location.z = -0.057
    foot = render_court.mesh(a.court, a.maps)
    doors.release(bpy.data.objects[doors.BODY])
    data = json.loads(a.cameras.read_text())
    doc = json.loads((a.court / 'court.json').read_text())
    # Share geometry, not the colour calibration of the summer paving.
    winter_foot = foot.copy()
    winter_foot.name = 'xl_XingyunApproach_winter'
    for scene in (first, second):
        scene.collection.objects.link(fixture)
        scene.collection.objects.link(foot if scene == first else winter_foot)
        scene.unit_settings.system = 'METRIC'
        scene.unit_settings.scale_length = 1.0
        if scene == first:
            scene.camera = studio.camera(scene.collection, 'WestStep', **data['WestStep'])
        else:
            scene.camera = museum_set.mount(scene, a.show)
            studio.camera(scene.collection, 'Xingyun2025', **data['Xingyun2025'])
        museum_set.garden(scene, doc['solar'], scene == first, a.court)
        sample(scene, 2048, 48, 0)
    # Blender can keep the append-source ID until the next reload.
    # Reject any linked dependencies. Discard only that unused ID in
    # this new, self-contained file, never the referenced .blend file.
    refs = [item.name for item in bpy.data.user_map() if item.library]
    if refs:
        raise ValueError(('Found linked data', refs[:5]))
    for library in list(bpy.data.libraries):
        bpy.data.libraries.remove(library)
    return proof()


def proof():
    cameras = {}
    for scene in bpy.data.scenes:
        cameras[scene.name] = scene.camera.name
        if museum_set.approach(scene).type != 'MESH':
            raise ValueError('Missing stairs')
        vegetation = [x for x in scene.objects if x.name.startswith('xl_summer_frame')]
        if len(vegetation) != (5 if scene.name.startswith('01') else 0):
            raise ValueError('Summer leaves in wrong study')
        if any(abs(v['ground'] - v.location.z - 0.117) > 0.001 for v in vegetation):
            raise ValueError('Displaced roots')
        n = sum(x.name.startswith('xl_sheet_') for x in scene.objects)
        if n != (8 if scene.name.startswith('02') else 0):
            raise ValueError('Banner in wrong study')
    if len(cameras) != 2 or len(bpy.data.libraries):
        raise ValueError((cameras, [(lib.name, lib.users) for lib in bpy.data.libraries]))
    textures = [img for img in bpy.data.images if img.source == 'FILE']
    if not textures or any(not m.packed_file for m in textures):
        raise ValueError('Expected packed textures')
    first = bpy.context.scene
    if not first.name.startswith('01'):
        raise ValueError('Select sunset before saving')
    return dict(
        cameras=cameras,
        images=len(textures),
        textures=sorted(t.name for t in textures),
        rays=footfall.check(first),
        glass=doors.verify(bpy.data.objects[doors.BODY]),
        objects=len(bpy.data.objects),
        triangles=sum(len(m.loop_triangles) for m in bpy.data.meshes),
    )


def run(a):
    a.output.mkdir(parents=True)
    result = assemble(a)
    if a.save:
        path = a.output / 'Xingyun.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()), compress=True, check_existing=True)
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False, use_scripts=False)
        if result != proof():
            raise ValueError('Check reopened set')
        result['file'] = digest(path)
    print('Verified', result, flush=True)
    result['frames'] = {}
    for scene in bpy.data.scenes:
        label = scene.camera.name[8:]
        if label not in a.select:
            continue
        sample(scene, a.width, a.samples, a.threads)
        dest = a.output / (label + '.png')
        scene.render.filepath = str(dest.resolve())
        bpy.ops.render.render(scene=scene.name, write_still=True)
        result['frames'][label] = digest(dest)
    if set(result['frames']) != set(a.select):
        raise ValueError('Unknown view')
    result['render'] = [a.width, a.samples, a.threads]
    (a.output / 'Xingyun.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('library', 'court', 'maps', 'cameras', 'show', 'output'):
        p.add_argument(k, type=Path)
    p.add_argument('--width', type=int, default=800)
    p.add_argument('--samples', type=int, default=5)
    p.add_argument('--threads', type=int, default=1)
    p.add_argument('--save', action='store_true')
    p.add_argument('--select', nargs='*', default=['WestStep', 'XingyunWinter'])
    run(p.parse_args())
