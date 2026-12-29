"""A lower, drooping crown layer either side of the grass court.

Local Z measures from the root. Grain, scale, opening in the canopy and autumn
colour are observations interpreted at distances of 4–85 m. Three different
habits, all with actual tapered branches and folded sprays of foliage.
"""
from random import Random
from math import pi,tau,cos,sin,sqrt
import numpy as np
import bpy
from mathutils import Vector
from kit import COLOURS,Batch,Palette,mesh_check
from platanus import Z,stem,branch

COLOURS.update(court_iron='344241',court_edge='70604a',court_pedestal='aba08c',
               court_opal='e8e8d8',court_cap='343829')
RANGES={'round':'172e22 243c26 33512b 3c5b2c 506e32 5e7834 918535 72542b',
        'lace':'142d1c 253a1c 284119 355221 475d1c 5e7924 869129 989b29',
        'spire':'17341d 233e13 365312 556e17 6a7e1d 80951b 9d9a16 b5a425'}
for style,palette in RANGES.items():
    for j,c in enumerate(palette.split()):COLOURS[f'leaf_{style}{j}']=c


def lamp(group,paint):
    """Square plinth, fluted post, raised centre and two lower milk-glass heads."""
    g=Batch()
    g.box('court_pedestal',0,0,.16,.393,.395,.49)
    g.box('weather',0,0,.414,.421,.424,.055)
    g.frustum('court_pedestal',0,0,.437,.352,.352,.672,.232,.232)
    g.rod('court_iron',(0,0,.638),(0,0,3.815),.077,.69,16)
    for i in range(8):
        v=stem(i*pi*.25,.069,.749)
        g.rod('court_iron',v,stem(i*pi*.25,.052,3.203),.012,.7,5)
    for z,r in [(.66,.131),(.773,.095),(1.023,.095),(2.69,.069),(3.26,.086),(3.744,.089)]:
        g.ring('court_edge',(0,0,z),r,.014,16)
    for side in (-1,1):
        p=Vector((0,0,3.206))
        for i in range(1,14):
            t=i/13
            q=Vector((side*.341*sin(.5*pi*t),0,3.198+.307*(1.-cos(t*pi*.5))))
            g.rod('court_iron',p,q,.023,1.,7)
            p=q
        g.ring('court_iron',(side*.159,0,3.424),.083,.009,21,(0,1,0))
    for side in (-1,0,1):
        x=.341*side
        h=3.463 if side else 3.774
        g.rod('court_iron',(x,0,h),(x,0,h+.108),.051,1.73,12)
        g.ring('court_edge',(x,0,h+.097),.09,.009,12)
        g.ball('court_opal',x,0,h+.323,.117,.117,.281,16,12)
        g.rod('court_cap',(x,0,h+.589),(x,0,h+.636),.043,.36,11)
    return g.build('gulou_court_milk_06',paint,group)


def shoot(g,kind,p,end,rng,shade):
    u=rng.uniform
    a=u(0,tau)
    twig='plane_bark_twig'
    mid=p.lerp(end,.41)+Z*u(.018,.173)
    g.rod(twig,p,mid,.0107,.72,4)
    g.rod(twig,mid,end,.0075,.33,4)
    fine=kind!='round'
    for i in range(19 if fine else 14):
        t=u(.065,1.)
        base=p.lerp(mid,t/.41) if t<.41 else mid.lerp(end,(t-.41)/.59)
        phi=a+i*2.399963+u(-.124,.124)
        s=rng.choice([-2,-1,0,0,0,1,1,2])
        col='leaf_'+kind+str(max(0,min(7,shade+s)))
        # Forked, descending fans have a lighter underside and sparse tips.
        # A broadleaf cluster has a visibly curved upper edge.
        size=u(.168,.384) if fine else u(.114,.208)
        down=u(-1.21,-.52) if fine else u(-.83,.72)
        vein=stem(phi,size*(.571 if fine else 1.),size*down)
        wing=stem(phi+pi*.5,size*u(.143,.271) if fine else size*u(.438,.644),size*u(-.173,.157))
        p0=base+stem(phi,u(.018,.101),u(-.084,.097))
        bend=Z*(size*(.11 if fine else .173))
        pt=[p0,p0+vein*.49-wing*.85+bend,p0+vein*.41+Z*(size*.047),
            p0+vein*.49+wing+bend,p0+vein]
        g.add(col,[tuple(q) for q in pt],[(0,1,2),(0,2,3),(1,4,2),(2,4,3)])


