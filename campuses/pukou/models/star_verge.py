"""The two sides of the planted island, south of Science Hall.

The south flower paths end against the edge of the star's paved base.
The road, touches of paint, joints and repair panels all follow the
actual triangles of the exported campus surface.
"""
from math import cos,sin,pi

from shapely import LineString,Point,Polygon,box
from shapely.ops import unary_union

import star_lane as a
from ribbons import cover


def surfaces():
    road=LineString(a.CURVE).buffer(.5*a.WIDTH,cap_style="flat",quad_segs=8)
    # Flared, worn corner between the plinth and the first concrete slab.
    # Keep the northern part of the rectangular plaza against bare turf.
    fan=Polygon([(12.25,a.PLAZA),(12.25,-75.619),(13.06,-75.179),(14.707,-73.304),
                 (16.801,-71.43),(18.276,-70.22),(20.342,-68.991),
                 (25.438,-69.229),(24.463,-71.616),(23.78,-73.645),
                 (23.26,-75.96),(22.517,-78.65),(21.26,-82.046),(19.711,-85.92),
                 (17.156,-87.6)])
    # Prevent a narrow grass crack at the end of the east brickwork.
    def bridge(walk,axis,side):
        # Reach under the path at a lower elevation. Connect to the
        # parent road inside the transverse slab where the beds begin.
        return Polygon([(x+side*.517,y) for x,y in walk[1:]]+
                       list(reversed([(x,y) for x,y in axis if -140.<=y<=-84.])))
    toe=bridge(a.FLOWERS,a.CURVE,1)
    road=road.union(fan).union(toe)
    other=LineString(a.BACK).buffer(5.05,cap_style="flat",quad_segs=8)
    other=other.union(bridge(a.OPPOSITE,a.BACK,-1))
    # The kerb is flush with the grey field around the star. There is a
    # small catchpit in the parking strip right before the NW corner.
    other=other.union(Polygon([(-7.26,-65.96),(-7.26,a.PLAZA),
                               (-8.516,a.PLAZA),(-8.517,-65.96)]))
    paths=[LineString(q).buffer(.93,cap_style="flat",quad_segs=8)
           for q in (a.FLOWERS,a.OPPOSITE)]
    return road,other,paths


def joints(s,p,top):
    # Readable longitudinal joint and transverse saw cuts, stopping
    # at the two repairs. Minor cracks in the photographs are omitted.
    seam=LineString([(a.joint(y),y) for y in (-70.249,-37.01)])
    strip=seam.buffer(.016,cap_style="flat")
    cover(s,p,strip,"joint",a.EAST_Z+.0027,False)
    edges=[]
    for i in range(7):
        y=-68.906+i*4.866
        x=a.joint(y)
        edge=LineString([(x-4.2,y+1.754),(x+4.2,y-1.754)])
        edges.append(edge.buffer(.009,cap_style="flat"))
    cover(s,p,unary_union(edges).intersection(top.buffer(-.035)).difference(strip),
          "verge_joint",a.EAST_Z+.0024,False)
    for j,outline in enumerate(a.REPAIRS):
        cover(s,p,Polygon(outline),"verge_slab"+str(j),a.EAST_Z+.005,False)
    u,v=a.GRATE
    rim=Point(u,v)
    rs=(.393,.346,.314)
    # Slightly inset circular iron cover and rings. The radial strokes
    # are raised geometry rather than a photograph on a horizontal quad.
    for i,(r,mat) in enumerate(zip(rs,("joint","iron","charcoal"))):
        cover(s,p,rim.buffer(r,quad_segs=12),mat,a.EAST_Z+.008+.003*i,False)
    def ring(r,t):return (u+cos(t)*r,v+sin(t)*r)
    rays=[LineString((ring(.15,2*pi*i/18),ring(.288,2*pi*i/18+.26))).buffer(.006)
          for i in range(18)]
    cover(s,p,unary_union(rays),"steel_sheet",a.EAST_Z+.016,False)


def parking(s,p,west):
    points=[(a.parking(y),y) for y in (-116.12,-95.245,-84.874,-43.951)]
    for start,stop in zip(points,points[1:]):
        s.strip(p,start,stop,.117,"paint")
    for y in (-116.061,-110.82,-105.411,-99.8,-94.39,-89.09,-83.87,-78.581,-73.237,
              -67.891,-61.889,-55.977,-49.914,-44.006):
        x=a.parking(y)
        reach=1.792 if y> -83.28 else 1.498 if y>=-95.245 else 1.231
        s.strip(p,(x+.057,y),(x+reach,y+.051),.098,"paint")
    # Rainwater inlet in the strip, distinct from the circular lid on
    # the east road. The number of visible slots is approximate.
    x,y=-7.922,-66.574
    pit=box(x-.26,y-.171,x+.26,y+.171)
    cover(s,p,pit,"charcoal",a.WEST_Z+.011,False)
    q=[box(x+i*.083-.015,y-.148,x+i*.083+.015,y+.148) for i in range(-2,3)]
    cover(s,p,unary_union(q),"iron",a.WEST_Z+.016,False)
    seam=LineString([(x-.959,y) for x,y in a.BACK[3:]])
    cover(s,p,seam.buffer(.009).intersection(west).intersection(box(-19.,-95.,-11.,-39.568)),
          "verge_joint",a.WEST_Z+.0027,False)


