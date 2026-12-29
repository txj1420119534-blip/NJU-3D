"""Stone lions beside the museum entrance.

Study of VR34 face F level 4, row 6, cols 4 & 6, and A10631 m15.
X across right, Y into the doorway, ground Z = 0 before placing the carving.
An approximate metric scale comes from the apparent width of the stone portal.
All solids are original. No image sampling for texturing or displacement.
"""
from math import pi,sin,cos,tau,sqrt
from pathlib import Path
from random import Random
import sys
import bpy
import numpy as np
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit import Batch,Palette,COLOURS,mesh_check,json_write,uv0

COLOURS.update(aged_stone_guard='b3ad9c',aged_stone_foot='a59e8b',
               aged_stone_chisel='c1bba9',aged_stone_moss='8d846e',
               aged_stone_tip='c6bfae',aged_stone_fold='a59a86',stone_hollow='4e493c')
CUT='aged_stone_chisel'
FOLD='aged_stone_fold'
SHADOW='stone_hollow'
BASE='aged_stone_foot'
STONE='aged_stone_guard'
TIP='aged_stone_tip'


def curve(g,k,pts,t=.012,r1=1.,n=7):
    pts=list(pts)
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        r=t*(1+(r1-1)*i/(len(pts)-1))
        rnew=t*(1+(r1-1)*(i+1)/(len(pts)-1))
        g.rod(k,a,b,r,rnew/r,n)
        if i:g.ball(k,*a,r,r,r,7,4)


def curl(g,k,x,y,z,right,out,r,t,flip=1,sweep=1.25,angle=0.):
    p=Vector((x,y,z))
    u=Vector(right).normalized()
    n=Vector(out).normalized()
    v=n.cross(u).normalized()
    u=v.cross(n)
    def pt(a):
        phi=tau*a*sweep*flip+angle
        return p+(cos(phi)*u+sin(phi)*v)*(r*(1-a*.97))+n*(.35+a*.67)*t
    curve(g,k,[pt(i/19.) for i in range(20)],t,.49,7)


def plinth(g):
    # Square base with four corner legs. A cusped apron hangs across each cutout.
    for s in (-1,1):
        for t in (-1,1):
            g.frustum(BASE,s*.257,t*.348,0.,.139,.159,.127,.146,.171)
    g.box(BASE,0,0,.135,.658,.87,.087)
    for centre,width,a in [((0,-.424),.633,0),((0,.424),.633,pi),
                           ((-.318,0),.846,-pi/2),((.318,0),.846,pi/2)]:
        p=Batch()
        # Curved lower edge with a shallow central pendant and two lobes.
        coords=[]
        for i in range(41):
            x=width*(i/40-.5)
            s=abs(x/width)
            z=.048+.024*sin(pi*3.6*s)**2+.023*cos(7.55*pi*s)
            coords.extend([(x,-.017,z),(x,.017,z),(x,.017,.129),(x,-.017,.129)])
        faces=[(0,3,2,1),(160,161,162,163)]
        for j in range(40):
            for i in range(4):
                u,v=4*j+i,4*j+(i+1)%4
                faces.append((u,v,v+4,u+4))
        p.add(BASE,coords,faces)
        g.append(p,*centre,0,a)
    for s,a in [(1,0),(-1,pi)]:
        for z,t,d,dx in ((.18,.047,.063,.037),(.454,.036,.064,.023),
                         (.501,.027,.067,.026),(.521,.024,.052,.024)):
            g.box(CUT if z==.454 else BASE,0,-.394*s,z,.574+dx*2,d,t)
            for i in (-1,1):
                g.box(BASE,(.292+dx*.21)*i,-.193*s,z,d,.414,t)
    g.frustum(STONE,0,0,.195,.633,.827,.334,.48,.692)
    g.frustum(STONE,0,0,.33,.48,.694,.487,.633,.827)
    # Two interlocking rows of lotus petals, with a raised centre vein.
    for u,v,a,n,width in [(0,-.321,0,5,.602),(0,.321,pi,5,.602),
                          (-.226,0,-pi*.5,7,.813),(.226,0,pi*.5,7,.813)]:
        p=Batch()
        for si in (-1,1):
            for i in range(n):
                x=((i+.5)/n-.5)*width
                p.ball(STONE,x,-.029,.328+si*.064,width/n*.508,.087,.077,10,6)
                curve(p,CUT,[(x,-.099-.021*sin(pi*j/6),.33+si*(.03+.091*j/6)) for j in range(7)],.005,.8,5)
        # Pointed cloth across the lotus frieze.
        pts=[(-.217,-.133,.513),(.217,-.133,.513),(0,-.133,.193)]
        p.add(CUT,pts+[(x,y+.066,z) for x,y,z in pts],[(0,2,1),(3,4,5),(0,1,4,3),(0,3,5,2),(1,2,5,4)])
        for si in (-1,1):
            p.rod(BASE,(0,-.139,.192),(.215*si,-.139,.513),.012,n=7)
            p.rod(BASE,(0,-.141,.225),(.19*si,-.141,.517),.006,n=7)
            curl(p,STONE,si*.071,-.136,.435,(1,0,0),(0,-1,0),.046,.009,si)
        for z,r in ((.441,.03),(.356,.024),(.307,.016)):
            p.ball(STONE,0,-.142,z,r,.018,r,10,6)
        g.append(p,u,v,0,a)
    g.box(STONE,0,0,.531,.652,.863,.038)


