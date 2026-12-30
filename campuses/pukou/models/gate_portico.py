"""Recessed glass-fronted porticoes on either side of the tower pair."""
from contextlib import contextmanager
from math import sin,cos,pi

import gate_house as g
from gate_house import X,Y,W,D,H,PITCH as P,SET,NECK,DECK as Z
from stations import ENTRY,GATE

HALF=W*.5
CAP=NECK+.309
FRONT=2.763
REAR=D-.44
INNER=-4.017
OUTER=1.5*P
WING=.5*P


@contextmanager
def part(c,side,kind,detail=0):
    p=c.part(g.key(side),kind,detail)
    with p.at(side*X,GATE+Y,ENTRY):
        yield p


def column(p):
    """A closed square shaft with four concave flutes on each face."""
    z0=Z+.274
    z1=NECK
    r=.308
    # A continuous boundary rather than ribs glued on a flat square.
    row=[(-r,0.)]
    for k in range(4):
        x=(k-1.5)*.131
        for i in range(7):
            t=i/6.
            row.append((x+(t-.5)*.078,.023*sin(pi*t)))
    n=4*len(row)
    verts=[]
    levels=[(z0,0.),(z0+.058,0.),(z0+.112,1.),
            (z1-.143,1.),(z1-.082,0.),(z1,0.)]
    for z,weight in levels:
        for j in range(4):
            a=j*pi/2.
            for x,h in row:
                y=-r+h*weight
                verts.append((x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z))
    faces=[]
    for j in range(len(levels)-1):
        for i in range(n):
            k=j*n+i
            t=j*n+(i+1)%n
            faces.append((k,t,t+n,k+n))
    m=len(verts)
    verts.extend([(0.,0.,z0),(0.,0.,z1)])
    for i in range(n):
        faces.append((m,(i+1)%n,i))
        faces.append((m+1,m-n+i,m-n+(i+1)%n))
    p.add(verts,faces,"marble_warm")
    for lo,hi,w,material in [
            (Z-.043,Z+.087,.844,"stone"),(Z+.081,Z+.157,.776,"marble_cap"),
            (Z+.145,Z+.237,.708,"marble_warm"),(Z+.23,z0+.033,.664,"pearl"),
            (z1-.028,z1+.058,.678,"pearl"),(z1+.051,z1+.093,.724,"stone"),
            (z1+.086,z1+.171,.776,"marble_cap"),(z1+.167,CAP+.038,.862,"marble_warm")]:
        p.box(0.,0.,(lo+hi)/2,w,w,hi-lo,material)


def deck(c,side):
    mid=-side*P
    lo=mid-g.RAMP
    hi=mid+g.RAMP
    with part(c,side,"deck") as p:
        w,a,b=g.PAD
        p.block(-w,w,a,b,-.198,Z,"granite")
        shape=[g.RAMP_BOTTOM,g.RAMP_TOP,(g.RAMP_TOP[0],.031),(g.RAMP_BOTTOM[0],.032)]
        pts=[(x,v,z) for x in (lo,hi) for v,z in shape]
        p.add(pts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),
                   (2,6,7,3),(3,7,4,0)],"walk")
    with part(c,side,"joints",1) as p:
        for j in range(-6,7):
            p.top(j*.924,D/2,Z+.001,.009,D+.197,"ash3")
        for k in range(1,10):
            p.top(0.,k*D/10,Z+.0014,W+.072,.009,"seam")
        for l,r in ((-HALF-.046,lo),(hi,HALF+.046)):
            p.box((l+r)/2,-.105,Z-.015,r-l,.012,.027,"marble_buff")
        for i in (-1,0,1):
            x=mid+i*g.RAMP*.5
            pts=[(u,v,g.grade(v)+.0017) for u in (x-.006,x+.006)
                 for v in (-1.59,-.109)]
            p.add(pts,[(0,2,3,1)],"ash3")
        for j in range(-6,7):
            if lo<=j*.924<=hi:continue
            p.box(j*.924,-.104,Z-.071,.011,.005,.087,"ash3")


