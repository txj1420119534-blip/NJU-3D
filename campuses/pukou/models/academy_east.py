"""The two-storey teaching courts adjoining A. Distances in metres.

Exterior edges combine 1-11, 2-07 and 198-2. The bridges, landings behind
them and tall trees screen much of the court. Treat those heights, door
locations and finishes as proposed, particularly below the upper gallery.
"""
from math import cos,sin,pi,atan2,hypot
from random import Random
import shapely as sh
import plaza as s
from foresteps import boxwall,local,obstacle,clipped_shrub
from masonry import coping
from details import sign

L,B,P,C=40.8,47.88,69.08,75.74
E,N,H=56.82,s.NORTH_END,8.136
A=s.END_BLOCK
Y=48.485
BACK=35.413
LOW=2.421
SLAB=2.682
LV=[(-.016,2.028),(3.832,5.782)]
FLOOR=s.GARDEN
CAP=7.176
GALLERY=10.687


def base(c,walls):
    # The two short flights extend one tread past the last nosing.
    edge=s.ARCHES[0].hi+s.ARCHES[0].tread
    with local(c,"east_floor") as p:
        p.block(A,76.38,-E,edge,s.GROUND-.324,s.LANE,"concrete")
        p.block(L,A,-E,-Y,s.GROUND-.328,s.LANE,"concrete")
        p.block(76.38,N,-E,-7.682,s.GROUND-.302,s.LANE,"concrete")
        p.block(A,76.38,edge,s.GALLERY_EDGE,s.GROUND-.293,FLOOR,"plaza2")
        p.block(33.821,A,-28.731,s.GALLERY_EDGE,s.GROUND-.293,FLOOR,"plaza2")
        p.prism([(33.821,-28.731),(A,-37.71),(A,-28.731)],
                s.GROUND-.326,FLOOR,"plaza2")
    with local(c,"court_joints",1) as f:
        for j in range(17):
            f.top(A+1.038+2.011*j,-31.106,FLOOR+.004,.017,7.173,"weatherbar")
        for j in range(4):
            f.top(59.347,-34.271+j*2.041,FLOOR+.005,33.971,.016,"smoke")
        for w in s.ARCHES:
            l,r,_,_=w.bounds()
            for a,b,z in [(-E,w.lo,s.LANE),(edge,-33.017,FLOOR)]:
                for i in (-1,1):
                    f.top((l+r)/2+i*(r-l)*.339,(a+b)/2,z+.003,.081,b-a,"slate")


def link_steps(c,p,f):
    from foresteps import slope
    l,r=s.BACK_STEPS
    for a,b in ((33.821,l.left),(l.right,r.left),(r.right,76.38)):
        p.block(a,b,s.GALLERY_EDGE,l.hi,s.GROUND-.21,FLOOR+.146,"stone")
        t=(l.hi+s.GALLERY_EDGE)*.5
        p.box((a+b)*.5,t,FLOOR+.331,b-a-.173,.94,.552,"hedge2")
        boxwall(c,a,b,s.GALLERY_EDGE,l.hi,s.GROUND,FLOOR+.643)
        n=max(1,round((b-a)/.434))
        rng=Random(n*247)
        for j in range(n):
            f.oval(a+(b-a)*(j+.5)/n,t,FLOOR+.565,.37,.467,.211,
                   "leaf1_"+str(j%3),8,3,rng,.145)
    for g in s.BACK_STEPS:
        for q in (g.left+.17,g.right-.17):
            foot=lambda v:(q,v,g.height(v))
            v,w=g.lo-.451,g.hi+.382
            at=lambda x:(q,x,g.height(x)+.909)
            for u in (v,g.lo+.238,g.hi-.247,w):f.tube(foot(u),at(u),.029,"rail",9)
            for i,j in zip((v,g.lo,g.hi),(g.lo,g.hi,w)):f.tube(at(i),at(j),.033,"metal",9)
            obstacle(c,q,(v+w)*.5,.094,w-v,s.LANE,1.547)
    slope(p,33.821,69.08,3.011,s.RAMP_END,s.GROUND-.31,s.GROUND-.31,
          s.LANE,s.GROUND,"concrete")
    for j in range(10):
        q=34.218+3.721*j
        f.panel([(q-.009,3.011,s.LANE+.003),(q+.009,3.011,s.LANE+.003),
                 (q+.009,s.RAMP_END,s.GROUND+.003),(q-.009,s.RAMP_END,s.GROUND+.003)],"smoke")


