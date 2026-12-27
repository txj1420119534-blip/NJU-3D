"""Directed autumn planting for the Gulou route. Metres, no texture downloads."""
from pathlib import Path
import sys
from math import cos, sin, tau, hypot
from random import Random

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus3'))
from grove import Parts, floor, frame, uv0, UP, colour, finish

# Visual types only. No species inventory has been surveyed.
CROWNS=(
    ('camphor','193621 2b4e20 48632c 687e39 98a14b'),
    ('plane','3c4720 576128 7c8033 a29340 c1ac53'),
    ('cedar','112b24 1d3f32 2a4934 436242 6d8451'),
    ('maple','572118 7a3822 af5323 c4742e d19244'),
    ('privet','143121 26472d 435f32 5d7c38 93a54c'),
    ('ginkgo','736126 918029 b39727 dab42b ecca5a'),
)
HEDGES=(
    ('box','153520 25522a 47722c 678a3d 97a64c'),
    ('gold','384c24 657a29 909f2f aaba35 cdbd47'),
    ('wine','351721 532028 802d32 96483e ba6c47'),
)


def tone(name,srgb,kind):
    m=bpy.data.materials.new('gulou_mat_grove4_'+name+'_04')
    finish(m,kind,srgb)
    m['grove4']=kind
    if kind=='blade':
        for n in m.node_tree.nodes:
            if n.type=='MIX_SHADER':n.inputs[0].default_value=.32
            if n.type=='BSDF_PRINCIPLED':
                n.inputs['Roughness'].default_value=.42
                n.inputs['Coat Weight'].default_value=.12
    return m


def leaves(title,swatches):
    return {i+1:tone('leaf_'+title+'_'+str(i),c,'blade') for i,c in enumerate(swatches.split())}


def refine(source,k):
    """Preserve every scaffold and petiole, vary the outline from each twig."""
    g=Parts()
    title,shades=CROWNS[k]
    palette=leaves(title,shades)
    rng=Random(417+k)
    palette[0]=source.materials[0]
    vertices=[v.co.copy() for v in source.vertices]
    count=0
    for face in source.polygons:
        coords=[vertices[i] for i in face.vertices]
        if not face.material_index:
            g.face(0,coords)
            continue
        b,r,a,l=coords
        e=(a-b)*rng.uniform(.58,.99)
        w=(l-r)*rng.uniform(.32,.54)
        z=UP*rng.uniform(.007,.028)
        count+=1
        if k==5:  # fan, including the apical split
            ring=(b,b+.58*e-w,b+.88*e-.61*w-z,b+.99*e-.20*w,
                  b+.80*e+z,b+.98*e+.32*w,b+.83*e+.78*w-z,b+.50*e+w)
        elif k==2:  # hanging needle clusters
            ring=(b,b+.30*e-.74*w,b+e-2*z,b+.42*e+.95*w)
        elif k in (1,3):  # plane / red maple lobes
            ring=(b,b+.27*e-1.03*w,b+.43*e-.59*w+z,b+.67*e-1.12*w,
                  b+.61*e-.33*w-z,b+e+z,b+.65*e+.39*w,b+.63*e+1.19*w-z,
                  b+.44*e+.64*w+z,b+.18*e+1.01*w)
        else:
            ring=(b,b+.27*e-w+.5*z,b+.62*e-.78*w,b+e-z,
                  b+.66*e+.84*w+z,b+.35*e+.91*w)
        # An articulated fold on either side of the midrib.
        g.face(face.material_index,ring)
    mesh=g.mesh('gulou_veg_grove4_'+title,palette)
    uv0(mesh)
    mesh['visual_type']=title
    return mesh,count


