"""Shared Gulou science hall and museum joinery, curved tiled roofs and studio.

Construction frame runs left to right looking at the entrance, with +Y inward.
Rotate the finished scene into the campus convention before writing any asset.
"""
import argparse
from math import sin, cos, pi, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/f) for f in ('campus', 'court', 'study')]
from build import group, illuminate
from chapel import Plane, wall, materials, pigment
from chapel_roof import Mesh, span, UP, material
from fabric import Parts
from model import uv0
import garden


def palette():
    p = materials()
    for key, rgb in dict(pine='284440', jade='426e64', lapis='24354a', rust='ac4d34',
                         black='221e22', tile='393d45', light='fff7e6', steel='97999b',
                         walnut='462722', oak='925e39', maple='bb8c58', wine='722f35',
                         pearl='ded9ca', ivory='f3efe5', wheat='d9c993', gold='ebbd64',
                         ash='81817d', teal='486465', sand='af9073', velvet='512e43').items():
        m = material(key, pigment(rgb)[:3], .33 if key not in ('pearl','wheat','ivory') else .7)
        b = m.node_tree.nodes.get('Principled BSDF')
        if key in ('gold','steel'):
            b.inputs['Metallic'].default_value = .65
        if key in ('gold','light'):
            b.inputs['Emission Color'].default_value = pigment(rgb)
            b.inputs['Emission Strength'].default_value = .34 if key=='gold' else 3.8
        p[key] = m
    # The raw chapel palette has very large stone blocks with intentionally
    # strong tonal contrasts. Reduce modulation for limewashed rooms and the
    # paler brick courses in these two facades.
    for key, m in p.items():
        noise = m.node_tree.nodes.get('Noise Texture')
        ramp = m.node_tree.nodes.get('Color Ramp')
        if not ramp or not noise:
            continue
        if key.startswith('brick'):
            tint = .094+.014*int(key[-1])
            for i,e in enumerate(ramp.color_ramp.elements):
                v = tint*(.67+i*.66)
                e.color = (v*1.045,v,v*.886,1)
        elif key not in ('grass','red','panel','rail'):
            for e in ramp.color_ramp.elements:
                e.color = tuple(.83*a+.17*b for a,b in zip(m.diffuse_color,e.color))
    m = p['ash']
    n = m.node_tree.nodes
    n.get('Noise Texture').inputs['Scale'].default_value = 156.
    n.get('Principled BSDF').inputs['Roughness'].default_value = .234
    for e,v in zip(n.get('Color Ramp').color_ramp.elements,(.083,.386)):
        e.color = (v,v,v,1.)
    return p