def pier(c,p,x,y,w,d,h=LOW):
    p.box(x,y,(s.LANE+h)/2,w,d,h-s.LANE+.053,"white_tile")
    p.box(x,y,(s.LANE-.034)/2,w+.012,d+.012,-s.LANE+.032,"sandstone")
    obstacle(c,x,y,w,d,s.LANE,h-s.LANE)


def passage(c,p,f,walls,k,l,r,flight):
    mid=(l+r)*.5
    x0,x1=flight.left,flight.right
    # The dark stripe on historical photos is the shadow below a solid
    # wall. A shallow return separates the lower membrane from the main roof.
    p.block(l,r,-E,-E+.461,LOW,CAP,"white_tile")
    p.block(l,r,-E+.421,-Y,LOW,SLAB,"pearl")
    p.block(l,r,-E+.419,-Y+.053,SLAB-.033,SLAB+.138,"bitumen")
    for u in (l+.104,r-.104):
        p.box(u,-(E+Y)/2,3.041,.24,E-Y,1.194,"cool_tile")
        f.box(u,-(E+Y)/2,3.661,.262,E-Y,.067,"stone")
    with f.at(0.,-E,0.):
        sign(f,k,mid,-.076,4.869,1.31,"iron",thick=.193)
        for q in (-.147,.151):
            f.tube((mid+q,.014,4.965),(mid+q,-.183,4.965),.019,"metal",7)
        f.box(mid,.112,CAP+.025,r-l,.375,.056,"stone")
    walls.face(p,0.,-Y,0,l,r,SLAB,H,LV[1:],[(mid,4.437,7)],guard=False,sash="iron")
    # Behind the first pair of jambs the opening narrows slightly.
    for x,d in [(x0-.112,-1.),(x1+.112,1.)]:
        off=.386 if k=="B" and d<0 else .257
        p.block(x-.1125,x+.1125,-50.466,-35.43,s.LANE-.121,LOW+.022,"cool_tile")
        # Close the reveal against the outer wall at each side of the stair.
        u0,u1=sorted([x,l if d<0 else r])
        if not (k=="B" and d<0):
            p.block(u0,u1,-50.478,-50.133,s.LANE-.121,LOW+.016,"cool_tile")
        obstacle(c,x,-42.948,.225,15.036,s.LANE,LOW-s.LANE)
        def guard(v):
            return (x-.214*d,v,flight.height(v)+.822)
        nodes=[-50.317,flight.lo-.5*flight.tread,flight.hi+.5*flight.tread,-47.78]
        for i,j in zip(nodes,nodes[1:]):
            f.tube(guard(i),guard(j),.033,"metal",9)
        for v in (-50.249,-49.557,-48.927,-47.89):
            u,_,z0=guard(v)
            f.tube((x-.052*d,v,z0-.081),(u,v,z0-.081),.018,"metal",7)
            f.tube((u,v,z0-.081),(u,v,z0),.018,"metal",7)
        f.box(x-.12*d,-39.21,.633,.067,1.6,2.409,"timber")
        f.box(x-.167*d,-39.21,1.075,.04,1.411,.8,"frost")
        for e in (49.85,44.11,36.45):
            f.box(x-off*.489*d,-e,1.766,.17,.295,.17,"metal")
            f.box(x-(off*.489+.034)*d,-e,1.756,.151,.23,.103,"beam")
    for e in s.PASSAGE_LAMPS:
        f.box((x0+x1)/2,-e,LOW-.057,1.221,.212,.074,"metal")
        f.box((x0+x1)/2,-e,LOW-.096,1.094,.161,.019,"beam")



