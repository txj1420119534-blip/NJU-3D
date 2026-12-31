"""Three reversible, scene-local Cycles overrides for the close lenses.

The linked campus, collection offsets, instance transforms and all other
shots remain untouched. Only the new geometry needs to be local.
"""

from pathlib import Path
import sys

import bpy
import numpy as np

from botanical import read
import foilstock
import practicals
import topiary

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'campus'))
import lake_lacquer

# The aisle was metered for the room rather than for the glazed foyer.
# Leave the camera exposure curve and every other take alone.
ILLUMINATION = dict(power=0.164, level=0.36)
GROUP = {'Shelves': 'XL · Special collections', 'Song': 'XL · Garden lacquer'}
PREFIX = 'xianlin_bld_duxia_01_bound_'


def mount(root):
    (item,) = [v for v in practicals.mounts(root) if v.instance_collection.name == 'XL_Library']
    return item


def folios(collection):
    meshes = {collection.all_objects[PREFIX + str(i)].data: i for i in range(4)}
    if len(meshes) != 4:
        raise ValueError('Four bindings expected')
    return {o: meshes[o.data] for o in collection.all_objects if o.type == 'MESH' and o.data in meshes}


def library(root):
    link = mount(root)
    source = link.instance_collection
    rows = folios(source)
    cloth = foilstock.material(foilstock.tooling())
    models = {}
    swaps = {}
    for obj, idx in sorted(rows.items(), key=lambda kv: kv[0].name):
        if idx not in models:
            models[idx] = foilstock.row(idx, obj, cloth)
        swaps[obj] = new = practicals.copy_of(obj)
        new.data = models[idx]
    return practicals.prepare(root, extras={link: swaps}, **ILLUMINATION)


def pine_motion(obj, points, per):
    """The same five poses as stage.hpp at t = 0, 1.475, … 5.9 seconds."""
    obj.shape_key_add(name='Root')
    xyz = points[-2 * per :].reshape(2, per, 3).astype(float)
    x, y, z = (xyz - xyz[:, 0:1]).transpose(2, 0, 1)
    crown = np.clip((z - 0.23) / 3.31, 0, 1) ** 2
    gust = x * 0.49 + np.arange(2)[:, None] * 2.77 + 0.75 * z
    for i in range(1, 4):
        phase = i * np.pi * 0.5
        sway = np.sin(phase + gust) - np.sin(gust)
        twitch = np.sin(2 * phase + 3.17 * y) - np.sin(3.17 * y)
        raw = np.stack((0.022 * sway, 0.009 * sway + 0.0041 * twitch, 0.006 * twitch), axis=2)
        p = points.copy()
        p[-2 * per :] += (raw * crown[:, :, None]).reshape(-1, 3)
        key = obj.shape_key_add(name=f'Pine {i}')
        key.data.foreach_set('co', p.ravel())
        for tick in range(5):
            key.value = float(tick == i)
            key.keyframe_insert('value', frame=1.0 + tick * 35.4)
    for curve in obj.data.shape_keys.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'
        curve.modifiers.new('CYCLES')


def plants(obj):
    src = obj.data
    v = read(src.vertices, 'co', 3, 'f')
    f = read(src.loops, 'vertex_index', 1, 'i').reshape(-1, 3)
    uv = read(src.uv_layers['Surface'].data, 'uv', 2, 'f').reshape(-1, 3, 2)
    slots = read(src.polygons, 'material_index', 1, 'i')
    labels = [m.name.removeprefix('xl_mat_') for m in src.materials]
    if (
        len(f) != len(slots)
        or src.shape_keys
        or obj.modifiers
        or any(read(src.polygons, 'loop_total', 1, 'i') != 3)
    ):
        raise ValueError('Expected the unmodified garden')
    count, per, (v, f, slots, uv) = topiary.meshes(v, f, slots, uv, labels, len(f), len(v))
    out = practicals.copy_of(obj)
    me = bpy.data.meshes.new('XL · Two pines')
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.ravel())
    me.loops.add(f.size)
    me.loops.foreach_set('vertex_index', f.astype('i').ravel())
    me.polygons.add(count)
    me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype='i'))
    for m in src.materials:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', slots.astype('i'))
    me.update(calc_edges=True)
    if me.validate():
        raise ValueError('Check the pine meshes')
    me.uv_layers.new(name='Surface').data.foreach_set('uv', uv.ravel())
    me.update()
    out.data = me
    pine_motion(out, v, per)
    return out