def roof(c,side):
    # Shallow ledges and the broad recessed frieze are continuous around
    # the four corners. The waterproof surface inside is inferred.
    with part(c,side,"entablature") as p:
        for lo,hi,trim,mat in [
                (CAP,CAP+.194,.123,"marble_warm"),
                (CAP+.183,CAP+.224,.102,"stone"),
                (CAP+.221,CAP+.348,.019,"marble_cap"),
                (CAP+.34,H-.25,.134,"marble_warm"),
                (H-.261,H-.191,.105,"stone"),
                (H-.203,H-.119,.078,"pearl")]:
            p.block(-HALF+trim,HALF-trim,trim,D-trim,lo,hi,mat)
        p.block(-HALF+.171,HALF-.171,.179,D-.179,H-.146,H-.101,"membrane")
        for sign in (-1,1):
            p.box(0.,D/2+sign*(D/2-.116),H-.068,W,.232,.136,"marble_cap")
            p.box(sign*(HALF-.116),D/2,H-.071,.232,D-.464,.142,"marble_cap")
    with part(c,side,"eaves",1) as p:
        for z in (CAP+.611,CAP+.882):
            for k in (-1,1):
                p.box(0.,D/2+k*(D/2-.133),z,W-.267,.006,.009,"dryjoint")
                p.box(k*(HALF-.133),D/2,z,.006,D-.267,.009,"dryjoint")
        for u in (-P,0.,P):
            for v in (1.467,D-1.517):
                p.cyl(u,v,CAP-.037,.164,.042,"alabaster",20)
                p.cyl(u,v,CAP-.047,.133,.021,"tube_light",20)
        # Gauged beam at the front edge of the soffit and three panel seams.
        p.box(0.,.431,CAP+.012,W-.315,.602,.106,"pale")
        for j in (-1.5,-.5,.5,1.5):
            p.box(j*P,D/2,CAP-.001,.014,D-1.58,.006,"dryjoint")
        for j in (-1,1):
            p.box(j*(HALF-.581),D/2,CAP+.032,.19,D-.459,.125,"alabaster")
        # A discreet roof-front strip on the old eastern pavilion. Do not
        # infer the current occupant from the former college name.
        if side>0 and c.gate_era=="vr":
            p.box(0.,.095,CAP+.742,W-.275,.079,.668,"mahogany")
            for line in (-1,1):
                p.box(0.,.053,CAP+.742+.307*line,W-.318,.015,.013,"brass")
            for i in range(12):
                p.box(.154*(i-5.5)-2.87,.053,CAP+.733,.112,.012,.103,"alabaster")


def windows(p,lo,hi,zmid,n,d=-1):
    """A run in local x. The outside is local -y. Divide around the door."""
    span=(hi-lo)/n
    sill=Z+1.02
    for j in range(n):
        x=lo+span*(j+.5)
        door=d<=j<d+2 and d>=0
        # Split the upper lights from translucent and backed lower panes.
        top=(CAP+zmid)/2
        p.box(x,.0,top,span-.055,.043,CAP-zmid-.055,
              ("pane1","pane2","pane3")[j%3])
        if not door:
            p.box(x,.036,(Z+sill)*.5,span-.008,.185,sill-Z+.012,"marble_warm")
            for k in (.323,.644):
                p.box(x,-.056,Z+k,span-.007,.006,.009,"dryjoint")
            p.box(x,.0,(sill+zmid)/2,span-.054,.048,zmid-sill-.049,
                  ("pane3","frost","pane2","pane3","pane1")[j%5])
            p.box(x,.0,sill,span,.19,.069,"metal")
        else:
            p.box(x,.018,(Z+zmid)*.5,span-.024,.046,zmid-Z-.052,"green_glass")
            p.box(x,-.004,Z+.107,span-.004,.073,.19,"chrome")
            for k in (-1,1):
                p.box(x+k*(span*.5-.074),-.026,(Z+zmid)*.5,.078,.055,zmid-Z-.049,"metal")
            u=x+(.5*span-.133)*(1 if j==d else -1)
            p.cyl(u,-.141,Z+1.013,.018,.589,"chrome",10)
            for v in (Z+1.059,Z+1.557):
                p.tube((u,-.145,v),(u,-.01,v),.016,"chrome",10)
    for j in range(n+1):
        p.box(lo+j*span,0.,(Z+CAP)*.5,.059,.134,CAP-Z+.009,"metal")
    p.box((lo+hi)/2,-.003,zmid,hi-lo,.145,.066,"metal")
    p.box((lo+hi)/2,-.011,CAP-.081,hi-lo,.146,.178,"chrome")


