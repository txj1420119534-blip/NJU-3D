"""Xing Lake basin. Ground and stonework are separate editable parts.

Height and cover vary with season. The default is the low-water state seen
from 2-20 right and 2-17 front. Leave the hexagon uncovered.
"""
from math import sin,cos,pi,tau,radians,hypot,atan2,ceil,floor
from random import Random

import numpy as np
from shapely.geometry import Polygon,Point,MultiPoint
from shapely import contains_xy,points,distance,unary_union,voronoi_polygons
from shapely.affinity import scale

import dining as d
import xinghu as x
from fieldcover import ground
from residence_wings import arc,place
from west_court import plant,barrier

KEY="xinghu"
G=x.BED
BASE=G-.837
EAST=x.DISK[2]
WEST=x.SEAT_Z
SIGN=(22.179,-263.232,pi+.183)


def shelf(u,v):
    east=np.clip((u-52.)/40.,0,1)
    north=np.clip((v+228.)/32.,0,1)
    return -3.855+.439*east+(.954-.916*east)*north


def recess(s):
    """Trim the DEM under every edge without excavating the entire bank.

    On a linear grid triangle the maximum is at a vertex. Those under the
    bed are first clamped. Along the detected shoreline the only additional
    extrema are at the vertical, horizontal and diagonal triangle edges.
    Lowering only ever tightens earlier constraints.
    """
    cap=d.Z+G-.091
    u,v=d.local(s.xx,s.yy)
    mask=contains_xy(x.POLY,u,v)
    s.zz[mask]=np.minimum(cap,s.zz[mask])
    grid=(np.array(x.META["basin"])-(s.X[0],s.Y[0]))/s.step
    for a,b in zip(grid,np.roll(grid,-1,axis=0)):
        cuts=[0.]
        for p,q in zip((*a,a[0]-a[1]),(*b,b[0]-b[1])):
            for g in range(floor(min(p,q))+1,ceil(max(p,q))):
                if min(p,q)<g<max(p,q):cuts.append((g-p)/(q-p))
        for t in sorted(cuts):
            x0,y0=a+t*(b-a)
            i,j=int(x0),int(y0)
            dx,dy=x0-i,y0-j
            iy,ix=[j,j,j+1,j+1],[i,i+1,i+1,i]
            w=np.array([1.-max(dx,dy),max(0.,dx-dy),min(dx,dy),max(0.,dy-dx)])
            h=s.zz[iy,ix]
            over=h@w-cap
            if over<=0:continue
            # On the coarse preview an 8 m cell can share the carriageway
            # and the lake. Keep the shoulder and move the hidden terrain
            # node below the flat bed instead, with a bounded cut.
            if s.step==8 and over>.00001:
                u,v=d.local(*((np.array([x0,y0])*s.step)+(s.X[0],s.Y[0])))
                if 44.<u<101. and v>-193.:
                    below=w*(h<cap-.03)
                    if below@w>.07:
                        change=below*(over/(below@w))
                        h-=np.clip(change,0.,np.maximum(h-cap+5.95,0.))
                        s.zz[iy,ix]=h
                        over=h@w-cap
                        if over<1.e-10:continue
            # Distribute the correction among high adjacent vertices,
            # weighted by their contribution at the interpolation point.
            pos=np.maximum(0.,h-cap)*w
            s.zz[iy,ix]=h-pos*(over/(pos@w))


