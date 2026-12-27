"""Gulou 03. Early autumn planting and terrain finishes. No photos used as textures.

The vegetation is illustrative, with metre-scale geometry in the same local
frame as the campus. Low detail silhouettes persist beyond the camera corridor.
"""
from math import sin, cos, tau, hypot
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'campus'))
from fabric import Parts
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'study'))
from model import uv0

ANGLE = .15872
UP = Vector((0, 0, 1))
PALETTE = [
    '1a371d 2c4b26 43642c 607a34 93943c',  # broad evergreen
    '38421d 566529 778034 9c963f bba956',  # plane
    '112e27 193c30 264b35 39593c 51714a',  # cedar
    '462018 773623 9c4a20 bf6b26 d79339',  # turning maple
    '20331b 324724 415a28 627439 93a040',  # broad evergreen
    '745120 987124 bf9124 d9b137 f4d46a',  # yellow fan
]


def frame(u, v, gate=False):
    x, y, a = (-30.3599, -342.8585, .112) if gate else (0., 0., ANGLE)
    return x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a)


def floor(raw):
    data = raw['surface']
    bvh = BVHTree.FromPolygons(data['vertices'],data['faces'],all_triangles=True)
    def sample(x, y):
        p, n, i, dist = bvh.ray_cast((x, y, 100), (0, 0, -1))
        if i is None:
            return None, None
        return p, data['materials'][data['index'][i]]
    return sample


def prepare(raw):
    """Clear inferred tree stems off the lawn centreline before building."""
    if 'grove03' in raw:
        return raw['grove03']
    sample = floor(raw)
    changes = []
    for i, (x, y, var, size) in enumerate(raw['trees']):
        u, v = x*cos(ANGLE)+y*sin(ANGLE), -x*sin(ANGLE)+y*cos(ANGLE)
        gx, gy = x+30.3599, y+342.8585
        r, t = gx*cos(.112)+gy*sin(.112), -gx*sin(.112)+gy*cos(.112)
        if -125 < v < -22 and -5.1 < u < 4.65:
            # Preserve an open view over the lawn. Sample adjacent planting strips.
            candidates = [frame(a,v+dy) for dy in (0,2,-2,4,-4,6,-6,8,-8)
                          for a in (6., -7., 10., -10., -12., 13., -16., 17.)]
        elif (-20. < t < 2. and abs(r) < 13.5) or (2. <= t < 10. and abs(r)<12.):
            # Clear the entrance forecourt and the two new guard booths.
            candidates = [frame(a if r>0 else -a,t+dy,True)
                          for dy in (0,1,-1,2,-2,3,-3,4,-4,5,-5,6,-6,7,-7,8,-8,9,-9)
                          for a in (14.,15.,16.,17.,18.,19.,20.,21.,22.,23.,24.,25.)]
        elif 19 < t < 44 and 0 < r < 4.2:
            # The upper parts of the crowns border the rising camera trajectory.
            candidates = [frame(a,t+dy,True) for dy in (0,2,-2,4,-4)
                          for a in (5.9,6.7,7.5,8.2)]
        else:
            continue
        for xx, yy in candidates:
            if any(hypot(xx-a,yy-b)<3.8 for a,b,*_ in raw['trees']):
                continue
            if any(sample(xx+dx,yy+dy)[1] not in ('green','lawn')
                   for dx,dy in ((0,0),(.56,0),(-.56,0),(0,.56),(0,-.56))):
                continue
            raw['trees'][i] = [round(xx,5), round(yy,5), var, size]
            changes.append(dict(index=i, old=[x,y], new=raw['trees'][i][:2]))
            break
        else:
            raise ValueError(('No open grass for relocated tree',i))
    raw['grove03'] = {'moved':changes}
    return raw['grove03']


def colour(h):
    return tuple((i/255.)**2.2 for i in bytes.fromhex(h))+(1.,)


