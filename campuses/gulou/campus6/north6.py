"""North Building, dedicated 06 conservation layers. Local frame in metres.

A10711, VR57 and VR59. Ivy is an autumn interpretation. The openwork and
folded-metal ornament are proportion studies, not a conservation survey.
"""
from math import cos,sin,pi,tau,sqrt
from random import Random
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from kit import Batch,COLOURS
from shoots6 import Shoots
import crest6

COLOURS.update(old_slate='494a4e',ridge_lip='686868',ridge_body='3a4146',ridge_chip='7c7d77',
    enamel_star='cd1422',enamel_star_dim='ac1021',enamel_star_edge='e53238',star_clasp='721725',
    horn='e8e0c6',board='354842',cork='986948',silver='b6b4a7',oxblood='633020',
    ebony='30231f',batiste='e7dec3',lamp_shade='f2e6c8',tea='477574',jade_rim='4a5f51')
ROOF='gulou_bld_north_01_towerroof_'


def replace_seat(scene):
    """Seat existing roll above an openwork band, retain UVs and shared edges."""
    result={}
    for side in ('e','w'):
        for label in ('tile','ridge'):
            o=scene.objects[ROOF+side+'_'+label];m=o.data
            points=np.empty((len(m.vertices),3),'f')
            m.vertices.foreach_get('co',points.ravel())
            M=np.array(o.matrix_world)
            world=points@M[:3,:3].T+M[:3,3]
            x,y,z=world.T
            if label=='tile':
                # Compress only the old top roll, keeping its upper extent.
                roll=(abs(np.hypot(y+6.69,z-30.307)-.143)<.0001)&((abs(x)<.0002)|(abs(abs(x)-3.124)<.0005))
                ribs=(abs(abs(y+6.69)-.213)<.048)&(abs(z-30.21)<.00001)
                if (roll.sum(),ribs.sum())!=(20,240):raise ValueError('05 roll signature')
                z[roll]=30.447+(z[roll]-30.447)*.726
                z[ribs]=30.087
            else:
                wall=(abs(abs(y+6.69)-.209)<.00014)&(abs(z-30.2875)<.0001)
                edges=(abs(np.hypot(abs(y+6.69)-.226,z-30.222)-.045)<.0001)&(abs(x)>.03)
                if (wall.sum(),edges.sum())!=(4,24):raise ValueError('05 ridge signature')
                z[wall]=30.088
                z[edges]+=.045
            q=(world-M[:3,3])@np.linalg.inv(M[:3,:3]).T
            result[side+'_'+label]=int((abs(q-points)>.00001).any(axis=1).sum())
            m.vertices.foreach_set('co',np.ascontiguousarray(q,dtype='f').ravel())
            m.update()
    return result


def ribbon(g,x,y,z,w,d,h):
    # Four closed wedges around an actual through-hole.
    # Each pair of fragments meets the next on the same X/Z plane.
    for s in (-1,1):
        for t in (-1,1):
            a,b=s*.5*w,t*.5*h
            holes=[(0,b),(a,b),(a,0),(a*.767,0),(0,b*.811)]
            pts=[(x+u,y+dy,z+v) for dy in (-d/2,d/2) for u,v in holes]
            fs=[(0,1,2,3,4),(9,8,7,6,5)]+[(i,i+5,(i+1)%5+5,(i+1)%5) for i in range(5)]
            if s*t==1:fs=[tuple(reversed(f)) for f in fs]
            g.add('old_slate',pts,fs)
            # Small half-round bead visible from the north and south.
            for q in (-1,1):
                g.rod('ridge_lip',(x+a*.783,y+q*d*.5,z),(x,y+q*d*.5,z+b*.837),.0081,1.,5)


def enamel(scene,g,palette):
    o=scene.objects[ROOF+'s_red']
    m=o.data
    pos=[o.matrix_world@v.co for v in m.vertices]
    if len(pos)!=12 or len(m.polygons)!=20:raise ValueError('Crest topology')
    # Retain surveyed/apparent tips. Folded faces are stamped and enamelled.
    for tint in ['enamel_star','enamel_star_dim']:
        mat=palette[tint]
        bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=.286
        bs.inputs['Metallic'].default_value=.269
        bs.inputs['Coat Weight'].default_value=.326
        bs.inputs['Coat Roughness'].default_value=.184
        m.materials.append(mat)
    for i,p in enumerate(m.polygons):p.material_index=len(m.materials)-(1+i%2)
    for i in range(10):
        a=pos[i+2]
        b=pos[(i+1)%10+2]
        g.rod('star_clasp',a,b,.014,1.,7)
        if i%2==0:
            edge=pos[0].lerp(a,.975)
            g.rod('enamel_star_edge',pos[0],edge,.012,.41,6)
            g.ball('enamel_star_dim',*pos[0].lerp(a,.895),.016,.018,.016,7,4)
        else:g.rod('enamel_star_dim',pos[0],a,.006,.89,5)
    g.ball('enamel_star',*pos[0],.032,.027,.032,12,6)
    # Keep the earlier silhouette and a folded, dimensional back.
    if not np.allclose(np.array(pos[2]),[0.,-9.522,29.16],atol=.00001):raise ValueError('Top')


