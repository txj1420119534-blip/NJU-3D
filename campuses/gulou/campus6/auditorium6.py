"""Gulou auditorium. Architect's plan, A10691, VR24 and the 2024 ceremony.

Front on +X, nave floor Z=0. Side-wall grilles, return rails and lecture
lighting are interpretations. The ceremonial head cloth is an optional layer.
"""
from math import tau,pi,cos,sin,sqrt
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from kit import Batch,Edge,letters,COLOURS
import joinery6 as j

COLOURS.update(cranberry='98223b',maroon_fold='751d31',red_braid='b33849',woven='e8d6bb',
               slot='282628',louvre='7b7976',stone_insert='d9cebb',scoured='cac4b7',
               pit='1d1d20',iron_dark='2b2827',flat_black='211f1e',iron_lamp='3b3c41',
               stage_lens='8f9699',stage_cell='b4ae99',red_beam='8e2926',door_oxide='883127',
               red_bead='a23f35',pew_blue='466886',pew_edge='688399',cerulean='334a5e')

OPTION='10 Hall | 2024 ceremony (optional)'


def rehang(sc):
    """05 fascia fittings were floating in front of the projection screen.

    Match each of the 33 original sets to the actual rear gallery panels
    (auditorium.gallery, x=6.79, z=3.787, pitch .83). A half turn keeps
    normals outward. Neither the object nor a single face is discarded.
    """
    o=sc.objects['gulou_bld_hall_patina_05']
    if not np.allclose(o.matrix_world,np.eye(4),atol=.00001):raise ValueError('Expected hall local space')
    m=o.data
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    ids=np.flatnonzero(p[:,0]<-10)
    if len(ids)!=2112:raise ValueError(('Fascia vertex signature',len(ids)))
    parts=p[ids].reshape(33,64,3)
    for j0,q in enumerate(parts):
        old=(j0-16)*.409
        if abs(q[:,1].mean()-old)>.0001 or abs(q[:16,0].mean()+10.194)>.0001:
            raise ValueError('05 rail order')
        v=j0-16
        y=0. if v==0 else -np.sign(v)*(.83*((abs(v)+1)//2)+(.163 if v%2==0 else -.163))
        q[:,1]=y-(q[:,1]-old)
        q[:,2]-=.678
        q[:16,0]=-q[:16,0]-3.438
        q[16:,0]=6.774-(q[16:,0]+10.20)*1.349
    p[ids]=parts.reshape(-1,3)
    m.vertices.foreach_set('co',p.ravel())
    m.update()
    return dict(sets=33,vertices=len(ids),span_x=[float(parts[:,:,0].min()),float(parts[:,:,0].max())])


def screen(sc):
    """Sample the physical surface of the screen from the stalls camera."""
    dg=bpy.context.evaluated_depsgraph_get()
    eye=sc.objects['stalls'].matrix_world.translation
    hit=0
    bad=[]
    for y in np.linspace(-2.895,2.895,17):
        for z in [*np.linspace(2.149,6.009,11),5.45,5.052,5.182,4.874]:
            delta=Vector((-14.342,y,z))-eye
            ok,p,_,_,o,_=sc.ray_cast(dg,eye,delta.normalized(),distance=delta.length+.05)
            if ok and o.name=='gulou_bld_chapel_screen_02' and abs(p.x+14.342)<.003:hit+=1
            else:bad.append([float(y),float(z),o.name if o else 'none'])
    if bad:raise ValueError(('Obstructed slide',len(bad),bad[:3]))
    return dict(camera='stalls',clear=hit)


def embroidered():
    """Head pad wraps over a swept back, centred on an existing seat instance."""
    g=Batch()
    # Sweep top hem, raised fabric edge, front and reverse faces.
    profile=[(.302,.795),(.308,.801),(.308,.821),(.311,.875),(.307,.923),
             (.304,.964),(.294,.981),(.281,.992),(.178,.993),(.157,.984),(.146,.969),
             (.132,.904),(.127,.841),(.13,.836)]
    def point(x,y,z):
        t=y/.241
        xx=x-.016*t*t+.0024*cos(37*y+z*17)
        return (xx,y,z+.0037*cos(41*y)-.016*max(0,abs(t)-.92))
    def hem(pts,colour,r):
        for a,b in zip(pts,pts[1:]):g.rod(colour,a,b,r,1,5)
    n=22
    ys=[-.244+.488*i/n for i in range(n+1)]
    for j0,((x,z),(u,h)) in enumerate(zip(profile,profile[1:])):
        pts=[point(a,y,b) for y in ys for a,b in ((x,z),(u,h))]
        g.add('maroon_fold' if j0 in (0,1,12) else 'cranberry',pts,
              [(2*k,2*k+2,2*k+3,2*k+1) for k in range(n)])
    for s in (-1,1):
        q=[point(x,.244*s,z) for x,z in profile]
        q.extend([point(.14,.244*s,.803),point(.251,.244*s,.795)])
        g.face('cranberry',q if s<0 else q[::-1])
        hem(q,'red_braid',.0027)
    for x,z in [(.313,.818),(.123,.847),(.303,.969)]:hem([point(x,y,z) for y in ys],'red_braid',.0021)
    # Fresh type, never a copied photograph or insignia. Follow the bow of the pad.
    font=Batch()
    letters(Edge(font,(0,-.22),(0,.22)),'南京大学',.22,.897,.316,.058,.078,'woven',False,1.01)
    font.v=[point(x,y,z) for x,y,z in font.v]
    g.append(font)
    return g


def occasion(w):
    chairs=sorted((o for o in w.scene.objects if o.type=='MESH' and o.data.name=='gulou_hall_seat'),
                  key=lambda o:o.name)
    if len(chairs)!=666:raise ValueError('Original seating')
    col=bpy.data.collections.new(OPTION)
    # Standalone option deliberately outside the campus library children.
    w.scene.collection.children.link(col)
    g=embroidered()
    model=w.add('hall','occasion',g,OPTION)
    for i,o in enumerate(chairs):
        pad=model if not i else model.copy()
        if i:
            pad.name='gulou_bld_hall_cover_%03d_06'%i
            col.objects.link(pad)
            w.stats[pad.name]=dict(collection=OPTION,triangles=w.stats[model.name]['triangles'])
        pad.matrix_world=o.matrix_world
        pad['ceremonial']=o.name
    col.hide_render=True
    col.hide_viewport=True
    col['note']='Turn on viewport and render on this collection to show temporary headrest covers.'
    return dict(count=len(chairs),mesh=model.data.name,triangles=w.stats[model.name]['triangles'])


def verify(sc):
    group=bpy.data.collections[OPTION]
    if not group.hide_viewport or not group.hide_render:raise ValueError('Expected ordinary lecture setup')
    # A disabled collection has stale world matrices on opening the file.
    # Temporarily enable the option to verify all its evaluated transforms.
    group.hide_viewport=False
    bpy.context.view_layer.update()
    owners=set()
    meshes=set()
    drift=0.
    for o in group.objects:
        n=o['ceremonial']
        t=sc.objects[n]
        drift=max(drift,float(np.max(np.abs(np.array(o.matrix_world)-np.array(t.matrix_world)))))
        if drift>1.e-5 or t.data.name!='gulou_hall_seat':
            raise ValueError('Seat registration '+n)
        owners.add(n)
        meshes.add(o.data)
    group.hide_viewport=True
    bpy.context.view_layer.update()
    if len(owners)!=666 or len(meshes)!=1 or not group.hide_render or not group.hide_viewport:
        raise ValueError(('Cover geometry',len(owners),len(meshes)))
    return dict(count=len(owners),max_matrix_error=drift,default='off')


def rake(g,x,y,z):
    """Individually rigged shutters and yokes over the original luminaire."""
    s=1 if y>0 else -1
    centre=Vector((x-.384,y-s*.76,z-.178))
    axis=Vector((-.384,-s*.19,-.178)).normalized()
    a=axis.cross(Vector((0,0,1))).normalized()
    b=a.cross(axis).normalized()
    g.rod('stage_lens',centre,centre+axis*.012,.101,1,16)
    g.ring('iron_dark',centre+axis*.009,.127,.012,18,axis)
    for j,k in enumerate([a,b,-a,-b]):
        t=axis.cross(k)
        pts=[centre+axis*d+t*v+k*u for v,u,d in [
            (-.091,.106,.006),(.091,.106,.006),(.108,.178,.148),(-.108,.178,.148)]]
        g.add('flat_black',pts+[(p+k*.004) for p in pts],
              [(0,1,2,3),(4,7,6,5)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)])
        g.rod('iron_lamp',pts[0],pts[1],.012,1,7)
    for sign in (-1,1):
        u=x+.138*sign
        g.rod('iron_dark',(x,y-s*.31,z+.151),(u,y-s*.42,z+.16),.016)
        g.rod('iron_lamp',(u,y-s*.42,z+.16),(u,y-s*.586,z-.032),.023,.69)
        g.ball('pewter',u,y-s*.586,z-.032,.031,.031,.031,8,4)
    pts=[(x+.196*sin(pi*j/14),y-s*(.248+.342*j/14),z-.071-.221*sin(pi*j/14)) for j in range(15)]
    for a,b in zip(pts,pts[1:]):g.rod('pit',a,b,.006,.95,5)


def fittings(w):
    g=Batch()
    for s in (-1,1):
        y=7.18*s
        # Remaining slots on the high sidewall below the dark clerestory.
        for a in (-8.82,-2.90,2.90):
            for offset in (1.39,4.347):
                u=a+offset
                g.box('louvre',u,y-s*.153,4.09,1.16,.051,.312)
                g.box('slot',u,y-s*.189,4.09,1.097,.032,.274)
                for k in range(9):
                    g.box('louvre',u,y-s*.211,3.965+.031*k,1.123,.026,.014)
                for k in range(4):
                    g.box('pewter',u+.293*(k-1.5),y-s*.222,4.09,.013,.027,.297)
        for i in range(6):
            x=-8.7+i*3.088
            g.rod('iron_dark',(x,y-s*.291,3.74),(x,y-s*.291,5.59),.019,1.,8)
            g.rod('pit',(x+.045,y-s*.29,3.712),(x+.045,y-s*.291,5.6),.009,1.,6)
            for z in (4.195,4.878):rake(g,x,y,z)
            g.rod('iron_dark',(x,y-s*.288,3.814),(x,y-s*.583,3.814),.017,1.,6)
        # Return of the curtain and wall under the gallery.
        for i in range(3):
            u=(i-1)*5.9
            g.box('walnut',u,11.653*s,3.171,4.72,.172,.094)
            for t in (-1,1):
                for k in range(28):
                    x=u+t*(1.341+.037*k)
                    y1=(11.485+.052*sin(k*.963))*s
                    bottom=.21+.036*sin(k*.93)
                    g.rod('maroon_fold' if k%4 else 'mahogany',(x,y1,bottom),(x,y1,3.194),.038,.85,6)
                # Turned buttons on the top and mid rails, where the curtains gather.
                for x in (u+t*1.748,u+t*2.032):
                    g.rod('brass',(x,s*11.382,1.376),(x,s*11.705,1.376),.017,1,7)
                g.box('buckram',u+t*1.854,s*11.391,1.379,1.102,.048,.037)
        # Low aisle step lights in the shadow of the side gallery.
        for x in (-9.,-2.96,3.04,8.88):
            g.box('walnut',x,s*11.697,.221,.267,.096,.214)
            g.box('lampglass',x,s*11.633,.223,.169,.032,.059)
            for q in range(3):g.box('bronze',x,s*11.614,.208+.023*q,.188,.016,.008)
    # A row of strip lights and clamps at the stage return.
    for i in range(13):
        y=(i-6)*.668
        g.rod('iron_dark',(-10.851,y,6.957),(-10.851,y,6.037),.021)
        g.box('iron_dark',-10.851,y,5.979,.143,.387,.129)
        for k in range(7):
            z=y+(k-3)*.049
            g.rod('stage_cell',(-10.783,z,5.956),(-10.765,z,5.948),.017,.87,8)
    g.append(j.folio(2024),-10.924,2.68,1.859,pi*.5)
    for sign in (-1,1):
        g.ball('pit',-10.942,2.68+sign*.159,2.169,.037,.021,.028,10,6)
    w.add('hall','wings',g,'03 Auditorium')
    return dict(barns=24,vents=12,rig=13,monitors=2)


def exterior(w):
    g=Batch()
    r=j.Random(1918)
    # Short seam clips along each aisle roof. V5 tapered rolls project
    # to +-12.86 m, soffit line follows the course of the eaves.
    for s in (-1,1):
        for x in (-8.737,-2.94,2.94,8.737):
            for y,z in [(12.32,3.621),(12.232,3.954),(12.12,4.086)]:
                # Vertical joints on parapet returns only, never in mid-air.
                if abs(x)<8.7:continue
                g.box('weather',x+.23*(1 if x>0 else -1),s*12.307,z,.068,.028,.075)
        # The A10691 north-west view shows inset stone tablets in the darker
        # brick return. No inscription is legible at source scale.
        if s>0:
            for x,z,width in [(-10.97,1.607,.912),(-10.66,.165,.822)]:
                g.box('basalt',x,s*12.313,z,width+.052,.021,.293)
                g.box('stone_insert',x,s*12.34,z,width,.041,.246)
                for q in (-1,1):
                    g.box('scoured',x,s*12.365,z+q*.107,width-.021,.012,.008)
                for j0 in range(13):
                    g.box('weather',x+(.412-j0*.067)*width,s*12.365,z-.048,.029,.004,.007)
        for x in (-8.743,8.743):
            g.rod('steel',(x,s*12.449,-.652),(x,s*12.449,3.142),.049,1.,10)
            for z in (.477,1.542,2.726):
                g.ring('iron_dark',(x,s*12.449,z),.049,.009,16)
                g.rod('iron_dark',(x,s*12.304,z),(x,s*12.442,z),.012,1.,6)
            g.rod('steel',(x,s*12.449,-.649),(x,s*12.579,-.753),.05,1.,10)
            g.rod('pit',(x,s*12.577,-.751),(x,s*12.581,-.756),.043,1.,10)
        # Independent rafter end at each outer window jamb.
        for i in range(3):
            u=(i-1)*5.9
            for side in (-1,1):
                x=u+side*2.374
                g.rod('red_beam',(x,s*12.294,2.803),(x,s*12.598,3.106),.063,.93,7)
                g.box('walnut',x,s*12.508,3.063,.144,.408,.08)
                g.box('red_bead',x,s*12.723,3.063,.137,.055,.084)
            # Small metal catches, divided sill and rain channels.
            for m in range(6):
                x=u+(m-2.5)*.76
                for t in (-1,1):
                    g.box('door_oxide',x+t*.314,s*12.345,1.765,.029,.072,.103)
                    g.rod('brass',(x+t*.317,s*12.381,1.767),
                          (x+t*.279,s*12.391,1.784),.008,1.,6)
    # East stair wear. Leave the calibrated tread centrelines unobstructed.
    for i in range(6):
        x=19.175-i*2.225/6
        z=-.85+(i+1)*.85/6
        for t in (-1,1):
            for k in range(29):
                y=(k+.511)*.151*t
                g.box(r.choice(('taupe','weather','granite','concrete')),x-.039,y,z+.0002,.055,.148,.0012)
        for offset in (.083,.108):
            g.box('basalt',x-offset,0,z+.0007,.005,8.654,.0012)
    # Lintel cleats and contrasting returns at the three vermilion doors.
    for y in (-2.64,0.,2.64):
        for s in (-1,1):
            for k in range(6):
                a=y+s*.959
                z=.271+k*.49
                g.box('door_oxide',16.895,a,z,.086,.078,.117)
                g.rod('bronze',(16.935,a,z),(16.95,a,z),.017,.73,9)
    w.add('hall','aisles',g,'01 Masonry and carpentry')


def foyer(w):
    g=Batch()
    for s in (-1,1):
        g.append(j.aspidistra(1924+s,.721),15.878,s*3.996,.009)
        g.append(j.aspidistra(1929+s,.91),12.565,s*2.698,.009)
        for x in (13.184,14.871):
            # Flush battens under the foyer ceiling.
            g.box('walnut',x,s*2.104,3.21,.097,4.206,.116)
            g.box('red_bead',x,s*2.104,3.151,.041,4.183,.031)
            g.box('brass',x,s*2.107,3.123,.297,.297,.065)
            g.box('lampglass',x,s*2.107,3.083,.212,.212,.041)
    w.add('hall','narthex',g,'07 Joinery and equipment')


def layers(w):
    result=dict(balcony=rehang(w.scene),side=fittings(w))
    exterior(w)
    foyer(w)
    result['option']=occasion(w)
    return result
