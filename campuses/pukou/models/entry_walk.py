"""Platform, short flight and a path from each low-court loggia."""
from math import ceil,pi,cos,atan2
import numpy as np
import shapely as sh
from ribbons import ground,triangulate
import gables as g
import student_paths as a
import student_entries as e


def grade(xy,faces,z,target,join,limit=.153):
    """Project the design onto a feasible surface, retaining exact joints.

    Very thin triangles can cross the start of a grade transition almost
    tangentially. Bound the 2D gradient of every triangle, including those
    at the corners of the long apron, without lifting street-side vertices.
    """
    t=xy[faces]
    transform=np.linalg.inv(t[:,1:]-t[:,:1])@np.array([[-1.,1.,0.],[-1.,0.,1.]])
    tilt=transform@target[faces][...,None]
    if np.max(np.linalg.norm(tilt,axis=1))<=limit:return target
    from scipy.optimize import linprog
    from scipy.sparse import csr_matrix,eye,bmat
    total=len(z)
    turns=np.arange(12)*(pi/6)
    proj=np.c_[np.cos(turns),np.sin(turns)]@transform
    mat=csr_matrix((proj.ravel(),(np.arange(len(faces)*12).repeat(3),
                                 np.repeat(faces,12,axis=0).ravel())),shape=(len(faces)*12,total))
    unit=eye(total)
    # Linear L1 fit and an inscribed twelve-sided slope bound.
    A=bmat([[mat,None],[unit,-unit],[-unit,-unit]],format="csr")
    rhs=np.r_[np.full(mat.shape[0],limit*cos(pi/12)),target,-target]
    bounds=[(v,v) if fixed else (u+.038,None) for u,v,fixed in zip(z,target,join)]
    solution=linprog(np.r_[np.zeros(total),np.ones(total)],A_ub=A,b_ub=rhs,
                     bounds=bounds+[(0.,None)]*total,method="highs-ds")
    if not solution.success:raise ValueError(("Apron",solution.message))
    return solution.x[:total]


def plaza(c,s,i,data):
    public=a.patches()[0]
    approach=e.forecourt(i)
    s.reserve.append(approach.buffer(1.05))
    patch=approach.difference(public)
    if patch.geom_type!="Polygon":raise ValueError(("Disconnected forecourt",i))
    xy,faces=triangulate(s,patch.segmentize(1.161))
    z=ground(s,xy)
    leg=sh.distance(public,sh.points(xy))
    # Preserve the shelf on the entire block. Drop gradually toward
    # the road instead of following the short bank, especially at 6.
    datum=g.plinth(i)-e.FALL
    height=np.full(len(z),datum)
    for j,_,line in e.routes(i):
        start,end=np.array(line.coords)
        direction=(end-start)/line.length
        d=(xy-start)@direction
        side=(xy-start)@np.array([-direction[1],direction[0]])
        mask=(d>.955)&(abs(side)<1.5)
        # Distance back to the road for each strip, varying around a bend.
        pitch=np.maximum(.01,d[mask]-.92)
        w=pitch/(pitch+leg[mask])
        lip=sh.get_coordinates(sh.shortest_line(sh.points(xy[mask]),public))[1::2]
        height[mask]=datum+w*(ground(s,lip)+a.LEVEL-datum)
    height=np.maximum(z+.051,height)
    height[leg<.001]=z[leg<.001]+a.LEVEL
    height=grade(xy,faces,z,height,leg<.001)
    pos=np.c_[xy,height]
    data["aprons"].append([*patch.bounds,pos[faces].tolist()])
    p=c.part(a.KEY,"approach"+str(i))
    p.add(pos.tolist(),faces.tolist(),"flag_light" if i in (2,4,5) else "flag_grey")
    pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,idx,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
    q=c.part(a.KEY,"foundations")
    feet=np.c_[xy,z-.197]
    for b,d in pairs[idx[count==1]]:
        if leg[b]<.001 and leg[d]<.001:continue
        q.panel([pos[b],feet[b],feet[d],pos[d]],"cap_cold")