def high(scene,g,palette,shape='inset'):
    stats=dict(seat=replace_seat(scene))
    stats['curl']=crest6.revise(scene,shape)
    stats['trial']=shape
    enamel(scene,g,palette)
    for s in (-1,1):
        # 12 pierced tiles each side of the central finial. The main silhouette
        # is independently measured and kept separate from this infill.
        y=-6.69
        for j in range(12):
            x=s*(.367+(j+.5)*.1795)
            ribbon(g,x,y,30.16,.1795,.353,.161)
        g.box('ridge_lip',s*1.49,y,30.092,2.464,.467,.03)
        for q in (-1,1):
            # Carved retaining blocks at the ends of this strip.
            g.box('ridge_body',s*2.823,y+q*.235,30.26,.539,.064,.394)
            for j in (-1,1):
                g.box('ridge_chip',s*2.823+j*.248,y+q*.276,30.254,.021,.03,.348)
                g.box('ridge_lip',s*2.823,y+q*.276,30.26+j*.178,.492,.026,.023)
            for v in range(3):
                a=pi*.66667*v+.36
                pts=[]
                for j in range(14):
                    r=.071+.039*cos(j*tau/13)
                    theta=a+.74*sin(j*tau/13)
                    pts.append((s*(2.823+r*cos(theta)),y+q*.293,30.267+r*sin(theta)))
                for u,w in zip(pts,pts[1:]):g.rod('ridge_lip',u,w,.011,1,6)
            g.ball('ridge_chip',s*2.823,y+q*.292,30.267,.025,.017,.025,7,4)
        # Register on the actual roundels of study/roofs.py, leaving their
        # sculpted central relief legible. Thin worn bands at the exposed edge.
        for j in range(14):
            x=s*(.134+(2.976-.134)*j/13)
            z=30.048-3.146*abs(x)/3.065-.324
            y=-6.69-2.759-.429*abs(x)/3.065-.103-.062
            g.ring('ridge_chip',(x,y,z),.078,.0045,20,(0,1,0),4)
            for j0 in range(6):
                v=j0*tau/6
                g.ball('ridge_lip',x+.078*cos(v),y-.003,z+.078*sin(v),.007,.005,.007,5,3)
    for z,r,t in [(30.733,.222,.019),(30.839,.216,.011),(30.921,.239,.017),
                  (30.970,.284,.012),(31.019,.312,.019)]:
        g.ring('ridge_lip' if t>.015 else 'old_slate',(0,-6.69,z),r,t,32)
    return stats


def window_check(scene,trim):
    # Rays through openwork cones. Exclude the rear gable occluded by the finial.
    checks=[]
    for ob in scene.objects:
        if ob.type!='MESH' or not (ob.name.startswith(ROOF) or ob.name==trim):continue
        if max((ob.matrix_world@Vector(pt)).z for pt in ob.bound_box)<30.0:continue
        m=ob.data
        checks.append((ob.name,BVHTree.FromPolygons([ob.matrix_world@v.co for v in m.vertices],
                       [tuple(t.vertices) for t in m.loop_triangles],all_triangles=True)))
    faults=[]
    for s in (-1,1):
        for j in range(12):
            x=s*(.367+(j+.5)*.1795)
            hits=[]
            for ob,bvh in checks:
                z=bvh.ray_cast((x,-7.001,30.159),(0,1,0),.622)
                if z[0] is not None:hits.append(ob.removeprefix(ROOF))
            if hits:faults.append([s,j,hits])
    return {'clear':24-len(faults),'blocked':faults}