def pavilion(c,side):
    # Local coordinate a increases outward on either side of the gate.
    # The rear's two high sashes and the glazing on the inner return are
    # visible through the trees. The opaque partitions behind them are estimates.
    with part(c,side,"masonry") as p:
        u=side*(OUTER-WING)*.5
        depth=REAR-FRONT
        p.box(side*(OUTER-.018),(REAR+FRONT)*.5,(CAP+Z)*.5,.265,depth,CAP-Z+.01,"wall")
        a,b=Z+2.259,Z+3.327
        for z0,z1 in ((Z-.013,a),(b,CAP+.033)):
            p.box(u,REAR,(z0+z1)*.5,OUTER+WING,.242,z1-z0,"wall")
        starts=[-WING+.953,WING+.937]
        last=-WING
        for left in starts+[OUTER]:
            p.box(side*(left+last)*.5,REAR,(a+b)*.5,left-last,.242,b-a,"marble_warm")
            last=left+1.772
        for i in range(1,7):
            p.box(u,REAR+.121,Z+i*.317,OUTER+WING,.014,.011,"dryjoint")
        # Blind return behind the glazed outer waiting bay.
        p.box(side*(-WING),REAR-.789,(Z+CAP)*.5,.153,1.603,CAP-Z+.009,"pale")
    with part(c,side,"sashes",1) as p:
        for left in starts:
            x=side*(left+.886)
            for j in (-1,1):
                p.box(x+j*.443,REAR+.031,(a+b)*.5,.858,.035,b-a-.071,"pane0")
                p.box(x+.872*j,REAR+.021,(a+b)*.5,.074,.087,b-a,"rail")
                p.box(x,REAR+.014,(a+b)*.5+j*.506,1.774,.091,.081,"metal")
            p.box(x,REAR+.018,(a+b)*.5,.041,.071,b-a,"rail")
            p.box(x,REAR+.078,a,1.905,.217,.075,"stone")
    with part(c,side,"windows") as p:
        lo,hi=sorted((side*INNER,side*OUTER))
        with p.at(0.,FRONT,0.):
            windows(p,lo,hi,Z+2.524,10,0 if side>0 else 8)
        with p.at(side*INNER,(FRONT+REAR)/2,0.,-side*pi/2):
            windows(p,-depth*.5,depth*.5,Z+2.159,6,2)
        with p.at(side*(INNER-WING)/2,REAR,0.,pi):
            width=-WING-INNER
            windows(p,-width*.5,width*.5,Z+2.196,2)
    with part(c,side,"reveals",1) as p:
        # A few inner surfaces give parallax through the door lights.
        for n in range(6):
            p.box(side*(-3.19+n*1.382),5.704,Z+1.271,1.321,.147,2.573,"pale")
        p.box(.021,5.44,Z+1.185,3.951,.473,.087,"wood")
        p.box(.021,5.613,Z+.535,3.776,.067,1.118,"oak_light")
        for i in range(3):
            z=Z+.402+i*.402
            p.box(side*(OUTER+.114),D*.5+1.156,z,.007,REAR-FRONT-.147,.009,"dryjoint")
    c.obstacle(g.key(side),side*(X+(INNER+OUTER)*.5),GATE+Y+(REAR+FRONT)*.5,
               OUTER-INNER+.198,REAR-FRONT+.21,ENTRY+Z,H-Z)


def build(c,side):
    key=g.key(side)
    c.group(key,"南一门 · "+("东门房" if side>0 else "西门房"),"bld",
            "VR 1-01 / 1-12 / 1-13, YXNDTP-08-073", (side*X,GATE+Y+D*.5),
            "calibrated portico, estimated back and glass infill")
    deck(c,side)
    roof(c,side)
    pillar=c.part(key,"shaft")
    column(pillar)
    for j in (-1.5,-.5,.5,1.5):
        x=side*X+j*P
        for y in (SET,D-SET):
            v=GATE+Y+y
            c.instance(pillar,x,v,ENTRY)
            c.obstacle(key,x,v,.844,.844,ENTRY+Z,CAP-Z)
    pavilion(c,side)
