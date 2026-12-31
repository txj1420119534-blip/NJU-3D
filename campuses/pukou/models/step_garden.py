"""The lower stairs, flagstone return and the white-edged grass bank.

Work in the teaching frame. The bank is scenery, not an access ramp.
The hatch is not centred on the entrance of the upper teaching block.
"""
from math import atan2,cos,hypot,pi,sin
from random import Random
import shapely as sh
from arbor import topiary
from foresteps import local,obstacle,boxwall
import plaza as s
from plaza import (GROUND,MID,EAST,EDGE,LOWER,ELBOW,NOTCH,NOTCH_E,FLAG_E,
                   HATCH_END,RETURN,SOUTH_FLIGHT,SIDEWAY)

L,R=-8.887,6.356
A,B=-72.349,-57.452
LOW=LOWER-.195


def box_junction(p):
    # Hand-worn ends and a slight skew between the two sides. Split
    # the diagonal paint into intact lengths separated by narrow gaps.
    rng=Random(7615)
    def line(a,b,w,h,split):
        x,y=a
        u,v=b[0]-x,b[1]-y
        d=hypot(u,v)
        for i in range(split):
            t=(i+.5)/split
            omit=.0 if split<2 else rng.choice((.004,.013,.028,.041))
            # A very slight difference prevents coincident diagonals.
            with p.at(x+u*t,y+v*t,GROUND+h,atan2(v,u)):
                p.top(0.,0.,0.,d/split-omit,w*rng.uniform(.902,1.04),"yellow")
    ab,bb,ba,aa=(L,B),(R,B-.033),(R-.129,A+.027),(L+.108,A)
    for p0,p1 in ((ab,bb),(bb,ba),(ba,aa),(aa,ab)):
        line(p0,p1,.113,.004,13)
    line(ab,ba,.112,.005,24)
    line(bb,aa,.109,.006,21)
    for x in (-7.48,-2.779,2.115):
        p.top(x,(LOWER+HATCH_END)*.5,GROUND+.0017,.014,LOWER-HATCH_END,"seam")
    for v in (-61.225,-66.279,-71.142):
        p.top((SOUTH_FLIGHT+EDGE)/2,v,GROUND+.0026,EDGE-SOUTH_FLIGHT,.014,"seam")


def south(c,p,f):
    # Keep a narrow L-shaped seat by the return. Its absence used to
    # make the first nine steps appear centred on the roof axis.
    edge=[(ELBOW,EAST),(ELBOW,NOTCH_E),(NOTCH,NOTCH_E),
          (NOTCH,FLAG_E),(RETURN,FLAG_E),(RETURN,NOTCH_E),(-30.293,NOTCH_E)]
    rim=sh.LineString(edge[:-1]).buffer(.116,cap_style="flat",join_style="mitre")
    p.prism(rim,MID-.282,MID+.146,"wall")
    f.prism(rim.buffer(.013,join_style="mitre"),MID+.146,MID+.191,"granite")
    for (x,y),(u,v) in zip(edge,edge[1:-1]):
        obstacle(c,(x+u)/2,(y+v)/2,hypot(u-x,v-y),.238,MID-.199,.411,atan2(v-y,u-x))
    # Rounded stone edge at the foot, at the same level as the road.
    arc=[(-31.315-1.361*cos(j*pi/20),LOW+1.361-1.361*sin(j*pi/20))
         for j in range(11)]
    foot=sh.LineString([(-32.676,-51.869),*arc,(ELBOW,LOW)])
    strip=foot.buffer(.127,cap_style="flat",join_style="mitre")
    p.prism(strip,GROUND-.311,GROUND+.198,"stone")
    f.prism(strip.buffer(.009),GROUND+.198,GROUND+.227,"granite")
    # Triangulate the bank between the two broken outlines. Set each
    # top vertex by the outline it belongs to, retaining the face under
    # the return and the narrow level grass strip under all five shrubs.
    terrace=sh.Polygon([*edge,(-32.676,-51.869),(-32.676,LOW+1.361),
                       (ELBOW,LOW+1.361)])
    start=len(p.vertices)
    p.prism(terrace,GROUND-.273,GROUND+.01,"turf1")
    for i in range(start,len(p.vertices)):
        x,y,z=p.vertices[i]
        u,v=s.local(x,y)
        if z>s.Z+GROUND-.004:
            h=MID-.071 if u>-30.34 and v>LOW+1.39 else GROUND+.086
            p.vertices[i]=(x,y,s.Z+h)
    p.prism([*arc,(ELBOW,LOW),(ELBOW,LOW+1.361)],
            GROUND-.268,GROUND+.086,"turf0")
    for l,r,b in ((-32.5,RETURN,NOTCH_E),(RETURN,NOTCH,FLAG_E),(NOTCH,ELBOW,NOTCH_E)):
        boxwall(c,l,r,LOW,b,GROUND-.191,MID+.168)
    for i,u in enumerate((-30.018,-25.732,-21.219,-16.959,-12.487)):
        with f.at(u,LOW+.884,GROUND+.084,.541+2.113*i):
            topiary(f,Random(7193+i),i%2)
    # Small inset cover marked by a rust coloured frame in 1-11 down.
    x,y=-12.723,-52.398
    with f.at(x,y,MID-.099):
        f.box(0.,0.,-.242,.671,1.238,.568,"stone")
        f.box(0.,0.,.056,.642,1.219,.077,"weatherbar")
        f.top(0.,0.,.096,.548,1.099,"terrace_tan")
        for i in (-1,1):f.top(0.,i*.477,.099,.125,.028,"iron")