def creepers(w):
    from lamina6 import Close
    a=Shoots(1950)
    a.close=Close()
    rng=a.rng
    # Sweep under the rail and vary the length of silhouette, guided by VR59.
    for s in (-1,1):
        for j in range(22):
            x=s*(.12+j*.123+rng.uniform(-.093,.093))
            a.trailing((x,-12.142,22.154),rng.uniform(.584,2.06)+.79*abs(x)/2.93,
                       rng.uniform(.349,.57),s*rng.uniform(-.49,.31),rng.choice((1,0,0,4)),
                       .929,1.32,width=.0098)
        for j in range(16):
            x=s*rng.uniform(1.064,2.91)
            a.trailing((x,-11.702,24.538),rng.uniform(.47,2.732),rng.uniform(.194,.478),
                       s*rng.uniform(-.37,.42),rng.choice((1,0,2,0)),.952,1.25)
        for j in range(35):
            x=s*rng.uniform(.72,4.893)
            z=rng.uniform(13.4,22.64)
            a.trailing((x,-11.74,z),rng.uniform(1.32,5.34),rng.uniform(.224,.499),
                       s*rng.uniform(-.811,.76),rng.choice((1,1,0,0,2,0,3)),.892,1.217,
                       stop=lambda x,z:abs(x)>5.06 or abs(x)<2.775 and z<9.681)
        for j in range(32):
            x=s*rng.uniform(3.019,5.)
            z=rng.uniform(4.2,11.02)
            a.trailing((x,-11.706,z),rng.uniform(1.16,min(5.01,z-.6)),rng.uniform(.227,.469),
                       s*rng.uniform(-.551,.527),rng.choice((1,0,2,0,0,3)),.787,1.,True,
                       stop=lambda x,z:abs(x)<2.917 or abs(x)>5.091 or z<.662)
    w.add('north','shoots',a.g,'Tower')
    close=a.close.install(w)
    b=Shoots(1921)
    import walls
    r=b.rng
    for s in (-1,1):
        posts=[5.621,*[(x+y)/2 for x,y in zip(walls.BAYS,walls.BAYS[1:])],31.71]
        for i,u in enumerate(posts):
            for j in range(5 if i<5 else 3):
                x=s*(u+r.uniform(-.217,.217))
                z=r.uniform(5.511,10.086)
                b.trailing((x,-9.513,z),r.uniform(1.405,min(z-1.215,6.231)),r.uniform(.149,.337),
                           r.uniform(-.34,.324),r.choice((1,0,0,2,3,1)),.871,r.uniform(.95,1.23),
                           detail=i<4,stop=lambda x,z:min(abs(abs(x)-p) for p in walls.BAYS)<.498
                           and (1.767<z<4.415 or 6.19<z<8.731) or z<1.45)
    w.add('north','spurs',b.g,'Hall')
    return [dict(a.report(),close_subset=close),b.report()]


def layers(workshop):
    g=Batch()
    result=high(workshop.scene,g,workshop.p)
    workshop.add('north','high',g,'Tower')
    result['autumn']=creepers(workshop)
    result['seminar']=seminar(workshop)
    gallery(workshop)
    return result


def plan(dark=False):
    """Diagram engraved from the cross-wing dimensions. Wall unit faces -Y."""
    from dimensions import SPAN,DEPTH,TOWER,TOWER_PROJECTION
    g=Batch()
    for mat,w,d,h,y in [('oak',1.97,.078,.965,-.039),('brass',1.893,.024,.89,-.081),
                        ('birch',1.875,.013,.862,-.1),('blueprint' if dark else 'paper',1.811,.007,.804,-.109)]:
        g.box(mat,0,y,0,w,d,h)
    k='paper' if dark else 'board'
    def line(a,b,t=.004,colour=k):
        def point(p):return (.025*p[0],-.114,.025*(p[1]+.719))
        g.rod(colour,point(a),point(b),t,1.,4)
    half=SPAN*.5
    y=DEPTH*.5
    q=TOWER*.5
    front=-y-TOWER_PROJECTION
    for s in (-1.,1.):
        for a,b in [((0,y),(s*half,y)),((s*half,y),(s*half,-y)),((s*half,-y),(s*q,-y)),
                    ((s*q,-y),(s*q,front)),((s*q,front),(0,front)),((s*q,-y),(s*q,-2.37)),
                    ((s*26.55,1.53),(s*26.55,2.96)),((s*26.55,2.96),(s*half,2.96)),
                    ((s*28.79,-2.96),(s*half,-2.96)),((s*28.79,-2.96),(s*28.79,-1.348))]:
            line(a,b,.006)
        for v,cuts,edge in [(1.53,[5.62,14.82,24.575],y),(-2.37,[9.82,14.875,19.34,24.575],-y)]:
            line((s*(1.047 if v>0 else 2.22),v),(s*24.575,v),.004)
            for x in cuts:line((s*x,v),(s*x,edge))
        for j in range(15):
            x=s*(26.55+.28*j)
            line((x,1.32),(x,2.94),.0021)
        for j in range(6):
            x=s*(30.47-.28*j)
            line((x,-2.94),(x,-1.32),.0021)
        for j in range(17):
            v=-4.188-j*.286
            line((s*2.58,v),(s*4.27,v),.002)
        line((s*2.58,-4.188),(s*2.58,-8.764))
        line((s*4.27,-4.188),(s*4.27,-8.764))
        for j in range(4):line((s*(1.47+.286*j),-4.188),(s*(1.47+.286*j),-2.43),.002)
    for j in range(7):
        v=-14.59+.265*j
        line((-2.895,v),(2.895,v),.002)
    for j in range(5):
        g.box(k,.37+.103*j,-.115,-.332,.091,.002,.006 if j%2 else .012)
    for i in (-1,1):
        for j in (-1,1):g.ball('brass',i*.952,-.078,.449*j,.008,.007,.008,6,4)
    return g