def eaves(c,p,f,walls):
    bays=[]
    for u in (51.284,58.424,65.631):
        bays.extend([(u-1.326,1.829,3),(u+1.157,2.19,3)])
    for l,r,b in [(B,P,bays),(C,83.11,[(79.336,4.207,7)])]:
        walls.face(p,0.,-E,0.,l,r,s.GROUND,H,LV,b,skirting=-.016,seed=4,sash="iron")
        boxwall(c,l,r,-E,-BACK,s.GROUND,H)
        for v in (l+.149,r-.149):
            p.box(v,-(Y+E)*.5,(H+s.LANE)*.5,.298,E-Y,H-s.LANE,"cool_tile")
            p.box(v,-(Y+E)*.5,(s.LANE-.022)*.5,.302,E-Y,-s.LANE-.022,"sandstone")
    walls.face(p,0.,-E,0.,83.11,N,LOW,H,LV[1:],[(86.686,4.338,7)],guard=False,sash="iron")
    for x in (83.461,N-.411):
        pier(c,p,x,-E+.39,.747,.798)
    # The north face returns towards a second, smaller roof notch.
    walls.face(p,N,0.,pi/2,-E,-42.68,LOW,H,LV[1:],
               [(-53.303,4.239,7),(-46.058,4.245,7)],guard=False,sash="iron")
    pier(c,p,N-.417,-49.626,.796,.851)
    pier(c,p,N-.417,-43.078,.796,.851)
    p.block(82.928,83.247,-E,-42.724,s.GROUND,H,"white_tile")
    p.block(82.96,N,-42.899,-42.627,s.GROUND,H,"cool_tile")
    p.block(83.142,N,-42.637,-35.31,s.LANE,2.461,"cool_tile")
    boxwall(c,83.11,N,-42.891,-35.271,s.GROUND,H)
    for l,r,k,flight in [(L,B,"B",s.ARCHES[0]),(P,C,"C",s.ARCHES[1])]:
        passage(c,p,f,walls,k,l,r,flight)
    # Set the two large classrooms back from the window walls.
    for x in (48.047,68.933,75.881):
        pier(c,p,x,-E+.336,.426,.635)
    # Internal lightwell face. Eliminate a thin line of sky between wall
    # and canopy by continuing the wrapping course above the low walkway.
    walls.face(p,0.,-BACK,pi,-P,-B,s.GROUND,H,LV,
               [(-66.239,1.599,2),(-61.291,6.681,9),(-56.495,1.468,2),
                (-51.783,3.963,6)],skirting=-.016,seed=1,sash="iron")
    walls.face(p,0.,-BACK,pi,-83.11,-C,s.GROUND,H,LV,
               [(-79.22,4.367,7)],skirting=-.016,seed=6,sash="iron")
    for l,r in [(A,B),(P,C)]:
        if l==A:
            a,b,d=(l,-37.71),(47.824,-32.566),(51.002,-BACK)
        else:
            a,b,d=(65.379,-BACK),(66.841,-32.462),(76.38,-BACK)
        for m,n in ((a,b),(b,d)):p.girder(m,n,2.421,H,.319,"white_tile")
    # Three sides of the second recess. The roof photograph resolves
    # an upper window on the west face, but hides the ground floor.
    p.block(83.024,N,-35.641,-35.304,s.LANE,H,"cool_tile")
    p.block(N-.365,N,-42.728,-35.31,s.LANE,CAP,"white_tile")
    p.block(83.063,N-.156,-42.778,-35.384,SLAB-.02,SLAB+.151,"bitumen")
    walls.face(p,83.184,0.,pi/2,-42.68,-35.304,2.766,H,LV[1:],
               [(-39.12,4.157,7)],guard=False,sash="iron")
    # Ribbed drains and round clamps at the lowest corners.
    for x in (47.747,68.993,75.782,82.996):
        f.cyl(x,-E-.063,s.LANE,.061,7.99,"porcelain",9)
        for j in range(5):f.cyl(x,-E-.063,j*1.62-.56,.077,.045,"metal",8)


