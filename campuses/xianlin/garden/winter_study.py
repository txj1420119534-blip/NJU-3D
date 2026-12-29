"""Make a self-contained moving close-up and stationary lens tests at the lake room.

Work in the original campus grid. Only the immediate architecture, garden trees
and the lighting needed by these lenses are present. No photos or type assets
are read here. A signed build keeps its 3D letters, a public one keeps blanks.
"""

from pathlib import Path
import argparse
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'campus')]
import edition
import lake_lacquer
import needles
import relief
import studio

END = 144
HALL = needles.PLANE + np.array([0.37, 13.794, 1.502]) @ needles.R.T
STOPS = [
    ('XXH_Entry', '正面配准'),
    ('XXH_Lacquer', '东岸配准'),
    ('Ink', '楹联笔画'),
    ('Latch', '门环与锁'),
    ('Plaque', '横匾侧光'),
    ('Drip', '檐口滴水'),
]


def at(x, y, z):
    return Vector(HALL + np.array([x, y, z]) @ needles.R.T)


def assemble(file, patch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = '香雪海园 · 松风水月榭'
    names = ['xl_view_XXH_Entry', 'xl_view_XXH_Lacquer', 'xl_sun']
    names += [
        'xl_Xiangxuehai_' + k for k in ('lake_room', 'ribbon', 'west', 'east', 'link', 'banks', 'plants')
    ]
    with bpy.data.libraries.load(str(file.resolve(strict=True)), link=False) as (src, out):
        if set(names) - set(src.objects):
            raise ValueError('Expected the complete Xianlin assembly')
        # Keep actual neighbouring garden trees for depth and reflected light.
        names += sorted(n for n in src.objects if n.startswith('xl_array_Garden_tree_') and '_mid' in n)
        out.objects = names
    for item in out.objects:
        scene.collection.objects.link(item)
    if patch:
        proof = json.loads((patch / 'checks.json').read_bytes())
        relief.attach(patch, proof)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.glossy_bounces = 3
    scene.cycles.sample_clamp_indirect = 4.2
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.fps_base = 1
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.442
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = '//Proof/Still_'
    scene.view_settings.view_transform = 'AgX'
    scene.frame_start = 1
    scene.frame_end = END + len(STOPS)
    scene.frame_preview_start = 1
    scene.frame_preview_end = END
    scene.use_preview_range = True
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return scene


def glide(frame):
    u = (frame - 1) / (END - 1)
    t = 0.375 * u + 0.625 * u * u * (3 - 2 * u)
    return t, np.array((-1.115 + 1.586 * t, -9.47 + 4.003 * t, 1.616 + 0.399 * t))


def lenses(scene):
    for key, eye, aim, lens, stop in [
        ('Ink', (-1.431, -3.387, 1.924), (-1.807, -2.155, 1.965), 75.0, 10.5),
        ('Latch', (0.815, -2.978, 1.042), (1.108, -2.06, 0.869), 67.0, 7.1),
        ('Plaque', (-0.916, -4.417, 2.031), (0.0, -2.425, 2.767), 35.2, 8.2),
        ('Drip', (-1.26, -5.28, 3.671), (-0.076, -3.265, 3.043), 70.0, 10.0),
    ]:
        cam = studio.camera(scene.collection, key, at(*eye), at(*aim), lens)
        cam.data.dof.use_dof = True
        cam.data.dof.aperture_fstop = stop
        cam.data.dof.aperture_blades = 9
    for n, (key, title) in enumerate(STOPS):
        cam = scene.objects['xl_view_' + key]
        lake_lacquer.focus(cam)
        scene.timeline_markers.new(title, frame=END + n + 1).camera = cam
    cam = studio.camera(scene.collection, 'Flurry', at(-1.115, -9.47, 1.616), at(0, -2.14, 1.941), 47.3)
    scene.timeline_markers.new('雪中近榭', frame=1).camera = cam
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_blades = 9
    cam.data.dof.aperture_fstop = 6.6
    # A low, continuous six-second move towards the inscription. Exterior
    # only. End the move at the south side of the terrace railing.
    for frame in range(1, END + 1):
        t, pos = glide(frame)
        cam.location = at(*pos)
        aim = at(-0.024 + 0.036 * t, -2.14 - 0.258 * t, 1.941 + 0.782 * (t * 1.231 - 0.231 * t * t))
        ray = aim - cam.location
        cam.rotation_euler = ray.to_track_quat('-Z', 'Y').to_euler()
        cam.data.dof.focus_distance = ray.length
        cam.keyframe_insert('location', frame=frame)
        cam.keyframe_insert('rotation_euler', frame=frame)
        cam.data.dof.keyframe_insert('focus_distance', frame=frame)
    scene.camera = cam
    return cam


def flurries(scene):
    """Four flocks at different velocities. True 3D camera and shutter blur."""
    coll = bpy.data.collections.new('初雪 · Snow')
    scene.collection.children.link(coll)
    snow = bpy.data.materials.new('xl_snow')
    snow.use_nodes = True
    shader = next(n for n in snow.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (0.861, 0.932, 1.0, 1.0)
    shader.inputs['Roughness'].default_value = 0.72
    shader.inputs['Emission Color'].default_value = (0.74, 0.846, 0.963, 1.0)
    shader.inputs['Emission Strength'].default_value = 0.263
    rng = np.random.default_rng(490641)
    # Irregular octahedra, local spindle vertical. Keep out of the covered
    # walkway. The unseen volume above the frame feeds the entire shot.
    verts = np.array([[1, 0, 0], [0, 0.8, 0], [-0.91, 0, 0], [0, -0.83, 0], [0, 0, 1.27], [0, 0, -0.915]])
    faces = np.array([(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)])
    count = 0
    for i, (dx, dy, dz, n, r) in enumerate(
        [
            (0.522, -0.06, -1.37, 3190, 0.0023),
            (0.337, -0.103, -0.937, 1658, 0.0035),
            (0.472, -0.058, -1.153, 2098, 0.0032),
            (0.354, 0.017, -0.863, 775, 0.0056),
        ]
    ):
        p = rng.uniform([-6.3, -10.68, -0.52], [3.48, -3.478, 4.823 - 6.12 * dz], size=(n, 3))
        def gust(t):
            return np.array((t * dx + 0.11 * np.sin(t * 1.93 + i), t * dy, t * dz))

        # The virtual lens has a rain hood. Re-sample near passes along
        # the full move, including shutter endpoints. Otherwise a single
        # large blurred flake can cover a character for several frames.
        rays = np.array([glide(j)[1] - gust((j - 1) / 24.0) for j in range(0, END + 2, 2)])
        for trial in range(13):
            close = np.zeros(n, bool)
            for eye in rays:
                delta = p - eye
                close |= np.einsum('ij,ij->i', delta, delta) < 1.109**2
            if not close.any():
                break
            p[close] = rng.uniform(
                [-6.3, -10.68, -0.52], [3.48, -3.478, 4.823 - 6.12 * dz], size=(close.sum(), 3)
            )
        else:
            raise ValueError('Could not keep the snow clear of the camera')
        scale = rng.uniform(0.63, 1.41, (n, 1, 1)) * r
        co = (p[:, None] + scale * verts).reshape(-1, 3)
        ids = (np.arange(n)[:, None, None] * 6 + faces[None]).reshape(-1, 3)
        geom = dict(
            v=np.ascontiguousarray(co, dtype='f'),
            f=np.ascontiguousarray(ids, dtype='i'),
            mids=np.zeros(len(ids), 'i'),
            smooth=np.ones(len(ids), bool),
        )
        ob = studio.new_mesh('xl_flake_' + str(i), geom, lambda tag: snow, dict(materials=['snow']))
        coll.objects.link(ob)
        ob.visible_shadow = False
        ob.display_type = 'WIRE'
        ob.rotation_euler.z = np.radians(17.7)
        for j in range(0, END + 7, 6):
            t = (j - 1) / 24.0
            ob.location = at(*gust(t))
            ob.keyframe_insert('location', frame=j)
        # Leave the inspection frames clear.
        for frame, off in [(END, False), (END + 1, True)]:
            ob.hide_render = off
            ob.keyframe_insert('hide_render', frame=frame)
        count += n
    return count


def inspect(scene):
    if bpy.data.libraries or bpy.data.texts or bpy.data.sounds:
        raise ValueError(
            (
                'Study should be standalone',
                [(b.name, b.users) for b in bpy.data.libraries],
                list(bpy.data.sounds.keys()),
                list(bpy.data.texts.keys()),
            )
        )
    textures = []
    for image in bpy.data.images:
        if image.source not in ('VIEWER', 'GENERATED'):
            if not image.packed_file:
                raise ValueError('Unpacked image ' + image.name)
            textures.append(image.name)
    markers = {m.frame: m.camera.name for m in scene.timeline_markers}
    expected = {1: 'xl_view_Flurry', **{END + j + 1: 'xl_view_' + k for j, (k, t) in enumerate(STOPS)}}
    if markers != expected or len(scene.timeline_markers) != len(expected):
        raise ValueError('Camera markers changed')
    checks = []
    for frame in [1, END // 2, END, *range(END + 1, END + len(STOPS) + 1)]:
        scene.frame_set(frame)
        cam = scene.camera
        if cam.name != expected.get(frame, expected[1]):
            raise ValueError('Wrong camera ' + cam.name)
        if any(scene.objects[f'xl_flake_{i}'].hide_render != (frame > END) for i in range(4)):
            raise ValueError('Wrong weather')
        checks.append([frame, cam.name, list(cam.location), cam.data.dof.focus_distance])
    scene.frame_set(1)
    return dict(textures=sorted(textures), markers=markers, lenses=checks, objects=len(scene.objects))


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('dest', type=Path)
    p.add_argument('--patch', type=Path, help='Optional preflighted layer for an older lettered scene')
    a = p.parse_args(argv)
    if a.dest.exists():
        raise FileExistsError(a.dest)
    scene = assemble(a.source, a.patch)
    lenses(scene)
    finish = lake_lacquer.weather(scene)
    particles = flurries(scene)
    # Blender keeps the library datablock of an appended file until
    # the session ends. Require local IDs before dropping that in-memory
    # handle, and check for libraries again on a fresh reopen.
    blocks = bpy.data.user_map()
    linked = [b.name for b in blocks if b.library]
    if linked:
        raise ValueError(('Unexpected linked dependencies', linked))
    for lib in list(bpy.data.libraries):
        if blocks.get(lib) or Path(lib.filepath).resolve() != a.source.resolve():
            raise ValueError('Unexpected source library ' + lib.name)
        bpy.data.libraries.remove(lib)
    info = inspect(scene)
    a.dest.mkdir(parents=True)
    target = (a.dest / 'LakeRoom.blend').resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
    recent = inspect(bpy.context.scene)
    # Saving prunes unused textures from material copies.
    if any(recent[k] != info[k] for k in ('markers', 'lenses', 'objects')):
        raise ValueError('Scene changed on reopen')
    report = dict(sha256=edition.digest(target), flakes=particles, surfaces=finish, reopened=recent)
    edition.write(a.dest / 'LakeRoom.json', report)
    print(report)


if __name__ == '__main__':
    try:
        main(sys.argv[sys.argv.index('--') + 1 :])
    finally:
        bpy.ops.wm.read_factory_settings(use_empty=True)