def gardens(c,site):
    with local(c,"flag_bank") as p,local(c,"flag_margin",1) as f:
        south(c,p,f)
        north(c,p,f)
        verge(c,site,f)

def lip(v):
    if v<EAST:return GROUND+(MID-GROUND)*max(0.,(v-LOWER)/(EAST-LOWER))
    if v<s.CENTRE:return MID
    return MID*(1.-min(1.,(v-s.CENTRE)/(s.UPPER-s.CENTRE)))


def bank_z(u,v):
    a=EDGE+.289
    k=min(1.,max(0.,(u-a)/(SIDEWAY.hi-a)))
    return (1-k)*(lip(v)-.051)+k*(GROUND+.055)


def drape(p,poly,h,mat):
    # Clip at both landings and at the stair ends. A single quadrangle
    # from the top of the upper landing to the bottom stair would cut
    # through the approach and leave a triangular vertical face.
    stops=sorted({*poly.bounds[1::2],LOWER,EAST,s.CENTRE,s.UPPER})
    for a,b in zip(stops,stops[1:]):
        if a>=poly.bounds[3] or b<=poly.bounds[1]:continue
        count=max(1,round((b-a)/.396)) if abs(lip(a)-lip(b))>.02 else 1
        for i in range(count):
            y=a+(b-a)*i/count
            end=a+(b-a)*(i+1)/count
            for chunk in sh.get_parts(poly.intersection(sh.box(EDGE,y,SIDEWAY.hi+.3,end))):
                if chunk.area<1.e-6:continue
                k=len(p.vertices)
                p.prism(chunk,GROUND-.299,GROUND+.028,mat)
                for j in range(k+1,len(p.vertices),2):
                    x0,y0,_=p.vertices[j]
                    u,v=s.local(x0,y0)
                    p.vertices[j]=(x0,y0,s.Z+bank_z(u,v)+h)


def north(c,p,f):
    first,last=SIDEWAY.left,SIDEWAY.right
    a=EDGE+.278
    b=SIDEWAY.hi
    radius=1.684
    for y0,y1,sign in ((LOW,first,1.),(s.TOE,last,-1.)):
        # The straight sections along the teaching block bend towards
        # the low service lane, then return on either side of the flight.
        path=[(a,y0)]
        path+=[(b-radius+radius*sin(j*pi/20),
                y0+sign*radius*(1-cos(j*pi/20))) for j in range(11)]
        path.extend(((b,y1),(a,y1)))
        lawn=sh.Polygon(path)
        curb=lawn.intersection(sh.LineString(path).buffer(.192,cap_style="flat"))
        drape(p,lawn,.0,"turf2")
        drape(f,curb,.162,"stone")
        boxwall(c,a,b,*sorted((y0,y1)),GROUND-.021,.214)