def shrub(k):
    """Densely clipped outer leaves, without street-tree limewash on twigs."""
    label,colors=HEDGES[k]
    p=leaves('hedge_'+label,colors)
    p[0]=tone('twig_'+label,'483721','bark')
    g=Parts()
    rng=Random(600+k)
    u=rng.uniform
    h=(.68,.58,.84)[k]
    # Model the woody interior, then fill the surfaces above and along the sides.
    for j in range(16):
        x,y=u(-.72,.72),u(-.25,.25)
        a=Vector((x,y,-.09))
        b=Vector((x+u(-.08,.08),y,h*.59))
        g.rod(0,a,b,.012,.41,4)
        for l in range(5):
            t=Vector((b.x+u(-.13,.13),u(-.35,.35),h*u(.77,.93)))
            g.rod(0,b,t,.006,.26,3)
    for j in range(3800):
        x,y,z=u(-.9,.9),u(-.35,.35),u(.046,h)
        edge=u(0,1)
        if edge<.37: z=h-.034*abs(x)-.046*abs(y)
        elif edge<.78: y=.346 if y>0 else -.346
        elif edge<.88:x=.88 if x>0 else -.88
        b=Vector((x,y,z+u(-.03,.026)))
        angle=u(0,tau)
        l=u(.04,.089)
        e=Vector((cos(angle),sin(angle),u(.05,.88)))*l
        w=Vector((-e.y,e.x,u(-.024,.025)))*u(.35,.72)
        g.face(max(1,min(5,int(3*z/h)+rng.choice((0,1,2)))),
               (b,b+.60*e-w,b+1.4*e-.68*w,b+2*e-UP*.023,b+e+w))
    mesh=g.mesh('gulou_veg_grove4_hedge_'+label,p)
    uv0(mesh)
    return mesh


def hedge_layer(scene,raw,ground):
    prototypes=[shrub(i) for i in range(3)]
    count=[0,0,0]
    rng=Random(205)
    existing=[o for o in scene.objects if o.name.startswith('gulou_veg_hedge_')]
    for i,o in enumerate(existing):
        x,y,_=o.location
        # Warm new growth and occasional red shoots behind the dark front edge.
        k=(1 if i%6!=1 else 2) if (x*.15805-y*.98743)<21 else 0
        o.data=prototypes[k]
        count[k]+=1
        o.scale.z=min(o.scale.z,1.12)*rng.uniform(.95,1.16)
        if k==0:continue
        f=Vector((-sin(o.rotation_euler.z),cos(o.rotation_euler.z),0))
        q=o.location-.72*f
        at,kind=ground(q.x,q.y)
        if kind not in ('lawn','green') or any(hypot(at.x-a,at.y-b)<.8 for a,b,*_ in raw['lamps']):continue
        ob=bpy.data.objects.new('gulou_veg_frontborder_%02d_04'%i,prototypes[0])
        scene.collection.objects.link(ob)
        ob.location=at
        ob.rotation_euler=o.rotation_euler
        ob.scale=(o.scale.x,.8,.62)
        count[0]+=1
    return dict(replaced=len(existing),by_type={k:n for (k,_),n in zip(HEDGES,count)})


def blades(ground):
    """Mixed cut lawn and longer grass, with root-pinned travelling gusts."""
    g=Parts()
    p={i:tone('grass_%d'%i,c,'sprig') for i,c in enumerate('415923 607633 84903f 97a34e b29d5a'.split())}
    rng=Random(2012); u=rng.uniform
    for gate in (True,False):
        for j in range(6800 if gate else 15500):
            sign=rng.choice((-1,1))
            x,y=frame((0 if gate else -1.54)+sign*((2 if gate else 1)+rng.random()**1.8*(6 if gate else 15)),
                      u(12,53) if gate else u(-71,-18),gate)
            at,kind=ground(x,y)
            if kind not in ('lawn','green'):continue
            h=u(.044,.143)*(.63 if kind=='lawn' else 1)
            tint=int(2.24+.69*sin(x*1.3)+.56*cos(y*.88))
            for n in range(4):
                a=u(0,tau)
                axis=Vector((cos(a)*h,sin(a)*h,u(.72,1.14)*h))
                side=Vector((-.005*sin(a),.005*cos(a),0))
                b=at+Vector((u(-.022,.022),u(-.022,.022),-.007))
                mid=b+axis*.38+UP*h*.19
                g.face(max(0,min(4,tint+rng.randrange(-1,2))),
                       (b-side,mid-side*.65,b+axis,mid+.65*side,b+side))
    ob=g.emit('gulou_veg_grove4_turf',p)
    mesh=ob.data
    uv0(mesh)
    # Two shape keys represent an approximately 4 m moving wind pattern.
    basis=ob.shape_key_add(name='Roots')
    xyz=np.empty((len(mesh.vertices),3),np.float32)
    basis.data.foreach_get('co',xyz.ravel())
    w=np.tile([0,.39,1,.39,0],len(g.f))
    for j in range(2):
        key=ob.shape_key_add(name='Breeze %d'%j,from_mix=False)
        key.slider_min=-1
        v=xyz.copy()
        shift=.021*w*np.sin(xyz[:,0]*1.47+xyz[:,1]*.83+j*tau/4)
        v[:,0]+=shift
        v[:,1]+=shift*.27
        key.data.foreach_set('co',v.ravel())
        for f in range(1,922,8):
            t=(f-1)/24
            key.value=(.67+.28*sin(t*1.84))*sin(t*2.64+j*tau/4)
            key.keyframe_insert(data_path='value',frame=f)
    return dict(blades=len(g.f),triangles=len(mesh.loop_triangles),gust_keys=2)


