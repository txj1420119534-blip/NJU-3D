"""Gulou Day Chapel, study 02. Run with the Blender 4.5 LTS environment.

Retain the 795c011 frame, stair levels, shared seating and all review lenses.
Restore details seen on the NJU archive images (article 10691), checked
against Commons Nju.auditoria.jpg and 南京大學大礼堂.jpg. The contemporary
presentation setup is illustrative and can be hidden as one collection.
"""
import argparse
from math import sin, cos, pi, tau
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'court'))
import build
from auditorium import Batch, area
from chapel import Plane, pigment
from model import uv0


def group(name):
    view = bpy.context.view_layer
    view.active_layer_collection = view.layer_collection.children[name]


def swatches():
    palette = {}
    for material in bpy.data.materials:
        for prefix in ('gulou_mat_chapel_', 'gulou_mat_hall_'):
            if material.name.startswith(prefix):
                palette[material.name[len(prefix):-3]] = material
    for key, rgb, rough, metallic in [
        ('ironwork','303239',.46,.65), ('oxblood','47201e',.52,.09),
        ('patina','60604c',.69,.58), ('ash','877961',.57,0.),
        ('stain','40352c',.49,0.), ('fire','376844',.53,.11),
        ('moss','52622b',.92,0.), ('lime_moss','818443',.96,0.),
        ('lead','575855',.53,.24), ('clay','8f877d',.72,0.),
        ('shadow','222327',.72,.14), ('glass_lens','54788d',.105,.54),
    ]:
        m = bpy.data.materials.new('gulou_mat_chapel_'+key+'_02')
        m.use_nodes = True
        m.diffuse_color = pigment(rgb)
        shader = m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = m.diffuse_color
        shader.inputs['Metallic'].default_value = metallic
        shader.inputs['Roughness'].default_value = rough
        if key=='fire':
            shader.inputs['Emission Color'].default_value = (.005,.57,.18,1)
            shader.inputs['Emission Strength'].default_value = 1.35
        palette[key] = m
    return palette


def texture(m, freq, grain, darken, lighten, tint=None, wear=False):
    """Coherent weathering in local architectural space, retaining base noise."""
    n, link = m.node_tree.nodes, m.node_tree.links.new
    s = n.get('Principled BSDF')
    ramp = n.new('ShaderNodeValToRGB')
    ramp.location = (-640,730)
    uv = n.new('ShaderNodeTexCoord')
    uv.location = (-1560,730)
    scale = n.new('ShaderNodeVectorMath')
    scale.location = (-1310,730)
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = grain
    link(uv.outputs['Object'],scale.inputs[0])
    field = n.new('ShaderNodeTexNoise')
    field.location = (-1010,730)
    field.inputs['Scale'].default_value = freq
    field.inputs['Detail'].default_value = 6
    field.inputs['Roughness'].default_value = .66
    link(scale.outputs[0],field.inputs[0])
    a,b = ramp.color_ramp.elements
    a.position,b.position = .275,.72
    a.color = (darken, darken*.92, darken*.86,1.)
    b.color = (lighten*.98, lighten, lighten*1.04,1.)
    link(field.outputs[0],ramp.inputs[0])
    if wear:
        # Dark base courses, warm efflorescence where water reaches the sill.
        axes = n.new('ShaderNodeSeparateXYZ')
        axes.location = (-1350,1260)
        link(uv.outputs['Object'], axes.inputs[0])
        height = n.new('ShaderNodeMapRange')
        height.location = (-1070,1260)
        height.inputs[1].default_value = -.71
        height.inputs[2].default_value = 1.36
        height.inputs[3].default_value = .51
        height.inputs[4].default_value = 1.
        link(axes.outputs['Z'], height.inputs[0])
        age = n.new('ShaderNodeMixRGB')
        age.location = (-340,1160)
        age.blend_type = 'MULTIPLY'
        age.inputs[0].default_value = 1.
        link(ramp.outputs[0],age.inputs[1])
        link(height.outputs[0],age.inputs[2])
    else:
        age = ramp
    mix = n.new('ShaderNodeMixRGB')
    mix.location = (-250,660)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1
    inp = s.inputs['Base Color']
    if inp.is_linked:
        link(inp.links[0].from_socket,mix.inputs[1])
    else:
        mix.inputs[1].default_value = pigment(tint) if tint else inp.default_value
    link(age.outputs[0],mix.inputs[2])
    link(mix.outputs[0],inp)
    if not s.inputs['Normal'].is_linked:
        bump = n.new('ShaderNodeBump')
        bump.location = (-420,346)
        bump.inputs['Distance'].default_value = .003
        bump.inputs['Strength'].default_value = .31
        link(field.outputs[0],bump.inputs['Height'])
        link(bump.outputs[0],s.inputs['Normal'])


