"""Sparse grass, dormant tips and individually curled litter below North.

This strip is over the retained forecourt lawn only, 6 mm below the
North Building datum. Its extent is checked against the actual triangles
before shipping. The species, season and placement are inferred.
"""
from math import pi,sin,cos
from mathutils import Vector
import random
import hashlib
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from inscribe6 import fast_mesh,lattice
from bindery6 import linear
from fossil6 import Paint
from courses6 import DEP,HALF,BAY

BANK='VI | North · 沿墙草丛'
LAWN=-.006
VERGE='VI | North · Grass and loam'
BLADE='VI_blade'
HUE='VI_pigment'


def grass():
    p=Paint('Under the ivy','6d7637')
    height=p.attr(BLADE)
    green=p.field(8.4,2.7,.51,'Heather')
    season=p.field(1.26,2.9,.625,'Dry patches')
    seed=p.math('ADD',p.math('MULTIPLY',p.attr(HUE),.52),
                p.math('ADD',p.math('MULTIPLY',season,.36),p.math('MULTIPLY',green,.12)))
    warm=p.ramp(seed,[(.114,'263616'),(.344,'455a20'),(.618,'747737'),(.751,'908347'),
                      (.928,'c4a965')],'Chlorophyll and straw')
    rise=p.levels(height,.035,.81)
    col=p.mix(linear('201e0b'),warm,rise,'Dark base')
    tip=p.math('MULTIPLY',p.levels(height,.68,1.),p.levels(green,.23,.75))
    col=p.mix(col,linear('cabc76'),p.math('MULTIPLY',tip,.434),'Dry tips')
    ridges=p.field(392.,2.1,.64,'Surface grooves')
    normal=p.relief(ridges,.000106,.27,'Cell texture')
    return p.complete(col,.578,normal,.284,.034)


def ochre():
    p=Paint('Gold on grass','996d23')
    mid=p.levels(p.attr(BLADE),.52,.965)
    mark=p.math('MULTIPLY',p.attr(HUE),.64)
    fade=p.field(31.78,4.13,.69,'Faded spots')
    rot=p.field(260.,2.27,.681,'Vein porosity')
    sep=p.math('ADD',mark,p.math('MULTIPLY',fade,.36))
    tone=p.ramp(sep,[(.07,'45351c'),(.276,'87512a'),(.562,'af5822'),
                     (.828,'d29632'),(.95,'dcb859')],'Leaf fall')
    col=p.mix(tone,linear('3f2d1a'),p.levels(fade,.536,.748),'Damp ends')
    col=p.mix(col,linear('e7c170'),p.math('MULTIPLY',mid,.447),'Old veins')
    grit=p.relief(rot,.000623,.356,'Wrinkles')
    return p.complete(col,.613,grit,.146,.022)


def mesh(key,pts,faces,mat,level,decal):
    m=fast_mesh(key,pts,faces)
    for name,values in [(BLADE,level),(HUE,decal)]:
        a=m.attributes.new(name,'FLOAT','POINT')
        a.data.foreach_set('value',np.asarray(values,dtype='f').ravel())
    m.materials.append(mat)
    m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),dtype=bool))
    m.update()
    return m


def tuft(j,mat):
    """Multiple tufts per prototype. A bent centre ridge catches the light."""
    rng=np.random.default_rng(16013+j*401)
    low=j<7
    trim=j>=12
    clumps=294 if trim else 15 if low else 6
    blades=1 if trim else 14 if low else 11
    q=clumps*blades
    centre=rng.uniform([-.247,-.122],[.247,.122],size=(clumps,2))
    root=np.repeat(centre,blades,axis=0)+.017*rng.normal(size=(q,2))
    t=np.array([0.,.365,.705,1.])[None,:,None]
    s=np.array([-1.,0.,1.])[None,None,:]
    n=lambda:rng.uniform(size=(q,1,1))
    az=2.*pi*n()
    angle=az+1.6*(n()-.5)*t
    width=(.00072+.0029*n())*(1.-.928*t*t)
    h=(.074+.063*n() if low else .052+.044*n())*(.69+.27*n())
    h*=.924+.123*sin(j)
    reach=(.027+.06*n())*t**1.58
    if trim:
        reach*=.532
        h*=.716
        width*=.942
    splay=.46+.24*n()
    draw=.173+.391*n()
    x=root[:,0,None,None]+np.cos(az)*reach-s*width*np.sin(angle)
    y=root[:,1,None,None]+np.sin(az)*reach+s*width*np.cos(angle)
    z=-.008+h*(t-draw*t**2.7)+np.abs(s)*width*splay
    xyz=np.stack([x,y,z],axis=-1)
    faces=lattice(3,4)[None,:,:]+np.arange(q)[:,None,None]*12
    vi=np.broadcast_to(t,(q,4,3))
    hue=np.broadcast_to(n(),vi.shape)
    m=mesh('Bent grass %02d'%j,xyz,faces,mat,vi,hue)
    m['leaves']=q
    return m