def haunches(g,trim,s):
    raised=-s
    # Leaned chest, hindquarters, tense shoulder, large rounded haunches.
    g.ball(STONE,0,.114,.791,.249,.318,.232,18,12)
    g.ball(STONE,0,-.011,.984,.262,.253,.29,18,12)
    g.ball(STONE,0,-.133,1.05,.256,.208,.176,18,12)
    g.ball(STONE,0,.226,.716,.212,.165,.169,16,9)
    for d in (-1,1):
        x=d*.197
        g.ball(STONE,x,.157,.764,.129,.178,.177,16,10)
        g.ball(STONE,x,.28,.642,.116,.123,.107,14,9)
        g.rod(STONE,(x,.291,.652),(x,.054,.576),.094,.731,14)
        g.ball(STONE,x,.06,.589,.097,.156,.071,14,9)
        for j0 in (-1,0,1):
            g.ball(STONE,x+.044*j0,-.073,.585,.033,.048,.042,9,6)
        # Stylised rear fur.
        curl(trim,STONE,d*.309,.165,.78,(0,1,0),(d,0,0),.087,.018,-d)
        for i in range(3):
            curve(trim,FOLD,[(d*(.285-.032*i),.217+.153*t,.784-.163*t+.046*i+.02*sin(7*t))
                              for t in np.linspace(0.,1.,12)],.018,.39,6)
        g.ball(STONE,d*.203,-.119,1.00,.123,.151,.152,16,10)
        if d==raised:
            wrist=(d*.139,-.301,.781)
            elbow=(d*.253,-.171,.919)
            g.ball(STONE,*elbow,.088,.112,.117,15,9)
            g.rod(STONE,elbow,wrist,.092,.712,14)
            g.ball(STONE,d*.124,-.326,.751,.104,.095,.064,16,10)
            g.rod(STONE,(d*.176,-.287,.557),(d*.15,-.302,.711),.065,.913,10)
            if s<0:
                # Smaller carved animal, face and ears peeking out at the right.
                g.ball(STONE,.164,-.152,.66,.084,.19,.081,12,9)
                g.ball(STONE,.232,-.138,.757,.075,.085,.082,12,9)
                for u in (-1,1):
                    g.ball(STONE,.232+u*.049,-.108,.801,.032,.036,.042,11,6)
                    g.ball(STONE,.259+u*.028,-.211,.784,.014,.014,.014,9,6)
                    g.rod(STONE,(.2,-.124,.644),(.211+u*.056,-.223,.563),.032,.771,9)
                g.ball(STONE,.268,-.212,.749,.045,.041,.032,11,6)
            else:
                g.ball(STONE,-.144,-.314,.632,.091,.106,.094,18,10)
                for i in range(3):
                    a=pi*i/3
                    trim.ring(CUT,(-.144,-.314,.632),.097,.009,20,(cos(a),0,sin(a)))
            pos=.114
            h=.72
        else:
            g.rod(STONE,(d*.229,-.086,.989),(d*.203,-.21,.863),.091,.88,12)
            g.ball(STONE,d*.21,-.229,.889,.091,.096,.098,12,8)
            g.rod(STONE,(d*.206,-.221,.9),(d*.181,-.276,.612),.093,.646,15)
            g.ball(STONE,d*.175,-.303,.595,.103,.109,.075,14,9)
            pos=.179
            h=.59
        # Curved toes and protruding individual nails.
        for i in range(4):
            a=i-1.5
            u=d*pos+a*.046
            y=-.391+.018*abs(a)
            z=h+.009*abs(a)
            g.ball(STONE,u,y,z,.031,.051,.047,12,7)
            curve(trim,CUT,[(u,y-.042,z+.016),(u,y-.059,z-.004),(u+.003*d,y-.051,z-.023)],.014,.47,6)
    # Tail spirals against the far haunch.
    curve(g,STONE,[(.182*s,.337,.659),(.164*s,.397,.748),(.077*s,.387,.849),
                   (-.038*s,.358,.926),(-.116*s,.319,.946),(-.126*s,.274,1.041)],.056,1.12,10)
    curl(trim,STONE,-.091*s,.339,.983,(1,0,0),(0,1,0),.081,.027,s)
    for i in range(4):
        g.ball(STONE,(-.111+.04*i)*s,.294,1.064,.049,.069,.097,12,7)