def edges(s,p,paths):
    # Edge stones stop at the plinth paving. Leave both ends open.
    for i,(q,surface) in enumerate(zip((a.FLOWERS,a.OPPOSITE),paths)):
        line=LineString(q)
        for j in (-1,1):
            rim=line.offset_curve((.844 if j==-1 else .854)*j,quad_segs=8)
            mat="stone" if (j>0)==(i==0) else "slate"
            cover(s,p,rim.buffer(.053,cap_style="flat").intersection(surface),mat,a.WALK_Z+.022)
        # A broad seam every two square metres, visible at standing height.
        strips=[]
        for k in range(1,53):
            pt=line.interpolate(k*1.24)
            pt2=line.interpolate(k*1.24+.1)
            dx,dy=(pt2.x-pt.x)*7.86,(pt2.y-pt.y)*7.86
            strips.append(LineString([(pt.x-dy,pt.y+dx),(pt.x+dy,pt.y-dx)]).buffer(.009,cap_style="flat"))
        cover(s,p,unary_union(strips).intersection(surface),"weatherbar",a.WALK_Z+.002,False)


def pavement(s):
    c=s.c
    c.group(a.KEY,"南京大学星 · 花带、路口与灯位","road",
            "NJU 421451, VR 1-08_f / 1-07_l",(8.91,-73.8))
    road,west,paths=surfaces()
    cover(s,s.p,road,"verge_east",a.EAST_Z)
    cover(s,s.p,west,"verge_west",a.WEST_Z)
    for path in paths:cover(s,s.paths,path,"walk",a.WALK_Z)
    p=c.part(a.KEY,"seams",1)
    joints(s,p,road)
    parking(s,c.part(a.KEY,"parking",1),west)
    edges(s,p,paths)
    crossing(s,west)
    # Do not continue lips across the lateral walk or drop kerb at the
    # worn corner. The east edge runs straight into the earth bank.
    for top in (road,west):
        rim=top.difference(top.buffer(-.159)).intersection(box(-27.,-142.12,31.,-97.04))
        cover(s,s.grades,rim,"edge",.102)
    curb=LineString([(-17.151,-95.2),(-17.258,-82.51),(-17.401,-77.13),
                     (-17.452,-65.79),(-17.863,-57.01)])
    cover(s,p,curb.buffer(.094,cap_style="flat"),"edge",.134)


def lamp(p):
    """Saucer diffuser and head, normalized to the 3.674 m near lamp."""
    p.box(0.,0.,-.051,.439,.432,.237,"ash3")
    p.box(0.,0.,.078,.244,.239,.021,"iron")
    for i in (-1,1):
        for j in (-1,1):p.cyl(.093*i,.093*j,.087,.015,.024,"silver",6)
    p.frustum(0.,0.,.088,.092,.081,.679,"iron",16)
    p.cyl(0.,0.,.176,.096,.057,"rail",16)
    p.cyl(0.,0.,.728,.087,.041,"rail",16)
    p.frustum(0.,0.,.767,.054,.039,2.598,"iron",14)
    for z in (1.226,3.047):p.cyl(0.,0.,z,.058,.023,"charcoal",16)
    p.frustum(0.,0.,3.344,.044,.081,.163,"iron",16)
    p.frustum(0.,0.,3.507,.081,.288,.109,"tube_light",24)
    p.frustum(0.,0.,3.616,.288,.334,.037,"alabaster",28)
    p.cyl(0.,0.,3.653,.357,.026,"rail",32)
    p.frustum(0.,0.,3.679,.358,.219,.051,"metal",32)
    p.frustum(0.,0.,3.73,.219,.039,.031,"metal",24)
    p.cyl(0.,0.,3.761,.046,.008,"charcoal",14)