def finish(mat, kind, tone=None):
    """Meter-space mottling, grain, joint relief and thin-leaf backlighting."""
    if mat.get('grove03'):
        return
    mat['grove03'] = kind
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    wire = tree.links.new
    def node(typ, x, y):
        n = tree.nodes.new('ShaderNode'+typ)
        n.location = (x,y)
        return n
    tint = colour(tone) if tone else tuple(mat.diffuse_color)
    mat.diffuse_color = tint
    out = node('OutputMaterial',825,0)
    bs = node('BsdfPrincipled',325,-30)
    bs.inputs['Roughness'].default_value = .69
    bs.inputs['Specular IOR Level'].default_value = .21
    uv = node('TexCoord',-1420,380)
    uv = uv.outputs['Object']
    bark = kind in ('bark','lime')
    foliage = kind in ('blade','sprig')
    if bark:
        mul = node('VectorMath',-1190,400)
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = (2.4, 2.4, .52)
        wire(uv, mul.inputs[0])
        axes = mul.outputs[0]
    else:
        axes = uv
    def noise(scale, detail, y):
        tex = node('TexNoise',-980,y)
        tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = detail
        tex.inputs['Roughness'].default_value = .68
        wire(axes,tex.inputs[0])
        return tex.outputs['Fac']
    def ramp(signal, x, y, a, b, lo, hi):
        n = node('ValToRGB',x,y)
        e, f = n.color_ramp.elements
        e.position, e.color = lo, a
        f.position, f.color = hi, b
        wire(signal, n.inputs[0])
        return n
    grain = noise(13 if bark else 44 if foliage else 36,3,-190)
    if kind=='turf':
        macro = noise(.37,5,500)
        mix = node('MixRGB',-685,235)
        mix.inputs[0].default_value = .46
        wire(macro,mix.inputs[1])
        wire(grain,mix.inputs[2])
        tones = ramp(mix.outputs[0],-450,290,colour('3b5321'),colour('bdaa65'),.32,.69)
        tones.color_ramp.elements.new(.509).color = tint
        paint = tones.outputs[0]
    elif bark:
        pattern = noise(1.66,4,530)
        barkmap = ramp(pattern,-720,530,colour('382e23'),colour('99846a'),.27,.7)
        barkmap.color_ramp.elements.new(.517).color = colour('5f4935')
        barkmap.color_ramp.elements.new(.55).color = colour('827969')
        paint = barkmap.outputs[0]
        if kind=='lime':
            split = node('SeparateXYZ',-1170,815)
            wire(uv,split.inputs[0])
            cut = node('Math',-923,818)
            cut.operation='LESS_THAN'
            cut.inputs[1].default_value=1.15
            wire(split.outputs['Z'],cut.inputs[0])
            white = ramp(grain,-676,220,colour('786e56'),colour('e1ddce'),.22,.63)
            combine = node('MixRGB',-352,563)
            wire(cut.outputs[0],combine.inputs[0])
            wire(paint,combine.inputs[1])
            wire(white.outputs[0],combine.inputs[2])
            paint=combine.outputs[0]
    else:
        def mod(k):
            return tuple(k*v for v in tint[:3]) + (1.,)
        base = noise(2.6 if foliage else .7,3,360)
        tones = ramp(base,-707,370,mod(.57),mod(1.29),.25,.75)
        paint = tones.outputs[0]
        if kind=='flags':
            # Align the paver joint direction to the north tower grid.
            rotate = node('VectorRotate',-1205,-586)
            rotate.rotation_type='Z_AXIS'
            rotate.inputs['Angle'].default_value = -ANGLE
            wire(uv,rotate.inputs['Vector'])
            brick = node('TexBrick',-972,-569)
            brick.inputs['Color1'].default_value=(.86,.85,.83,1.)
            brick.inputs['Color2'].default_value=(.65,.67,.7,1.)
            brick.inputs['Mortar'].default_value=(.16,.14,.11,1.)
            brick.inputs['Scale'].default_value=1.
            brick.inputs['Mortar Size'].default_value=.004
            brick.inputs['Mortar Smooth'].default_value=.65
            brick.inputs['Brick Width'].default_value=.78
            brick.inputs['Row Height'].default_value=.57
            brick.offset=0.
            wire(rotate.outputs['Vector'],brick.inputs['Vector'])
            blend = node('MixRGB',-399,388)
            blend.blend_type='MULTIPLY'
            blend.inputs[0].default_value=1.
            wire(paint,blend.inputs[1])
            wire(brick.outputs[0],blend.inputs[2])
            paint=blend.outputs[0]
            relief=node('MixRGB',-645,-190)
            relief.inputs[0].default_value=.67
            wire(grain,relief.inputs[1])
            wire(brick.outputs[0],relief.inputs[2])
            grain=relief.outputs[0]
        if foliage:
            # Variation is deterministic per instance, constant over time.
            detail = node('ObjectInfo',-707,760)
            shift = ramp(detail.outputs['Random'],-482,775,
                         (.68,.76,.65,1.),(1.42,1.24,1.,1.),.025,.995)
            mix = node('MixRGB',-167,411)
            mix.blend_type='MULTIPLY'
            mix.inputs[0].default_value=.95
            wire(paint,mix.inputs[1])
            wire(shift.outputs[0],mix.inputs[2])
            paint=mix.outputs[0]
    bump=node('Bump',12,-120)
    bump.inputs['Strength'].default_value=.35
    bump.inputs['Distance'].default_value=.018 if bark else .029 if kind=='turf' else .002 if foliage else .008
    wire(grain,bump.inputs['Height'])
    wire(bump.outputs[0],bs.inputs['Normal'])
    wire(paint,bs.inputs['Base Color'])
    if foliage:
        bs.inputs['Roughness'].default_value=.48
        thin=node('BsdfTranslucent',318,473)
        wire(paint,thin.inputs['Color'])
        mix=node('MixShader',592,325)
        mix.inputs[0].default_value=.25 if kind=='blade' else .17
        wire(bs.outputs[0],mix.inputs[1])
        wire(thin.outputs[0],mix.inputs[2])
        wire(mix.outputs[0],out.inputs['Surface'])
    else:
        wire(bs.outputs[0],out.inputs['Surface'])