def felt(p,f):
    outline=sh.Polygon([(A,-37.71),(47.824,-32.566),(51.002,-BACK),
                        (65.379,-BACK),(66.841,-32.462),(76.38,-BACK),
                        (83.11,-BACK),(83.11,-42.68),(N,-42.68),(N,-E),
                        (C,-E),(C,-Y),(P,-Y),(P,-E),(B,-E),(B,-Y),(A,-Y)])
    # Join the membrane behind A after the side of the notch.
    inset=outline.buffer(-.103,join_style="mitre")
    joint=sh.box(A-.182,-Y+.077,A+.411,-37.75)
    slab=inset.union(joint).union(sh.box(A+.055,-Y-.001,B-.047,-Y+.235))
    p.prism(slab,SLAB-.261,SLAB,"pearl")
    p.prism(slab,7.51,7.875,"bitumen")
    p.block(83.015,83.211,-42.724,-35.318,2.441,2.782,"white_tile")
    for l,r in ((L,B),(P,C)):
        for u in (l,r):
            coping(f,u,-(Y+E)/2,H+.053,E-Y,pi/2)
        coping(f,(l+r)/2,-Y+.119,H+.048,r-l)
    for l,r in ((B,P),(C,N)):coping(f,(l+r)/2,-E+.134,H+.047,r-l)
    coping(f,N-.13,-(E+42.68)/2,H+.027,E-42.68,pi/2)
    for a,b in zip(outline.exterior.coords[:7],outline.exterior.coords[1:8]):
        coping(f,(a[0]+b[0])*.5,(a[1]+b[1])*.5,H+.028,
               hypot(b[0]-a[0],b[1]-a[1]),atan2(b[1]-a[1],b[0]-a[0]))
    # The strips turn at the inner returns. No long pieces over the notches.
    safe=outline.buffer(-.296,join_style="mitre")
    for j in range(27):
        y=-56.586+j*.941
        q=safe.intersection(sh.LineString([(42.,y),(91.,y)]))
        for part in sh.get_parts(q):
            if part.length>.122:f.girder(*part.coords,7.87,7.893,.027,"membrane")
    rng=Random(111902)
    for j in range(133):
        u,v=rng.uniform(42.871,89.),rng.uniform(-56.39,-32.)
        if safe.contains(sh.Point(u,v).buffer(.644)):
            f.top(u,v,7.878,rng.uniform(.246,.927),rng.uniform(.36,.907),
                  "membrane" if j%5==0 else "tar")


def block(c,walls):
    base(c,walls)
    roof_fittings(c)
    with local(c,"east_wing") as p,local(c,"east_details",1) as f:
        felt(p,f)
        eaves(c,p,f,walls)
    spine(c,walls)


def spine(c,walls):
    """The double line of small west windows measures about 3.4 m per floor.

    The shaded service strip beneath the raised part is not a surveyed
    through-passage. Leave the space open at both ends pending a plan.
    """
    a,b,x,y=34.31,69.08,-7.688,2.362
    floor,h=1.661,GALLERY
    with local(c,"garden_gallery") as p,local(c,"garden_detail",1) as f:
        p.block(a,b,x,y,floor,2.023,"cool_tile")
        p.block(a,b,x+.292,y-.278,5.778,6.017,"cool_tile")
        p.block(a,b,x+.192,y-.172,h-.472,h-.229,"bitumen")
        boxwall(c,a,b,x,y,floor,h)
        lv=[(3.87,5.541),(7.331,8.985)]
        left=[(-u,1.079,2) for u in [63.135,61.098,56.149,53.926,49.03,46.891,41.917,39.637]]
        walls.face(p,0.,y,pi,-b,-a,floor,h,lv,left,guard=False,sash="iron")
        right=[]
        for u in (37.773,44.81,51.861,58.898,65.788):
            right.extend([(u-1.518,1.645,2),(u+1.079,2.59,4)])
        walls.face(p,0.,x,0.,a,b,floor,h,lv,right,guard=False,sash="iron")
        for n in (39.995,47.058,54.095,61.132):
            f.box(n,x-.051,4.913,1.647,.112,.972,"cool_tile")
            f.box(n,x-.114,4.921,1.506,.047,.897,"rail")
            for i in range(10):
                f.box(n,x-.169,4.566+.079*i,1.527,.101,.027,"slate")
        for i in range(1,5):
            u=a+(b-a)*i/5
            f.cyl(u,x-.135,floor-.082,.069,h-floor+.095,"metal",9)
            for j in range(5):f.cyl(u,x-.135,2.217+1.674*j,.09,.079,"porcelain",9)
        for i in range(7):
            u=a+1.58+5.235*i
            f.cyl(u,(x+y)/2,h-.248,.066,.376,"stone",9)
            f.cyl(u,(x+y)/2,h+.128,.147,.136,"rail",10)
        coping(f,(a+b)/2,x+.13,h+.057,b-a)
        # The second and third storeys end at the south tower on axis.
        p.block(a,a+.331,x,y,floor,h,"cool_tile")
        for u in (a+.172,b-.167):
            p.box(u,(x+y)*.5,h-.054,.368,y-x,.144,"stone")
        p.block(33.821,69.08,s.BACK_STEPS[0].hi,3.011,s.GROUND-.276,s.LANE,"concrete")
        link_steps(c,p,f)
        for x0 in (35.108,42.006,49.044,56.037,62.902,68.311):
            pier(c,p,x0,-6.793,.584,.579,floor)
            pier(c,p,x0,-.326,.589,.586,floor)
        p.block(40.791,62.987,-4.167,-.01,s.LANE,floor,"wall")
        boxwall(c,40.791,62.987,-4.167,-.01,s.LANE,floor)
        for n in (42.141,49.141,57.077,61.318):
            with f.at(n,.06,s.LANE,pi):
                f.box(0.,0.,1.19,1.917,.14,2.405,"iron")
                for i in (-1,1):
                    f.box(i*.463,-.112,1.139,.855,.087,2.233,"teal")
                    f.box(i*.463,-.19,1.552,.722,.082,.774,"pane0")
                    f.box(i*.114,-.247,.93,.06,.102,.229,"metal")
        for i in range(7):
            u=35.934+i*5.244
            f.box(u,.993,floor-.067,.198,1.304,.097,"beam")
            f.box(u,-5.432,floor-.067,.198,1.304,.097,"beam")
        # Six-sided roof pavilion at the east end of the high wing.
        shape=[(86.746,-5.094),(86.747,-8.96),(83.211,-8.96),
               (79.379,-5.281),(79.379,-1.31),(82.916,-1.31)]
        p.prism(shape,17.46,19.811,"white_tile")
        p.prism(shape,19.811,19.937,"tar")
        for v,w in zip(shape,shape[1:]+shape[:1]):
            p.girder(v,w,19.898,20.202,.244,"white_tile")
            f.girder(v,w,20.202,20.274,.309,"porcelain")
        for j in range(4):
            walls.ac(f,71.317,1.131+j*9.13,17.591,pi/2)