def plane_leaf(j,mat):
    rng=random.Random(157+j*308)
    rr=np.linspace(.002,1.,9)[:,None]
    t=np.linspace(-2.61,2.61,75)[None,:]
    phi=np.abs(t)
    length=np.interp(phi,[0,.23,.55,.81,1.02,1.22,1.49,1.777,2.25,2.61],
                     [1.,.774,.46,.882,.713,.402,.516,.679,.274,.043])
    length*=1.+.036*np.sin(36.*t+j*.211)*np.cos(23.2*t)
    r=.157*rng.uniform(.66,1.06)*length*rr
    x=r*np.sin(t)*(.91+.042*np.cos(t*7.12+j))
    y=r*np.cos(t)
    crease=np.max(np.exp(-((t[:,:,None]-np.array([-1.763,-.811,0.,.811,1.763]))/.044)**2),axis=2)
    veins=rr*(.2+crease)*.78
    z=.0039*np.sin(3.*t+j)*rr+.0017*np.sin(23.5*rr-1.82*t+j)*rr
    z+=x*x*rng.uniform(.61,1.647)+y*y*rng.uniform(.17,.82)+.0037*veins
    z+=.014*np.cos(t*2.42+j)*rr**3
    z-=z.min()
    z-=.00055
    xyz=np.stack([x,y,z],axis=-1)
    m=mesh('Plane leaf %02d'%j,xyz,lattice(75,9),mat,veins,np.full_like(veins,rng.random()))
    m['leaves']=1
    return m


def floor(terrain):
    ground=terrain.data
    pts=[terrain.matrix_world@v.co for v in ground.vertices]
    if any(len(p.vertices)!=3 for p in ground.polygons):raise ValueError('TIN')
    return BVHTree.FromPolygons(pts,[p.vertices[:] for p in ground.polygons],all_triangles=True)