def materials(p):
    for i in range(8):
        texture(p['brick%d'%i],1.65,(1.,1.,.48),.49,1.25,wear=True)
    for k in ('granite','stone','carve'):
        texture(p[k],1.86,(1.,1.,.35),.46,1.19,wear=True)
    for k in ('red','panel','rail'):
        texture(p[k],6.7,(7.,9.,.9),.49,1.08)
    for k in ('edge','oak','walnut','stain','ash'):
        texture(p[k],5.4,(8.,1.,5.),.52,1.18)
    for k in ('chair','shell','piping','velvet','valance','gold'):
        texture(p[k],62,(1.,1.,1.5),.64,.98)
    texture(p['carpet'],13.,(3.,2.,1.),.58,1.2,'645e55')
    texture(p['floor'],6.,(1.,1.,1.),.58,1.1)
    p['bronze'].node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .38
    s = p['pane'].node_tree.nodes.get('Principled BSDF')
    s.inputs['Alpha'].default_value = .48
    s.inputs['Metallic'].default_value = .46
    # The red carpet and brass centre stripes in study 01 were conjectural.
    # Retain the width and floor level, use a stone-coloured finish instead.
    arcade = bpy.data.objects['gulou_hall_arcade'].data
    for i,material in enumerate(arcade.materials):
        if material==p['gold']:
            arcade.materials[i] = p['schist']


