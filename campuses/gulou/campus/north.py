"""Join the third North exterior with the entrance hall in the same metric frame.

Python 3.11 with bpy 4.5. The default path reconstructs both studies. --shell
accepts a saved unmodified study-03 to speed iteration. No linked resources
are required after saving. Earlier source and binary assets are never edited.
"""
import argparse
import json
from math import pi, radians
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import bpy
import bmesh
from mathutils import Vector

GULOU = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GULOU/'campus'),str(GULOU/'study'), str(GULOU/'court')]
import model
import north_lobby as room
import north_wings
from north_lobby import F1, F2, TOP, HS

PREFIX = model.ASSET+'_tower_'
CAMERAS = {
    'lobby': ((0,1.035,2.385),(0,-9.93,2.452),21.4),
    'stairs': ((-.754,-2.621,2.501),(2.913,-5.961,2.978),21.4),
    'gallery': ((-1.218,-1.88,6.175),(.571,-10.03,6.324),22.7),
    'threshold': ((-.17,-15.86,1.71),(.05,-10.2,2.54),24.6),
    'outward': ((.54,-7.24,2.60),(-.28,-13.59,2.23),22.7),
    'passage': ((-.15,-11.96,2.66),(.32,-4.36,2.58),19.5),
    'corridor': ((-9.81,-.86,2.661),(.52,-.27,2.495),24.5),
    'end_stairs': ((22.69,-.32,2.614),(29.84,.32,3.303),20.8),
    'seminar': ((4.877,2.306,2.665),(.094,6.116,2.399),21.2),
}


def shell(path,out):
    if path:
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = 'METRIC'
        # All maps are generated and packed before the scratch directory closes.
        with TemporaryDirectory(dir=out) as scratch:
            subprocess.run([str(GULOU.parents[1]/'.venv/bin/python'),'-I',
                            str(GULOU/'study/textures.py'),scratch],check=True)
            model.finishes(Path(scratch)/'textures')
        model.assemble()
        model.group('Landscape')
        model.garden.build()
        model.lamps.build()
        model.rig(scene)
        model.viewpoints.install()
    root = bpy.data.objects[model.ASSET]
    if root.get('revision')!='study-03':
        raise ValueError('Expected a North study-03 exterior')
    root['revision'] = 'campus-01'
    bpy.context.view_layer.update()
    return root


def edit(obj, fn):
    """Operate in world coordinates, preserving existing UV loops and pivots."""
    temp = bmesh.new()
    temp.from_mesh(obj.data)
    temp.transform(obj.matrix_world)
    fn(temp)
    temp.transform(obj.matrix_world.inverted())
    temp.normal_update()
    temp.to_mesh(obj.data)
    temp.free()
    obj.data.update()