def build(owner,tf,site):
    meadow=bpy.data.collections.new(BANK)
    owner.children.link(meadow)
    anchor=bpy.data.objects.new('VI | Grass · datum',None)
    anchor.matrix_world=tf
    anchor.empty_display_size=.096
    meadow.objects.link(anchor)
    leaves=ochre()
    blades=grass()
    grasses=[tuft(j,blades) for j in range(12)]
    short=[tuft(j,blades) for j in range(12,18)]
    litter=[plane_leaf(j,leaves) for j in range(11)]
    rng=random.Random(105109)
    def place(m,x,y,angle,scale,vertical,z=LAWN):
        ob=bpy.data.objects.new('VI | Lawn · %04d'%len(meadow.objects),m)
        ob.parent=anchor
        ob.rotation_euler[2]=angle
        ob.location=(x,y,z)
        ob.scale=(scale,scale,vertical)
        meadow.objects.link(ob)
    for a,b in [(-HALF+.464,-BAY-.51),(BAY+.51,HALF-.464)]:
        for row in range(5):
            x=a
            while x<b:
                near=x<-18.5 and row<4
                lush=near or row==0 or (row==1 and rng.random()<.6)
                if row<2 or (near and rng.random()>.142) or rng.random()<.413:
                    proto=rng.choice(grasses[:7] if lush else grasses[7:])
                    size=rng.uniform(.883,1.213)
                    y=-DEP-(.481+.266*row+rng.uniform(-.065,.059))
                    tall=1.+.238*cos(x*2.608)+.196*sin(x*1.579)
                    if row==0:tall*=1.48
                    if row>1:tall*=.736
                    place(proto,x,y,rng.choice((0.,pi))+rng.uniform(-.22,.22),size,tall)
                x+=rng.uniform(.331,.499)
        # Keep discrete fallen leaves separated, including the widest
        # elevated tips. Only the low point sinks into the soil.
        prior=[]
        for j in range(76 if a<0 else 43):
            x=rng.uniform(a,b)
            y=-DEP-rng.uniform(.441,1.765)
            if min((math_dist(x,y,u,v) for u,v in prior),default=1.)<.295:continue
            prior.append((x,y))
            size=rng.uniform(.612,1.055)
            place(rng.choice(litter),x,y,rng.uniform(-pi,pi),size,rng.uniform(.928,1.702))
    # A second low layer at the camera end of the wall fills the
    # gaps between tall tufts. Thin progressively into the lawn.
    for line in range(6):
        x=-HALF+.479
        while x<-16.4:
            if x<-24.1 or rng.random()<(-16.4-x)/7.7:
                place(rng.choice(short),x,-DEP-.462-line*.242+rng.uniform(-.03,.03),
                      rng.choice((0.,pi))+rng.uniform(-.149,.149),rng.uniform(.878,1.126),rng.uniform(.823,1.268))
            x+=rng.uniform(.379,.484)
    # The narrow west return is sloped. Place it on the terrain, not
    # the southern datum or the neighbouring pavement.
    tree=floor(site)
    for y in np.arange(-DEP+.223,-2.11,.186):
        x=-HALF-.357
        hit=tree.ray_cast(tf@Vector((x,y,.48)),(0.,0.,-1.),.75)[0]
        place(rng.choice(short),x,y,pi*.5,rng.uniform(.346,.421),rng.uniform(.86,1.56),hit.z-.0016)
        place(rng.choice(grasses),x,y,pi*1.5,rng.uniform(.328,.415),rng.uniform(.593,1.055),hit.z-.0016)
    bpy.context.view_layer.update()
    return meadow


def math_dist(x,y,u,v):
    return ((x-u)**2+(y-v)**2)**.5


def inspect(c,matrix,terrain):
    anchor,=[ob for ob in c.objects if not ob.parent]
    if not np.allclose(anchor.matrix_world,matrix,atol=2.e-6,rtol=0):raise ValueError('Grass drift')
    digest=hashlib.sha256()
    templates={}
    # Use the original triangle vertices and inspect contacts at the
    # bottom of every blade, plus the lowest point on each fallen leaf.
    ground=terrain.data
    tree=floor(terrain)
    roots=[]
    fallen=0
    blades=0
    for ob in sorted(c.objects,key=lambda x:x.name):
        if ob==anchor:continue
        m=ob.data
        digest.update((ob.name+' | '+m.name).encode())
        digest.update(np.asarray(ob.matrix_world,dtype='<f4').round(5).tobytes())
        if m not in templates:
            p=np.empty(len(m.vertices)*3,'f')
            f=np.empty(len(m.loops),'i')
            m.vertices.foreach_get('co',p)
            m.loops.foreach_get('vertex_index',f)
            digest.update(p);digest.update(f)
            p=p.reshape((-1,3))
            h=np.empty(len(m.vertices),'f')
            for tag in [BLADE,HUE]:
                m.attributes[tag].data.foreach_get('value',h)
                digest.update(h)
            templates[m]=p[np.argmin(p[:,2]),None,:] if m['leaves']==1 else p[1::12]
        if len(templates[m])!=m['leaves']:raise ValueError('Lost roots')
        if m['leaves']==1:fallen+=1
        else:blades+=m['leaves']
        mat=np.array(ob.matrix_world)
        roots.append(templates[m]@mat[:3,:3].T+mat[:3,3])
    roots=np.vstack(roots)
    axis=Vector((0.,0.,-1.))
    metrics=[]
    for x,y,z in roots:
        p,n,k,gap=tree.ray_cast((float(x),float(y),.4),axis,.6)
        if p is None or z>=p.z or n.z<.98 or p.z-z>.022:
            raise ValueError(('Check tuft',x,y,z,p))
        if not ground.materials[ground.polygons[k].material_index].name.endswith('_green_01'):
            raise ValueError('Not lawn')
        metrics.append(p.z-z)
    return dict(instances=len(c.objects)-1,library=len(templates),roots=len(roots),blades=blades,litter=fallen,
        unique_triangles=sum(len(m.polygons)*2 for m in templates),
        triangles=sum(len(ob.data.polygons)*2 for ob in c.objects if ob.data),sha256=digest.hexdigest(),
        embedded_mm=np.round(np.array([min(metrics),max(metrics)])*1000.,4).tolist())