def roof_fittings(c):
    """Circular caps and raised duct heads, from the 1-11 roof view.

    198-2 showed a smooth pale roof. Use the darker patched appearance
    in the more recent VR. Do not infer openings through the hall ceiling.
    """
    rng=Random(81962)
    z=7.874
    with local(c,"weathering",1) as f:
        measured=[(22.29,38.75),(22.14,45.30),(26.44,43.06),(28.82,52.25),
                  (31.19,47.67),(35.80,45.55),(35.65,52.09)]
        for k,(x,y) in enumerate(measured):
            r=.731+(k%2)*.039
            f.cyl(x,-y,z-.021,r+.097,.058,"tar",24)
            f.cyl(x,-y,z+.029,r,.142,"membrane",24)
            f.cyl(x,-y,z+.162,r-.05,.045,"tar" if k==0 else "slate",24)
            f.cyl(x,-y,z+.192,r-.117,.035,"bitumen" if k==0 else "membrane",24)
            f.box(x,-y,z+.229,1.335,.061,.037,"tar",.052)
            for j in range(8):
                a=pi*j/4
                f.cyl(x+(r-.074)*cos(a),-y+(r-.074)*sin(a),z+.195,.027,.034,"rail",6)
        for x,y,d in ((28.81,38.97,1.641),(26.58,38.93,1.513),(37.85,42.965,1.633)):
            f.box(x,-y,z+.453,1.714,d,.956,"bitumen")
            f.box(x,-y,z+.997,1.863,d+.167,.218,"tar")
            f.box(x,-y,z+1.113,1.836,d+.161,.065,"membrane")
            for a in (-1,1):
                f.box(x+a*.862,-y,z+.473,.033,d-.165,.673,"black")
                for j in range(6):
                    f.box(x+a*.887,-y,z+.176+j*.111,.042,d-.113,.028,"iron")
        for u in (24.37,28.899,33.16,37.221):
            for e in (38.573,43.409,48.491,53.351):
                if u>37 and e<45:continue
                if min(hypot(x-u,y-e) for x,y in measured)<1.21:continue
                f.box(u,-e,z+.103,.487,.461,.213,"tar")
                f.box(u,-e,z+.236,.542,.537,.094,"seam")
        # Short transverse patches on the long strips of roofing felt.
        for i in range(22):
            u=21.426+(i%6)*3.273
            for j in range(4):
                e=36.976+(i//6)*4.663+j*1.026
                if u>35.199 and e<38.:continue
                f.top(u,-e,z+.004,rng.uniform(1.51,3.288),rng.uniform(.431,.921),
                      "membrane" if rng.random()<.26 else "tar")
        for y in (13.071,18.578,23.372):
            x=26.184+.83*cos(y)
            f.box(x,-y,H+.083,1.117,1.148,.953,"tar")
            f.box(x,-y,H+.64,1.263,1.293,.177,"rail")
        for y in (20.376,26.271):
            f.box(25.814,-y,8.113,4.518,.871,.539,"bitumen")