def lower_bank(s):
    """Keep a single continuous triangulated DEM below the new bed."""
    region=(s.xx>-664)&(s.xx<-469)&(s.yy>-438)&(s.yy<-314)
    u,v=d.local(s.xx[region],s.yy[region])
    inside=contains_xy(x.POLY,u,v)
    t=distance(points(u,v),x.POLY.exterior)
    t=np.where(inside,-t,t)
    def ramp(a):
        b=np.clip(a,0.,1.)
        return b*b*(3.-2.*b)
    level=G-.734+(shelf(u,v)-G+.548)*ramp((t-.62)/4.87)
    s.zz[region]+=(d.Z+level-s.zz[region])*ramp((15.1-t)/8.26)
    # Low planted sign facing the pond. Grade only the root zone.
    a,b,theta=SIGN
    i=(u-a)*cos(theta)+(v-b)*sin(theta)
    j=-(u-a)*sin(theta)+(v-b)*cos(theta)
    dist=np.hypot(i/14.85,j/6.474)
    zz=s.zz[region]
    fixed=np.minimum(zz,d.Z-3.742+.056*j)
    s.zz[region]=zz+(fixed-zz)*ramp((1.52-dist)/.447)
    # Retain the crown of the avenue. Lower the north shoulder under
    # the new path before constructing roads and planting.
    center,h=x.footpath(u)
    road=np.maximum.reduce((np.abs(v-center)-1.296,-27.4-u,u-45.5))
    zz=s.zz[region]
    tie=zz+(d.Z+h-.242-zz)*ramp((6.449-road)/5.272)
    zz=np.where(u< -23.584,np.minimum(zz,tie),tie)
    # The line through the east plaza ends at Cuiping Road.
    ramp_edge=np.maximum(np.abs(v+211.)-5.802,np.abs(u-112.571)-4.821)
    s.zz[region]=np.minimum(zz,zz+(d.Z+EAST-.135-zz)*ramp((4.1-ramp_edge)/3.586))
    # Preserve the highest bound on the bed even on a coarse grid.
    import jinling_lane
    jinling_lane.embankment(s)
    # The diagonal grid triangles shared with the roadbed also support
    # the start of the descending footpath. Limit their high vertices
    # on the lake side, under the pavement and both narrow verges.
    zz=s.zz[region]
    mask=ramp((7.38-np.abs(v-center))/3.16)*ramp((u+28.9)/4.55)
    mask*=ramp((-7.53-u)/4.2)
    s.zz[region]+=np.minimum(.0,d.Z+h-.126-zz)*mask
    import rear_lane
    rear_lane.junction(s)
    recess(s)
    s.reserve.append(Polygon(x.META["basin"]).buffer(5.3))


def bank(c,s):
    # Join the horizontal bed to a narrow stone face. The outer contour
    # follows the actual rendered DEM, not the raster before grading.
    outer=x.POLY.buffer(6.7,quad_segs=6).simplify(.07)
    bank=outer.difference(x.POLY).segmentize(1.14)
    with place(c,KEY,"slopes",0.,0.) as p:
        p.prism(bank,BASE-.071,-3.43,"turf1")
        for j in range(1,len(p.vertices),2):
            a,b,_=p.vertices[j]
            u,v=d.local(a,b)
            edge=x.POLY.exterior.distance(Point(u,v))<.02
            z=d.Z+float(shelf(u,v))-.114 if edge else s.z(a,b)+.012
            p.vertices[j]=(a,b,z)
    # Irregular runs of stone and two narrow reeds belts. Do not draw a
    # second complete railing across the unguarded north steps.
    rng=Random(67731)
    with place(c,KEY,"retaining",0.,0.) as p,place(c,KEY,"edge_growth",0.,0.,detail=1) as q:
        for a,b in zip(x.BASIN,(*x.BASIN[1:],x.BASIN[0])):
            u,v=(a[0]+b[0])/2,(a[1]+b[1])/2
            if ((10.4<u<35.2 and v<-240.) or (99.<u and -233.7<v<-197.8)
                or (94.8<u<102.7 and -247.6<v<-233.7) or (33.7<u<46.98 and v>-195.)):continue
            w=hypot(b[0]-a[0],b[1]-a[1])
            yaw=atan2(b[1]-a[1],b[0]-a[0])
            n=max(1,round(w/.774))
            with p.at(u,v,0.,yaw),q.at(u,v,0.,yaw):
                for j in range(n):
                    k=(j+.5)/n-.5
                    z=float(shelf(u+w*k*cos(yaw),v+w*k*sin(yaw)))-rng.uniform(.041,.178)
                    # Looking along the clockwise ring, the basin is to
                    # the right. Stones project into it.
                    p.box(w*k,-.043,(G+z)/2-.077,w/n+.012,.289,z-G+.154,rng.choice(("gneiss","slate","rock")))
                    p.oval(w*k,-.119,z-.045,w/n*.619,.189+rng.random()*.085,.102+rng.random()*.054,
                           rng.choice(("rock","socle","granite_wet")),6,3,rng,.12)
                    if j%2 or rng.random()<.51:continue
                    for _ in range(9):
                        a0=w*k+rng.uniform(-.37,.37)
                        b0=-rng.uniform(.237,.862)
                        h=rng.uniform(.16,.61)
                        m=rng.choice(("reed","turf0","turf_straw","honey"))
                        q.tube((a0,b0,G-.034),(a0+.108*rng.random(),b0-.091,h+G),.014,m,4,.002)