def small_hedge(c,f,u1,v1,u2,v2,grade,width,height):
    from star_green import block
    from foresteps import KEY
    # Vegetation modules are copied with positive uniform scale. The
    # underlying curb is a continuous strip with a separate collision.
    length=hypot(u2-u1,v2-v1)
    yaw=atan2(v2-v1,u2-u1)
    n=round(length/.778)
    u,v=(u1+u2)/2,(v1+v2)/2
    ends=[grade(u1,v1),grade(u2,v2)]
    obstacle(c,u,v,length,width,min(ends)-.171,height+.271+abs(ends[1]-ends[0]),yaw)
    rng=Random(n*315+76)
    for i in range(n):
        t=(i+.5)/n
        u,v=u1+t*(u2-u1),v1+t*(v2-v1)
        x,y=s.world(u,v)
        z=grade(u,v)
        f.box(u,v,z+.012,length/n,width-.024,.146,"stone",yaw)
        f.box(u,v,z+.5*height,length/n,width*.868,height-.016,"hedge",yaw)
        q=c.part(KEY,"apronHedge"+str(round(width*100))+"_"+str(i%2))
        if not q.vertices:
            block(q,7631+i%2,1-i%2)
            q.vertices[:]=[(x0*.811,y0*width*.918,z0*height*1.585)
                           for x0,y0,z0 in q.vertices]
        c.instance(q,x,y,s.Z+z,s.ANGLE+yaw+(i%2)*pi,rng.uniform(.975,1.035))

def hanging(p,seed):
    # Short weeping canopies at the foot of the flight, below the
    # neighbouring road trees. Sample twigs at unequal radial distances.
    from arbor import spray
    rng=Random(seed)
    p.frustum(0.,0.,-.166,.103,.078,1.912,"bark",10)
    for k in range(11):
        a=k*2.399963
        u,v=cos(a),sin(a)
        r=rng.uniform(.82,1.198)
        z=rng.uniform(2.128,2.362)
        p.tube((0.,0.,1.281),(.399*u,.399*v,z),.064,"bark",8,end=.03)
        p.oval(.534*u,.534*v,z-.173,.597,.515,.517,"leaf1_0",8,5,rng,.247)
        for j in range(5):
            th=a+.63*(j-2)
            x,y=cos(th)*r,sin(th)*r
            d=rng.uniform(.418,1.115)
            prev=(.399*u,.399*v,z)
            for i in range(1,6):
                t=i*.2
                tail=(.399*u+.689*x*t,.399*v+.689*y*t,z+.202*t-1.347*d*t*t)
                p.tube(prev,tail,.02-.0025*i,"bark",5,end=.005)
                p.oval(*tail,.281,.263,.257,"leaf1_"+str(rng.randrange(2)),6,4,rng,.423)
                for j in range(7):spray(p,rng,tail,th+j*2.401,rng.randrange(1,4),1,.139)
                prev=tail


def verge(c,site,f):
    from foresteps import KEY
    from ribbons import cover
    # No continuous wall across the alignment of either lower stair.
    # The parallel pedestrian access to A is beyond the northern bed.
    def grade(u,v):
        return site.z(*s.world(u,v))+.163-s.Z
    p=c.part(KEY,"roadsideGrass")
    for a,b in ((-31.381,-9.717),(EDGE+.036,11.322)):
        poly=sh.Polygon([s.world(x,y) for x,y in ((a,HATCH_END),(b,HATCH_END),
                         (b,LOW+.012),(a,LOW+.012))])
        cover(site,p,poly,"turf2",.163)
    small_hedge(c,f,-10.178,LOW-.004,-10.121,HATCH_END+.174,grade,.79,.792)
    small_hedge(c,f,-10.349,HATCH_END+.32,-31.324,HATCH_END+.281,grade,.647,.687)
    small_hedge(c,f,7.497,LOW-.028,7.458,HATCH_END+.411,grade,.72,.764)
    small_hedge(c,f,7.661,HATCH_END+.312,11.358,HATCH_END+.331,grade,.668,.762)
    # 1-11 right. Retain the tree above the corner, but reduce the row
    # of large placeholder shrubs to a few distinct planting positions.
    for i,(u,v) in enumerate(((-10.744,-57.187),(8.383,-57.997),(-10.91,-71.058))):
        q=c.part(KEY,"curtainTree"+str(i%2))
        if not q.vertices:hanging(q,7694+i)
        z=grade(u,v)
        c.instance(q,*s.world(u,v,z),s.ANGLE+i*.821,(1.037,1.002,.921)[i])
        obstacle(c,u,v,.333,.343,z-.13,2.864)
    for i,(u,v,h) in enumerate(((-12.814,-63.937,.796),(-16.962,-66.016,.891),
                              (-22.265,-64.109,1.1),(-28.542,-68.573,.825))):
        q=c.part(KEY,"lowBall"+str(i%2))
        if not q.vertices:topiary(q,Random(7612+i),i%2)
        z=grade(u,v)
        c.instance(q,*s.world(u,v,z),s.ANGLE+i*.742,h)
        obstacle(c,u,v,1.872*h,1.978*h,z-.113,1.56*h)
