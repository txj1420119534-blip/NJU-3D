"""Local window-light study. Follow Du Xia Library's two collection instances.

Local overrides for a single shot can include bindings and separate light levels.
The dusk collection, its visibility keys and the other shots stay linked.
"""

import math
import bpy

NAME = 'XL · Library daylight'
SOURCE = 'xl_practical_source'
POWER = 0.094
STRIP = 'xianlin_mat_duxia_strip_01'
LEVEL = 0.08
GROUPS = {'XL_Library', 'XL_Library_Lamps'}


def emitter(obj):
    return obj.type == 'LIGHT' and obj.name.startswith('xl_dx_') and obj.data.type == 'AREA'


def panels(obj):
    if obj.type != 'MESH':
        return []
    return [i for i, s in enumerate(obj.material_slots) if s.material and s.material.name == STRIP]


def gain(material):
    (shader,) = (node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    control = shader.inputs['Emission Strength']
    if control.is_linked:
        raise ValueError('Check the practical emission graph')
    return control


def mounts(root):
    result = [
        ob
        for ob in root.all_objects
        if ob.instance_type == 'COLLECTION'
        and ob.instance_collection
        and ob.instance_collection.name in GROUPS
    ]
    if len(result) != 2 or {o.instance_collection.name for o in result} != GROUPS:
        raise ValueError('Check both library instances')
    return result


def override(root, copies):
    """Share untouched branches and preserve the collection offsets of linked assemblies."""
    paths = {}

    def branch(source):
        if source in paths:
            return paths[source]
        if not any(o in copies for o in source.all_objects):
            return source
        col = bpy.data.collections.new(NAME if source == root else 'Print · ' + source.name)
        paths[source] = col
        col.hide_render = source.hide_render
        col.hide_viewport = source.hide_viewport
        col.instance_offset = source.instance_offset
        for o in source.objects:
            col.objects.link(copies.get(o, o))
        for child in source.children:
            col.children.link(branch(child))
        return col

    return branch(root)


def copy_of(obj):
    day = obj.copy()
    day.name = 'Print · ' + obj.name
    day[SOURCE] = obj.name
    return day


def prepare(root, *, power=POWER, level=LEVEL, extras=None):
    """Set a local dimmer and optionally replace shelf rows on this same branch."""
    extras = extras or {}
    replacements, lamps, finishes = {}, {}, {}
    for mount in mounts(root):
        base = mount.instance_collection
        copies = {}
        for obj in sorted(base.all_objects, key=lambda x: x.name):
            indices = panels(obj)
            if not emitter(obj) and not indices:
                continue
            day = copies[obj] = copy_of(obj)
            if emitter(obj):
                if obj.data.animation_data and obj.data.animation_data.action:
                    raise ValueError('Do not replace a lamp cue')
                if obj.data not in lamps:
                    data = obj.data.copy()
                    data.energy *= power
                    lamps[obj.data] = data
                day.data = lamps[obj.data]
            for i in indices:
                mat = obj.material_slots[i].material
                if mat not in finishes:
                    strip = mat.copy()
                    gain(strip).default_value = level
                    finishes[mat] = strip
                slot = day.material_slots[i]
                slot.link = 'OBJECT'
                slot.material = finishes[mat]
        if not copies:
            raise ValueError('No practicals in ' + base.name)
        if copies.keys() & extras.get(mount, {}).keys():
            raise ValueError('An inserted object overlaps a practical')
        copies.update(extras.get(mount, {}))
        unit = replacements[mount] = copy_of(mount)
        unit.instance_collection = override(base, copies)
    group = override(root, replacements)
    print('Interior lighting', verify(root, group, power=power, level=level, extras=extras), flush=True)
    return group


def changes(root, group, wanted):
    source = set(root.all_objects)
    lookup = {o.name: o for o in wanted}
    actual = set(group.all_objects)
    if (
        len(actual) != len(source)
        or source - actual != set(lookup.values())
        or root.instance_offset != group.instance_offset
    ):
        raise ValueError('Library set membership changed')
    for obj in actual - source:
        original = lookup.pop(obj[SOURCE])
        if (
            obj.library
            or obj.type != original.type
            or obj.parent != original.parent
            or obj.matrix_basis != original.matrix_basis
        ):
            raise ValueError('Practical moved')
        yield original, obj
    if lookup:
        raise ValueError('Missing practicals')


def verify(root, group, *, power=POWER, level=LEVEL, extras=None):
    """Check that no object was lost and the source light data is distinct."""
    extras = extras or {}
    lights = strips = 0
    for mount, copy in changes(root, group, mounts(root)):
        base = mount.instance_collection
        targets = [o for o in base.all_objects if emitter(o) or panels(o)]
        extra = extras.get(mount, ())
        for original, obj in changes(base, copy.instance_collection, [*targets, *extra]):
            if original in extra:
                continue
            if emitter(original):
                if obj.data.library or not math.isclose(
                    obj.data.energy, original.data.energy * power, rel_tol=1.0e-5
                ):
                    raise ValueError('Unexpected daylight wattage')
                lights += 1
            else:
                if obj.data != original.data:
                    raise ValueError('Changed geometry')
                for i in panels(original):
                    slot = obj.material_slots[i]
                    if (
                        slot.link != 'OBJECT'
                        or slot.material.library
                        or not math.isclose(gain(slot.material).default_value, level, abs_tol=1.0e-5)
                    ):
                        raise ValueError('Missing local strip finish')
                    strips += 1
    if not lights or not strips:
        raise ValueError('Incomplete practical selection')
    return dict(areas=lights, strips=strips)