def lowland(c):
    with place(c,KEY,"basin",0.,0.) as p:
        ground(p,x.POLY,BASE,G,old=True,spacing=.479,seed=373,
               grades=("turf_straw","turf_dormant","turf_dust","turf0","turf1"))
    with place(c,KEY,"puddles",0.,0.) as p:
        rng=Random(28713)
        for j,(cx,cy,a,b) in enumerate(((17.19,-211.43,4.071,3.739),(86.08,-208.44,4.81,3.142),
                                        (107.62,-253.42,13.587,5.36))):
            ring=[]
            for i in range(39):
                t=i*tau/39
                r=1.+.089*cos(t*4.3)+.112*sin(t*3.)+rng.uniform(-.062,.072)
                ring.append((cx+r*a*cos(t),cy+r*b*sin(t)))
            g=Polygon(ring).intersection(x.POLY.buffer(-.153))
            if g.geom_type!="Polygon":raise ValueError("Check east shore intersection")
            p.prism(g,G-.069,G+.007,"peat" if j<2 else "pond_brown")
            h=scale(g,.61,.59).intersection(g)
            p.prism(h,G-.031,G+.016,"pond_brown" if j==2 else "pond_mud")
            for k in range(19):
                u,v=g.exterior.interpolate((k+.5)/19,normalized=True).coords[0]
                p.oval(u,v,G+.012,rng.uniform(.11,.45),rng.uniform(.19,.41),.037,
                       "algae" if k%3 else "turf_dust",7,3,rng,.09)
    with place(c,KEY,"rushes",0.,0.,detail=1) as p:
        for i in range(1044):
            u,v=rng.uniform(-14.,117.),rng.uniform(-260.,-185.)
            if (not x.POLY.contains(Point(u,v)) or hypot(u-x.RING[0],v-x.RING[1])<7.15 or
                (sin(.35*u+.12*v)+sin(v*.23)<.4 and rng.random()<.7)):continue
            for j in range(6):
                y=v+rng.uniform(-.18,.18)
                a=u+rng.uniform(-.22,.22)
                h=rng.uniform(.089,.286)
                m=rng.choice(("reed","turf_straw","turf0","turf1"))
                p.add([(a-.031,y,G-.008),(a+.031,y,G-.008),(a+.116,y+.038,G+h*.76),
                       (a,y-.068,G-.008),(a,y+.012,G-.008),(a-.019,y+.088,G+h)],
                       [(0,1,2),(3,4,5)],m)