def head(g,trim,sign):
    # The head looks up. Chin clear of collar, upper teeth clear of the
    # curled lower lip. Deep-set sockets between eyebrows and whiskers.
    g.ball(STONE,0,.003,1.281,.264,.257,.296,24,16)
    g.ball(STONE,0,-.136,1.38,.242,.188,.229,22,14)
    g.ball(STONE,0,-.178,1.238,.18,.132,.131,20,11)
    g.ball(STONE,0,-.292,1.209,.148,.121,.062,20,11)
    g.ball(STONE,0,-.257,1.473,.168,.067,.113,18,12)
    g.ball(STONE,0,-.349,1.449,.076,.078,.119,18,10)
    # Slight, continuous upcurl in each side of the lower lip.
    p=[(-.143+.286*i/21,-.404+.038*((i-10.5)/10.5)**2,1.218+.037*((i-10.5)/10.5)**2)
       for i in range(22)]
    curve(g,STONE,p,.023,.917,9)
    trim.ball(SHADOW,0,-.384,1.326,.132,.022,.025,22,10)
    for d in (-1,1):
        g.ball(STONE,d*.107,-.305,1.412,.092,.082,.071,20,12)
        g.ball(STONE,d*.174,-.237,1.324,.065,.088,.103,17,12)
        g.rod(STONE,(d*.182,-.291,1.357),(d*.126,-.343,1.209),.032,1.14,10)
        trim.ball(FOLD,d*.119,-.341,1.458,.053,.041,.042,14,9)
        trim.ball(CUT,d*.118,-.372,1.462,.032,.025,.031,12,8)
        trim.ball(BASE,d*.119,-.391,1.473,.017,.01,.017,10,7)
        g.ball(STONE,d*.084,-.339,1.511,.103,.054,.056,16,10,d*.106)
        curve(g,STONE,[(d*.024,-.391,1.519),(d*.072,-.389,1.498),(d*.142,-.371,1.51),
                      (d*.173,-.326,1.535),(d*.191,-.292,1.582)],.029,.627,9)
        # Recurved ear with a folded inner rim.
        g.ball(STONE,d*.189,-.212,1.522,.074,.06,.067,14,10)
        g.rod(STONE,(d*.177,-.234,1.478),(d*.234,-.223,1.594),.041,.495,9)
        curve(trim,CUT,[(d*.18,-.259,1.483),(d*.163,-.28,1.549),(d*.208,-.273,1.578),
                         (d*.239,-.241,1.572),(d*.205,-.276,1.512)],.014,1.127,7)
        trim.ball(BASE,d*.202,-.265,1.543,.027,.014,.026,10,6)
        # Mouth and sharply divided whiskers along the cheeks.
        g.ball(STONE,d*.068,-.373,1.398,.083,.072,.048,16,10)
        g.ball(STONE,d*.083,-.37,1.359,.077,.049,.045,14,9)
        trim.ball(BASE,d*.042,-.424,1.422,.023,.012,.012,12,7)
        curve(trim,FOLD,[(d*.029,-.447,1.401),(d*.077,-.446,1.391),
                         (d*.122,-.427,1.405),(d*.155,-.391,1.407)],.006,.76)
        g.ball(STONE,d*.065,-.371,1.263,.075,.058,.049,18,10)
        curl(trim,STONE,d*.075,-.425,1.264,(1,0,0),(0,-1,0),.044,.013,-d,1.05)
        for j0 in range(3):
            curve(trim,CUT,[(d*(.091+.068*t),-.411+.048*t,1.314-.021*j0-.042*t*t) for t in np.linspace(0,1,7)],
                  .01,.53,6)
        g.rod(STONE,(d*.113,-.361,1.351),(d*.111,-.39,1.303),.023,.52,10)
        g.ball(STONE,d*.101,-.271,1.161,.044,.051,.067,14,8)
    g.ball(STONE,0,-.411,1.433,.067,.042,.039,17,9)
    g.ball(STONE,0,-.349,1.152,.065,.051,.064,15,9)
    g.ball(STONE,0,-.308,1.096,.048,.056,.061,13,9)
    for i in (-1,0,1):
        g.box(STONE,i*.032,-.415,1.34,.031,.046,.037)
        g.rod(STONE,(i*.031,-.385,1.16),(i*.025,-.378,1.075+abs(i)*.018),.019,.51,8)
    # Coiled mane, all round to back, lower curls over the shoulders.
    rng=Random(1928+sign)
    for j0,(z,rx,ry,n,start) in enumerate([(1.113,.252,.263,12,.877),(1.234,.263,.256,14,.794),
                             (1.354,.261,.241,13,.805),(1.465,.217,.189,12,.986),(1.544,.13,.132,8,.635)]):
        for i in range(n):
            a=start+(tau-2*start)*i/(n-1)+.019*rng.uniform(-1,1)
            c,s=sin(a),-cos(a)
            h=z+.019*rng.uniform(-1,1)
            x,y=c*rx,s*ry
            r=rng.uniform(.052,.072) if j0<4 else rng.uniform(.04,.058)
            g.ball(STONE,x,y,h,r*1.052,r*1.07,r*1.112,12,8)
            curl(trim,STONE,x+c*r*.921,y+s*r*.921,h,(-s,c,0),(c,s,.182),
                 r*.82,.012,(-1)**(j0+i),1.133,j0+i*.088)