def step(c,i,j,k,mid,data):
    x,y=g.place(i,j,mid,e.FOOT)
    H=g.plinth(i,j)
    # Read the three support heights on the already drawn pavement.
    h=[e.height(data,*g.place(i,j,mid+u,e.FOOT)) for u in (-.773,0.,.773)]
    if None in h:raise ValueError(("No bottom landing",i,j,k,h))
    rise=H-h[1]
    count=max(1,round(rise/.154),ceil(rise/(.194-max(0.,h[1]-min(h)))))
    riser=rise/count
    if not .066<riser<.196 or count>7:raise ValueError(("Riser",i,j,k,h,H,count))
    data["ports"].append([i,j,k,x,y,H,count,riser])
    name=f"home{i:02}"
    stair=c.part(name,"stoops")
    strip=c.part(name,"thresholds",1)
    side=e.WIDTH*.5
    with stair.at(x,y,H,g.ANGLE), strip.at(x,y,H,g.ANGLE):
        for n in range(count):
            far=-e.STAIR*n
            near=far-e.STAIR if n!=count-1 else e.BEGIN-e.FOOT
            top=(n+1-count)*riser
            stair.block(-side,side,near,far,-rise-.612,top-.043,"cap_cold")
            stair.block(-side-.011,side+.011,near,far,-.043+top,top,"stair")
            strip.box(0,far-.007,top-.021,e.WIDTH+.028,.023,.039,"stone")
            for dy in (.055,.078):
                strip.top(0,far-dy,top+.0018,e.WIDTH-.131,.008,"joint")
            for edge in (-1.,1.):
                a=edge*(side+.062)
                strip.box(a,(far+near)*.5,top-.108,.101,far-near,.312,"bluebrick2")
                strip.box(a,(far+near)*.5,top+.054,.114,far-near,.028,"stone")
        # Worn sill and a low drain. Keep 1.5 m clear between handrails.
        strip.box(0,e.BEGIN-e.FOOT+.111,.003,e.WIDTH-.031,.138,.006,"weatherbar")
        for t in (-.304,.304):
            strip.box(t,e.BEGIN-e.FOOT+.114,.006,.014,.137,.004,"joint")
        if count>2:
            for sign in (-1,1):
                u=sign*(side+.043)
                a=(u,-.148,riser-rise+.887)
                b=(u,-(count-1)*e.STAIR-.148,.887)
                for pt in (a,b):strip.tube(pt,(*pt[:2],pt[2]-.839),.022,"rail",9)
                strip.tube(a,b,.026,"rail",10)
                strip.tube(b,(u,e.BEGIN-e.FOOT+.318,.887),.026,"rail",10)
                strip.tube((u,e.BEGIN-e.FOOT+.318,.887),(u,e.BEGIN-e.FOOT+.318,.059),.022,"rail",9)
    c.obstacle(name,*g.place(i,j,mid,5.822),1.716,.124,H-.154,2.637,g.ANGLE)
    with strip.at(*g.place(i,j,mid,0.),H,g.ANGLE):
        for side in (-1,1):
            # Scuff guards on the return walls and a dark reveal at the door.
            strip.box(side*1.114,7.147,.099,.053,2.873,.197,"bluebrick4")
            strip.box(side*1.114,7.142,.201,.059,2.886,.021,"slate")
            strip.box(side*.842,5.746,1.223,.061,.177,2.454,"copper")
            strip.box(side*.392,5.863,.204,.722,.012,.203,"rail")
            for r in (1.069,1.877):
                strip.box(side*.392,5.869,r,.509,.022,.025,"brushed")
            for r in (.151,.633):
                strip.box(side*r,5.869,1.473,.022,.022,.839,"brushed")
        strip.box(0.,5.731,2.435,1.739,.151,.064,"copper")
        strip.box(0.,5.705,2.637,1.721,.108,.344,"frost")
        strip.box(0.,5.725,2.824,1.741,.158,.041,"copper")
        for x in (-.831,-.31,.31,.831):
            strip.box(x,5.771,2.636,.036,.044,.367,"rail")
        strip.box(.949,5.776,1.233,.135,.094,.219,"dark")
        strip.box(.949,5.828,1.244,.094,.016,.128,"slate")
        strip.box(.949,5.841,1.297,.049,.009,.015,"mint")
        # Cable casing from the header to the ceiling fixture.
        soffit=g.STOREY[i]-.145
        strip.box(0,6.884,soffit-.012,.029,2.302,.028,"slate")
        strip.block(-.083,.083,6.993,7.129,min(3.002,soffit-.068),soffit+.002,"rail")