def posts(c,s):
    p=c.part(a.KEY,"disc")
    lamp(p)
    for x,y,h in a.LIGHTS:
        z=s.z(x,y)
        c.instance(p,x,y,z,0.,h/3.674)
        c.obstacle(a.KEY,x,y,.334,.334,z-.127,h+.222)
    # White post above the repaired right-hand slab. Head and cabling
    # can only be read as a silhouette.
    x,y=a.POST
    z=s.z(x,y)
    w=c.part(a.KEY,"post")
    with w.at(x,y,z,-.36):
        w.cyl(0.,0.,-.266,.105,.589,"chalk",14)
        w.frustum(0.,0.,.313,.078,.049,4.19,"white",14)
        w.tube((.022,0.,4.368),(-1.033,0.,4.45),.026,"white",10)
        w.tube((0.,0.,4.103),(-.433,0.,4.4),.017,"white",10)
        w.box(-1.098,0.,4.425,.293,.145,.176,"chalk")
        w.box(-1.249,0.,4.409,.014,.134,.126,"iron")
        w.box(.063,0.,2.513,.212,.173,.44,"light_walk")
    c.obstacle(a.KEY,x,y,.199,.191,z-.261,4.844,-.36)
    p=c.part(a.KEY,"parking_sign")
    x,y=-20.434,-32.514
    z=s.z(x,y)
    with p.at(x,y,z,.096):
        p.cyl(0.,0.,-.161,.047,2.636,"silver",12)
        for j in range(2):p.cyl(0.,0.,.813+j*.22,.048,.106,"red",12)
        p.box(0.,-.057,2.096,.714,.052,.925,"silver")
        p.box(0.,-.094,2.096,.679,.026,.877,"blue")
        for u,v,b,d in ((-.119,2.11,.073,.531),(.009,2.346,.266,.067),
                        (.009,2.114,.266,.067),(.16,2.23,.072,.239)):
            p.box(u,-.113,v,b,.014,d,"white")
        for j in (-1,0,1):p.box(j*.143,-.113,1.731,.112,.013,.046,"white")
    c.obstacle(a.KEY,x,y,.169,.16,z-.146,2.775)


def cars(c,s):
    # Illustrative only. Keep each wheel on the sloping parking lane.
    from motor import on_slope
    spots=((-70.552,1.009,"car_gray"),(-58.898,.976,"car_green"))
    poses=[(a.parking(y)+shift,y,pi+.04626,colour) for y,shift,colour in spots]
    # The door remains clear between the first two disc lamps. The
    # two kerbside silhouettes and the car across the lane are movable.
    poses.extend([(-15.728,-98.31,.055,"white"),(-15.214,-107.291,.057,"car_gray"),
                  (a.parking(-119.)+.976,-119.,pi+.066,"white")])
    on_slope(c,a.KEY,s,poses,a.WEST_Z,tall=(0,))


def crossing(s,road):
    """Brick transverse walk and the pale strip right up to the apron.

    The separator lines in 1-07_l and the modular surface in 1-18_b
    are the controls. The ground plane is uncertain by several metres
    in that rear view, so preserve the P70 transverse centre line.
    """
    from random import Random
    from hillside import ground_grid
    import numpy as np
    rng=Random(7352)
    c=s.c
    bed=c.part(a.KEY,"crossing")
    p=c.part(a.KEY,"brick",1)
    west,east,bottom,top=a.CROSS
    cover(s,bed,box(west,bottom,east,top),"joint",.119)
    # Ease the inferred 48 mm change in pavement level where the
    # parking lane reaches the transverse walk. Keep the seam visible.
    foot=bottom-a.TAPER
    end=bottom+a.TAPER_END
    taper=road.intersection(box(west,foot,-7.45,end))
    c.star_crossing=dict(cross=a.CROSS,brick=a.BRICK,taper=a.TAPER,end=a.TAPER_END,
                         wedge=list(taper.exterior.coords),west=a.WEST_Z)
    def approach(xy,z):return z+.044*(xy[:,1]-foot)/(end-foot)
    cover(s,bed,taper,"verge_west",a.WEST_Z+.002,adjust=approach)
    # About 110 x 205 mm, in running bond. Fit complete columns against
    # the grey strips. The wide band across the paving is a distinct run.
    panels={}
    def quad(x0,y0,x1,y1,tone,split=.0019):
        panels.setdefault(tone,[]).append((x0+split,y0+split,x1-split,y1-split))
    def band(y0,y1):
        for x0,x1 in zip(xstride,xstride[1:]):
            quad(x0,y0,x1,y1,"verge_band",.0028)
    xstride=np.linspace(west,east,79)
    for y0,y1 in ((bottom,bottom+.161),(top-.176,top)):band(y0,y1)
    for x0,x1,light in ((west,-17.977,False),(-17.977,-17.823,True),(-17.823,-15.83,False),
                        (-15.83,-15.674,True),(-15.674,11.714,False),
                        (11.714,13.988,True),(13.988,east,False)):
        n=round((x1-x0)/(.155 if light else .109))
        cols=np.linspace(x0,x1,n+1)
        for i,(u,v) in enumerate(zip(cols,cols[1:])):
            lo,hi=bottom+.161,top-.176
            run=(hi-lo)/25
            for j in range(25+i%2):
                y=lo+(j-.5*(i%2))*run
                tone="verge_band" if light else "verge_brick"+str(rng.choice([0,1,2,1,2,3,4]))
                quad(u,max(lo,y),v,min(hi,y+run),tone)
    # Four ground readings per brick rather than tilting an entire row.
    for tone,series in panels.items():
        blocks=np.asarray(series)
        x=blocks[:,[0,2,2,0]].ravel()
        y=blocks[:,[1,1,3,3]].ravel()
        vertices=np.c_[x,y,ground_grid(s,x,y)+a.BRICK]
        p.add(vertices.tolist(),np.arange(len(x)).reshape(-1,4).tolist(),tone)