def verge(site,tf):
    """Modify only the local copy of the lawn slot. Preserve the original
    shader exactly at and beyond 4 m from the rectangular footprint."""
    copied=site.copy()
    slot,=[s for s in copied.material_slots if s.material.name=='gulou_mat_site_green_01']
    p=Paint.__new__(Paint)
    p.m=m=slot.material.copy()
    m.name=VERGE
    slot.link='OBJECT'
    slot.material=m
    p.t=m.node_tree
    out,=[n for n in p.t.nodes if n.type=='OUTPUT_MATERIAL']
    dest=out.inputs['Surface']
    old=dest.links[0].from_socket
    p.pos=p.node('NewGeometry','World position').outputs['Position']
    op,v=p.math,p.vec
    origin=tf.translation
    xy=v('SUBTRACT',p.pos,origin)
    def distance(i,offset):
        proj=v('DOT_PRODUCT',xy,tf.to_3x3().col[i])
        node=p.node('Math','Distance from centre')
        node.operation='ABSOLUTE'
        p.plug(proj,node.inputs[0])
        return op('SUBTRACT',node.outputs[0],offset)
    extent=op('MAXIMUM',distance(0,HALF),distance(1,DEP))
    shade=op('SUBTRACT',1.,p.levels(extent,1.4,4.))
    mole=p.field(2.13,4.57,.641,'Bare soil')
    void=p.field(18.5,3.8,.712,'Clipped turf',distort=.496)
    stems=p.field(139.,3.,.668,'Pale stem ends')
    grains=p.field(326.,2.,.576,'Granules')
    brown=p.ramp(stems,[(.16,'271c0a'),(.378,'493423'),(.61,'625034'),(.836,'8a7153')],'Soil strata')
    green=p.ramp(stems,[(.131,'242b12'),(.42,'414620'),(.638,'676b31'),(.846,'968641')],'Fine blades')
    cloud=op('ADD',op('MULTIPLY',mole,.625),op('MULTIPLY',void,.375))
    patch=op('ADD',cloud,op('MULTIPLY',p.levels(extent,.279,1.68),.109))
    cover=p.levels(patch,.384,.633)
    color=p.mix(brown,green,cover,'Ground cover')
    color=v('SCALE',color,op('ADD',.412,op('MULTIPLY',grains,1.052)))
    damp=p.levels(op('ADD',extent,op('MULTIPLY',mole,.291)),.285,.808)
    color=p.mix(v('MULTIPLY',color,(.31,.276,.209)),color,damp,'Under the eaves')
    base=p.relief(void,.029,.592,'Roots and debris')
    rough=p.relief(stems,.014,.783,'Short blades',base)
    normal=p.relief(grains,.0041,.435,'Grains',rough)
    soil=p.node('BsdfPrincipled','Loam')
    p.plug(color,soil.inputs['Base Color'])
    p.plug(.844,soil.inputs['Roughness'])
    p.plug(normal,soil.inputs['Normal'])
    blend=p.node('MixShader','Local transition')
    for i,q in enumerate((shade,old,soil.outputs[0])):p.plug(q,blend.inputs[i])
    p.plug(blend.outputs[0],dest)
    p.layout()
    return copied