def close_cut(mesh, axis, height):
    cut = bmesh.ops.bisect_plane(mesh, geom=list(mesh.verts)+list(mesh.edges)+list(mesh.faces),
                                 dist=.00001,plane_co=Vector(axis)*height,
                                 plane_no=axis,clear_outer=True)
    edges = [e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    if edges:
        bmesh.ops.holes_fill(mesh,edges=edges,sides=0)


def open_shell():
    """Remove opaque study-only reveals and the closed door leaves."""
    for key in ('panel','interior','bronze','brass'):
        bpy.data.objects.remove(bpy.data.objects[PREFIX+'s_'+key],do_unlink=True)

    # These first-storey timber objects are individual solids. Preserve the
    # upper fanlight, surrounding jambs and horizontal lintel.
    def timber(mesh):
        remaining = set(mesh.verts)
        discard = []
        while remaining:
            stack = [remaining.pop()]
            part = set(stack)
            while stack:
                v = stack.pop()
                for edge in v.link_edges:
                    n = edge.other_vert(v)
                    if n in remaining:
                        remaining.remove(n)
                        stack.append(n)
                        part.add(n)
            if min(v.co.z for v in part) < 3.15 and abs(sum(v.co.x for v in part)/len(part))<.925:
                discard.extend(part)
        bmesh.ops.delete(mesh,geom=discard,context='VERTS')
    edit(bpy.data.objects[PREFIX+'s_wood'],timber)
    panes = [o for o in bpy.data.collections['Tower'].objects
             if o.name.startswith(PREFIX+'s_sash') and (o.matrix_world.translation.z<10.)]
    if len(panes)!=5:
        raise RuntimeError('The original stair-window layout has changed')
    panes += [o for o in bpy.context.scene.objects if any(o.name.startswith(model.ASSET+'_'+s+'_sash') for s in ('east','west','north','south'))]
    clear = bpy.data.materials['gulou_mat_glass_tree_01'].copy()
    clear.name = 'gulou_mat_north_lobby_panes_01'
    shader = clear.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Alpha'].default_value = .145
    shader.inputs['Metallic'].default_value = .13
    for obj in panes:
        obj.data = obj.data.copy()
        def remove_lining(mesh):
            backing = [f for f in mesh.faces if obj.data.materials[f.material_index].name=='gulou_mat_interior_01']
            bmesh.ops.delete(mesh,geom=list({v for f in backing for v in f.verts}),context='VERTS')
        edit(obj,remove_lining)
        for slot in obj.material_slots:
            if 'glass' in slot.material.name:
                slot.material = clear
    # Trim the tower's projecting returns only below the corridor ceiling.
    # Use two separately capped pieces so the upper shaft is left intact.
    for side in ('w','e'):
        for material in ('stone','brick'):
            ob = bpy.data.objects[PREFIX+side+'_'+material]
            high = ob.copy()
            high.data = ob.data.copy()
            bpy.data.collections['Tower'].objects.link(high)
            edit(high,lambda bm:close_cut(bm,(0,0,-1),-9.76))
            def trim_low(bm):
                close_cut(bm,(0,0,1),9.76)
                close_cut(bm,(0,1,0),-2.428)
            edit(ob,trim_low)


def door(builder,side):
    """Local pivot at the hinge. Six-point timber lattice over real panes."""
    g = builder
    g.box('glass',0,0,1.485,.714,.009,1.122)
    for s in (-1,1):
        g.box('rose',.401*s,0,1.048,.104,.094,2.096)
        g.box('rose',.339*s,0,1.464,.041,.107,1.22)
        g.box('rose',0,0,1.474+s*.585,.775,.123,.044)
        g.box('oak',0,0,1.474+s*.555,.737,.105,.016)
        g.box('bronze',side*.366,s*.051,1.036,.126,.021,.295)
        g.rod('bronze',(side*.366,s*.099,.931),(side*.366,s*.099,1.142),.015,12)
        for z in (.93,1.142):
            g.rod('bronze',(side*.366,s*.054,z),(side*.366,s*.11,z),.019)
        g.box('veneer',0,s*.045,.422,.593,.018,.454)
        for z in (.161,.684):
            g.box('rose',0,s*.047,z,.688,.05,.051)
            g.box('oak',0,s*.049,z+.033,.632,.034,.013)
        for x in (-.321,.321):
            g.box('rose',x,s*.045,.422,.058,.054,.519)
    g.box('rose',0,0,.438,.72,.084,.869)
    g.box('rose',0,0,2.068,.709,.088,.06)
    g.box('bronze',0,0,.054,.895,.101,.078)
    for z in (.241,1.035,1.874):
        g.rod('bronze',(-side*.45,0,z-.07),(-side*.45,0,z+.07),.024)
    # Three directions of slats, clipped to a rectangular daylight opening.
    for k in range(-2,3):
        g.box('rose',k*.145,.001,1.478,.021,.055,1.109)
    for slope in (-.57735,.57735):
        for j in range(-9,10):
            intercept = 1.478+j*.16743
            lo,hi = sorted(((.919-intercept)/slope,(2.037-intercept)/slope))
            a,b = max(-.339,lo),min(.339,hi)
            if b>a:
                g.rod('rose',(a,0,slope*a+intercept),(b,0,slope*b+intercept),.017,8)


def foyer(g):
    # A plaster skim lines the retained 500 mm exterior wall. No duplicated
    # glass or luminous backing behind the five south windows.
    g.box('stone',0,-11.447,F1-.048,5.478,.515,.096)
    for d in (-1,1):
        for r in range(4):
            g.box('bronze',d*.59,-11.62+r*.073,F1+.001,1.168,.015,.003)
        g.box('oak',d*.999,-11.319,2.126,.143,.264,2.130)
        g.box('rose',d*1.059,-11.278,2.627,.086,.17,3.123)
        g.box('rose',d*2.659,-11.359,2.613,.148,.331,3.105)
        room.chandelier(g,d*3.51,F1+1.93)
        room.chandelier(g,d*3.548,F2+2.437)
        g.box('dado',d*3.555,HS+.041,F1+.529,1.59,.03,1.058)
        for z,h,m in [(F1+.095,.19,'jade'),(F1+1.074,.066,'oak'),(F1+1.125,.034,'stone')]:
            g.box(m,d*3.555,HS+.064,z,1.59,.072,h)
        for low,high,offset in ((F1,4.19,2.73),(6.66,9.144,2.745)):
            g.box('lime',d*(4.35+offset)/2,HS+.016,(low+high)/2,4.35-offset,.034,high-low)
        for z in (6.91,7.77,8.70):
            g.box('oak_post',d*2.705,-11.375,z,.069,.387,.77)
    for low,high in ((4.19,6.66),(9.144,TOP)):
        g.box('lime',0,HS+.016,(low+high)/2,8.7,.034,high-low)
    g.box('stone',0,-11.34,6.599,5.78,.565,.12)
    g.box('dado',0,HS+.043,F2+.512,8.7,.046,1.024)
    for k,w,m in [(.095,.19,'jade'),(1.014,.074,'oak'),(1.081,.038,'stone')]:
        g.box(m,0,HS+.079,F2+k,8.7,.068,w)
    for z,w,h in [(3.252,2.088,.141),(4.181,5.608,.103),(4.268,5.718,.071),(9.124,5.703,.078)]:
        g.box('oak',0,-11.30,z,w,.361,h)
    room.lamp('Fanlight bounce',(0,HS+.08,3.41),236,4.87,'AREA',(0,1,-.36))
    room.lamp('Landing bounce',(0,HS+.08,7.55),630,4.73,'AREA',(0,1,-.54))


def lobby(parent):
    col = model.group('North | Interior')
    root = model.parent('gulou_bld_north_lobby_01',root=parent)
    root['floor_levels_m'] = [F1,F2]
    root['rise_m'] = room.RISE
    root['status'] = 'Entrance integration. Interior trim and stair distribution inferred.'
    palette = room.finishes()
    rose = palette['oak_post'].copy()
    rose.name = 'gulou_mat_north_rosewood_01'
    palette['rose'] = rose
    for node in rose.node_tree.nodes:
        if node.type=='VALTORGB':
            for e,hexcode in zip(node.color_ramp.elements,('361719','842e29')):
                e.color = room.pigment(hexcode)
    for name,fn in [('hall',room.shell),('plants',room.plants),('corridor',north_wings.corridor),
                    ('floor',lambda g:room.pavement(g,F1)),('west',lambda g:room.stair(g,-1)),
                    ('east',lambda g:room.stair(g,1)),('entry',foyer)]:
        g = room.Assembly(root,name)
        fn(g)
        g.finish(palette)
    for sign in (-1,1):
        hinge = model.parent('gulou_bld_north_hinge_'+('w' if sign>0 else 'e'),(-sign*.919,-11.343,F1+.024),root)
        hinge.rotation_euler.z = radians(sign*85)
        hinge['closed_rotation_z'] = 0.
        g = room.Assembly(hinge,'door_'+str(sign))
        door(g,sign)
        prev = set(col.objects)
        g.finish(palette)
        for ob in set(col.objects)-prev:
            ob.location.x = .453*sign
    for ob in col.objects:
        if ob.type=='MESH' and not ob.data.uv_layers:
            model.uv0(ob.data)
        if ob.type=='LIGHT':
            ob.parent = root
    model.group('North | Inside cameras')
    for key,(eye,target,mm) in CAMERAS.items():
        data = bpy.data.cameras.new(key)
        data.lens,data.sensor_fit,data.clip_start = mm,'HORIZONTAL',.025
        ob = bpy.data.objects.new(key,data)
        bpy.context.collection.objects.link(ob)
        ob.location = eye
        ob.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        ob['aspect'] = 1.6
    scene = bpy.context.scene
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.transparent_max_bounces = 10
    scene.camera = scene.objects['threshold']
    scene.render.resolution_x,scene.render.resolution_y = 1280,800
    bpy.context.view_layer.update()


def verify():
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()

    def clear(a,b):
        d = Vector(b)-Vector(a)
        hit,p,_,_,obj,_ = scene.ray_cast(graph,Vector(a),d.normalized(),distance=d.length)
        if hit:
            raise ValueError(f'{a} to {b} blocked by {obj.name} at {p}')

    def floor(x,y,z):
        hit,p,_,_,ob,_ = scene.ray_cast(graph,Vector((x,y,z+.11)),Vector((0,0,-1)))
        if not hit or abs(p.z-z)>.008:
            raise ValueError(f'Floor {(x,y,z)} hit {ob} at {p}')
        return round(p.z,4)

    for x in (-.58,0,.58):
        for z in (1.20,1.91,2.66,3.05):
            clear((x,-14.88,z),(x,1.13,z))
    for z in (2.58,6.05):
        clear((-27.9,-.415,z),(27.9,-.415,z))
    front = [floor(0,-14.59+(k+.5)*.265,(k+1)*F1/7) for k in range(7)]
    seam = [floor(.24,y,F1) for y in (-12.13,-11.67,-11.46,-11.24,-11.14,-10.9)]
    stairs = {}
    for s in (-1,1):
        stairs['east' if s>0 else 'west'] = [
            floor(s*(1.47+.286*(k+.5)),-3.38,F1+.175*(k+1)) if k<4 else
            floor(s*3.45,-4.188-.286*(k-3.5),F1+.175*(k+1)) for k in range(20)]
    for x in (-.58,0,.58):
        clear((x,-14.88,2.61),(x,8.73,2.61))
    for s in (-1,1):
        stairs['side_east' if s>0 else 'side_west'] = [
            floor(s*(26.55+.28*(k+.5)),2.126,F1+.175*(k+1)) if k<14 else
            floor(s*(30.47-.28*(k-13.5)),-2.126,F1+.175*(k+1)) for k in range(20)]
    return dict(entry_clear_rays=12,seminar_clear_rays=3,corridor_clear_rays=2,porch_m=front,threshold_m=seam,
                staircase_m=stairs,cameras=list(CAMERAS),units='m')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--shell',type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    target = out/'north.blend'
    if target.exists() or (out/'north-check.json').exists():
        raise FileExistsError('Choose a new destination')
    root = shell(args.shell,out)
    open_shell()
    for i in range(13):
        tree = bpy.data.objects['Garden_Tree_%02d'%(i%8)].copy()
        tree.name = 'Garden_Distant_%02d'%i
        bpy.data.collections['Landscape'].objects.link(tree)
        tree.location = ((i-6)*5.49,-97.+(i*5)%7,0.)
        tree.rotation_euler.z += i*1.308
    lobby(root)
    result = verify()
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    with (out/'north-check.json').open('x') as stream:
        json.dump(result,stream,indent=2)
        stream.write('\n')


if __name__=='__main__':
    main()