def garden(root):
    hall = root.all_objects[topiary.HALL]
    nets = root.all_objects[topiary.PLANTS]
    room = practicals.copy_of(hall)
    for slot in room.material_slots:
        mat = slot.material
        tag = mat.name.removeprefix('xl_mat_')
        if tag in lake_lacquer.PALETTE:
            slot.link = 'OBJECT'
            slot.material = lake_lacquer.finish(tag, mat)
    return {hall: room, nets: plants(nets)}


def sets(pines):
    return GROUP if pines else {'Shelves': GROUP['Shelves']}


def prepare(root, *, pines=True):
    result = {'Shelves': library(root)}
    if pines:
        result['Song'] = practicals.override(root, garden(root))
    for key, group in result.items():
        group.name = GROUP[key]
    return result


def verify(root, garden, *, pines=True):
    """Check the local lights, linkage, palette and layout of each replacement."""
    link = mount(root)
    rowset = bpy.data.collections[GROUP['Shelves']]
    old = link.instance_collection
    targets = folios(old)
    lamps = practicals.verify(root, rowset, extras={link: targets}, **ILLUMINATION)
    copy = dict(practicals.changes(root, rowset, practicals.mounts(root)))[link]
    plates = [obj for obj in old.all_objects if practicals.emitter(obj) or practicals.panels(obj)]
    cases = {}
    total = 0
    for ref, obj in practicals.changes(old, copy.instance_collection, [*targets, *plates]):
        if ref not in targets:
            continue
        me = obj.data
        if (
            me.library
            or cases.setdefault(targets[ref], me) != me
            or 'Spine' not in me.uv_layers
            or 'Dye' not in me.color_attributes
            or me.materials[1] != ref.data.materials[1]
            or me.materials[0].name != 'XL · Silk and foil'
            or len(me.vertices) % 84
        ):
            raise ValueError('Incomplete book cover')
        total += len(me.vertices) // 84
    texture = bpy.data.images['XL · Tooling RGB']
    if (
        len(cases) != 4
        or sum(len(m.vertices) for m in cases.values()) != 108 * 84
        or not texture.packed_file
        or texture.colorspace_settings.name != 'Non-Color'
    ):
        raise ValueError('Missing tooling or shared shelf geometry')
    if pines:
        verify_grove(root)
    plants = set()
    for cloud in garden.objects:
        group = cloud.modifiers['Point instances'].node_group
        (node,) = [n for n in group.nodes if n.type == 'OBJECT_INFO']
        plant = node.inputs['Object'].default_value
        plants.add(plant.data)
    drops = 0
    for m in plants:
        indices = read(m.polygons, 'material_index', 1, 'i')
        count = int((indices == len(m.materials) - 1).sum())
        if not count or count != m.get('xl_water_faces') or m.materials[-1].name != 'XL · Dew 1.333':
            raise ValueError('Missing refractive surface on ' + m.name)
        drops += count
    if len(plants) != 4:
        raise ValueError('Need all four flower prototypes')
    return dict(
        practicals=lamps,
        shelves=len(targets),
        volumes=total,
        nets=len(cases),
        dew_faces=drops,
        pines=2 if pines else 0,
    )


def verify_grove(root):
    grove = bpy.data.collections[GROUP['Song']]
    hall, trees = [root.all_objects[name] for name in (topiary.HALL, topiary.PLANTS)]
    replacements = dict(practicals.changes(root, grove, [hall, trees]))
    for left, right in zip(hall.material_slots, replacements[hall].material_slots, strict=True):
        if left.material.name.removeprefix('xl_mat_') in lake_lacquer.PALETTE:
            if right.link != 'OBJECT' or right.material.library:
                raise ValueError('Expected a local varnish')
        elif left.material != right.material:
            raise ValueError('Unrelated garden material changed')
    mesh = replacements[trees].data
    if (
        mesh.library
        or not mesh.shape_keys
        or len(mesh.shape_keys.key_blocks) != 4
        or 'Surface' not in mesh.uv_layers
        or len(mesh.polygons) - len(trees.data.polygons) != 250560
    ):
        raise ValueError('Incomplete pine set')