def label(p, text, x, y, z, size, spacing, color='gold'):
    """Newly typeset inscriptions, no photo texture or embedded font file."""
    path = Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc')
    if not path.exists():
        print('Omitting inscription, font unavailable:', text)
        return
    curve = bpy.data.curves.new('Inscription','FONT')
    curve.body, curve.size = text, size*1.545
    curve.font = bpy.data.fonts.load(str(path),check_existing=True)
    curve.align_x = curve.align_y = 'CENTER'
    curve.space_character = spacing
    curve.extrude = .008
    curve.bevel_depth = .0015
    curve.bevel_resolution = 0
    curve.resolution_u = 2
    obj = bpy.data.objects.new('Inscription',curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (x,y,z)
    obj.rotation_euler.x = pi/2
    curve.materials.append(p[color])
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    obj.select_set(False)


def sash(f, x, w, b, t, divisions=3, trim=True):
    """Glazed casements with operable outer stiles and lites under a transom."""
    l,r = x-w/2,x+w/2
    f.rect('pane',l,r,b,t,-.152,-.143)
    if trim:
        f.rect('carve',l-.115,r+.115,b-.11,b,-.49,.081)
        f.rect('stone',l-.116,r+.116,t,t+.204,-.48,.052)
    for u in span(l,r,divisions):
        f.rect('red',u-.031,u+.031,b,t,-.195,-.097)
    for z in (b+.032,b+.724*(t-b),t-.032):
        f.rect('rail',l,r,z-.034,z+.034,-.19,-.082)
    for i in range(divisions):
        u,v = l+w*i/divisions,l+w*(i+1)/divisions
        for a in (u+.074,v-.074):
            f.rect('panel',a-.009,a+.009,b,t,-.165,-.125)
        for a in (.13,.60,.92):
            h = b+(t-b)*a
            f.rect('panel',u,v,h-.011,h+.011,-.164,-.119)


def roof(half, hip, front, back, ridge, base, apex, title, *, rear=None, wing=.8,
         porch=False, skirt=False, cut=0., join=None):
    """Half hips. Central raised roofs can omit the upper part of a skirt.
    cut excludes the wing roof underneath a higher full-depth central bay.
    """
    pan, roll, cap, rafter, cheek = (Mesh() for _ in range(5))
    radius = .075 if not porch else .065
    steps = 17 if not porch else 4
    thickness = .24 if not porch else .13

    def tile(bands, pos):
        for start,end in bands:
            n = max(2,round((end-start)/(.221 if not porch else .185)))
            lines = []
            for u in span(start,end,n):
                line = [pos(u,t) for t in span(0,1,steps)]
                ring = line+[q-UP*thickness for q in reversed(line)]
                if (line[-1]-line[0]).cross(-UP).dot(pos(u+.0001,1)-line[-1])<0:
                    ring.reverse()
                lines.append(ring)
            pan.loft(lines)
            rafter.beam([pos(x,1)-UP*thickness for x in span(start,end,n)],.12,.16)
            for i in range(n):
                x = start+(end-start)*(i+.5)/n
                line = [pos(x,t) for t in span(0,1,steps)]
                a = (line[-1]-line[-2]).normalized()
                q = line[-1]
                roll.beam(line,radius,sides=7)
                if not porch:
                    rafter.beam([q-UP*(thickness+.06)-a*2.2,q-UP*(thickness+.06)],.052,sides=6)
                    for v,w in zip(line,line[1:]):
                        if (w-v).length>.47:
                            roll.beam([v.lerp(w,.634),v.lerp(w,.71)],radius*1.087,sides=7)
                cap.beam([q-a*.03,q+a*.146],radius*1.15,sides=10)
                roll.beam([q+a*.146,q+a*.163],radius*.71,sides=9)
                cap.beam([q+a*.163,q+a*.18],radius*.26,sides=6)

    def rib(path, k=1.):
        cap.beam([v+UP*(.115*k) for v in path],.32*k,.296*k)
        roll.beam([v+UP*(.26*k) for v in path],.225*k,.104*k)
        cap.beam([v+UP*(.332*k) for v in path],.077*k,sides=8)

    # A quadratic profile with a finite slope at the drip line.
    def z(t, lift, high):
        u = 1-t
        return high+(apex-high)*(.52*u+.48*u*u)+lift*wing

    depth = (back-front)/2
    delta = half-hip
    transition = min(.82,delta/depth)
    bands = [(-hip,-cut),(cut,hip)] if cut else [(-hip,hip)]
    for y,h in ((front,base),(back,rear if rear is not None else base)):
        def point(x,t):
            k = max(0,(abs(x)-hip)/delta) if delta else 0.
            v = 1-transition*(1-k) if k else (.72 if skirt else 0.)
            a = v+(1-v)*t
            depth = ridge+(y-ridge)*a
            if join and y==front:
                height = join(depth)
            else:
                height = z(a,k*k,h)
            return Vector((x,depth,height))
        tile(bands,point)
        for s in (-1,1):
            u = 1-transition
            if delta:
                def flank(x,t):
                    k = (abs(x)-hip)/delta
                    a = u+(1-u)*(k+t*(1-k))
                    return Vector((x,ridge+(y-ridge)*a,z(a,k*k,h)))
                x0,x1 = sorted((s*hip,s*(half-.016)))
                tile([(x0,x1)],flank)
                rib([flank(s*x,0) for x in span(hip,half,14)])
            if not skirt:
                stop = .331 if join and y==front else u
                rib([point(s*hip,t) for t in span(0,stop,14)],.54 if porch else 1.)
                if not porch and not join:
                    a = z(u,0,h)-.32
                    for t in span(0,u*.975,48):
                        q = point(s*(hip-.195),t)
                        b = q.z-.108
                        cheek.beam([Vector((s*x,q.y,(a+b)/2)) for x in (hip-.3,hip-.14)],
                                   abs(y-ridge)*u/45,b-a)

    if delta:
        for s in (-1,1):
            def side(y,t):
                k = (y-ridge)/((front if y<ridge else back)-ridge)
                lift = max(0,(k+transition-1)/transition)
                a = lift+(1-lift)*t
                return Vector((s*(hip+delta*a),y,z(1-transition*(1-a),a*a,base)))
            tile([(front+.023,back-.023)],side)

    if not skirt:
        for l,r in bands:
            rib([Vector((x,ridge,apex)) for x in (l,r)],.58 if porch else 1.36)
        for s in (-1,1):
            scale = .36 if porch else 1.
            x = hip-.405*scale
            for i in (0,1):
                k = scale*(1-.3*i)
                arc = [Vector((s*(x-i*.46*scale+.336*k*cos(a)),ridge,
                               apex+.29*scale+.48*k*(1+sin(a)))) for a in span(-pi*.5,pi,21)]
                cap.beam(arc,.135*k,sides=9)
                rib([Vector((s*u,ridge,apex+.35*k)) for u in (x-.57*k,x+.37*k)],k*.88)
    for geo,key,rgb,rough in ((pan,'pan',(.034,.041,.049),.66),(roll,'roll',(.062,.071,.082),.48),
                              (cap,'ridge',(.042,.052,.064),.48),(rafter,'rafter',(.071,.041,.024),.53),
                              (cheek,'board',(.248,.049,.03),.66)):
        geo.emit(title+'_'+key,material(key,rgb,rough))


def entrance(p, front, level, museum=False):
    """Recessed open leaves, diagonal transom grate and projecting marble portal."""
    f = Plane(0,front,0,-1)
    t = level+3.37
    edge = 2.69 if museum else 2.37
    color = 'black' if museum else 'red'
    f.rect('granite',-edge,edge,-.33,level,-.44,.92)
    f.rect('carve',-edge,edge,t,t+.58,-.044,.70)
    for h,d,w in ((.58,.73,.041),(.67,.779,.111),(.755,.831,.155)):
        f.rect('ivory',-edge-w,edge+w,t+h,t+h+.109,-.012,d)
    f.rect('pane',-.976,.976,t-.805,t,-.155,.147)
    for s in (-1,1):
        for h in (t-.802,t-.735,t-.104,t-.019):
            f.rect(color,-1.01,1.01,h-.035,h+.035,.136,.246)
        for i in range(-11,12):
            d = i*(.138 if museum else .093)
            u,v = max(-.945,d-.304),min(.945,d+.304)
            if v-u>.003:
                f.strip(color,(u,t-.41+s*(u-d)),(v,t-.41+s*(v-d)),.016,.179,.215)
        x = s*(edge-.483)
        f.rect('ivory',min(s*edge,s*.98),max(s*edge,s*.98),level,t,-.03,.444)
        f.rect('carve',x-.481,x+.481,level,t,.423,.654)
        if museum:
            for i,h in enumerate((1.472,1.983,2.494) if s<0 else (1.604,2.163)):
                c = 'gold' if s>0 and i or not i else 'black'
                f.rect(c,x-.337,x+.337,level+h,level+h+.413,.661,.69)
                for side in (-1,1):
                    u = x+.304*side
                    for z in (level+h+.037,level+h+.378):
                        f.rect('steel',u-.011,u+.011,z-.012,z+.012,.691,.699)
                for j in range(3):
                    z = level+h+.109+j*.077
                    extent = (.163,.241,.112)[j]
                    f.rect('walnut' if c=='gold' else 'gold',x-extent,x+extent,z,z+.014,.691,.698)
            w = s*1.557
            f.rect('pane',w-.175,w+.175,level+.55,t,.46,.483)
            for a in span(w-.181,w+.18,3):
                f.rect('black',a-.019,a+.019,level+.55,t,.48,.529)
            for z in span(level+.55,t,15):
                f.rect('black',w-.195,w+.195,z-.018,z+.018,.49,.53)
            for z,c in ((2.03,'black'),(2.17,'light')):
                w = s*1.17
                f.rect(c,w-.071,w+.071,level+z,level+z+.167,.477,.682)
        else:
            for lo,hi,w,d in ((.014,.173,.523,.74),(.173,.276,.496,.711),
                              (.276,.771,.393,.632),(.771,.874,.481,.688),
                              (.874,1.022,.503,.717),(3.015,3.075,.415,.702)):
                f.rect('ivory',x-w,x+w,level+lo,level+hi,.54,d)
            f.rect('ivory',x-.368,x+.368,level+1.053,t-.204,.636,.686)
        f.rect(color,.944*s-.053,.944*s+.053,level,t,.096,.239)
        # Open leaves. The modern East Building also has inner glass doors.
        u = s*1.015
        f.rect(color,u-.045,u+.045,level+.018,level+1.074,.193,1.087)
        f.rect('pane',u-.022,u+.022,level+1.07,t-.83,.219,1.076)
        for a in (.23,1.024):
            f.rect(color,u-.044,u+.044,level+1.044,t-.794,a-.052,a+.052)
        f.rect(color,u-.049,u+.049,t-.874,t-.794,.213,1.088)
        f.rect('gold',u-.084,u+.084,level+.92,level+1.27,.897,.951)
    if museum:
        # One partly closed leaf and the other held against the reveal.
        f.rect('black',-.952,-.01,level+.016,t-.843,.138,.234)
        f.rect('pane',-.843,-.111,level+.827,t-.941,.227,.24)
        for s in (-1,1):
            for i in range(-7,8):
                k = i*.193
                a,b = max(-.346,k-.731),min(.346,k+.731)
                if a<b:
                    f.strip('steel',(-.479+a,level+1.613+s*(a-k)),
                            (-.479+b,level+1.613+s*(b-k)),.017,.245,.267)
        f.rect('tile',-.855,-.084,level+.123,level+.638,.225,.276)
    else:
        f.rect('pane',-.965,.965,level,t-.761,-.301,-.28)
        f.rect('velvet',-.936,.936,level+1.359,level+1.917,-.26,-.233)
        f.rect('steel',-.008,.008,level,t-.761,-.207,-.194)
        for z,words in ((1.724,'南京大学'),(1.517,'藝術學院')):
            label(p,words,0,front+.206,level+z,.192,1.087,'pearl')
        for x in (-.071,.071):
            f.rect('steel',x-.011,x+.011,level+.73,level+1.393,-.266,-.21)
    f.finish('portal',p)
    label(p,'南京大学校史博物馆' if museum else '南京大學藝術學院',0,front-.717,t+.271,.418,1.04)
    roof(edge+.151,edge+.151,front-.994,front-.026,front-.46,t+.931,t+1.159,
         'awning',porch=True)


def grounds(p, front, key):
    rng = Random(1958)
    site = Parts()
    # Leave room for the basement and real stairwell openings.
    site.box('grass',0,front-42,-.127,170,84.1,.23)
    if key=='east':
        site.box('grass',0,57,-.127,170,90,.23)
        for s in (-1,1):
            site.box('grass',s*15.953,8.828,-.127,17.75,6.878,.23)
    else:
        site.box('grass',0,0,-.147,110,98,.248)
    for s in (-1,1):
        site.box('grass',s*54,(front+12)/2,-.127,65,12-front,.23)
    if key=='east':
        for s in (-1,1):
            for i in range(23):
                site.box('paver',s*8.119,front-9.103-i*1.71,-.034,1.89,1.701,.07)
    for i in range(29):
        for x in range(-2,3):
            site.box('paver',1.08*x,front-.725-i*1.44,-.027,1.073,1.433,.06)
    site.box('paver',0,front-7.25,-.052,85,2.46,.104)
    site.emit('Court',p)
    col = bpy.context.collection
    saved = set(col.objects)
    garden.avenue(rng)
    trees = [bpy.data.meshes['Garden_'+k] for k in ('Crown_1','Crown_3','Crown_5','Conifer_1')]
    shrub = bpy.data.meshes['Garden_LowShrub']
    for o in set(col.objects)-saved:
        bpy.data.objects.remove(o,do_unlink=True)
    for s in (-1,1):
        for i in range(21):
            x = s*(3.363+i*1.062)
            garden.place('Privet',shrub,(x,front-4.822,.201),rng.uniform(-.3,.3),rng.uniform(.86,1.056))
        for i in range(4):
            garden.place('Privet',shrub,(s*3.371,front-3.665+1.024*i,.147),rng.uniform(-.34,.34),.874)
        fore = ((5.73,.901),(10.261,.848),(19.294,1.383),(28.,1.45),(33.,1.678))
        if key=='museum':
            fore = ((6.33,.908),(16.731,.959),(22.441,1.289),(29.,1.389),(32.45,1.418))
        for i,(x,h) in enumerate(fore):
            tree = trees[3 if i==2 else i%3]
            garden.place('Courtyard',tree,(s*x,front-rng.uniform(2.3,3.682),-.02),rng.random()*tau,h)
        for i in range(20):
            x = s*(28.94+rng.random()*9)
            garden.place('Row',rng.choice(trees[:3]),(x,i*3.663-44.,-.04),rng.uniform(0,tau),
                         rng.uniform(.827,1.516))
    for i in range(33):
        garden.place('Background',rng.choice(trees),(-55+i*3.6,rng.uniform(19,27),-.034),
                     rng.uniform(0,tau),rng.uniform(1.063,1.658))


def build(key, angle, dims, front, reference, recipe, views, lamps):
    parser = argparse.ArgumentParser()
    parser.add_argument('dest',type=Path)
    out = parser.parse_args().dest.resolve()
    out.mkdir(exist_ok=True,parents=True)
    file = out/(key+'.blend')
    if file.exists():
        raise FileExistsError(file)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.seed = 1958
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.resolution_x,scene.render.resolution_y = 1280,800
    scene.render.resolution_percentage = 100
    group('Asset '+key)
    p = palette()
    recipe(p)
    group('Garden '+key)
    grounds(p,front,key)
    group('Rig '+key)
    illuminate(scene)
    scene.objects['Morning sun'].rotation_euler = Vector((.878,1.12,-.988)).to_track_quat('-Z','Y').to_euler()
    for pos,power,size,color in lamps:
        data = bpy.data.lights.new(key+'_area','AREA')
        data.energy,data.size,data.color = power,size,color
        ob = bpy.data.objects.new(data.name,data)
        bpy.context.collection.objects.link(ob)
        ob.location = pos
    for title,(eye,aim,lens) in views.items():
        data = bpy.data.cameras.new(title)
        data.sensor_fit = 'HORIZONTAL'
        data.clip_start,data.clip_end = .025,460.
        data.lens = lens
        ob = bpy.data.objects.new(title,data)
        bpy.context.collection.objects.link(ob)
        ob.location = eye
        ob.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        ob['aspect'] = 1.6
    scene.camera = scene.objects[key+'_hero']
    scene['study'],scene['views'] = key,','.join(views)
    scene['footprint_m'] = dims
    scene['reference'] = reference
    bpy.context.view_layer.update()
    rotation = Matrix.Rotation(angle,4,'Z')
    for ob in scene.objects:
        if ob.type=='MESH' and ob.name in bpy.data.collections['Asset '+key].objects:
            ob.name = 'gulou_bld_'+key+'_01_'+ob.name.removeprefix('gulou_bld_chapel_')
            ob.data.name = ob.name
            ob.data.transform(rotation@ob.matrix_world)
            ob.matrix_world = Matrix.Identity(4)
        else:
            ob.matrix_world = rotation@ob.matrix_world
    for m in {o.data for o in scene.objects if o.type=='MESH'}:
        if not m.uv_layers:
            uv0(m)
    for mat in bpy.data.materials:
        mat.name = mat.name.replace('gulou_mat_chapel_', 'gulou_mat_'+key+'_')
    bpy.context.view_layer.update()
    print('Envelope m',dims,flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