def collar(g,k):
    # Wide stone collar sloping outwards over the lion's shoulders.
    levels=[(1.148,.225,.26),(1.111,.272,.304),(1.052,.304,.352),
            (1.017,.323,.372),(1.003,.324,.371),(.986,.322,.363),(.981,.243,.335)]
    n=48
    pts=[]
    faces=[]
    for j0,(h,w,d) in enumerate(levels):
        row=[]
        for i in range(n):
            a=i*tau/n
            p=(w*sin(a),-.008-d*cos(a),h+.035*(1-cos(a)))
            row.append(p)
            if j0:
                b=(j0-1)*n+i
                u=(j0-1)*n+(i+1)%n
                faces.append((b,b+n,u+n,u))
        if j0 in (1,4):curve(k,CUT,row+[row[0]],.009,1.,6)
        pts.extend(row)
    g.add(STONE,pts,faces+[(j,i+n*(len(levels)-1),j+n*(len(levels)-1),i)
                            for i,j in ((i,(i+1)%n) for i in range(n))])
    curve(k,CUT,[(-.102,-.284,1.144),(.023,-.331,1.091),(.144,-.343,1.031)],.018,.92,9)
    k.ring(CUT,(-.044,-.39,1.023),.041,.014,18,(0,1,0))
    k.ball(STONE,-.044,-.383,.963,.041,.036,.052,12,7)
    k.frustum(CUT,-.044,-.389,.869,.097,.074,.941,.049,.046)
    k.ball(CUT,-.044,-.389,.864,.056,.043,.029,14,8)
    for i in range(16):
        a=(i+.5)*tau/16
        k.ball(FOLD,.305*sin(a),-.007-.349*cos(a),1.041+.035*(1-cos(a)),.017,.019,.017,9,5)


def parts(side):
    g,d=Batch(),Batch()
    haunches(g,d,side)
    prev=len(g.v),len(d.v)
    head(g,d,side)
    for b,index in zip((g,d),prev):
        # The first profile looked straight ahead. The downslope photograph
        # shows the muzzle tipped back and slightly towards the centre.
        a=-.298 if side<0 else -.256
        rotate=np.array(Matrix.Rotation(-.062*side,3,'Z')@Matrix.Rotation(a,3,'X'))
        p=np.array(b.v[index:])
        anchor=(0,-.097,1.309)
        q=(p-anchor)@rotate.T+anchor
        # Blend into the loose coils on the nape.
        w=np.minimum(1.,np.maximum(0.,(.27-p[:,1])/.298))
        q=p+(q-p)*w[:,None]
        b.v[index:]=[tuple(r) for r in q]
    collar(g,d)
    plinth(d)
    return g,d


