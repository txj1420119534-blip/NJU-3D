"""Details that follow surface grades, particularly the path through Bamboo Hill."""
from math import cos, sin, tau, hypot
from random import Random

from shapely.geometry import box, MultiPoint, LineString
from shapely import voronoi_polygons, orient_polygons


def upland(c, site):
    """Drape individual irregular flagstones over the original terrain mesh.

    VR 2-11 gives the visual scale and direction of the first stretch, not
    the joint layout. X here measures width and Y measures distance uphill.
    """
    p = c.part("land", "flagstones", 1)
    r = Random(228)
    line = LineString([(-535,-58), (-534,-34), (-534,-12), (-544,13), (-537,51)])
    banks = [-1,1]
    def xy(u,v):
        a = line.interpolate(min(v+.027,line.length))
        b = line.interpolate(max(0,v-.027))
        x,y = line.interpolate(min(line.length,max(0,v))).coords[0]
        norm = max(.00001,hypot(a.y-b.y,a.x-b.x))
        # Measured appearance is an uneven edge against the grass. Keep
        # the central strip intact while tapering and flaring the margins.
        u*=1.+.049*sin(v*.817)+.031*sin(v*2.093)+.018*sin(v*3.719)
        u+=.036*sin(v*1.336)
        x += (a.y-b.y)/norm*u
        y -= (a.x-b.x)/norm*u
        return x,y,site.z(x,y)

    # A pale bedding layer fills the broad joints between stones.
    for a,b in zip(list(line.coords),list(line.coords)[1:]):
        site.strip(p,a,b,2.591,"sandbed",.09,.771)
    width = 1.263
    surface = box(-width,.03,width,line.length-.03)
    scatter = [(j*.392+r.uniform(-.16,.16),i*.438+r.uniform(-.16,.16))
               for j in range(-4,5) for i in range(-1,int(line.length/.438)+3)]
    # The centroid is also draped to keep long faces close to slope changes.
    for patch in voronoi_polygons(MultiPoint(scatter)).geoms:
        base = patch.intersection(surface)
        if base.is_empty or base.area < .012:
            continue
        shape = orient_polygons(base.buffer(-.018, join_style="bevel"))
        if shape.is_empty or shape.geom_type!="Polygon" or shape.area<.008:
            continue
        # Bevel clipping may introduce sub-millimetre edges whose two XY
        # endpoints coincide after conversion to Blender's 32-bit vertices.
        rim=[]
        for u,v in list(shape.exterior.coords)[:-1]:
            if not rim or hypot(u-rim[-1][0], v-rim[-1][1]) >= .001:
                rim.append((u,v))
        if len(rim)>=3 and hypot(rim[-1][0]-rim[0][0],rim[-1][1]-rim[0][1])<.001:
            rim.pop()
        if len(rim)<3:continue
        dz = r.uniform(.117,.129)
        points = [xy(u,v) for u,v in [shape.centroid.coords[0],*rim]]
        points = [(x,y,z+dz) for x,y,z in points]
        n=len(rim)
        p.add(points,[(0,i+1,(i+1)%n+1) for i in range(n)],
              r.choice(("granite","smoke","rock","schist","slate","gneiss","schist")))
        skirt = points[1:] + [(x,y,z-.074) for x,y,z in points[1:]]
        p.add(skirt,[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],"rock")
    # The pale, pebbled path branches from the left in 2-11_f.
    site.strip(p,(-541.96,-54.732),(-536.007,-50.53),1.624,"stone",.103,.613)
    for i in range(1104):
        k=r.random();a=r.uniform(-.763,.763)
        x=-541.96+k*5.953-.576*a;y=-54.732+k*4.202+.818*a
        z=site.z(x,y)
        p.oval(x,y,z+.107,.054,.039,.011,r.choice(("rock","granite","seam")),5,3)
    for side in banks:
        for j in range(int(line.length/.75)):
            a,b = [xy(side*1.33,v) for v in (j*.75,(j+1)*.75)]
            if j<26:continue
            if j%9 not in (1,5,8):
                p.tube((*a[:2],a[2]+.084),(*b[:2],b[2]+.084),.036,"rock",5)
            for _ in range(4):
                x,y,z=xy(side*r.uniform(1.238,1.794),j*.75+r.uniform(0,.698))
                p.oval(x,y,z+r.uniform(.035,.094),r.uniform(.071,.143),
                       r.uniform(.105,.288),r.uniform(.048,.132),
                       r.choice(("soil","peat","rock","hedge","reed")),6,3,r,.17)
        # Marker posts and sparse groundcover. Keep the walking width clear.
        for j in range(4):
            x,y,z=xy(side*1.765,j*24.63+4.56+(14.3 if side>0 else 0))
            p.box(x,y,z+.19,.18,.19,.48,"honey")
            p.box(x,y,z+.438,.19,.2,.06,"sand")
        for j in range(449):
            x,y,z=xy(side*r.uniform(1.41,3.01),r.uniform(.17,line.length))
            a=r.uniform(0,tau);h=r.uniform(.17,.57)
            if y< -40.4 and x> -536.5:continue
            if -54.86<y< -49.36:continue
            for k in range(4):
                u=a+k*1.58
                v=.24*cos(u);w=.24*sin(u)
                leaf=[(x,y,z-.015),(x+v*.44-w*.14,y+w*.44+v*.14,z+h*.7),
                      (x+v,y+w,z+h),(x+v*.44+w*.14,y+w*.44-v*.14,z+h*.7)]
                p.panel(leaf,r.choice(("reed","leaf1_1","leaf0_1","leaf1_2")))
        for j in range(6):
            x,y,z=xy(side*r.uniform(2.21,3.64),r.uniform(3,line.length-3))
            if y < -42:continue
            p.oval(x,y,z+.13,.48,.42,.43,"rock",8,4,r,.28)


