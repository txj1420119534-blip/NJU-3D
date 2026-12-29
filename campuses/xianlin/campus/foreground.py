"""Optional close-range geometry and optics for the portable gate study.

Change only an in-memory assembly. Preserve the terrain and all lettering.
A point attribute selects the detailed prototype only on the front lawn.
"""
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio


def turf():
    # The scatter's XYZ scales are ~.7, .7, .33. The tip should be 2-4 cm
    # above grade and the whole ribbon about 2-5 mm across at its widest.
    rng=np.random.default_rng(1662026)
    vertices=[]
    faces=[]
    ids=[]
    for j in range(653):
        angle=2.39996323*j
        r=.61*rng.random()**.54
        stem=np.array([cos(angle)*r,sin(angle)*r,0.])
        turn=angle+rng.uniform(-2.17,2.17)
        width=rng.uniform(.0017,.0039)
        along=np.array([cos(turn),sin(turn),0.])
        side=np.array([-sin(turn),cos(turn),0.])*width
        rise=np.array([0.,0.,rng.uniform(.065,.119)*(1.-.24*r)])
        lean=along*rng.uniform(.01,.059)
        a=stem-[0.,0.,.039]
        b=stem+rise*.53+lean*.23
        bend=side*.78+along*rng.uniform(-.0019,.0019)
        top=stem+lean+rise
        idx=len(vertices)
        vertices.extend([a-side,a+side,b-bend,b+bend,top])
        faces.extend([(idx,idx+1,idx+2),(idx+1,idx+3,idx+2),(idx+2,idx+3,idx+4)])
        ids.extend([int(rng.choice([0,1,2,3],p=[.27,.23,.39,.11]))]*3)
    tags=['tuft_61772d','tuft_455720','tuft_7a9736','tuft_a2a756']
    part=dict(v=np.asarray(vertices,'f'),f=np.asarray(faces,'i'),mids=np.asarray(ids,'i'),
              smooth=np.ones(len(faces),bool))
    return studio.new_mesh('xl_south_mown',part,lambda s:bpy.data.materials['xl_mat_'+s],
                           dict(materials=tags,note='Gate turf · 653 tapered blades per clump'))


def lawn(scene):
    cloud=scene.objects['xl_array_Understorey_tufts_green']
    mesh=cloud.data
    xy=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',xy.ravel())
    a=9.88*pi/180.
    u,v=((xy[:,:2]-[71.03,-429.55])@np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])).T
    keep=(abs(u)<20.)&(v<0.)&(v>-13.)
    if not 900<keep.sum()<2400:
        raise ValueError('Unexpected gate lawn point count')
    return substitute(cloud, keep, 'close_grass', turf())