def guards(c,data):
    p=c.part(a.KEY,"handrails")
    def rail(line,close=True):
        n=ceil(line.length/1.334)
        stations=np.linspace(0.,line.length,n+1)
        xy=sh.get_coordinates(sh.line_interpolate_point(line,stations))
        levels=[e.height(data,x,y) for x,y in xy]
        if None in levels:raise ValueError(("Post off walk",line,levels))
        span_stations=len(xy) if close else len(xy)-1
        for (x,y),z in zip(xy[:span_stations],levels):
            p.box(x,y,z+.039,.124,.124,.089,"iron")
            p.cyl(x,y,z+.064,.03,.978,"gunmetal",9)
        for (x,y),(u,v),z,h in zip(xy,xy[1:],levels,levels[1:]):
            span=np.hypot(x-u,y-v)
            for level,radius in ((.172,.014),(.882,.014),(1.032,.031)):
                p.tube((x,y,z+level),(u,v,h+level),radius,"teal",8)
            bars=ceil(span/.133)
            for j in range(1,bars):
                f=j/bars
                p.cyl(x+(u-x)*f,y+(v-y)*f,z+(h-z)*f+.169,.012,.72,"gunmetal",6)
            c.obstacle(a.KEY,(x+u)/2,(y+v)/2,span,.093,min(z,h)-.062,
                       1.135+abs(z-h),atan2(v-y,u-x))
    # Outboard return above the bank east of block 1. The ground level
    # on the north side is about 0.9 m below the pavement at the corner.
    xx=g.PITCH+e.MIDS[1]+1.202
    corner=g.world(1,xx,13.596)
    rail(sh.LineString([g.world(1,27.871,13.596),corner]))
    rail(sh.LineString([g.world(1,xx,11.529),corner]),False)
    # The three ramps end at slightly different heights on the bend.
    for j,u,route in e.routes(6):
        length=route.difference(a.patches()[0]).length
        for sign in (-1,1):
            side=route.offset_curve(sign*.997)
            rail(sh.LineString([side.interpolate(t) for t in (1.649,length-.793)]))


def build(c,s):
    data=s.student_walk=dict(angle=g.ANGLE,foot=e.FOOT,step=e.STAIR,width=e.WIDTH,ports=[],aprons=[])
    for i in e.EXIT:
        plaza(c,s,i,data)
        for j,k,mid in e.ports(i):step(c,i,j,k,mid,data)
    guards(c,data)
    for name,i,j,k,ds,dv,h,aim,lens in (
            ("GableDoors",6,1,0,-.074,16.355,.761,1.914,18.),
            ("GableCill",1,1,1,-.816,13.92,1.161,.371,17.),
            ("GableDrain",4,1,0,.897,13.916,1.349,.016,21.),
            ("GablePorch",2,1,0,.154,10.225,1.486,1.257,18.),
            ("GableEnd",1,1,1,4.15,17.978,2.53,1.429,22.),
            ("GableEntry",7,2,0,4.31,23.657,5.609,1.818,26.)):
        u=e.MIDS[k]
        eye=(*g.place(i,j,u+ds,dv),g.plinth(i,j)+h)
        v={"GableCill":10.55,"GableDrain":10.98}.get(name,8.421)
        target=(*g.place(i,j,u,v),g.plinth(i,j)+aim)
        c.camera(name,str(i)+" 舍 · 北凹廊与台阶",eye,target,lens)