def curb(c,site):
    """Restate worn road edges and drainage at the west and east entrances."""
    p = c.part("land","inlets",1)
    for x in (-653.3, -.71):
        for sign in (-1,1):
            for j in range(14):
                y=-382+j*15.4
                if x>-20 and -294<y<-238: continue
                a=x+sign*(4.937 if x<-200 else 11.43)
                z=site.z(a,y)
                p.box(a,y,z+.102,.51,.89,.058,"rail")
                for k in range(9):p.top(a,y-.364+k*.091,z+.14,.37,.046,"dark")
    # Service covers and small setbacks at the canteen entrance, VR 2-03.
    for x,y in [(-636,-152),(-641,-154),(-644,-151),(-637,-143),(-652,-140)]:
        z=site.z(x,y)
        p.box(x,y,z+.099,.69,1.12,.024,"smoke")
        for k in range(3):
            p.top(x,y-.34+k*.34,z+.115,.59,.29,"slate")
    # Lines south of Kongzi Road are generated in Site.paths_main.
    # 1_d shows asymmetric ends of two more rows closer to the plaza.
    for side,y0,n in [(-1,-275.38,15),(1,-279.72,14)]:
        a,b=(side*7.086-.67,side*11.914-.67)
        site.strip(p,(a,y0),(a,y0-2.82*n),.086,"paint")
        for j in range(n+1):
            y=y0-2.82*j
            site.strip(p,(a,y),(b,y),.081,"paint")


def lots(c,s):
    """Add narrow shadow and seam widths without modifying the ground raster."""
    p = c.part("land","apron",1)
    for i in range(-7,8):
        x=i*5.29
        for a,b in [(-424.68,-406)]:
            s.strip(p,(x,a),(x,b),.016,"smoke",.094)
    for y in (-424.68,-420.5,-414.2,-407.9):
        s.strip(p,(-36.9,y),(36.9,y),.019,"smoke",.095)
    # Two expansion bands frame the approach to the canteen.
    for x in (-634.1,-633.82,-641.2,-641.43):
        s.strip(p,(x,-175.6),(x,-121.4),.089,"smoke",.114)


def paving(c,s):
    upland(c,s)
    curb(c,s)
    lots(c,s)