def substitute(cloud, keep, key, detailed):
    """Split the selection, keeping the original transform sockets for both branches."""
    mesh = cloud.data
    if key in mesh.attributes:
        raise ValueError('Close-range layer already attached')
    attr=mesh.attributes.new(key,'BOOLEAN','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(keep))
    tree=cloud.modifiers['Point instances'].node_group
    nodes=tree.nodes
    wire=tree.links.new
    far=next(n for n in nodes if n.bl_idname=='GeometryNodeInstanceOnPoints')
    end=next(n for n in nodes if n.type=='GROUP_OUTPUT')
    end.location.x=763

    def new(kind,x,y):
        n=nodes.new(kind)
        n.location=x,y
        return n

    select=new('GeometryNodeInputNamedAttribute',-649,516)
    select.data_type='BOOLEAN'
    select.inputs['Name'].default_value=key
    other=new('FunctionNodeBooleanMath',-310,507)
    other.operation='NOT'
    wire(select.outputs['Attribute'],other.inputs[0])
    wire(other.outputs[0],far.inputs['Selection'])
    blade=new('GeometryNodeObjectInfo',-340,-724)
    blade.inputs['Object'].default_value=detailed
    blade.inputs['As Instance'].default_value=True
    near=new('GeometryNodeInstanceOnPoints',17,-241)
    for port in ('Points','Rotation','Scale'):
        wire(far.inputs[port].links[0].from_socket,near.inputs[port])
    wire(blade.outputs['Geometry'],near.inputs['Instance'])
    wire(select.outputs['Attribute'],near.inputs['Selection'])
    joint=new('GeometryNodeJoinGeometry',458,63)
    for n in [near,far]:
        wire(n.outputs['Instances'],joint.inputs['Geometry'])
    wire(joint.outputs[0],end.inputs['Geometry'])
    mesh.update()
    return int(keep.sum())


def install(scene):
    if 'xl_gate_close' in scene:
        return int(scene['xl_gate_close'])
    count=lawn(scene)
    # A 41 mm lens focused on the central pair reduces a distracting
    # near planter, leaving the first and last glyph within depth of field.
    for name,focus,fstop in [('Inscription',19.4,2.12),('Gold2',7.39,4.7)]:
        dof=scene.objects['xl_view_'+name].data.dof
        dof.use_dof=True
        dof.focus_distance=focus
        dof.aperture_fstop=fstop
        dof.aperture_blades=9
    # Keep separate weathering on the parapet and inclined return stones.
    for tag,ratio in [('gate_wall',5.41),('stone_838384',3.12)]:
        mat=bpy.data.materials['xl_mat_'+tag]
        for node in mat.node_tree.nodes:
            if node.type=='MATH' and node.operation=='MULTIPLY' and not node.inputs[1].is_linked:
                pin=node.inputs[1]
                if abs(pin.default_value-9.65)<.002:
                    pin.default_value=ratio
    scene['xl_gate_close']=count
    return count


def restore_selection(scene, *, verify=False):
    """Recover an old west-steps fork's missing gate attribute, with exact row identity.

    The original cloud is parked in the scene. Never replay a spatial
    approximation, or overwrite an edited stand or an existing selection.
    """
    import venue

    original = scene.objects['xl_array_Understorey_tufts_green']
    current = venue.active(scene, original)
    key = 'close_grass'
    if current == original or not current.matrix_world.is_identity or not original.matrix_world.is_identity:
        raise ValueError('Restore only a filtered Xingyun approach in campus coordinates')
    tree = 'Point instances'
    first = original.modifiers[tree].node_group
    last = current.modifiers[tree].node_group
    old = original.data.attributes[key]
    if (
        current.library or current.data.library or current.data.users != 1
        or old.data_type != 'BOOLEAN' or old.domain != 'POINT'
        or sum(n.bl_idname == 'GeometryNodeInstanceOnPoints' for n in first.nodes) != 2
    ):
        raise ValueError('Inspect the original foreground graph')
    pts = venue.plate(original)
    keep = np.empty(len(pts), bool)
    old.data.foreach_get('value', keep)
    rows = {x.tobytes(): i for i, x in enumerate(pts)}
    poses = venue.plate(current)
    # Duplicate inputs are ambiguous. Refuse even a valid subset in that case.
    indices = np.array([rows.get(x.tobytes(), -1) for x in poses], dtype=int)
    if (
        len(rows) != len(pts) or not len(indices) or indices.min() < 0
        or np.any(np.diff(indices) <= 0) or not np.array_equal(pts[indices], poses)
        or keep[indices].sum() != keep.sum() or not 900 < keep.sum() < 2400
    ):
        raise ValueError('Check turf transforms and the gate selection before migrating')
    if key not in current.data.attributes:
        if (
            verify or len(current.modifiers) != 1
            or last.users != 1 or sum(n.bl_idname == 'GeometryNodeInstanceOnPoints' for n in last.nodes) != 1
            or len(last.nodes) != 6 or last.animation_data
        ):
            raise ValueError('Inspect an unexpected foreground graph before migrating')
        new = current.data.attributes.new(key, 'BOOLEAN', 'POINT')
        new.data.foreach_set('value', keep[indices])
        current.modifiers[tree].node_group = first
        current.data.update()
    new = current.data.attributes[key]
    live = np.empty(len(indices), bool)
    new.data.foreach_get('value', live)
    if not np.array_equal(keep[indices], live) or current.modifiers[tree].node_group != first:
        raise ValueError('A gate threshold or the instancer has changed')
    return dict(near=int(live.sum()), active=len(live), parked=len(keep))
