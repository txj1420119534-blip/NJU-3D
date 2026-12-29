"""Former library, stairs flanking the entrance, A10631 sheets 5/6/8.

The three directions follow the drawings. Counts, dimensions and carpentry
are an interpretation in the existing 05 envelope, not an as-built survey.
Coordinates in this file precede the half-turn to the gallery's campus grid.
"""
from math import hypot
import numpy as np
import bpy
from mathutils import Vector
from halls6 import WorkingGrid, MUSEUM, through
from kit import Batch, COLOURS

L,H=.54,4.405
STEP=(H-L)/24
SILL=-5.655
LAND=SILL-.296*8
TURN=-4.353
IN,OUT=4.483,7.162
TOP,HEEL=3.038,5.951
COLOURS.update(bannister='653320',stair_cap='552617',stair_pin='896340',
               stair_plaster='d3c7af',stair_tread='a59378',stair_run='705635',
               infill='dfd7c9',lip='b3a796',newel='5b3425')


def step(s,i):
    flight,t=divmod(i,8)
    z=L+(i+1)*STEP
    if flight==0:
        x,y=IN*s,SILL-(t+.5)*.296
        dims=(1.941,.296)
        rail=(5.378*s,y)
        nose=(x,y+.144)
    elif flight==1:
        x,y=OUT*s,LAND+(t+.5)*.296
        dims=(2.422,.296)
        rail=(6.023*s,y)
        nose=(x,y-.144)
    else:
        tread=(HEEL-TOP)/8
        x,y=s*(HEEL-(t+.5)*tread),TURN
        dims=(tread,2.304)
        rail=(x,-5.441)
        nose=(x+s*(tread*.5-.004),y)
    return np.array((x,y,z)),dims,rail,nose


def box(p,x,y,z,dx,dy,dz):
    before=np.ptp(p,axis=0)
    if len(p)!=8 or before.min()<.002:
        raise ValueError('Expected eight corners')
    p[:]=(p-p.mean(0))/before*(dx,dy,dz)+(x,y,z)


def endpost(g,x,y,z):
    g.box('newel',x,y,z+.464,.109,.109,.932)
    for a,b,r,k in ((.018,.129,.163,'stair_cap'),(.172,.058,.137,'newel'),
            (.824,.032,.124,'stair_pin'),(.915,.064,.148,'newel')):
        g.box(k,x,y,z+a,r,r,b)
    g.ball('bannister',x,y,z+.993,.066,.066,.069,12,7)


def fence(g,p,q,z):
    a,b=p
    u,v=q
    n=max(2,round(hypot(a-u,b-v)/.126))
    for i in range(n+1):
        x,y=a+(u-a)*i/n,b+(v-b)*i/n
        if i==0 or i==n:
            endpost(g,x,y,z)
            continue
        g.rod('bannister',(x,y,z+.097),(x,y,z+.913),.019,1.,8)
        for h in (.231,.717):
            g.rod('newel',(x,y,z+h),(x,y,z+h+.042),.033,.817,8)
    for h,w,d,k in ((.116,.088,.104,'newel'),(.842,.048,.041,'bannister'),
                    (.926,.126,.077,'bannister')):
        g.beam(k,p,q,z+h,w,d)