def masonry(p):
    """Layered relief derived from the oblique east pediment detail."""
    for sign in (-1,1):
        f = Plane(16.95,5.975*sign,1,0)
        def stroke(points,width,d=.142,material='carve'):
            for a,b in zip(points,points[1:]):
                f.strip(material,a,b,width,.022,d)
        # Additional ring of interlocked angular returns around the old knot.
        for i in range(4):
            a = i*pi*.5
            shape = [(-.132,.282),(-.132,.242),(-.249,.242),(-.249,.168),
                     (-.313,.168),(-.313,.071),(-.25,.071),(-.25,-.027)]
            stroke([(u*cos(a)-v*sin(a),6.568+u*sin(a)+v*cos(a)) for u,v in shape],.028)
        for s in (-1,1):
            stroke([(0.,7.305),(.445*s,6.93),(.445*s,6.135)],.022,.106)
            stroke([(.065*s,5.786),(.183*s,5.924),(.854*s,5.924),(.956*s,5.863)],.032,.119)
            stroke([(0.,5.728),(.126*s,5.728),(.173*s,5.644),(.321*s,5.644)],.033,.111)
            stroke([(1.185*s,5.539),(1.26*s,5.455),(1.43*s,5.455)],.042,.103)
            for side in (-1,1):
                for ring in range(2):
                    pts = []
                    for j in range(31):
                        a = j/30*tau*1.54
                        r = ((.112 if ring else .089)-a*.0078)
                        pts.append((s*(1.35+side*.109+r*cos(a)),5.98+r*sin(a)))
                    stroke(pts,.019,.311 if ring else .318)
            # Mounted sockets and weathered end discs on the cornice.
            for j in range(10):
                v = .1+(1.525+.1)*j/9
                z = 7.64-1.21*v/1.525-.135
                for r,d,key in ((.061,.284,'ridge'),(.044,.296,'lead'),(.026,.307,'pan')):
                    f.prism(key,[(s*v+r*cos(i*tau/10),z+r*sin(i*tau/10)) for i in range(10)],.255,d)
        f.finish('stone_relief_'+str(sign),p)
    b = Batch(p)
    # Brass escutcheons, pull rings and strap hinges on the four
    # closed leaves. The central pair remains open all the way to the nave.
    for u in (-2.64,2.64):
        for sign in (-1,1):
            y = u+sign*.093
            b.rod('patina',(16.76,y,1.236),(16.849,y,1.236),.076,22)
            b.rod('bronze',(16.815,y,1.236),(16.876,y,1.236),.031,12)
            pts = [(16.88,y+.052*cos(i*tau/20),1.176+.052*sin(i*tau/20)) for i in range(21)]
            for x,z in zip(pts,pts[1:]):
                b.rod('bronze',x,z,.009,8)
            for h in (.32,.894,2.13):
                b.box('ironwork',16.797,u+sign*.816,h,.034,.097,.092)
    # Chiselled joints at both east plinth caps and short ashlar returns.
    for side in (-1,1):
        for j in range(8):
            b.box('clay',16.99,side*(4.65+.37*j),5.282,.19,.366,.054)
        for j in range(6):
            x = 16.95+(6-j-.5)*2.225/6
            b.box('granite',x,side*4.605,-.69+(j+1)*.85/6,.364,.38,.062)
    # Repeated stone sill joints and simple carved supporting brackets.
    for s in (-1,1):
        for row in range(24):
            x = -8.78+(row+.5)*17.56/24
            b.box('stone',x,s*12.375,1.257,.722,.06,.15)
        for x in (-8.739,-3.,3.,8.739):
            for j in range(3):
                b.box('oxblood',x,s*(12.343+.049*j),2.937+.111*j,.212+.047*j,.221+.123*j,.111)
        for y in (4.207,3.862):
            b.box('oxblood',17.019,s*y,3.219,.357,.183,.147)
            b.box('rail',17.064,s*y,3.37,.458,.214,.129)
    b.finish('bronze_work')


def tiled_roof(p):
    rng = random.Random(2001)
    b = Batch(p)
    # Rolled eave terminals terminate in a concentric boss and drop between
    # adjacent rolls. The centre line of the rain canopy is X=17.29.
    z = 5.96-1.15*2.6+.077*2.6**2
    for j in range(36):
        y = -4.47+8.94*(j+.5)/36
        for r,k,d in [(.046,'ridge',.012),(.037,'pan',.021),(.016,'ridge',.031)]:
            b.rod(k,(17.378,y,z-.075),(17.382+d,y,z-.078-d*.74),r,12)
        if j:
            y -= .124
            b.loft('ridge', [[(x,y-.065,z-.093),(x,y,z-.168),(x,y+.065,z-.093)]
                             for x in (17.278,17.341)])
    # Raised ridge bed coursing and weathered edge caps.
    for i in range(66):
        x = -12.75+(i+.5)*25.5/66
        b.box('ridge',x,0,13.392,.38,.369,.124)
    for s in (-1,1):
        # Weathered cap on the last row, following the short terminal roll.
        b.rod('lead',(s*12.61,0,13.352),(s*12.87,0,13.352),.239,14)
        b.rod('ridge',(s*12.84,0,13.352),(s*12.916,0,13.352),.172,14)
        b.rod('lead',(s*12.912,0,13.352),(s*12.948,0,13.352),.084,14)
        for i in range(23):
            x = 12.75+(i+.5)*5.35/23
            v = x-12.75+3.3
            t = (v-3.3)/5.35
            h = 13.125-1.02*v+.047*v*v+.54*t**5
            for sy in (-1,1):
                b.rod('lead',(s*x,sy*v,h+.124),(s*x,sy*v,h+.195),.135,8)
    b.finish('ridge_apron')
    # Small tufts model the broken green patches on the north slope (archive
    # photograph 06). Position each leaf on the actual east-west roof pitch.
    b = Batch(p)
    for x,v in ((-1.54,4.96),(.84,3.81),(-2.9,4.54),(2.65,4.72),(-1.03,3.56),(.53,4.14)):
        for i in range(48):
            px,py = x+rng.gauss(0,.135),v+rng.gauss(0,.088)
            h = 13.125-1.02*py+.047*py*py
            d = rng.uniform(.038,.122)
            a = rng.random()*tau
            b.rod(rng.choice(('moss','moss','lime_moss')),(px,py,h-.01),
                  (px+d*cos(a),py+d*sin(a),h+1.14*d),.024,4)
    b.finish('north_pitch_moss')