def hexagon(c):
    u,v,z,r1,r2,yaw=x.RING
    # Laid in two courses around a recessed centre. Square posts mark
    # every corner and side midpoint of the two concentric hexagons.
    with place(c,KEY,"islet",u,v,yaw) as p:
        p.frustum(0.,0.,G-.267,r1+.187,r1+.116,.451,"gneiss",6)
        p.frustum(0.,0.,G+.162,r1-.118,r1-.126,.047,"turf_dust",6)
        p.frustum(0.,0.,G+.195,r2-.091,r2-.129,.063,"pond_mud",6)
        for k,r in enumerate((r1,r2)):
            w=r*.5
            out=r*cos(pi/6)
            for j in range(6):
                with p.at(yaw=j*pi/3+pi/6):
                    for side in (-1,1):
                        rise=z-G-.347
                        p.box(out,side*w/2,G+.154+rise/2,.231,w+.01,rise,"socle")
                        p.box(out,side*w/2,z-.174,.274,w-.079,.069,"granite")
                    for a in (-w,0.):
                        with p.at(out,a):
                            p.block(-.174,.174,-.174,.174,G+.063,z-.065,"slate")
                            p.box(0.,0.,z-.055,.399,.399,.113,"rock")
                with p.at(yaw=j*pi/3):
                    p.cyl(r-.312 if k==0 else r+.315,0.,G+.156,.09,.119,"aggregate",8)
        for a,b in ((.29,.49),(-1.18,-1.31),(1.723,.1)):
            p.cyl(a,b,G+.243,.093,.086,"stone",9)
    barrier(c,KEY,u,v,r1*1.766,r1*1.766,G-.1,z-G+.155,yaw)


def rail(c,p,points,z,n=1):
    """Black balusters and flat coping. No rail across a path entrance."""
    for j,(a,b) in enumerate(zip(points,points[1:])):
        w=hypot(b[0]-a[0],b[1]-a[1])
        u,v=(a[0]+b[0])/2,(a[1]+b[1])/2
        yaw=atan2(b[1]-a[1],b[0]-a[0])
        with p.at(u,v,z,yaw):
            p.box(0.,0.,-.188,w+.018,.258,.481,"granite")
            p.box(0.,0.,.968,w+.041,.055,.064,"rail")
            p.box(0.,0.,.126,w+.026,.039,.042,"iron")
            bcount=max(3,round(w/.144))
            for i in range(bcount+1):
                if i==0 and j:continue
                t=w*(i/bcount-.5)
                thick=.061 if i in (0,bcount) else .017
                p.box(t,0.,.529,thick,thick,.899,"rail" if n else "bronze")
            if n:
                p.box(0.,0.,.799,w+.012,.042,.041,"rail")
                p.box(w/2,0.,1.014,.093,.093,.036,"brushed")
        barrier(c,KEY,u,v,w+.036,.16,z-.312,1.334,yaw)


def plank(q,a,b,z,w=.013,mat="joint"):
    q.girder(a,b,z+.001,z+.004,w,mat)