def habit(style,seed):
    """The central fan, its hanging spurs, and a shaded interior branch rack."""
    g=Batch()
    rng=Random(seed)
    u=rng.uniform
    tilt=u(0,tau)
    prog=[-.23,.26,1.2,2.14,3.45,4.93,6.33,7.79,9.05,10.23,10.89]
    spine=[stem(tilt,.38*(z/11.)**2+.008*sin(z*5),z)+
                  stem(tilt+1.76,.113*sin(z*.73)*max(0,z/11.),0) for z in prog]
    branch(g,spine,(.403,.331,.251,.225,.205,.172,.138,.099,.06,.033,.009),rng,3)
    for i in range(10):
        a=i*tau/10+u(-.03,.06)
        branch(g,[stem(a,.099,.79),stem(a,.28,.12),stem(a,u(.643,1.295),-.093)],
               (.138,.151,.028),rng,1)
    fine=style!='round'
    count={'round':47,'lace':52,'spire':57}[style]
    for i in range(count):
        q=(i+.41)/count
        a=i*2.399963+tilt+u(-.325,.325)
        # On either side of a public walk the lowest main crotch must be
        # high enough for hanging shoots to clear the pedestrian envelope.
        # Raise their attachment and taper the lowest fans, preserving tips.
        root=4.53+q*6.33 if fine else 1.91+q*8.95
        level=np.interp(root,prog,np.arange(len(prog)))
        ix=min(len(spine)-2,int(level))
        p=spine[ix].lerp(spine[ix+1],level-ix)
        # The narrower tree is full at the bottom, its upper spurs point up.
        taper=(1.-q**2.72)**.627 if style=='spire' else sin((.135+.85*q)*pi)**.53
        broad=1.01 if style=='round' else .83
        w=max(.269,3.51*u(.761,1.023)*taper*broad)
        if fine:w*=1.-.267*max(0.,1.-q/.37)**1.28
        rise=u(.712,1.87) if not fine else u(.33,1.18)
        if i<6:rise*=.67
        elbow=p+stem(a+u(-.418,.418),w*.397,rise*.594)
        top=p+stem(a,w*.82,rise+u(-.176,.164))
        tip=p+stem(a+u(-.156,.156),w,rise+u(-.328,.237))
        branch(g,[p,elbow,top,tip],(.079*(1-.57*q),.042*(1-.44*q),.026,.007),rng,1)
        for j in range(7):
            theta=a+(j-3)*.471+u(-.174,.174)
            s=elbow.lerp(tip,u(.18,1.))
            e=s+stem(theta,u(.639,1.11),u(-.276,.945))
            h=s.lerp(e,.56)+Z*u(.03,.426)
            branch(g,[s,h,e],(.024,.015,.0061),rng,0)
            shade=rng.choice([2,2,3,3,4])
            if style=='spire':shade+=1
            if q>.71 and rng.random()<.37:shade+=1
            for k in range(7):
                direction=theta+2.4*k+u(-.247,.224)
                at=h.lerp(e,u(.05,1.05))
                dx=u(.204,.659)
                lift=u(-1.36,-.073) if fine else u(-.527,.646)
                if fine:lift*=min(1.,.639+q*1.77)
                end=at+stem(direction,dx,lift)
                shoot(g,style,at,end,rng,shade)
    return g


def species(owner,style,paint):
    i=list(RANGES).index(style)
    g=habit(style,3796+61*i)
    name='gulou_veg_court6_tree_'+style
    ob=g.build(name,paint,owner)
    pos=np.empty(len(ob.data.vertices)*3,'f')
    ob.data.vertices.foreach_get('co',pos)
    pos=pos.reshape(-1,3)
    # Anchor at the root. Horizontal diameter uses a 99-percentile envelope,
    # to avoid one projecting twig causing the crown to shrink.
    crown=pos[pos[:,2]>1.45]
    diameter=2*np.percentile(np.linalg.norm(crown[:,:2],axis=1),99.)
    return ob,float(diameter),float(max(pos[:,2]))


def stand(sc,beds):
    paint=Palette('gulou_court06')
    layer=bpy.data.collections.new('G06 | North Garden')
    sc.collection.children.link(layer)
    templates={}
    stats={}
    for key in RANGES:
        sub=bpy.data.collections.new('G06_court006_'+key)
        tree,d,h=species(sub,key,paint)
        templates[key]=(sub,d,h)
        stats[key]=dict(triangles=mesh_check(tree.data),width=d,height=h)
    fixture=bpy.data.collections.new('G06_court006_lantern')
    stats['lamp']=dict(triangles=mesh_check(lamp(fixture,paint).data))
    for j,loc in enumerate(beds['centreline_lamps']):
        obj=bpy.data.objects.new(f'gulou_court_light_{j}_06',None)
        layer.objects.link(obj)
        obj.instance_type='COLLECTION'
        obj.instance_collection=fixture
        obj.location=loc
        obj.rotation_euler.z=.15872
        obj.empty_display_size=.17
    for j,t in enumerate(beds['trees']):
        src,d,h=templates[t['form']]
        obj=bpy.data.objects.new(f'gulou_court_tree_{j:02}_06',None)
        layer.objects.link(obj)
        obj.instance_type='COLLECTION'
        obj.instance_collection=src
        obj.location=t['xyz']
        obj.rotation_euler.z=t['turn']
        obj.empty_display_size=.17
        obj.scale=(t['width']/d,t['width']/d,t['height']/h)
        obj['band']=t['band']
        obj['confidence']='VR59 coverage and height, inferred species and root position.'
    return stats