def material(name, tone, kind):
    m=bpy.data.materials.new('gulou_mat_grove_'+name+'_03')
    finish(m,kind,tone)
    return m


def canopy(index, bark):
    """Root flare, segmented scaffold, bifurcating limbs and folded rosettes."""
    g=Parts()
    rng=Random(1902+index)
    u=rng.uniform
    palette={0:bark}
    for i,tone in enumerate(PALETTE[index].split(),1):
        palette[i]=material('leaves%d_%d'%(index,i),tone,'blade')
    conifer=index==2
    target=(11.1,13.1,13.9,10.7,10.58,11.55)[index]
    reach=(2.63,2.64,3.05,2.38,2.21,2.07)[index]
    def ray(a,r,h):
        return Vector((cos(a)*r,sin(a)*r,h))
    def limb(p,q,r,end,n):
        g.rod(0,p,q,r,end/r,n)
    # Low root flare continues below ground on gentle slopes.
    base=Vector((0.,0.,-.21))
    foot=Vector((.037,.02,.39))
    limb(base,foot,.39,.235,14)
    for k in range(8):
        toe=base+ray(k*2.4,u(.41,.61),.085)
        limb(foot,toe,u(.073,.105),.054,6)
    branches=[foot]
    for k in range(9):
        p=branches[-1]
        t=(k+1)/9
        q=ray(k*.93+1.2,.08 if conifer else .22,2.87+(target-3.9)*k/8)
        limb(p,q,.26-.216*(t-1/9),.26-.216*t,12 if k<3 else 7)
        branches.append(q)
    count=23 if conifer else 15
    for j in range(count):
        t=(j+.5)/count
        axis=t*7.9
        z=int(axis)+1
        p=branches[z].lerp(branches[z+1],axis%1)
        a=j*2.39996+u(-.26,.26)
        r=reach*u(.74,1.04)*((1-t)**.55 if conifer else 1-t**3)
        h=u(-.15,.58) if conifer else u(.95,1.71)
        elbow=p+ray(a+u(-.42,.42),r*.54,h*.65)
        end=p+ray(a,r,h)
        limb(p,elbow,.095-.055*t,.049-.023*t,7)
        limb(elbow,end,.049-.023*t,.015,5)
        for k in range(6):
            root=elbow.lerp(end,.2*k)
            b=a+(1 if k%2 else -1)*u(.4,1.72)
            tip=root+ray(b,u(.41,1.04)*(1-.48*t if conifer else 1),
                         u(-.33,.24) if conifer else u(-.33,.78))
            limb(root,tip,.024,.011,4)
            for l in range(6):
                c=b+2.4*l+u(-.44,.44)
                mid=root.lerp(tip,.62+.076*l)
                far=mid+ray(c,u(.25,.81),u(-.21,.12) if conifer else u(-.24,.49))
                limb(mid,far,.011,.0035,3)
                # Gradation from shaded centre to the outer new shoots.
                tint=min(4,max(1,1+int((k/6.+t)*1.3)+rng.choice((0,0,0,1))))
                for n in range(5):
                    center=mid.lerp(far,.20+n*.20)
                    for b2 in range(4):
                        phi=c+n*2.4+(b2-1.5)*1.43
                        scale=u(.116,.201)
                        length=scale*(1.46 if conifer else 1.0)
                        width=scale*(.32 if conifer else .66 if index!=5 else .84)
                        axis_leaf=ray(phi,length,u(-.055,.047) if conifer else u(-.117,.132))
                        side=ray(phi+tau/4,width,u(-.035,.055))
                        bend=center+axis_leaf
                        apex=bend+axis_leaf-UP*(.061 if conifer else .029)
                        g.face(tint+int(b2==3),[center,bend-side,apex,bend+side+.021*UP])
    mesh=g.mesh('gulou_veg_grove_%d_03'%index,palette)
    # Native UV-independent shaders. Keep blades flat shaded, bark gently smooth.
    for poly in mesh.polygons:
        if poly.material_index==0 and len(poly.vertices)==4:
            poly.use_smooth=True
    uv0(mesh)
    return mesh


