"""Gulou West Building. Dimensional hypothesis and entrance conservation study.

See west_scale.py for the independent checks on scale. All new construction
uses the first study's working grid until the single conversion to metres.
The historic and the present-day floor plans need not be identical.
"""
import argparse
from math import sin, cos, tau
from pathlib import Path
from random import Random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'campus'))
import west
from west import Plane, F1, X, Y, SITE, group, pigment, uv0

LENGTH = 51.0
S = LENGTH / (2 * Y)
RIG = '05 West rig'


def glass_and_stone(p):
    # Retain the dark reflections of the closed office bays. Only fitted
    # rooms behind the open central hall get transparent window assemblies.
    for key, rgb, rough, metal in (
            ('reflection','536670',.185,.39), ('pane','a6c0c5',.112,.18),
            ('plaque','7e9095',.39,.45), ('hedge','415226',.84,.0)):
        m = p[key]
        b = m.node_tree.nodes['Principled BSDF']
        m.diffuse_color = pigment(rgb)
        b.inputs['Base Color'].default_value = m.diffuse_color
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if key == 'pane':
            b.inputs['Alpha'].default_value = .19
    for i, rgb in enumerate('634633 80533f 874b36 8c3827 a74e2a 696136 807d4a 853e2e'.split()):
        m = p[f'leaf{i}']
        m.diffuse_color = pigment(rgb)
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = m.diffuse_color
    for key in ['granite', 'carve', 'stone', 'schist', 'paver', 'floor']:
        mat = p[key]
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        source = next(n for n in nodes if n.type == 'TEX_COORD')
        grain = nodes.new('ShaderNodeTexNoise')
        grain.location = -751, 374
        grain.inputs['Scale'].default_value = 127
        grain.inputs['Detail'].default_value = 3.
        link(source.outputs['Object'], grain.inputs[0])
        overlay = nodes.new('ShaderNodeMixRGB')
        overlay.blend_type = 'MULTIPLY'
        overlay.location = -216, 222
        overlay.inputs[0].default_value = .36
        bs = nodes['Principled BSDF']
        link(bs.inputs['Base Color'].links[0].from_socket, overlay.inputs[1])
        link(grain.outputs[0], overlay.inputs[2])
        link(overlay.outputs[0], bs.inputs['Base Color'])
        link(grain.outputs[0], bs.inputs['Roughness'])
    p['lantern'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.15
    # The original plaster and cast stone were quite yellow.
    for key in ['stone','carve','lime']:
        ramp = next(n.color_ramp for n in p[key].node_tree.nodes if n.type=='VALTORGB')
        for elem in ramp.elements:
            r,g,b,a = elem.color
            elem.color = (r*.98,g*1.06,b*1.26,a)


def casements(p):
    # Shallow box reveals behind the east casements and individually hung
    # blinds. The liners keep the upper shell from reading as a lit atrium.
    f = Plane(X,0,1,0)
    rng = Random(10651)
    east = bpy.data.objects['gulou_bld_west_east'].data
    east.materials.append(p['pane'])
    transparent = len(east.materials)-1
    for poly in east.polygons:
        if east.materials[poly.material_index] == p['reflection'] and poly.center.z > 2:
            poly.material_index = transparent
    for sign in (-1,1):
        for row,base in enumerate((2.27,6.77)):
            for centre,n in ((4,1),(7.98,3),(13.47,3),(18.99,3),(24.96,2)):
                for i in range(n):
                    mid = sign*centre+(i-(n-1)*.5)*1.615
                    l,r = mid-.605,mid+.605
                    f.rect('shadow',l,r,base-.15,base+3.06,-.807,-.791)
                    for side in (l,r):
                        f.rect('lime',side-.042,side+.042,base,base+3.02,-.802,-.506)
                    height = rng.choice((.05,.12,.15,.38,.53,.61,.85,.96))
                    if centre==4 and sign==1 and not row:
                        height = .45
                    z = base+2.97*(1.-height)
                    f.rect('stone',l,r,z,base+3.,-.447,-.436)
                    f.rect('red',l,r,z-.024,z+.035,-.49,-.42)
                    f.rect('bronze',l+.057,l+.068,z-.34,base+2.95,-.376,-.369)
                    for j in range(round(68*height)):
                        t = z+j*.043
                        f.rect('cream',l,r,t,t+.026,-.445,-.414)
                    if i%2==0:
                        for v in (base+.222,base+1.247,base+1.68,base+2.68):
                            f.rect('panel',l-.011,l+.046,v,v+.089,-.133,-.065)
                    f.rect('granite',l+.027,r-.027,base-.162,base-.136,.012,.069)
    f.finish('blinds',p)


def quatrefoils(p):
    # Archive eaves close-up shows a four-lobed high window and alternating
    # stone corbels. Replace the simple circular medallion on both gables.
    for sign in (-1,1):
        mesh = bpy.data.objects[f'gulou_bld_west_lecture_gable_{sign}'].data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        materials = {p[k] for k in ('carve','rail','reflection','red')}
        cut = [v for v in bm.verts if all(mesh.materials[f.material_index] in materials
                                           for f in v.link_faces)]
        if not cut or any(abs(v.co.x+7.4)>1.20 or abs(v.co.z-16.45)>1.2 for v in cut):
            raise ValueError('Unexpected original oculus extent')
        bmesh.ops.delete(bm, geom=cut, context='VERTS')
        bm.to_mesh(mesh)
        bm.free()
        f = Plane(0,(8.75-.198)*sign,0,sign)
        u,z = 7.4*sign,16.45
        for k in range(21):
            h = 14.75+k*.154
            f.rect('brick4',u-1.53,u+1.53,h,h+.143,-.005,.019)
        for key,size,d,t in [('stone',1.35,.016,.099),('carve',1.259,.095,.148),
                             ('panel',1.117,.14,.195),('red',1.039,.188,.218),
                             ('reflection',.948,.21,.223)]:
            verts = []
            for i in range(88):
                a = tau*i/88
                r = size*(.842+.144*cos(4*a))
                verts.append((u+1.175*r*cos(a), z+r*sin(a)))
            f.prism(key,verts,d,t)
        for i,h in enumerate((.271,.538,.653,.538,.271)):
            x = u+.336*(i-2)
            f.rect('red',x-.021,x+.021,z-h,z+h,.215,.245)
        for h in (-.366,0,.366):
            r = .81 if h else 1.126
            f.rect('rail',u-r,u+r,z+h-.023,z+h+.023,.218,.247)
        f.finish(f'quatrefoil_{sign}',p)


def level_one(p):
    # Interpolation between door jambs and walls on the plan. The return
    # depth is driven by the west elevation and the first-floor plan.
    f = Plane(0,0,1,0)
    for sign in (-1,1):
        for u in (10.65,18.25):
            f.rect('lime',u*sign-.103,u*sign+.103,F1,5.84,1.13,9.71)
        for l,r in ((2.88,8.91),(10.01,11.56),(12.69,19.46),(20.58,27.96)):
            a,b = sorted((sign*l, sign*r))
            f.rect('lime',a,b,F1,5.842,.776,1.163)
            f.rect('granite',a,b,F1,2.71,.728,.782)
            f.rect('stone',a,b,2.71,2.813,.694,.811)
            f.rect('red',a,b,F1,F1+.18,.68,.751)
        for centre in (9.46,12.125,20.02):
            u = centre*sign
            f.rect('lime',u-.59,u+.59,4.68,5.811,.776,1.149)
            f.rect('panel',u-.605,u+.605,4.03,4.144,.687,1.178)
            f.rect('red',u-.616,u+.616,4.62,4.766,.672,1.169)
            f.rect('pane',u-.551,u+.551,4.11,4.691,.833,.853)
            for e in (u-.546,u+.546):
                f.rect('panel',e-.063,e+.063,F1,4.671,.681,1.163)
            f.rect('red',u-.493,u+.493,F1,4.04,.961,1.086)
            for e in (u-.227,u+.227):
                f.rect('panel',e-.196,e+.196,F1+.154,2.726,.923,.972)
                f.rect('reflection',e-.196,e+.196,2.855,3.866,.917,.974)
            f.rect('bronze',u+.321,u+.451,2.548,2.589,.844,.951)
        # Wooden bench bays in the entrance corridor. Keep the accessible
        # line at x=-0.5 clear over the whole transverse corridor.
        for u in (3.91,14.93):
            y = sign*u
            f.rect('red',y-.884,y+.884,1.997,2.083,.011,.489)
            for end in (y-.773,y+.773):
                for x in (.075,.433):
                    f.rect('panel',end-.049,end+.049,F1,2.023,x-.041,x+.041)
                f.rect('panel',end-.057,end+.057,2.046,2.641,.386,.459)
            for j in range(3):
                f.rect('rail',y-.867,y+.867,2.241+j*.136,2.347+j*.136,.35,.401)
    for i in range(19):
        y = (i-9)*2.92
        f.rect('stone',y-.113,y+.113,5.538,5.815,-2.719,.994)
        if i%2:
            f.rect('bronze',y-.23,y+.23,5.441,5.569,-1.13,-.701)
            f.rect('lantern',y-.207,y+.207,5.379,5.46,-1.089,-.742)
    f.finish('level_01',p)


def accents(p):
    # The short tiled porch on the east wall casts a central
    # shadow over the door. A separate inset tile border catches grazing sun.
    f = Plane(0,0,1,0)
    for k in range(26):
        u = -2.916+(k+.5)*(5.832/26)
        z = 5.60+.111*(abs(u)/2.91)**3-.054
        for i in range(6):
            a = tau*i/6
            x,y = u+.037*cos(a),z+.037*sin(a)
            f.prism('ridge',[(x+.014*cos(tau*j/6),y+.014*sin(tau*j/6))
                            for j in range(6)],11.799,11.843)
    for i in range(20):
        y = (i-9.5)*.282
        f.rect('granite',y-.13,y+.13,5.476,5.511,11.526,11.563)
    for sign in (-1,1):
        u = 2.166*sign
        for j in range(3):
            z = 1.285+j*1.491
            for k in (-1,1):
                y = u+.417*k
                f.prism('granite',[(y-.073,z),(y,z-.092),(y+.073,z),(y,z+.092)],11.433,11.475)
    f.finish('porch_relief',p)


def foyer(p):
    # Remove the previous dummy corridor doors and their solid backing
    # in this generated variant only. All individual solids are disjoint.
    mesh = bpy.data.objects['gulou_bld_west_vestibule'].data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    cut = [v for v in bm.verts if -2.64 < v.co.x < -1.90]
    bmesh.ops.delete(bm, geom=cut, context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    # Real cut-through doorways at both former forestry rooms. Plan 10651
    # places the doors off the centre line. The glazed display is conjectural.
    f = Plane(0,0,1,0)
    f.rect('lime',-.115,.115,F1,5.843,-12.32,-2.89)
    for sign in (-1,1):
        for left,right in [(0,5.24),(6.44,8.46),(11.6,12.21),(13.40,19.80),
                           (21.04,27.98)]:
            a,b = sorted((left*sign, right*sign))
            f.rect('lime',a,b,F1,5.795,-2.98,-2.66)
            f.rect('granite',a,b,F1,2.71,-2.664,-2.61)
            f.rect('stone',a,b,2.71,2.79,-2.666,-2.577)
            f.rect('panel',a,b,F1,F1+.144,-2.66,-2.55)
        for u in (5.84,12.805,20.42):
            u *= sign
            f.rect('lime',u-.62,u+.62,4.743,5.8,-2.98,-2.66)
            for edge in (u-.604,u+.604):
                f.rect('red',edge-.057,edge+.057,F1,4.79,-3.02,-2.577)
            f.rect('panel',u-.63,u+.63,4.04,4.124,-2.97,-2.577)
            f.rect('red',u-.64,u+.64,4.661,4.802,-2.989,-2.563)
            f.rect('pane',u-.584,u+.584,4.116,4.677,-2.87,-2.831)
            for i in (-1,0,1):
                f.rect('rail',u+i*.243-.018,u+i*.243+.018,4.079,4.701,-2.851,-2.73)
            hinge = u + .518*sign
            f.rect('panel',hinge-.038,hinge+.038,F1+.03,4.075,-4.048,-2.95)
        # A pair of demonstration desks and shelving units sit off the door axis.
        for i in range(3):
            y = sign*(1.63+i*1.48)
            f.rect('rail',y-.65,y+.65,F1+.84,F1+.91,-8.45,-7.63)
            for leg in (y-.57,y+.57):
                for x in (-8.384,-7.749):
                    f.rect('panel',leg-.042,leg+.042,F1,F1+.87,x,x+.078)
            f.rect('paper',y-.33,y+.09,F1+.913,F1+.936,-8.14,-7.829)
        for u in (8.49,11.58,16.6,21.4):
            f.rect('lime',u*sign-.116,u*sign+.116,F1,5.789,-9.76,-2.89)
        # Wood rails with inset panels along the two entrance returns.
        side = Plane(0,sign*2.54,0,-sign)
        for i in range(7):
            a,b = sorted((sign*(3.48+i*.827),sign*(4.22+i*.827)))
            for u in (a,b):
                side.rect('stone',u-.02,u+.02,.26,1.116,.014,.041)
            for z in (.26,1.116):
                side.rect('stone',a,b,z-.019,z+.019,.014,.042)
        side.finish(f'foyer_{sign}',p)
    # Stile, rails and glazing, recessed display cabinet against the solid wall.
    f.rect('panel',-1.831,1.831,1.625,4.575,-2.68,-2.417)
    f.rect('lime',-1.717,1.717,2.598,4.382,-2.423,-2.38)
    for sign in (-1,1):
        for j in range(3):
            u = sign*(.307+j*.556)
            f.rect('red',u-.229,u+.229,1.759,2.499,-2.423,-2.372)
            f.rect('paper',u-.197,u+.197,2.785,4.142,-2.398,-2.349)
            for i in range(12):
                z = 3.93-.086*i
                f.rect('grille',u-.141,u+.12-.028*(i%3),z,z+.013,-2.355,-2.343)
    f.rect('pane',-1.755,1.755,2.56,4.42,-2.306,-2.282)
    for u in (-1.732,-.588,0,.588,1.732):
        f.rect('rail',u-.036,u+.036,2.5,4.464,-2.53,-2.25)
    for z in (2.5,4.44):
        f.rect('red',-1.818,1.818,z-.07,z+.07,-2.502,-2.218)
    f.finish('corridor',p)


def embellish(p):
    # Alternating recessed lozenges and beads on the small eastern porch.
    f = Plane(0,0,1,0)
    for j in range(25):
        u = -2.8+j*5.6/24
        z = 5.881+.06*(abs(u)/2.8)**3
        f.prism('ridge',[(u-.093,z),(u,z-.07),(u+.093,z),(u,z+.07)],11.326,11.49)
    f.rect('grille',-.23,.23,6.419,6.837,10.809,10.998)
    f.rect('shadow',-.194,.194,6.454,6.796,10.98,11.022)
    f.rect('reflection',-.17,.17,6.47,6.748,11.02,11.036)
    for u in (-.148,.148):
        f.rect('grille',u-.026,u+.026,6.152,6.44,10.871,10.916)
    # Two rows of darker projecting brickwork under the long gutter, as
    # viewed in the winter corner photograph. Add drip caps to service units.
    for k in range(2):
        for i in range(124):
            u = -28.33+.457*i+.216*k
            f.rect('brick4',u-.104,u+.108,10.19+.201*k,10.366+.201*k,10.16,10.315)
    for u,z in ((4.25,1.31),(-4.097,5.994),(18.69,1.32),(22.63,5.997),(-16.31,1.31)):
        f.rect('stone',u-.596,u+.596,z+.765,z+.803,10.146,10.728)
        f.strip('grille',(u+.565,z+.361),(u+.67,z+.257),.034,10.35,10.403)
        f.rect('grille',u+.653,u+.688,z-.23,z+.274,10.353,10.392)
    f.finish('porch',p)


def garden_study(p):
    # Keep garden features separate from the building for the campus link.
    rng = Random(1884)
    f = Plane(0,0,1,0)
    for side in (-1,1):
        for i in range(5710):
            u = side*(3.086+rng.uniform(0,6.915))
            z = rng.uniform(.012,1.105)
            d = rng.uniform(16.311,16.547)
            k = rng.uniform(.033,.094)
            j = len(f.verts)
            angle = rng.uniform(-1.,1.)
            f.verts.extend([f.point(u+k*(x*cos(angle)-y*sin(angle)),
                                   z+k*(y*cos(angle)+x*sin(angle)),d+w*k)
                            for x,y,w in [(-1,0,0),(0,-.51,.28),(.99,.12,0),(0,.45,.31)]])
            f.faces.extend(((j,j+1,j+2),(j+2,j+3,j)))
            f.slots.extend(['bush%d'%rng.randrange(5)]*2)
    f.finish('boxwood',p)
    # Remove only the old central path between the two new grass panels.
    mesh = bpy.data.objects['gulou_bld_west_court'].data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    cut = [v for v in bm.verts if 20.404<v.co.x<68.502 and abs(abs(v.co.y)-1.96)<.001]
    if len(cut)!=8:
        raise ValueError('Unexpected old lawn path')
    bmesh.ops.delete(bm, geom=cut, context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    import garden
    garden.place('West_Canopy',bpy.data.meshes['Garden_Crown_3'],(12.98,-20.17,-.03),1.88,2.152)
    garden.place('West_Canopy',bpy.data.meshes['Garden_Crown_5'],(13.08,9.19,-.03),3.54,.83)
    # Lawn walks bordering the grass panel facing the Maths entrance.
    f = Plane(0,0,1,0)
    for s in (-1,1):
        u = s*10.64
        f.rect('paver',u-1.57,u+1.57,-.06,-.008,20.41,67)
        for edge in (u-1.58,u+1.58):
            f.rect('stone',edge-.044,edge+.044,-.06,.006,20.41,67)
    f.finish('paths',p)


def build(out):
    scene = west.create()
    p = {m.name[15:-3]:m for m in bpy.data.materials if m.name.startswith('gulou_mat_west_')}
    glass_and_stone(p)
    group('06 West joinery')
    foyer(p)
    casements(p)
    level_one(p)
    quatrefoils(p)
    accents(p)
    embellish(p)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[SITE]
    garden_study(p)
    for ob in bpy.data.collections[SITE].objects:
        if ob.name.startswith(('Garden_West_Hedge','Garden_West_Return')):
            ob.location.z = .119
            ob.location.x -= .182 if 'Hedge' in ob.name else .0

    rig = bpy.data.collections[RIG]
    shell = bpy.data.collections.new('Asset west')
    scene.collection.children.link(shell)
    for name in ('01 West masonry','02 West roof','03 West entrance','06 West joinery'):
        col = bpy.data.collections[name]
        shell.children.link(col)
        scene.collection.children.unlink(col)
    for ob in list(shell.all_objects):
        if ob.type == 'LIGHT':
            for col in list(ob.users_collection):
                col.objects.unlink(ob)
            rig.objects.link(ob)
            ob.data.energy *= .46
    for name in ('autumn','service'):
        ob = bpy.data.objects['gulou_bld_west_'+name]
        bpy.data.collections['06 West joinery'].objects.link(ob)
        bpy.data.collections[SITE].objects.unlink(ob)
    for y in (-22,-16,-10,-4,4,10,16,22):
        data = bpy.data.lights.new('West gallery fixture','POINT')
        data.energy = 77
        data.color = (1.,.832,.64)
        data.shadow_soft_size = .43
        ob = bpy.data.objects.new('West gallery fixture',data)
        rig.objects.link(ob)
        ob.location = (-.864,y,5.288)
    # Keep all original cameras, including their transforms. Scale each
    # shared geometry datablock just once, then move its instances.
    objects = [ob for ob in scene.objects if ob.type=='MESH']
    for ob in objects:
        ob.name = ob.name.replace('gulou_bld_chapel_', 'gulou_bld_west_')
        ob.location *= S
    for mesh in {ob.data for ob in objects}:
        mesh.name = mesh.name.replace('gulou_bld_chapel_', 'gulou_bld_west_')
        mesh.transform(Matrix.Scale(S,4))
        if mesh.uv_layers.active:
            mesh.uv_layers.remove(mesh.uv_layers.active)
        uv0(mesh)
    for ob in rig.objects:
        if ob.type=='LIGHT' and ob.data.type=='POINT':
            ob.location *= S
    sun = bpy.data.objects['Morning sun']
    sun.rotation_euler = Vector((-.98,.454,-.87)).to_track_quat('-Z','Y').to_euler()
    sun.data.angle = .108
    sun.data.energy = 3.85
    scene['footprint_m'] = [a*S for a in scene['footprint_m']]
    scene['revision'] = 'gulou_bld_west_02'
    scene['reference'] = 'NJU Archives 10651. Estimated length 51 m including allowance for attic area'
    scene['conversion'] = S
    scene['rear_grade'] = S*west.BASE
    scene['front_floor'] = S*F1
    for name in ('west_detail','west_hero'):
        ob = bpy.data.objects[name]
        cam = ob.copy()
        cam.name = name+'_fit'
        cam.data = ob.data.copy()
        if name=='west_hero':
            cam.data.shift_y = .019
            cam.data.lens = 35.4
            cam['aspect'] = 1080/607
        else:
            cam['aspect'] = 1080/721
        rig.objects.link(cam)
        cam.location *= S
        scene['views'] += ','+cam.name
    for name,eye,aim,lens in (
            ('west_gallery',(-.81,-5.86,3.48),(-.24,11.23,3.49),24.8),
            ('west_oculus',(-18.8,23.64,3.12),(-7.22,8.52,15.394),50.4)):
        cam = bpy.data.cameras.new(name)
        cam.lens, cam.sensor_fit = lens,'HORIZONTAL'
        ob = bpy.data.objects.new(name,cam)
        rig.objects.link(ob)
        ob.location = Vector(eye)*S
        ob.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        scene['views'] += ','+name
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    dest = parser.parse_args().output.resolve()/'west.blend'
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        raise FileExistsError(dest)
    build(dest)
