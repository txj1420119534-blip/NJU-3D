"""Paving and garden edge below A. Heights are provisional.

Coordinates in the plan are (north, east), opposite in handedness to
plaza.py. Reflect the second coordinate at the last step.
"""
from math import atan2,cos,sin,pi,hypot
from random import Random
import shapely as sh
import plaza as s
from plaza import bank,SIDEWAY,NORTH_WALL,GROUND,EAVE,END_BANK,PATH_EDGE
from foresteps import local,clipped_shrub,obstacle
from arbor import canopy


def patch(p,u,t,l,r,m):
    # Two straight planar regions meet a warped junction between them.
    # Use an explicit grid to keep agreement with the bilinear walk height.
    n=14 if (u<s.NORTH_WALL or t>s.NORTH_END) and l<END_BANK else 1
    k=26 if n>1 else 1
    pts=[]
    for i in range(n+1):
        x=u+(t-u)*i/n
        for j in range(k+1):
            y=r-(r-l)*j/k
            pts.append((x,-y,bank(x,y)))
    count=len(pts)
    pts.extend((x,y,GROUND-.294) for x,y,z in pts[:])
    faces=[]
    for i in range(n):
        for j in range(k):
            a=i*(k+1)+j
            f=(a,a+k+1,a+k+2,a+1)
            faces.extend((f,tuple(x+count for x in f[::-1])))
    ends=([i*(k+1) for i in range(n)]+[n*(k+1)+j for j in range(k)]+
          [i*(k+1)+k for i in range(n,0,-1)]+list(range(k,0,-1)))
    for a,b in zip(ends,ends[1:]+ends[:1]):faces.append((a,a+count,b+count,b))
    p.add(pts,faces,m)


def line(p,a,b,width,m,lift=.004):
    u,e=a
    v,d=b
    L=hypot(v-u,d-e)
    a,b=(d-e)/L*width*.5,(u-v)/L*width*.5
    def at(t,k):
        x=u+t*(v-u)+a*k
        y=e+t*(d-e)+b*k
        return x,-y,bank(x,y)+lift
    n=int(L/.42)+1
    for i in range(n):
        p.panel([at(i/n,-1),at((i+1)/n,-1),at((i+1)/n,1),at(i/n,1)],m)

def lawn(p,shape):
    # Use small patches at the warped north end, larger ones on the planar side.
    from shapely.affinity import scale
    poly=scale(shape,1.,-1.,origin=(0.,0.))
    a=len(p.vertices)
    p.prism(poly,0.,.093,"turf2")
    for i in range(a,len(p.vertices)):
        x,y,z=p.vertices[i]
        u,v=s.local(x,y)
        p.vertices[i]=(x,y,bank(u,-v)+z-.024)


def edging(c,p,f,contour,seed,thick=.398):
    rng=Random(seed)
    for a,b in zip(contour,contour[1:]):
        length=hypot(b[0]-a[0],b[1]-a[1])
        if length<.018:continue
        count=max(1,round(length/.83))
        angle=atan2(a[1]-b[1],b[0]-a[0])
        for j in range(count):
            fac=(j+.5)/count
            x,y=a[0]*(1-fac)+b[0]*fac,a[1]*(1-fac)+b[1]*fac
            lo=bank(x,y)
            p.box(x,-y,lo+.084,length/count+.017,thick+.12,.179,"stone",angle)
            p.box(x,-y,lo+.363,length/count+.024,thick,.472,"hedge",angle)
            for k in (-1,1):
                u=length/count*.201*k
                f.oval(x+u*cos(angle),-y+u*sin(angle),lo+rng.uniform(.512,.563),
                       .267,.225,.132,"leaf0_"+str(rng.randrange(3)),7,4,rng,.12)
        mid=[(i+j)/2 for i,j in zip(a,b)]
        obstacle(c,mid[0],-mid[1],length,thick+.066,GROUND,1.53,angle)