def renew(key):
    modified=[]
    for m in list(bpy.data.materials):
        name=m.name
        if m.library or m.users==0:
            continue
        if name.startswith('Garden_Canopy_') or name.startswith('gulou_mat_west_bush'):
            finish(m,'sprig')
        elif name.startswith(('gulou_mat_west_leaf', 'gulou_mat_chapel_vine_')):
            finish(m,'blade')
        elif name=='Garden_Bark':
            finish(m,'bark')
        elif name=='Garden_Grass' or name.endswith('_grass_01'):
            finish(m,'turf','77823d')
        elif name in ('gulou_mat_site_green_01','gulou_mat_site_lawn_01'):
            finish(m,'turf','6f773f' if 'green' in name else '78813d')
        elif name=='gulou_mat_site_walk_01':
            finish(m,'flags','b9b5a9')
        elif name=='gulou_mat_site_asphalt_01':
            finish(m,'grit','626569')
        elif name=='gulou_mat_site_trunk_01':
            finish(m,'lime')
        elif name.startswith('Garden_Ivy_'):
            # Preserve the individually painted leaf vein network of the
            # North Building. Only adjust the waxy cuticle response.
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    n.inputs['Roughness'].default_value=.47
                    n.inputs['Coat Weight'].default_value=.105
                    n.inputs['Coat Roughness'].default_value=.31
            m['grove03']='cuticle'
        else:
            continue
        modified.append(name)
    return modified


def plant_trees(campus):
    templates={}
    counts={}
    bark=material('bark','6b5640','lime')
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.library or not o.data.name.startswith('gulou_veg_crown_'):
            continue
        if campus:
            x,y,z=o.location
            near=abs(x+30)<42 and -353<y<-181
            near|=abs(x+.16*y)<65 and -201<y<21
            if not near:
                continue
        index=int(o.data.name.rsplit('_',1)[1][:2])
        if index not in templates:
            templates[index]=canopy(index,bark)
        o.data=templates[index]
        counts[str(index)]=counts.get(str(index),0)+1
    return dict(instances=counts,triangles={str(i):len(m.loop_triangles) for i,m in templates.items()})


def verge(raw):
    """Constrain autumn scatter to the actual sloped supporting triangles."""
    sample=floor(raw)
    g=Parts()
    rng=Random(192404)
    u=rng.uniform
    palette={i:material('leaves_litter_%02d'%i,tone,'sprig') for i,tone in enumerate(
        '617035 8d933f a79b55 707d31 b6852d cba745 923f1f 995223 82552b'.split())}
    stats={'tufts':0,'fallen':0}
    # A belt of grass at the side of each path, with taller clumps under trees.
    for gate in (False,True):
        for _ in range(7600 if gate else 27200):
            side=rng.choice((-1,1))
            x,y=frame((0 if gate else -1.52)+side*((2.1 if gate else 1.12)+rng.random()**2*5.2),
                      u(2.4,38) if gate else u(-74,-17),gate)
            p,kind=sample(x,y)
            if kind not in ('green','lawn'):
                continue
            stats['tufts']+=1
            h=u(.028,.098)*(.72 if kind=='lawn' else 1.15)
            for j in range(4):
                a=u(0,tau)
                root=p+Vector((u(-.016,.016),u(-.016,.016),-.009))
                edge=Vector((-.006*sin(a),.006*cos(a),0))
                g.face(rng.randrange(4), [root-edge,root+edge,root+Vector((.6*h*cos(a),.6*h*sin(a),u(.66,1.16)*h))])
        for _ in range(1560 if gate else 1310):
            d=u(2.4,35.) if gate else u(-72.,-20.7)
            x,y=frame((0 if gate else -1.52)+rng.choice((-1,1))*u(.04,4.98),d,gate)
            p,kind=sample(x,y)
            if kind not in ('asphalt','walk','green','lawn','rim') or (not gate and abs(x*cos(ANGLE)+y*sin(ANGLE))<.35 and y>-25):
                continue
            if kind=='walk' and rng.random()>.19:
                continue
            stats['fallen']+=1
            tone=rng.randrange(4,9)
            a=u(0,tau)
            r=u(.024,.074)
            long=Vector((r*cos(a),r*sin(a),0))
            wide=Vector((-long.y,long.x,0))*u(.39,.71)
            p+=.004*UP
            root=p-long
            left=p-wide+UP*u(.002,.015)
            tip=p+long+UP*u(.001,.018)
            right=p+wide+UP*u(.002,.014)
            g.face(tone,[root,left,p])
            g.face(tone,[left,tip,p])
            g.face(tone,[tip,right,p])
            g.face(tone,[right,root,p])
    o=g.emit('gulou_veg_verges_03',palette)
    uv0(o.data)
    stats['triangles']=len(o.data.loop_triangles)
    return stats