def tree_rings(p):
    import garden
    # The old front photograph shows a conifer beyond the north window and
    # a deciduous tree south of the steps. Their positions are illustrative.
    b = Batch(p)
    # Move the existing foreground hedge off the stone tree well.
    for shrub in bpy.context.collection.objects:
        if shrub.name.startswith('Garden_Chapel_bank') and shrub.location.y<0 and 13.8<shrub.location.x<19:
            shrub.location.y -= 2.8
    for x,y,shape,scale in ((23.07,13.37,'Conifer_0',.683),(16.42,-16.47,'Crown_1',.837)):
        mesh = bpy.data.meshes['Garden_'+shape]
        garden.place('Chapel_court_tree',mesh,(x,y,-.794),1.24,scale)
        def disc(radius,a,z):
            return (x+radius*cos(a),y+radius*sin(a),z)
        for i in range(40):
            a,c = tau*i/40,tau*(i+.987)/40
            for inner,outer,z0,z1,k in ((1.46,1.66,-.86,-.578,'granite'),
                                        (1.43,1.71,-.578,-.52,'stone')):
                b.loft(k,[[disc(inner,a,z),disc(outer,a,z),disc(outer,c,z),disc(inner,c,z)]
                          for z in (z0,z1)])
        b.rod('stain',(x,y,-.865),(x,y,-.663),1.469,40)
    b.finish('court_plinth')


def lecture_screen(p):
    """Removable lecture equipment with our own study-03 image as a slide."""
    b = Batch(p)
    x = -14.342
    width = 5.86
    image = bpy.data.images.load(str(HERE.parents[2]/'docs/evidence/north-study-03/dusk.jpg'))
    image.pack()
    image.filepath = '//north-dusk.jpg'
    height = width*image.size[1]/image.size[0]
    z = 4.082
    b.box('blackout',x-.05,0,z,.082,width+.124,height+.106)
    b.box('shadow',x,0,z+height*.5+.118,.178,width+.279,.143)
    b.rod('ironwork',(x,-3.021,z-height*.5-.069),(x,3.021,z-height*.5-.069),.032)
    for s in (-1,1):
        b.rod('ironwork',(x,s*2.71,z+height*.5+.116),(x,s*2.71,7.342),.012)
    b.finish('roller')
    screen = bpy.data.materials.new('gulou_mat_chapel_projection_02')
    screen.use_nodes = True
    nodes = screen.node_tree.nodes
    shader = nodes.get('Principled BSDF')
    tex = nodes.new('ShaderNodeTexImage')
    tex.location = (-430,0)
    tex.image = image
    shader.inputs['Emission Strength'].default_value = 1.87
    shader.inputs['Roughness'].default_value = .89
    for key in ('Base Color','Emission Color'):
        screen.node_tree.links.new(tex.outputs[0],shader.inputs[key])
    m = bpy.data.meshes.new('gulou_bld_chapel_screen_02')
    m.from_pydata([(x,y*width/2,z+h*height/2) for y,h in ((-1,-1),(1,-1),(1,1),(-1,1))],
                  [],[(0,1,2,3)])
    m.materials.append(screen)
    uv = m.uv_layers.new(name='UV0')
    for cell,point in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):
        cell.uv = point
    m.update()
    bpy.context.collection.objects.link(bpy.data.objects.new(m.name,m))