def arch(c,p,f,u,e,lens=1.):
    z=bank(u,e)+.003
    p.cyl(u,-e,z-.039,.145,.263,"slate",12)
    f.frustum(u,-e,z+.122,.103,.063,5.123*lens,"metal",10)
    with f.at(u,-e,z+5.115*lens,0.):
        f.tube((0.,0.,0.),(.035,-.26,.284),.049,"metal",8)
        f.box(.037,-.451,.316,.25,.583,.119,"teal")
        f.box(.038,-.498,.254,.181,.387,.048,"ivory")
    obstacle(c,u,-e,.218,.219,z,4.971*lens)


class Trees:
    def __init__(self,c):
        self.c=c
        self.m={}

    def plant(self,u,e,kind,scale,yaw,base=None):
        if kind not in self.m:
            m=self.c.part("teaching",f"lane_tree{kind}",1)
            canopy(m,Random(511+kind),kind,True)
            self.m[kind]=m
        z=bank(u,e) if base is None else base
        self.c.instance(self.m[kind],*s.world(u,-e,z+.013),yaw,scale)
        obstacle(self.c,u,-e,.338*scale,.338*scale,z,2.76*scale)


def round_hedge(c,p,f,u,v,left,right,radius,seed):
    bottom=left
    turf=sh.box(u,bottom,v,right).buffer(-radius).buffer(radius,quad_segs=7)
    lawn(p,turf)
    d=right-radius
    contour=[(u,left+.471),(u,d)]
    contour.extend([(u+radius-radius*cos(t*pi/16),d+radius*sin(t*pi/16))
                    for t in range(1,9)])
    contour.append((v-radius,right))
    contour.extend([(v-radius+radius*sin(t*pi/16),d+radius*cos(t*pi/16))
                    for t in range(1,9)])
    contour.append((v,left+.519))
    edging(c,p,f,contour,seed,.457)


def fencing(c,p,f):
    # A low rail and sloping well beneath the middle row of windows.
    # Its depth cannot be recovered from the historical east photograph.
    u,v,e=48.297,68.575,59.458
    y=bank(50.,e)
    p.block(u,v,-e,-56.87,y-.174,y+.191,"sandstone")
    for a,b in ((u+.147,v-.126),):
        f.box((a+b)/2,-e+.043,y+.899,b-a,.046,.052,"iron")
        f.box((a+b)/2,-e+.043,y+.342,b-a,.035,.036,"iron")
        for j in range(125):
            x=a+(b-a)*j/124
            d=.057 if j%7==0 else .025
            f.box(x,-e+.046,y+.578,d,d,.686,"iron")
        for x in (a,b):
            f.box(x,-e+1.288,y+.905,.055,2.494,.056,"rail")
            for j in range(15):
                f.box(x,-e+.058+.17*j,y+.581,.038,.034,.714,"iron")
        for j in range(15):
            x=a+(j+.5)*(b-a)/15
            f.box(x,-e+1.279,y+.216,1.332,2.285,.102,"iron")
            f.box(x,-e+1.256,y+.262,1.252,2.172,.044,"sky_glass")
            f.box(x,-e+1.269,y+.293,1.277,.055,.037,"metal")
    obstacle(c,(u+v)*.5,-e+1.32,v-u,2.672,y,1.091)


def bicycles(c,f,walls):
    from bike_street import bicycle
    # The wheels share the road camber. The ground falls to the east.
    from math import atan
    for j in range(11):
        if j in (4,9):continue
        t=2.043 if j%3 else 1.877
        e=59.439+j*.716
        u=75.416+.068*(j%4)
        z=bank(u,e)
        walls.repeat(f,"pedal_cycle"+str(j%3),(u,-e,z-.0022,t),bicycle,
                     ["teal","iron","silver"][j%3],
                     atan(cos(t)*(s.LANE-GROUND)/(END_BANK-EAVE)))
    obstacle(c,75.478,-63.031,2.034,8.328,GROUND,2.244)