def joists(g,s):
    # Opaque stringer and a warm coloured fascia on the underside.
    for i in range(3):
        pa,da,ra,na=step(s,i*8)
        pb,db,rb,nb=step(s,i*8+7)
        dx,dy=(pb[:2]-pa[:2])/7
        r=Vector((dx,dy,0)).normalized()
        side=Vector((-r.y,r.x,0))
        A=Vector(pa)-r*hypot(dx,dy)*.5
        B=Vector(pb)+r*hypot(dx,dy)*.5
        half=(da[1] if i==2 else da[0])*.5
        height=Vector((0,0,1))
        def plate(x,w,h,t,k):
            a=A+side*x-height*(h+STEP*.5)
            b=B+side*x-height*(h-STEP*.5)
            g.add(k,[tuple(p+side*j*w*.5+height*z) for z in (-t,0.)
                     for p,j in ((a,-1),(b,-1),(b,1),(a,1))],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        plate(0.,2*half,.174,.142,'stair_plaster')
        for j in (-1,1):
            plate(j*(half-.032),.062,.157,.204,'newel')
            plate(j*(half-.038),.059,.345,.023,'stair_pin')
        for p in (ra,rb):
            endpost(g,*p,pa[2] if p==ra else pb[2])
    # Close the underside of the turn without blocking the approach.
    g.box('stair_plaster',s*5.942,LAND-.113,(L+8*STEP)*.5+L*.5-.1,
          4.937,.219,8*STEP-.213)
    g.box('newel',s*5.724,-5.748,(L+16*STEP)*.5+L*.5,.377,.171,16*STEP)
    for y in (-9.627,-5.845):
        h=STEP*(8 if y<-8 else 16)-.203
        g.box('newel',s*8.184,y,L+h*.5,.296,.229,h)
    # The last riser retains the landing. Previously the top of a newel
    # reached through the granite nose, and a dark slit opened to the foyer.
    g.box('stair_plaster',s*5.724,-3.079,H-.768,5.371,.242,1.526)
    g.box('stair_cap',s*5.712,-3.203,H-.298,5.371,.063,.113)
    for i in range(7):
        x=s*(3.471+i*.749)
        g.box('infill',x,-3.213,H-.797,.694,.018,.751)
        for d in (-1,1):
            g.box('lip',x,-3.225,H-.797+d*.357,.643,.013,.019)
            g.box('lip',x+d*.321,-3.225,H-.797,.019,.013,.697)
    # Edge of the landing and the two open sides of the stairwell.
    for a,b in (((3.116,-2.984),(8.413,-2.984)),((2.97,-10.174),(2.97,-5.545))):
        fence(g,(a[0]*s,a[1]),(b[0]*s,b[1]),H)
    fence(g,(5.974*s,-5.508),(6.022*s,-5.72),L+16*STEP)
    # A short inner handrail between the first and second flights.
    g.rod('bannister',(5.378*s,LAND+.144,L+8*STEP+.891),
          (6.023*s,LAND+.144,L+9*STEP+.891),.044,1.,10)
    # Return against the recessed cheek of the wall.
    for a,b in ((-5.11,-3.244),(-10.213,-5.732)):
        g.box('stair_plaster',s*8.422,(a+b)*.5,2.268,.119,b-a,3.452)


def rebuild(w):
    g=Batch()
    def old(tag,n):
        a=WorkingGrid(w.scene.objects['gulou_bld_museum_'+tag],MUSEUM)
        if len(a.p)!=n:raise ValueError(('Unknown 05 geometry',tag,len(a.p)))
        return a
    structure=old('01_structure',1432)
    foyer=old('01_foyer',10072)
    trim=old('fittings_03',832)
    p=structure.p
    for s,k in ((-1,312),(1,872)):
        if not np.allclose(p[k+8:k+16].mean(0)[:2],(s*4.152,-5.894),atol=.001):
            raise ValueError('Unexpected original staircase')
        box(p[k:k+8],s*8.507,-6.643,4.263,.233,7.225,.284)
        for i in range(24):
            (x,y,z),(dx,dy),(a,b),(u,v)=step(s,i)
            f,j=divmod(i,8)
            m=k+8+176*f+20*j
            box(p[m:m+8],x,y,z-.113,dx,dy,.226)
            pin=p[m+8:m+20]
            pin[:]=pin-pin.mean(0)+(a,b,z+.409)
            if j==0:first=(a,b,z+.839)
            if j==7:
                q=Batch()
                q.rod('oak',first,(a,b,z+.839),.054,1.,8)
                p[m+20:m+36]=q.v
            # Inset nosing, grooves and a second intermediate turned spindle.
            horizontal=f<2
            g.box('lip',u,v,z-.012,dx+.008 if horizontal else .041,.041 if horizontal else dy+.008,.029)
            for c in (.041,.062):
                g.box('stair_run',u+(0 if horizontal else -s*c),v+((-1 if f==0 else 1)*c if horizontal else 0),
                      z+.001,dx-.102 if horizontal else .007,.007 if horizontal else dy-.105,.003)
            if j!=7:
                nex=step(s,i+1)[2]
                u,v=.542*a+.458*nex[0],.542*b+.458*nex[1]
                g.rod('newel',(u,v,z),(u,v,z+.908),.019,1.,8)
                for h in (.281,.487,.702):
                    g.rod('stair_pin',(a,b,z+h),(a,b,z+h+.047),.041,.942,8)
                g.rod('bannister',(a,b,z+.184),(nex[0],nex[1],z+STEP+.184),.037,1.,8)
        for off,x0,x1,y0,y1,z,h in ((536,3.514,8.379,-10.234,LAND,L+8*STEP,.204),
                 (544,HEEL,8.373,SILL,-3.121,L+16*STEP,.211),
                 (552,5.481,5.941,LAND,SILL,L+16*STEP-.218,16*STEP-.218)):
            box(p[k+off:k+off+8],s*(x0+x1)/2,(y0+y1)/2,z-h/2,x1-x0,y1-y0,h)
        joists(g,s)
    # Remove the false soffit spanning the old stair voids. Keep the
    # cupboards and lamps clear of the two entrance lanes.
    p=foyer.p
    box(p[3112:3120],0,-3.164,4.154,6.14,13.96,.147)
    for k in (4240,4248,4256,4264):
        q=p[k:k+8]
        q[q[:,1]<-5.,1]=-3.003
    p[4376:4408,1]+=.684
    trim.p[640:720,1]+=.684
    structure.finish()
    foyer.finish()
    trim.finish()
    w.add('museum','stairs',g,'Asset museum',MUSEUM)
    illumination(w)
    return dict(flights_per_side=3,treads_per_flight=8,riser=STEP,
                tread=[.296,.296,(HEEL-TOP)/8],return_y=LAND)


def illumination(w):
    for s in (-1,1):
        # Broad bounce at the two stair windows. Local fixtures follow
        # the ceiling geometry, without raising exposure for the whole room.
        for label,p,q,power,size,rgb in (
            ('window',(5.55*s,-10.094,2.735),(6.17*s,-6.11,3.193),109,1.83,(.914,.947,1.)),
            ('flight',(6.194*s,-8.273,8.643),(6.455*s,-6.278,2.796),168,1.504,(1.,.924,.799)),
            ('turn',(6.194*s,-1.713,8.643),(5.233*s,-4.782,3.102),101,1.487,(1.,.931,.833)),
            ('desk',(2.397*s,3.107,8.643),(.913*s,2.128,5.019),114,1.59,(1.,.932,.876)),
            ('head',(2.397*s,-1.713,8.641),(2.15*s,-.819,4.45),76,1.72,(1.,.961,.891))):
            w.light('museum',label+str(s),'Rig museum',MUSEUM,p,q,power,size,rgb)


def test(sc):
    """Proof from the saved mesh, including landings at both ends and headroom."""
    dg=bpy.context.evaluated_depsgraph_get()
    report={}
    for s in (-1,1):
        enter=through(sc,MUSEUM,[(.474,-10.21),(.474,-4.51),(s*IN,-4.51),(s*IN,SILL+.063)],L)
        turn1=through(sc,MUSEUM,[(s*IN,LAND-.037),(s*IN,-9.126),(s*OUT,-9.126),(s*OUT,LAND-.061)],L+8*STEP)
        turn2=through(sc,MUSEUM,[(s*OUT,SILL+.043),(s*OUT,TURN),(s*(HEEL+.055),TURN)],L+16*STEP)
        leave=through(sc,MUSEUM,[(s*(TOP-.081),TURN),(s*1.897,TURN),(s*1.897,.397),(s*12.176,.397)],H)
        treads=[]
        clear=[]
        for i in range(24):
            (x,y,z),(dx,dy),_,_=step(s,i)
            for a in (-.309,0.,.309):
                for b in (-.096,0.,.096):
                    q=Vector((-(x+(a if i<16 else b)),-(y+(b if i<16 else a)),z+.347))
                    yes,p,_,_,ob,_=sc.ray_cast(dg,q,Vector((0,0,-1)),distance=.52)
                    if not yes or abs(p.z-z)>.012:
                        raise ValueError(('Tread',i,q[:],p[:],z,ob and ob.name))
                    yes,u,_,_,ob,_=sc.ray_cast(dg,p+Vector((0,0,.012)),Vector((0,0,1)),distance=9.)
                    head=(u.z-p.z) if yes else 9.
                    if head<2.001:raise ValueError(('Stair clearance',i,p[:],head,ob.name))
                    clear.append(head)
                if not a:treads.append(p.z)
        if min(np.diff(treads))<.149 or max(np.diff(treads))>.173:raise ValueError(('Uneven climb',s))
        report[str(s)]=dict(approach=enter,first=turn1,second=turn2,gallery=leave,
                            steps=len(treads),rays=2*len(clear),min_headroom=min(clear))
    return report