def auditorium(p):
    # Additional seam at the front edge of each folded back, spindle and
    # tablet stop. Keep the 666 occurrences on the same edited mesh.
    old = bpy.data.meshes['gulou_hall_seat']
    # Tone down the overlarge brass plaques from study 01.
    plaque = old.materials.find(p['bronze'].name)
    for i in {v for poly in old.polygons if poly.material_index==plaque for v in poly.vertices}:
        pos = old.vertices[i].co
        pos.z = .928+(pos.z-.928)*.58
        pos.y *= .64
    old.materials[plaque] = p['patina']
    detail = Batch(p)
    for sign in (-1,1):
        detail.rod('steel',(.133,.24*sign,.534),(.133,.284*sign,.534),.042)
        detail.rod('patina',(.133,.284*sign,.534),(.133,.286*sign,.534),.018,8)
        detail.rod('shell',(-.213,.225*sign,.479),(.104,.225*sign,.479),.006,6)
        detail.rod('piping',(.087,.231*sign,.604),(.131,.231*sign,.93),.006,6)
    additions = detail.mesh('seat_hardware')
    # Join once in local coordinates, then all chairs share the same mesh.
    import bmesh
    slots = [old.materials.find(m.name) for m in additions.materials]
    for i,k in enumerate(slots):
        if k<0:
            slots[i] = len(old.materials)
            old.materials.append(additions.materials[i])
    mesh = bmesh.new()
    mesh.from_mesh(old)
    count = len(mesh.faces)
    mesh.from_mesh(additions)
    mesh.faces.ensure_lookup_table()
    for j in range(count,len(mesh.faces)):
        poly = mesh.faces[j]
        poly.material_index = slots[poly.material_index]
    mesh.to_mesh(old)
    mesh.free()
    old.update()

    b = Batch(p)
    # Flown bars, stage spots with compact barn doors and twin speaker arrays.
    for side in (-1,1):
        y = side*5.721
        b.rod('ironwork',(-10.152,y,6.783),(6.952,y,6.783),.042)
        for i in range(7):
            a = -9.78+2.632*i
            b.rod('ironwork',(a,y,6.762),(a,y,7.53),.016)
        for i in range(5):
            z = 6.421-i*.308
            b.box('shadow',-9.991,5.946*side,z,.414,.66,.308)
            b.box('console',-9.766,5.946*side,z,.034,.602,.273)
            for u in (-.18,.18):
                b.rod('ironwork',(-9.751,5.946*side+u,z),(-9.735,5.946*side+u,z),.115,14)
            for j in range(7):
                b.box('shadow',-9.728,5.946*side,z-.12+.04*j,.015,.611,.014)
        for i in range(3):
            z = 6.755-i*.12
            b.rod('steel',(-10.286,side*4.94,z),(-10.286,side*6.328,z),.041)
        for i in range(4):
            y0 = side*(1.52+i*.91)
            b.rod('ironwork',(-9.22,y0,7.558),(-9.22,y0,6.918),.022)
            b.rod('shadow',(-9.13,y0,7.108),(-9.424,y0,6.807),.147)
            b.rod('glass_lens',(-9.38,y0,6.844),(-9.451,y0,6.774),.121)
        # A narrow valance and side tabs bring the opening closer to h13.
        for i in range(17):
            y0 = side*(4.37+i*.041)
            b.rod('velvet',(-11.24+.046*sin(i*.667),y0,.803),
                  (-11.253+.051*sin(i*.667),y0,6.27),.053,8)
        # Audio rack, cue desk and stacked road cases, only inside the
        # reconstructed stage envelope. No conjectural external addition.
        y0 = side*5.892
        for i in range(3):
            x0 = -14.959+i*.525
            b.box('shadow',x0,y0,1.25,.497,.725,.9)
            for dz in (-.402,.402):
                b.box('steel',x0,y0,1.25+dz,.507,.736,.029)
            for j in range(9):
                b.box('console',x0,y0-side*.37,.959+.073*j,.423,.021,.054)
                b.box('patina',x0+.137,y0-side*.386,.959+.073*j,.08,.012,.021)
        b.box('edge',-14.44,y0,1.727,1.591,.809,.046)
        b.box('shadow',-14.512,y0,1.964,.15,.38,.448)
        # Perforated timber panelling on the balcony fascia.
        for i in range(8):
            u = (.83+i*.83)*side
            for j in range(8):
                b.box('stain',6.761,u+(j-3.5)*.073,3.796,.041,.024,.661)
        for i in range(16):
            y0 = side*(.23+i*.43)
            b.rod('ironwork',(6.932,y0,4.482),(6.932,y0,4.745),.013,8)
        # Evacuation lights. Geometry stands in for illuminated pictograms.
        b.box('fire',-11.343,side*9.25,2.808,.01,.487,.141)
        for j in range(4):
            b.box('lamp',-11.331,side*9.25+(j-1.5)*.061,2.81,.011,.025,.069)
    b.rod('walnut',(6.932,-7.13,4.747),(6.932,7.13,4.747),.038)
    # Ceiling-mounted projector seen from the stage.
    b.rod('steel',(2.17,0,7.362),(2.17,0,6.817),.051)
    b.box('console',2.17,0,6.756,.49,.662,.15)
    b.box('plaster',2.17,0,6.601,.49,.638,.169)
    b.rod('ironwork',(1.962,0,6.631),(1.891,0,6.631),.079)
    b.rod('glass_lens',(1.906,0,6.631),(1.879,0,6.631),.064)
    b.finish('equipment')

    for lamp in bpy.data.lights:
        if lamp.name.startswith('gulou_hall_gold_wash'):
            lamp.energy = 53
            lamp.color = (1.,.661,.329)
        elif lamp.name.startswith('gulou_hall_front_light'):
            lamp.energy = 131
            lamp.color = (1.,.748,.515)
        elif lamp.name.startswith('gulou_hall_house'):
            lamp.energy = 226
            lamp.color = (.89,.954,1.)
        elif lamp.name.startswith('gulou_hall_aisle'):
            lamp.energy = 185
            lamp.color = (1.,.97,.904)
    for s in (-1,1):
        area('follow', (-9.21,s*2.42,6.583),(-10.747,s*2.56,.799),123,.738,(1.,.798,.575))
        area('backlight',(-13.283,s*5.39,4.41),(-14.3,s*5.941,1.7),33,.681,(.659,.77,1.))
    # Display lamp housings are cooler in the activity photograph.
    lamp = p['lamp'].node_tree.nodes.get('Principled BSDF')
    lamp.inputs['Emission Color'].default_value = (.968,.988,1.,1.)
    lamp.inputs['Emission Strength'].default_value = 7.5


def create():
    scene = build.create('hall')
    p = swatches()
    materials(p)
    group('02 Tiled roofs')
    tiled_roof(p)
    group('04 Courtyard')
    tree_rings(p)
    build.group('06 Lecture screen')
    lecture_screen(p)
    build.group('07 Joinery and equipment')
    masonry(p)
    auditorium(p)
    for mesh in {o.data for o in scene.objects if o.type=='MESH'}:
        if not mesh.uv_layers:
            uv0(mesh)
    scene['revision'] = 'gulou_bld_chapel_02'
    scene['projection'] = 'Illustrative North Building slide from study 03. Hide collection 06 to retract.'
    bpy.context.view_layer.update()
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(exist_ok=True,parents=True)
    target = output/'hall.blend'
    if target.exists():
        raise FileExistsError(target)
    create()
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    from verify import inspect
    print(inspect(target))


if __name__=='__main__':
    main()