def landing(c):
    """Three down-steps facing the bed. The outer edge has a slight bow."""
    a,b,last,z,t,h,r=x.DECK
    u=np.linspace(a,b,22)
    dists=[0.,r,r+t,r+t*2]
    def edge(w):
        return [(k,x.rim(k)+w) for k in u]
    with place(c,KEY,"north_steps",0.,0.) as p,place(c,KEY,"north_noses",0.,0.,detail=1) as q:
        for i,s0 in enumerate(dists):
            fronts=edge(s0)
            rear=edge(dists[i+1]) if i!=3 else [(a,last),(b,last)]
            shape=Polygon(fronts+rear[::-1])
            if i==3:shape=shape.union(Polygon(x.NORTH))
            p.prism(shape,BASE-.119,z+i*h,"stair" if i<3 else "terrace_sand")
            for l,m in zip(fronts,fronts[1:]):
                q.girder((l[0],l[1]+.041),(m[0],m[1]+.041),z+i*h-.009,z+i*h+.007,.092,"granite")
            for k in u[1:-1:2]:
                plank(q,(k,x.rim(k)+s0+.103),
                      (k,x.rim(k)+(dists[i+1] if i<3 else last-x.rim(k))-.02),z+i*h)
        for k in range(8):
            row=[(j,front+(last-front)*(k+1)/9) for j,front in edge(dists[-1])]
            for l,m in zip(row,row[1:]):plank(q,l,m,x.HIGH)
        # One shadow line under the projecting sill of each side wall.
        for k,side in ((a,-1),(b,1)):
            q.block(k+min(-.031,side*.047),k+max(.031,side*.047),
                    x.rim(k)+dists[-1],last,x.HIGH-.183,x.HIGH-.091,"slate")
        for k in (a-.342,b+.342):
            barrier(c,KEY,k,(x.rim(k)+last)/2,.243,last-x.rim(k),G-.124,2.91)
        for k in np.linspace(a+.58,b-.58,10):
            barrier(c,KEY,k,x.rim(k)-.122,1.327,.16,G-.1,2.191,-.115)
    with place(c,KEY,"north_apron",0.,0.) as q:
        # These two low bins are visible just beyond the stairs from 2-20.
        with q.at(b-.65,-192.37,x.HIGH):
            for j in (-.276,.276):
                q.box(0.,j,.446,.445,.51,.871,"gunmetal")
                q.box(.018,j,.498,.434,.449,.515,"court_green" if j<0. else "dove")
                q.box(.0,j,.978,.519,.523,.081,"iron")
        barrier(c,KEY,b-.65,-192.37,.551,1.107,x.HIGH,1.065)


def approaches(c,s):
    a,b,_,w,_=x.TRACK
    at=np.sort(np.r_[np.linspace(a,b,84),*x.META["slope"]])
    mid,z=x.footpath(at)
    outline=[*zip(at,mid-w),*zip(at[::-1],(mid+w)[::-1])]
    with place(c,KEY,"entry",0.,0.) as p:
        p.prism(outline,BASE,-2.635,"walk")
        for j in range(1,len(p.vertices),2):
            xo,yo,_=p.vertices[j]
            u,v=d.local(xo,yo)
            p.vertices[j]=(xo,yo,d.Z+float(x.crown(u,v))+.006)
        # A shallow transition to the eastern sidewalk, fitted to the
        # road edge instead of extending the level stone platform.
        start=len(p.vertices)
        p.prism([(116.,-212.41),(120.791,-212.41),(120.791,-209.287),(116.,-209.287)],
                EAST-.859,EAST,"concrete")
        for j in range(start+1,len(p.vertices),2):
            xo,yo,_=p.vertices[j]
            u,v=d.local(xo,yo)
            z=s.z(xo,yo)+.076 if u>119. else d.Z+EAST+.008
            p.vertices[j]=(xo,yo,z)
    with place(c,KEY,"verges",0.,0.) as p:
        for sign in (-1,1):
            lo=mid+w*sign
            hi=lo+1.536*sign
            start=len(p.vertices)
            p.prism([*zip(at,lo),*zip(at[::-1],hi[::-1])],BASE-.773,x.HIGH,"turf3")
            for j in range(start+1,len(p.vertices),2):
                xo,yo,_=p.vertices[j]
                u,v=d.local(xo,yo)
                central,_=x.footpath(u)
                level=d.Z+x.crown(u,v)-.027 if abs(central-v)<w+.016 else s.z(xo,yo)+.012
                p.vertices[j]=(xo,yo,level)
    c.lanes.append(dict(name="星湖北岸小径",width=2*w,
                        points=[d.world(u,v) for u,v in zip(at,mid)]))