def enhance(raw):
    """Call once, after world.build. Returns a serialisable change log."""
    scene=bpy.context.scene
    if scene.get('grove03'):
        raise ValueError('Grove already applied')
    if not raw.get('grove03'):
        raise ValueError('Run grove.prepare on the metric input before assembly')
    data=dict(materials=renew('campus'),trees=plant_trees(True),verge=verge(raw),borders=borders(raw),**raw['grove03'])
    scene['grove03']=True
    bpy.context.view_layer.update()
    return data


def studio(key):
    """Adjust only local landscaping. The building collection is untouched."""
    scene=bpy.context.scene
    if scene.get('grove03'):
        raise ValueError('Grove already applied')
    data=dict(materials=renew(key))
    if key=='quads':
        data['trees']=plant_trees(False)
    scene['grove03']=True
    bpy.context.view_layer.update()
    return data


def borders(raw):
    """Rows flanking the north entry, blocked from paving by support tests."""
    ground=floor(raw)
    rng=Random(10651)
    u=rng.uniform
    groves=[]
    hedge=Parts()
    palette={0:bpy.data.materials['gulou_mat_grove_bark_03']}
    for i,c in enumerate('1a3220 294329 43592b 557133 727f37 999947'.split(),1):
        palette[i]=material('leaves_hedge_%d'%i,c,'sprig')
    for i in range(18):
        stem=Vector((u(-.65,.65),u(-.27,.27),-.06))
        end=stem+UP*u(.44,.77)
        hedge.rod(0,stem,end,.015,.55,5)
        for j in range(28):
            a=tau*rng.random()
            r=u(.21,.46)
            tip=end+Vector((r*cos(a),r*sin(a),u(-.08,.27)))
            hedge.rod(0,end,tip,.006,.2,3)
            for n in range(9):
                p=end.lerp(tip,.34+.084*n)
                angle=a+2.4*n
                long=Vector((cos(angle),sin(angle),u(.14,.72)))*u(.04,.095)
                width=Vector((-long.y,long.x,u(-.02,.017)))*.47
                mid=p+long
                hedge.face(min(6,max(1,int(mid.z*4.6)+rng.randrange(-1,3))),
                           [p,mid-width,mid+long-UP*.026,mid+width+UP*.012])
    bush=hedge.mesh('gulou_veg_hedge_03',palette)
    uv0(bush)
    def plant(tag,variant,a,b,z,scale):
        x,y=frame(a,b)
        p,kind=ground(x,y)
        if kind not in ('green','lawn'):
            return
        if any(hypot(x-r,y-t)<.87 for r,t in raw['lamps']):
            return
        if isinstance(variant,int):
            if any(hypot(x-r,y-t)<2.72 for r,t,*_ in raw['trees']):
                return
            variant=bpy.data.meshes['gulou_veg_grove_%d_03'%variant]
        ob=bpy.data.objects.new('gulou_veg_'+tag+'_%03d'%len(groves),variant)
        bpy.context.scene.collection.objects.link(ob)
        ob.location=p
        ob.rotation_euler.z=ANGLE+u(-.2,.2) if tag=='hedge' else u(0,tau)
        ob.scale=(scale,scale,z)
        groves.append(dict(name=ob.name,xyz=list(ob.location),support=kind))
    for side in (-1,1):
        for j in range(15):
            plant('hedge',bush,side*(7.86+1.53*j),-17.33+u(-.084,.084),u(.88,1.36),u(.81,1.14))
        for x,m,z,w in [(8.65,2,.72,.49),(12.72,0,.84,.8),(20.74,4,.86,.84),
                        (25.18,2,1.26,.94),(29.5,0,.68,.68)]:
            plant('canopy',m,side*x,u(-20.1,-19.),z,w)
        for j in range(13):
            plant('hedge',bush,side*(5.75+j*2.08),-25.64+u(-.35,.25),u(1.32,2.28),u(1.14,1.6))
    return groves