def seminar(w):
    import joinery6 as j
    g=Batch()
    r=Random(1919)
    F=1.065
    # Outer aisles kept open between shelves and desks. Maintain the prospect
    # through the two doors, first landing and rear glazing.
    for s in (-1,1):
        for idx,y in enumerate([4.156,5.332,6.515]):
            g.append(j.shelving(139+17*s+idx,1.087,5,1,.786),s*5.235,y,F,-s*pi/2)
        g.append(j.aspidistra(222+31*s,.808),s*4.989,8.296,F)
        for i in range(4):
            x,y = s*2.548,3.23+i*1.439
            z=F+.8065
            g.append(j.folio(i+s,i!=2,r.choice(j.COVERS)),x,y,z,pi+r.uniform(-.138,.116))
            if i%2 or s>0:g.append(j.mug(r.choice(('porcelain','linen','tea'))),x+s*.327,y-.122,z,pi*.951)
            if i==0 or (i==2 and s<0):g.append(j.tasklight(),x-s*1.239,y-.143,z,pi+.28*s)
            if i==0 or s<0 and i>1:
                for q in range(2+i%2):
                    g.append(j.folio(i+q,False,r.choice(j.COVERS)),x+s*1.236,y+.035,z+.029*q,
                             pi+r.uniform(-.251,.127))
            for t in (-1,1):
                for v in (-.24,.24,.435,.662):
                    g.box('brass',x+t*1.304,y+v,F+.174,.086,.086,.024)
            # Thin metal rails along the seat and top.
            g.box('brass',x,y+.707,F+.853,2.889,.011,.008)
            g.box('walnut',x,y-.322,F+.761,3.043,.009,.039)
    g.append(j.clock(.244),-5.424,5.27,F+2.753,pi/2)
    g.append(plan(True),3.476,1.653,F+1.873,pi)
    g.append(plan(False),-3.476,1.653,F+1.873,pi)
    # Low louvred venetian heads covering only the upper lights.
    for i in range(-2,3):
        x=i*2.36
        g.rod('walnut',(x-.741,8.85,4.155),(x+.741,8.85,4.155),.024,1,10)
        n=6+(i+3)*7%9
        for m in range(n):
            z=4.118-.037*m
            h,k=.009,.027
            g.add('batiste',[(x+s*.684,8.841+t*k,z+t*h) for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))],
                  [(0,1,2,3)])
        for s in (-1,1):
            g.rod('brass',(x+s*.546,8.831,4.18),(x+s*.546,8.831,z-.007),.005,1,5)
            g.rod('walnut',(x+s*.667,8.851,4.154),(x+s*.667,9.01,4.154),.017,1.,6)
        g.box('chestnut',x,8.841,z-.014,1.371,.032,.014)
    w.add('north','seminar',g,'North | Interior')
    return dict(cases=6,desks=8,blinds=5)


def gallery(w):
    import joinery6 as j
    g=Batch()
    for z in (1.065,4.565):
        for s in (-1,1):
            for k,x in enumerate([3.536,11.58,20.07]):
                if z>3 and k==0:continue
                g.append(plan(k%2==0),s*x,1.433,z+1.838)
            for x in [4.102,10.735,20.597]:
                g.append(plan(x>9),s*x,-2.279,z+1.832,pi)
            g.append(j.clock(.217),s*24.659,2.346,z+2.718,s*pi/2)
            # A pair of independent framed pinboards in the west and east arms.
            for x in [9.023,22.72]:
                g.box('oak',s*x,1.387,z+1.842,1.03,.084,1.167)
                g.box('cork',s*x,1.344,z+1.842,.943,.016,1.074)
                for i in range(3):
                    for v in (-1,1):
                        f=x+.297*(i-1)
                        t=z+1.836+v*.219+.034*sin(i+v)
                        g.box(('linen','paper','horn')[i],s*f,1.326,t,.233,.012,.357)
                        for q in range(8):
                            g.box('leaflet',s*f,1.319,t+.101-.026*q,.139+.042*sin(q*7+f),.002,.006)
                        g.ball('signal',s*f,1.312,t+.152,.013,.009,.013,8,4)
                for a in (-1,1):
                    for b in (-1,1):
                        g.ball('brass',s*x+a*.491,1.344,z+1.842+b*.561,.009,.006,.009,6,4)
    w.add('north','gallery',g,'North | Interior')