def gardens(c,p,f,walls,trees):
    # The western half of island two is behind a narrow glazed well.
    round_hedge(c,p,f,48.093,68.833,59.861,70.942,3.85,712)
    round_hedge(c,p,f,76.839,86.849,58.536,70.798,4.82,913)
    lawn(p,sh.box(85.,58.924,90.133,62.05))
    edging(c,p,f,[(86.849,63.644),(87.106,62.414),(87.851,62.075),
                  (89.988,62.075),(94.94,62.075),(97.929,62.139)],919,.43)
    # Split the north end at the grade change. The small slab termination
    # under the last hedge follows the same ruled field as the pavement.
    for i in range(12):
        u=90.133+i*.646
        lawn(p,sh.box(u,58.924,u+.646,62.05))
    fencing(c,p,f)
    bicycles(c,f,walls)
    arch(c,p,f,51.317,68.531)
    arch(c,p,f,79.244,68.396,.929)
    for j,(a,b,k,t) in enumerate([(50.705,63.016,1,.792),(55.152,66.891,0,.84),
            (59.534,62.345,1,.638),(62.911,67.039,1,.682),(66.817,62.673,0,.59),
            (79.885,63.244,0,.679),(83.593,61.027,1,.541),(82.722,65.369,1,.759),
            (88.931,60.515,0,.853),(93.677,60.475,0,.688),(96.324,60.468,1,.458)]):
        trees.plant(a,b,k,t,1.74*j+.775)
    for j,(u,e) in enumerate([(49.939,65.388),(52.373,67.816),(54.965,62.14),
              (59.653,69.127),(64.241,64.481),(66.747,66.172),(65.717,61.242),
              (78.461,61.261),(79.24,65.126),(82.119,68.131),(85.21,61.374)]):
        z=bank(u,e)
        walls.repeat(f,"lane_tuft"+str(j%2),(u,-e,z+.069,1.831*j),
                     clipped_shrub,0.,0.,0.,.93,1.485,1289+j%2)
        obstacle(c,u,-e,1.694,1.711,z,1.58)
    for u in (44.387,72.382,89.883,95.34):
        for j in (-1,1):
            line(f,(u+j*2.692,56.91),(u+j*2.692,73.138),.019,"smoke")
        for i in range(4):
            line(f,(u-2.658,59.814+i*3.758),(u+2.658,59.814+i*3.758),.016,"seam")
    for a,b in ((s.LOWER*-1.,-s.DOCK+2.74),(-s.DOCK-2.74,-s.TOE)):
        rng=Random(round(a*131))
        n=int((a-b)/.436)
        for j in range(n):
            u=18.419+rng.uniform(-.08,.08)
            v=b+(j+.5)*(a-b)/n
            f.oval(u,-v,s.LANE+rng.uniform(.468,.561),.741,.37,.172,
                   "leaf1_"+str(rng.randrange(3)),8,4,rng,.13)
    inner_grove(c,p,f,walls,trees)


def inner_grove(c,p,f,walls,trees):
    z=s.GARDEN
    poly=sh.box(37.922,-27.731,72.451,-11.312).buffer(-2.156).buffer(2.156,quad_segs=5)
    p.prism(poly,z-.187,z+.127,"turf2")
    edge=poly.buffer(.169)
    p.prism(edge.difference(poly),z-.05,z+.182,"stone")
    for u,v in [(40.591,21.993),(43.48,16.016),(46.465,23.683),
                (49.893,17.624),(54.771,22.476),(58.821,15.531),
                (61.045,22.979),(65.433,17.278),(68.571,22.282)]:
        trees.plant(u,v,int(u*19)%2,1.17+.109*sin(u),v,z+.067)
    for j in range(11):
        u,v=42.234+2.704*j,25.926+.38*cos(j)
        walls.repeat(f,"inner_hedge"+str(j%2),(u,-v,z+.142,1.157*j),
                     clipped_shrub,0.,0.,0.,1.221,1.714,871+j%2,1)
        obstacle(c,u,-v,2.082,2.238,z,1.81)
    for i in range(4):
        u=44.26+7.371*i
        for j in (-1,1):
            f.box(u+.636*j,-28.148,z+.252,.149,.439,.504,"stone")
        for j in range(4):
            f.box(u,-28.353+j*.135,z+.479,1.891,.107,.061,"timber")
        obstacle(c,u,-28.154,1.924,.618,z,.556)
    for l,r,e in [(37.99,68.936,9.717),(37.757,72.836,10.931)]:
        f.top((l+r)*.5,-e,z+.004,r-l,.071,"smoke")