def litter(ground):
    """Small windrows with curled maple-like leaves and a scattering of ochre fans."""
    rng=Random(1937);u=rng.uniform
    g=Parts()
    p={i:tone('fallen_%d'%i,c,'sprig') for i,c in enumerate('796a35 8d5324 b07a2b d39630 7f3723 9f5831 d4b442'.split())}
    occupied=set()
    count=0
    for gate in (True,False):
        for j in range(1850 if gate else 2180):
            sign=rng.choice((-1,1))
            a,b=frame((0 if gate else -1.51)+sign*u(2.35 if gate else .52,12),
                      u(12,43) if gate else u(-63,-16),gate)
            for n in range(rng.randrange(2,6)):
                x=a+u(-.42,.42);y=b+u(-.58,.58)
                cell=(round(10*x),round(10*y))
                if cell in occupied:continue
                at,kind=ground(x,y)
                if kind not in ('green','lawn','walk','asphalt','rim'):continue
                if kind in ('walk','asphalt') and rng.random()>.31:continue
                at.z+=.006
                occupied.add(cell)
                angle=u(0,tau)
                r=u(.031,.087)
                palette=rng.randrange(7)
                ring=[]
                for j2,coef in enumerate((1,.44,.92,.52,.73,.29,.74,.47,.89,.42)):
                    angle2=angle+tau*j2/10
                    ring.append(at+r*Vector((coef*cos(angle2),.78*coef*sin(angle2),u(0,.21))))
                core=at+r*UP*.07
                for i in range(len(ring)):g.face(palette,(core,ring[i-1],ring[i]))
                count+=1
    ob=g.emit('gulou_veg_grove4_fallen',p)
    uv0(ob.data)
    return dict(leaves=count,triangles=len(ob.data.loop_triangles))


def apply(scene,raw):
    if scene.get('grove4'):raise ValueError('Fourth planting already present')
    scene['grove4']=True
    ground=floor(raw)
    crown_data={}
    for i,(label,_) in enumerate(CROWNS):
        old=bpy.data.meshes['gulou_veg_grove_%d_03'%i]
        instances=[o for o in scene.objects if o.type=='MESH' and not o.library and o.data==old]
        mesh,count=refine(old,i)
        for ob in instances:
            ob.data=mesh
            x,y,z=ob.location
            # Keep narrow silhouettes beside the camera ascent.
            if y < -290 or ob.name.startswith('gulou_veg_canopy'):continue
            ratio=1.+.084*sin(.4*x+1.1*y)
            ob.scale.x*=ratio
            ob.scale.y*=1.04+.096*cos(.25*x)
        crown_data[label]=dict(instances=len(instances),leaves=count,triangles=len(mesh.loop_triangles))
    # Broaden the outer avenue while keeping the centre of the tracking shot clear.
    avenue=[]
    for i,w,h in ((371,1.46,1.28),(849,1.51,1.22),(850,1.46,1.31),(851,1.62,1.36),
                  (852,1.46,1.39),(854,1.47,1.27),(855,1.38,1.20)):
        ob=scene.objects['gulou_veg_tree_%04d'%i]
        ob.scale.x*=w
        ob.scale.y*=w
        ob.scale.z*=h
        avenue.append(dict(tree=i,horizontal=w,vertical=h))
    for name,swatch,colours in [('lawn','7b843d',('324a1d','a29c53')),('green','626f32',('243e22','959743'))]:
        m=next(m for m in bpy.data.materials if not m.library and m.name=='gulou_mat_site_'+name+'_01')
        m.diffuse_color=colour(swatch)
        for n in m.node_tree.nodes:
            if n.type=='VALTORGB':
                for pair,t in zip(n.color_ramp.elements,(colours[0],swatch,colours[1])):pair.color=colour(t)
    result=dict(avenue=avenue,crowns=crown_data,hedges=hedge_layer(scene,raw,ground),
                turf=blades(ground),drifts=litter(ground))
    bpy.context.view_layer.update()
    print('Grove04',result,flush=True)
    return result