def sculpt(body,p,coll,name,matrix,size=.008):
    """Fuse the volumes on Blender's VDB grid. Retain sharp external trim.
    Remesh in carving metres before the rigid transformation and UVs.
    """
    sc=bpy.context.scene
    ob=body.build(name,p,coll,uv=False)
    oldob=bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active=ob
    me=ob.data
    if size:
        me.remesh_voxel_size=size
        me.remesh_voxel_adaptivity=0.
        me.use_remesh_fix_poles=True
        me.use_remesh_preserve_volume=True
        rc=bpy.ops.object.voxel_remesh()
        if 'FINISHED' not in rc:raise RuntimeError(rc)
        me=ob.data
        print(name,'Fused',len(me.vertices),len(me.polygons),flush=True)
        if len(me.vertices)<17000:raise ValueError('Voxel sculpture lost detail')
        # Light Laplacian smoothing. Keep enough folds in the mane and claws.
        edges=np.empty((len(me.edges),2),np.int32)
        me.edges.foreach_get('vertices',edges.ravel())
        a,b=edges.T
        p0=np.empty((len(me.vertices),3),np.float32)
        me.vertices.foreach_get('co',p0.ravel())
        n=len(p0)
        counts=(np.bincount(a,minlength=n)+np.bincount(b,minlength=n)).clip(min=1)
        for _ in range(3):
            q=np.array([(np.bincount(a,weights=p0[b,j0],minlength=n)+
                         np.bincount(b,weights=p0[a,j0],minlength=n))/counts for j0 in range(3)]).T
            p0[:]=.39*p0+.61*q
        x,y,z=p0.T
        p0[:,2]+=.0016*(np.sin(x*49.07+z*13.74)*np.sin(y*54.01)+.44*np.cos(y*93+z*67))
        me.vertices.foreach_set('co',p0.ravel())
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
        me.update()
    me.transform(matrix)
    me.update()
    uv0(me)
    bpy.context.view_layer.objects.active=oldob
    return ob


def pair(w,side,origin,turn=pi,size=.008,scale=(1.,1.,1.)):
    g,detail=parts(side)
    key='left' if side<0 else 'right'
    tag='gulou_bld_museum_guard_'+key+'_06'
    col='Asset museum'
    M=Matrix.Rotation(turn,4,'Z')@Matrix.Translation(origin)@Matrix.Diagonal([*scale,1.])
    ob=sculpt(g,w.p,bpy.data.collections[col],tag,M,size)
    ob['study']='VR34 estimate. Z by photograph relative to entrance.'
    w.stats[tag]=dict(collection=col,triangles=mesh_check(ob.data))
    other=w.add('museum','guard_'+key+'_trim',detail,col,M)
    bpy.context.view_layer.update()
    box=np.array([tuple(p) for o in (ob,other) for p in o.bound_box])
    return dict(low=box.min(0).tolist(),high=box.max(0).tolist(),
                surface=w.stats[tag]['triangles'],ornament=w.stats[other.name]['triangles'])


def trial(dest,size,labels):
    from heritage6 import Workshop
    from district import light,aim,shoot
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    col=bpy.data.collections.new('Asset museum')
    sc.collection.children.link(col)
    light(sc)
    w=Workshop(sc)
    dest.mkdir(exist_ok=False)
    data={}
    for side in (-1,1):
        data[str(side)]=pair(w,side,(.584*side,0,0),turn=0,size=size)
    g=Batch()
    g.box('concrete',0,0,-.114,9,8,.226)
    g.box('granite',0,1.286,2.22,9,.427,4.51)
    g.build('Court',w.p,sc.collection)
    bpy.context.view_layer.update()
    print('Shapes',data,flush=True)
    json_write(dest/'summary.json',data)
    sun=bpy.data.objects['Late morning']
    for label,eye,look,lens,aspect,ray in (
          ('front',(0,-7.582,1.053),(0,-.167,.792),97.,.907,(.394,.922,-.659)),
          ('side',(-2.512,-3.207,1.014),(-.583,-.013,.834),61.,.975,(.781,.516,-.686)),
          ('mask',(-.1,-1.874,1.543),(-.61,-.214,1.302),57.,.697,(.571,.531,-.617)),
          ('back',(1.79,.928,1.826),(.588,.069,.99),28.,1.,(-.313,-.615,-.97))):
        if label not in labels:continue
        sun.rotation_euler=Vector(ray).to_track_quat('-Z','Y').to_euler()
        aim(sc,eye,look,lens)
        shoot(sc,dest/(label+'.png'),530,round(aspect*530),5)


if __name__=='__main__':trial(Path(sys.argv[1]).resolve(),float(sys.argv[2]),sys.argv[3:])