def promenade(c):
    """East marginal walkway, circular lookout and stone inlays."""
    u,v,z,r=x.DISK
    xy=x.CURVE[:2]
    east=unary_union([Polygon(points) for points in [x.LINK,x.ROUNDS,x.RAMP,x.EAST]])
    if east.geom_type!="Polygon":raise ValueError("Split east landing")
    with place(c,KEY,"east",0.,0.) as p:
        p.prism(east,BASE,EAST,"terrace_tan")
    with place(c,KEY,"east_rail",0.,0.) as q:
        rail(c,q,x.arc(delta=.144,n=16),z)
        rail(c,q,[(101.347,-224.861),(101.216,-227.692),(100.781,-230.316),(100.735,-233.983)],z)
        angles=np.linspace(radians(105),radians(307),22)
        rail(c,q,[x.circle(t,x.MOSAIC-.126) for t in angles],z)
        # The east edge is open to the footpath. No invented bridge span.
        for j,t in enumerate(np.linspace(x.MINUS,x.PLUS,19)):
            plank(q,x.point(t,.292),x.point(t,5.063),z)
        with q.at(*xy):
            for s in (.389,2.564,4.868):
                r0=x.CURVE[2]+s
                arc(q,x.MINUS,x.PLUS,r0-.049,r0+.049,z+.002,z+.008,"sandstone",36)
    with place(c,KEY,"mosaic",u,v) as p:
        p.cyl(0.,0.,z-.053,r,.066,"pond_mosaic",72)
        p.cyl(0.,0.,z+.011,.769,.014,"terra",28)
        for j in range(18):
            a=j*tau/18
            arc(p,a,a+tau/18,r-.164,r+.024,z+.005,z+.021,"pale",4)
            arc(p,a,a+tau/18,.735,.947,z+.016,z+.029,"rose_band",4)
    with place(c,KEY,"tesserae",u,v,detail=1) as q:
        rng=Random(420)
        for n in range(1,13):
            r0=1.04+(n-1)*.379
            m=round((r0+.169)*tau/.493)
            for j in range(m):
                mat=rng.choice(("granite","terrace_sand","granite_wet","terrace_rose","flag_grey","sandstone"))
                a=(j+.38*n)*tau/m
                arc(q,a+.016/r0,a+tau/m-.016/r0,r0,r0+.351,z+.011,z+.024,mat,2)
        for k in range(6):
            t=tau*k/6
            q.box(.476*cos(t),.476*sin(t),z+.028,.185,.137,.013,"stair",t+pi/4)
    with place(c,KEY,"ramp_inlay",0.,0.,detail=1) as p:
        for j in range(9):
            a,b=x.point(-.129+j*.032,4.423)
            p.box(a,b,z+.004,.913,.214,.007,"rose_band",-.129+j*.032)
        for j in (0,1):
            p.girder(x.RAMP[1+j],(116.265,-209.093 if j==0 else -212.713),z+.004,z+.088,.286,"brick")


def benches(c):
    with place(c,KEY,"south",0.,0.) as p:
        p.prism(x.SOUTH,BASE,WEST,"pond_mosaic")
        rail(c,p,x.WALL,WEST,0)
        rail(c,p,[x.WALL[-1],(36.015,-252.509),(36.628,-255.71)],WEST,0)
    with place(c,KEY,"south_stones",0.,0.,detail=1) as p:
        rng=Random(7327)
        floor=Polygon(x.SOUTH).buffer(-.117)
        # Broken rather than tiled stone. Set small chips directly in the
        # mortar. No floating discs or red/blue default window material.
        group=MultiPoint([(i*.405+9.+rng.uniform(-.145,.145),
                           j*.407-257.+rng.uniform(-.145,.145))
                          for i in range(71) for j in range(23)])
        colors=("sandstone","terrace_sand","granite","terrace_rose","stone",
                "terrace_tan","pond_mosaic","sandstone","concrete","terrace_tan")
        for tile in voronoi_polygons(group).geoms:
            if not floor.covers(tile.centroid):continue
            inset=tile.intersection(floor).buffer(-.017,join_style="bevel").simplify(.028)
            for chip in getattr(inset,"geoms",[inset]):
                if chip.area>.013 and chip.minimum_clearance>.004:
                    p.prism(chip,WEST-.017,WEST+.004,rng.choice(colors))
    p=c.part(KEY,"red_seats")
    for side in (-1,1):
        p.block(.537*side-.073,.537*side+.073,-.272,.243,-.019,.378,"slate")
        p.box(.537*side,0.,.396,.207,.573,.052,"iron")
    for j in range(5):
        p.box(0.,(j-2)*.117,.431,1.507,.107,.056,"claret_band" if j==0 else "dining_reveal")
        for sign in (-1,1):p.cyl(.533*sign,(j-2)*.117,.448,.012,.014,"metal",6)
    for (a,b),deg in zip(x.SEATS,(13,14,9,-.1,-14,-51)):
        c.instance(p,*d.world(a,b,WEST+.006),d.ANGLE+radians(deg),1.)
        barrier(c,KEY,a,b,1.536,.593,WEST-.017,.498,radians(deg))