def east(c,walls):
    trees=Trees(c)
    with local(c,"grade") as g:
        for a,b in ((SIDEWAY.hi,NORTH_WALL),(NORTH_WALL,s.NORTH_END),(s.NORTH_END,s.NORTH_TOE)):
            patch(g,a,b,EAVE,END_BANK,"concrete")
            patch(g,a,b,END_BANK,PATH_EDGE,"walk")
        patch(g,s.NORTH_END,s.NORTH_TOE,s.NORTH_BOUND,EAVE,"concrete")
    with local(c,"east_lane") as p,local(c,"hedges",1) as f:
        # Separation from the earlier yellow cross and the doorway stairs.
        p.block(11.322,SIDEWAY.hi,-PATH_EDGE,-EAVE,GROUND-.288,GROUND+.041,"turf0")
        # The full southern edge of this bed belongs to step_garden.
        for e in (65.75,69.58):
            for j in range(6):
                x=12.921+j*.754
                line(f,(x,e),(x+.453,e),.054,"yellow")
        for a in (13.109,15.54):
            line(f,(a,65.75),(a+2.21,69.58),.051,"yellow")
        # VR shows two pairs of granite bollards offset in depth. Keep
        # the opening in the middle, and the four feet out of the avenue.
        for u,e in [(13.184,71.061),(13.939,71.565),(16.61,71.666),(17.254,70.882)]:
            z=bank(u,e)
            p.cyl(u,-e,z-.041,.272,.131,"granite",16)
            p.cyl(u,-e,z+.043,.161,.086,"stone",12)
            p.oval(u,-e,z+.286,.249,.249,.242,"granite",16,8)
            obstacle(c,u,-e,.499,.499,z,.617)
        edging(c,p,f,[(11.971,57.801),(11.971,69.262),(11.746,70.319),(11.314,71.006)],518)
        # 1-04 b shows the blue lamp against foliage. The old crown
        # covered the lens and both uprights. Set the nearer tree back
        # into the bed and leave the slim lower trunk visible behind it.
        for j,(u,e,k,t) in enumerate([(9.414,65.018,1,.561),(10.323,68.694,0,.749)]):
            trees.plant(u,e,k,t,j*2.719,GROUND+.0634)
        # First garden. Set the circular returns inside the avenue's
        # existing edge and out of the south and north doorway aprons.
        lawn1=sh.box(18.727,58.331,33.224,70.991).buffer(-2.506).buffer(2.506,quad_segs=5)
        lawn(p,lawn1)
        contour=[(18.66,58.787),(18.66,66.757)]
        contour.extend([(22.845-4.185*cos(t*pi/16),66.757+4.185*sin(t*pi/16))
                        for t in range(1,9)])
        contour.append((29.472,70.942))
        contour.extend([(29.472+3.848*sin(t*pi/16),67.094+3.848*cos(t*pi/16))
                        for t in range(1,9)])
        contour.append((33.32,58.996))
        edging(c,p,f,contour,812)
        for j,(u,e,k,t) in enumerate([(23.681,62.93,0,.973),(27.215,66.146,1,.91),
              (30.363,60.812,0,.795),(21.677,67.811,1,.562),(30.141,67.669,1,.48)]):
            trees.plant(u,e,k,t,j*1.599)
        arch(c,p,f,21.486,69.749)
        for j in range(6):
            u,e=19.771+j*.147,59.601+1.449*j
            z=bank(u,e)
            walls.repeat(f,"lane_tuft"+str(j%2),(u,-e,z,1.327*j),
                         clipped_shrub,0.,0.,0.,.93,1.485,1289+j%2)
            obstacle(c,u,-e,1.52,1.535,z,1.5)
        for u in (34.04,41.166):
            line(f,(u,57.22),(u,70.913),.012,"stone")
        for e in [59.13,62.734,66.336,69.911]:
            line(f,(33.875,e),(42.091,e),.014,"seam")
        gardens(c,p,f,walls,trees)
    return trees
