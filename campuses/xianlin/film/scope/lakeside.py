"""Give the dolly the same camphor treatment in native Cycles.

The two south bank trees share one linked point array. Split the result of
the scatter, not its input or the campus library. Only the first root uses
the close prototype. Keep the wind driver of the other planted trees.
"""

import bpy
import numpy as np
from mathutils import Euler, Matrix

from botanical import read
import laurel
import practicals

GROUP = 'XL · South bank'
CLOUD = 'xl_array_Wetlands_tree_camphor_high2'


def frame(cloud):
    data = cloud.data
    if len(data.vertices) != 2 or np.linalg.norm(np.array(data.vertices[0].co)[:2] - laurel.BASE) > 0.12:
        raise ValueError('Recheck the first south-bank tree')

    def attribute(name):
        return data.attributes[name].data[0].vector

    r = Euler(attribute('rotation_euler')).to_matrix().to_4x4()
    tr = Matrix.Translation(data.vertices[0].co)
    s = Matrix.Diagonal((*attribute('scale_xyz'), 1.0))
    return np.asarray(cloud.matrix_world @ tr @ r @ s, dtype='f')[:3]


def opening(obj):
    """Measure the same wind pose used to select shoots by film/export.py."""
    scene = bpy.data.scenes.new('Opening pose')
    try:
        scene.collection.objects.link(obj)
        scene.frame_set(1)
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            dg = bpy.context.evaluated_depsgraph_get()
            return read(obj.evaluated_get(dg).data.vertices, 'co', 3, 'f')
    finally:
        bpy.data.scenes.remove(scene)


def template(src, pose):
    import studio

    mesh = src.data
    v = read(mesh.vertices, 'co', 3, 'f')
    f = read(mesh.loops, 'vertex_index', 1, 'i').reshape(-1, 3)
    material = read(mesh.polygons, 'material_index', 1, 'i')
    shade = read(mesh.polygons, 'use_smooth', 1, '?')
    mats = [{'name': m.name} for m in mesh.materials]
    labels = [m.name.removeprefix('xl_mat_') for m in mesh.materials]
    if (
        src.name != laurel.TREE
        or len(f) != len(material)
        or any(read(mesh.polygons, 'loop_total', 1, 'i') != 3)
    ):
        raise ValueError('Check source camphor')
    t = material.astype('<u4') | (shade.astype('<u4') << 31)
    xyz, faces, slots, _, _, _ = laurel.grow(v, f, t, mats, pose, opening(src))
    arrays = dict(
        v=xyz, f=faces.astype('i'), mids=slots & (laurel.SMOOTH - 1), smooth=slots >= laurel.SMOOTH
    )
    obj = studio.new_mesh(
        'XL · Camphor shoots', arrays, dict(zip(labels, mesh.materials)).get, dict(materials=labels)
    )
    if obj.data.validate():
        raise ValueError('Check the curved leaves')
    studio.wind(obj, laurel.TREE.removeprefix('xl_'))
    return obj


def prepare(root):
    source = root.all_objects[CLOUD]
    copy = practicals.copy_of(source)
    mod = copy.modifiers['Point instances']
    tree = mod.node_group.copy()
    mod.node_group = tree
    tree.name = 'XL · South bank scatter'
    node = tree.nodes
    (old,) = [item for item in node if item.type == 'INSTANCE_ON_POINTS']
    (info,) = [item for item in node if item.type == 'OBJECT_INFO']
    (end,) = [item for item in node if item.type == 'GROUP_OUTPUT']
    src = info.inputs['Object'].default_value
    grown = template(src, frame(source))

    def add(kind, x, y):
        n = node.new(kind)
        n.location = (x, y)
        return n

    wire = tree.links.new
    idx = add('GeometryNodeInputIndex', -704, 539)
    near = add('ShaderNodeMath', -427, 647)
    near.operation = 'LESS_THAN'
    far = add('ShaderNodeMath', -193, 526)
    far.operation = 'GREATER_THAN'
    for compare in [near, far]:
        compare.inputs[1].default_value = 0.5
        wire(idx.outputs['Index'], compare.inputs[0])
    detail = add('GeometryNodeObjectInfo', -218, 943)
    detail.inputs['Object'].default_value = grown
    detail.inputs['As Instance'].default_value = True
    branch = add('GeometryNodeInstanceOnPoints', 82, 823)
    for name in ['Points', 'Rotation', 'Scale']:
        wire(old.inputs[name].links[0].from_socket, branch.inputs[name])
    wire(detail.outputs['Geometry'], branch.inputs['Instance'])
    wire(near.outputs[0], branch.inputs['Selection'])
    wire(far.outputs[0], old.inputs['Selection'])
    joined = add('GeometryNodeJoinGeometry', 398, 436)
    for emit in (branch, old):
        wire(emit.outputs['Instances'], joined.inputs['Geometry'])
    end.location = (631, 420)
    wire(joined.outputs[0], end.inputs['Geometry'])
    result = practicals.override(root, {source: copy})
    result.name = GROUP
    return result


def verify(root, group):
    source = root.all_objects[CLOUD]
    ((_, local),) = practicals.changes(root, group, [source])
    frame(local)
    if local.data != source.data:
        raise ValueError('South-bank point array changed')
    tree = local.modifiers['Point instances'].node_group
    (end,) = [n for n in tree.nodes if n.type == 'GROUP_OUTPUT']
    merge = end.inputs['Geometry'].links[0].from_node
    if tree.library or merge.type != 'JOIN_GEOMETRY' or len(merge.inputs[0].links) != 2:
        raise ValueError('Missing the split scatter')
    templates = {}
    for link in merge.inputs[0].links:
        emit = link.from_node
        select = emit.inputs['Selection'].links[0].from_node
        info = emit.inputs['Instance'].links[0].from_node
        if (
            not info.inputs['As Instance'].default_value
            or select.inputs[1].default_value != 0.5
            or select.inputs[0].links[0].from_node.type != 'INDEX'
        ):
            raise ValueError('Changed the point selection')
        templates[select.operation] = info.inputs['Object'].default_value
    close, linked = templates['LESS_THAN'], templates['GREATER_THAN']
    if (
        linked.name != laurel.TREE
        or not linked.library
        or close.library
        or not close.data.shape_keys
        or len(close.data.uv_layers) == 0
        or list(linked.data.materials) != list(close.data.materials)
    ):
        raise ValueError('Check the wind, UVs and palette')
    count, rem = divmod(len(close.data.vertices) - len(linked.data.vertices), 136)
    if count < 1 or rem or len(close.data.polygons) - len(linked.data.polygons) != 182 * count:
        raise ValueError('Check the number of curved leaves')
    return dict(shoots=count, leaves=count * 3, triangles=len(close.data.polygons))