def lettering(c):
    """Raised shrubs. The two characters are typeset, not extracted artwork."""
    from details import glyph
    from shapely.affinity import translate
    a,b,yaw=SIGN
    rng=Random(2212)
    def tilt(p):
        for j,(gx,gy,z) in enumerate(p.vertices):
            u,v=d.local(gx,gy)
            p.vertices[j]=(gx,gy,z+.056*((v-b)*cos(yaw)-(u-a)*sin(yaw)))
    with place(c,KEY,"hedge",a,b,yaw) as p,place(c,KEY,"leaf",a,b,yaw,detail=1) as q:
        p.frustum(0.,0.,-5.56,(15.713,7.722),(14.145,6.371),1.967,"turf1",72)
        for i in range(22):
            t0,t1=i*tau/22,(i+.998)*tau/22
            for j in range(5):
                t=t0+(t1-t0)*j/5
                q.oval(14.096*cos(t),6.244*sin(t),-3.496,.481,.41,.261,
                       "hedge" if (i+j)%3 else "hedge2",7,3,rng,.156)
        for k,glyph_name in enumerate("星湖"):
            for outline in glyph(glyph_name,False):
                poly=translate(scale(outline,9.769,9.527,origin=(0,0)),(k-.5)*10.65,0.)
                p.prism(poly,-3.631,-3.117,"pond_foliage")
                x0,y0,x1,y1=poly.bounds
                for _ in range(round(poly.area*15)):
                    u,v=rng.uniform(x0,x1),rng.uniform(y0,y1)
                    if poly.contains(Point(u,v)):
                        q.oval(u,v,-3.113,.209,.163,.093,
                               rng.choice(("pond_foliage","hedge2","pond_foliage","woodland")),6,3,rng,.164)
        tilt(p)
        tilt(q)
    # Three segments follow the narrowing end of the planted mound.
    for xi,w,h in ((-10.3,6.47,7.678),(0.,14.,12.227),(10.3,6.47,7.678)):
        barrier(c,KEY,a+xi*cos(yaw),b+xi*sin(yaw),w,h,-4.132,1.613,yaw)


def landscaping(c,s):
    # The trees along the north shore screen the dormitory access road.
    # Retain a break opposite the steps. Avoid a regular ring of willows.
    rng=Random(72902)
    tree=[]
    # Set the second, fourth and fifth trees back from the footpath.
    # The coarse 8 m grid drops away sharply beside the paved verge.
    for u,v in ((-11.3,-184.619),(-5.,-182.912),(1.6,-184.03),(9.046,-184.13),
                (16.,-183.911),(21.5,-183.75),(27.12,-185.158),(31.42,-184.253),
                (51.76,-184.967),(58.013,-182.254),(62.082,-181.17),(69.6,-181.819),
                (77.664,-182.03),(84.569,-182.765),(90.207,-183.),(95.78,-185.581),
                (100.24,-189.411),(104.867,-190.319),(110.54,-190.163),
                (114.9,-194.187),(112.813,-202.82),(112.536,-220.747),
                (112.933,-234.9),(109.451,-229.362),(117.13,-237.4),
                (-14.455,-205.23),(-16.88,-213.077),(-14.224,-220.319),
                (62.382,-267.993),(47.765,-267.14),(99.5,-266.3),
                (79.38,-272.46),(56.742,-278.147)):
        tree.append((u,v,"shade",rng.uniform(.82,1.223)))
    for i,(u,v,kind,size) in enumerate(tree):
        z=s.z(*d.world(u,v))-d.Z
        plant(c,KEY,u,v,z,kind,i,size)
    for i,(u,v,h) in enumerate(((10.306,-255.678,WEST-.11),(105.522,-229.429,EAST-.095),
                                (106.214,-233.395,EAST-.216))):
        plant(c,KEY,u,v,h,"palm",i,.723+i*.067)
    with place(c,KEY,"path_edge",0.,0.) as p:
        for i in range(39):
            u=46.6+1.442*i
            v=-188.4+4.362*sin((u-47.)*.073)
            z=s.z(*d.world(u,v))-d.Z
            if x.POLY.distance(Point(u,v))<2.15:continue
            p.oval(u,v,z,.912+rng.random()*.525,.552,.269,
                   "azalea" if i%9==8 else "hedge",8,4,rng,.128)


def build(c,s):
    c.group(KEY,"星湖 · 低水位与岸道","prop",
            "VR 2-17_f · 2-20_r,d · 2024 map · Sentinel-2",d.world(50.,-221.),"estimate")
    lowland(c)
    bank(c,s)
    hexagon(c)
    landing(c)
    approaches(c,s)
    promenade(c)
    benches(c)
    lettering(c)
    landscaping(c,s)


def cameras(c):
    def cam(key,title,a,b,lens):
        c.camera(key,title,d.world(*a),d.world(*b),lens)
    cam("XinghuPath","金陵大道 · 星湖北岸小径",(-27.113,-183.229,1.361),(-17.75,-184.76,.32),27)
    cam("XinghuAir","星湖 · 东南向全景",(-4.661,-286.92,58.774),(52.,-221.52,-4.174),26)
    cam("XinghuDeck","星湖 · 北岸下阶",(40.217,-195.928,x.HIGH+1.66),(52.,-227.,-4.67),27)
    cam("XinghuSteps","星湖 · 踏鼻与近岸",(38.168,-198.719,x.HIGH+1.66),(38.02,-202.682,-3.94),20)
    cam("XinghuReturn","星湖 · 自下而上看台阶",(44.554,x.rim(44.554)+.416,x.LOW+1.66),(39.113,-197.226,-2.632),21)
    cam("XinghuBank","星湖 · 弧形栏杆",(*x.point(.367,2.664),EAST+1.66),(102.521,-230.493,-2.795),23)
    cam("XinghuDisk","星湖 · 拼花台回看岸墙",(102.412,-245.142,EAST+1.682),(101.871,-231.017,-3.011),20)
    cam("XinghuCircle","星湖 · 湖心低石圈",(78.961,-241.831,3.963),(62.391,-227.643,-4.617),42)
    cam("XinghuLow","星湖 · 近水位检查",(68.18,-238.927,G+1.274),(63.387,-227.671,G+.56),23)
    cam("XinghuSeat","星湖 · 西南岸长椅",(12.007,-252.954,WEST+1.66),(27.31,-251.162,-2.99),19)
    cam("XinghuHedge","星湖 · 南岸绿篱字",(26.,-240.971,14.274),(22.653,-262.991,-3.372),34)
    cam("XinghuStepAir","星湖 · 前台阶近景",(40.887,-215.371,2.861),(40.681,-197.472,-3.39),29)
    cam("XinghuArcAir","星湖 · 东岸铺地",(74.591,-219.672,18.315),(103.527,-221.81,-3.464),24)
