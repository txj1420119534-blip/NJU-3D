"""Hexagonal paving on the great lawn, both plazas and the topiary."""
from functools import lru_cache
from math import pi,sin,cos,atan2,ceil
from random import Random
import numpy as np
import shapely as shp
from shapely.geometry import LineString,Polygon,Point,box
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
import meadow as m
import verge as v
from ribbons import cover,lane,ground


def perimeter(coords):
    p=np.array(coords+[coords[0]])
    lengths=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    loop=CubicSpline(lengths,p,bc_type="periodic")
    return Polygon(loop(np.linspace(0.,lengths[-1],round(lengths[-1]/.214)))).buffer(0)


@lru_cache(maxsize=1)
def outline():
    polygons=[perimeter(m.WEST),perimeter(m.SOUTH)]
    polygons.extend(p.buffer(w/2,cap_style="flat") for p,w in zip(m.lines(),m.WIDTH))
    return shp.union_all(polygons).buffer(.683).buffer(-.683).simplify(.009)


def paving(s):
    for line,name,width in zip(m.lines(),m.NAMES,m.WIDTH):
        lane(s,name,line,width,.773)
    s.reserve.append(outline().buffer(2.62))
    # Avoid unverified tree rows and furniture on the open grass.
    s.reserve.append(Polygon([(-413.,-236.54),(-367.33,-196.11),(-324.41,-210.71),
        (-296.83,-256.72),(-278.29,-310.53),(-355.43,-308.13),(-361.65,-278.6),
        (-408.931,-278.65)]))
    cover(s,s.paths,outline(),"hex_fill",m.DEPTH)


def grids(key):
    if key=="west":return np.array(m.WEST_GRID_ROW),np.array(m.WEST_GRID)
    return np.array(m.SOUTH_GRID_ROW),np.array(m.SOUTH_GRID)


def pave_tiles(s,part,mat,xy):
    """Split a paver only where it crosses a terrain triangle.

    Interpolating just the six corner heights cuts under the mortar bed
    at changes of grade. Clip on the same diagonal as Site.mesh instead.
    """
    ij=(xy-[s.X[0],s.Y[0]])/s.step
    cell=np.floor(ij)
    uv=ij-cell
    over=uv[:,:,0]>uv[:,:,1]
    breaks=(cell!=cell[:,:1,:]).any(axis=(1,2))|(over!=over[:,:1]).any(axis=1)
    def emit(u,indices):
        z=ground(s,u)
        xyz=np.c_[u,z+m.DEPTH+.005]
        part.add(xyz.tolist(),indices.tolist(),mat)
    simple=xy[~breaks].reshape(-1,2)
    if len(simple):emit(simple,np.arange(len(simple)).reshape(-1,6))
    if not breaks.any():return
    # Search the four candidate cells around the lower-left corner of
    # each spanning brick. Keep all partial polygons, including tiny tips.
    cells=cell[breaks].min(axis=1)
    cells=cells[:,None,:]+np.array([[0,0],[1,0],[1,1],[0,1]])
    cells=np.unique(cells.reshape(-1,2),axis=0)
    corners=(cells[:,None,:]+np.array([[0,0],[1,0],[1,1],[0,1]]))*s.step+[s.X[0],s.Y[0]]
    grid=shp.polygons(corners[:,[0,1,2,0,2,3]].reshape(-1,3,2))
    bricks=shp.polygons(xy[breaks])
    i,j=shp.STRtree(grid).query(bricks,predicate="intersects")
    clipped=shp.intersection(bricks[i],grid[j])
    pieces=clipped[shp.area(clipped)>1.1e-7]
    tris=shp.orient_polygons(shp.get_parts(shp.constrained_delaunay_triangles(pieces)))
    pos=shp.get_coordinates(tris).reshape(-1,4,2)[:,:3,:].astype("f4")
    a,b=pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]
    valid=(a[:,0]*b[:,1]-a[:,1]*b[:,0])>1.1e-7
    points,idx=np.unique(pos[valid].reshape(-1,2),axis=0,return_inverse=True)
    emit(points.astype(float),idx.reshape(-1,3))


def tessellate(c,s,group,shape,key,extra):
    # Voronoi cells of the undistorted triangular lattice, transformed by
    # the same measured affine basis as the flower centres. A thin mortar
    # bed runs under all the hexagons and through the clipped margins.
    M,flowers=grids(key)
    a,b,o=M
    edge=np.array([a+b,2*b-a,b-2*a])/3.
    edge=np.r_[edge,-edge]*.958
    size=np.linalg.norm(edge,axis=1).max()
    inner=shape.buffer(-size-.003)
    shp.prepare(inner)
    corners=np.array(box(*shape.bounds).exterior.coords)[:-1]
    span=(corners-o)@np.linalg.inv(M[:2])
    p,q=np.meshgrid(*[np.arange(int(lo)-1,int(hi)+2)
                      for lo,hi in zip(span.min(0),span.max(0))])
    ij=np.column_stack([p.ravel(),q.ravel()])
    world=o+ij@M[:2]
    inside=shp.contains_xy(inner,*world.T)
    world,ij=world[inside],ij[inside]
    # Big motifs have a twelve-brick outer ring. The little flowers have
    # six. Place extra single rings along the curved parts of the paving.
    local=cKDTree(world)
    cores=[]
    for k,(i,j) in enumerate(flowers):
        cores.append(((i,j),2 if key=="west" or k%3==1 else 1))
    for p in extra:
        dist,idx=local.query(p)
        if dist<.197:cores.append((ij[idx],1))
    g=np.random.default_rng(204 if key=="south" else 217)
    tone=g.choice(4,len(world),p=(.43,.29,.19,.09))
    for point,count in cores:
        x,y=(ij-point).T
        ring=np.maximum(np.maximum(abs(x),abs(y)),abs(x+y))
        tone[ring<count]=4
        mask=ring==count
        tone[mask]=g.integers(5,7,mask.sum())
    # Keep the flowers in the base level. An editor may hide ordinary
    # running bonds at a distance without dropping the red centres.
    fine=c.part(group,key+"_hex",1)
    colour=c.part(group,key+"_flowers")
    xy=world[:,None,:]+edge[None,:,:]
    for j,mat in enumerate(("hex0","hex1","hex2","hex3","hex_key","hex_coral","hex_lake")):
        pos=xy[tone==j]
        if not len(pos):continue
        part=fine if j<4 else colour
        pave_tiles(s,part,mat,pos)
    return (len(world),len(cores))


def flowers(c,s,key):
    split=box(-431.,-276.,-357.03,-184.)
    sides=[outline().intersection(split),outline().difference(split)]
    runs=[[],[]]
    centres=[]
    for j,line in enumerate(m.lines()):
        for t in np.arange(1.71,line.length-1.,4.296 if j in (1,2) else 4.57):
            p=line.interpolate(t)
            if p.distance(Polygon(m.WEST))<.62 or p.distance(Polygon(m.SOUTH))<.51:continue
            if any(p.distance(other)<2.861 for other in centres):continue
            centres.append(p)
            runs[int(not split.contains(p))].append(p.coords[0])
    for tag,domain,row in zip(("west","south"),sides,runs):
        qty,centres=tessellate(c,s,key,domain,tag,row)
        print("Lawn",tag,qty,"hexagons",centres,"centres",flush=True)


def build(c,s):
    key=c.group("meadow","大草坪 · 花砖园路和坐凳","prop","校图 · VR 2_d / 2-04 / 2-17",(-347.52,-246.844))
    flowers(c,s,key)
    furniture(c,s,key)
    shield(c,s,key)


def cameras(c):
    cam=c.camera
    cam("MeadowAir","大草坪 · 上空",(-351.,-246.,127.645),(-351.03,-249.8,1.611),19.908)
    cam("MeadowRing","大草坪 · 小环与弯道",(-344.11,-266.27,15.317),
        (-322.27,-234.93,2.336),29.369)
    cam("MeadowSouth","大草坪 · 孔子路入口",(-318.064,-313.513,-.044),
        (-315.513,-279.13,2.913),25.117)
    cam("MeadowPlaque","大草坪 · 西侧广场",(-384.127,-233.747,5.015),
        (-377.457,-221.619,4.762),22.456)
    cam("MeadowTile","大草坪 · 六角砖",(-383.857,-232.689,5.176),
        (-382.537,-230.228,3.473),25.784)
    cam("MeadowFlower","大草坪 · 南侧双弧广场",(-320.241,-285.839,3.328),
        (-321.493,-276.57,2.334),20.553)
    cam("MeadowSward","大草坪 · 从小环看宿舍",(-320.271,-246.153,5.943),
        (-365.631,-237.909,7.236),26.33)
    cam("MeadowTopiary","大草坪 · 两层绿篱",(-336.475,-239.8,15.218),
        (-355.928,-238.86,3.623),28.52)
    cam("MeadowBench","大草坪 · 林边坐凳",(-394.864,-234.373,4.549),
        (-382.693,-224.92,4.381),24.335)


def bed(c,s,key,id0,vertices,g):
    """Low coping follows the grade with two openings for the benches."""
    from arbor import spray
    line=v.spline(vertices,.093)
    rim=c.part(key,"planters")
    green=c.part(key,"azaleas",1)
    length=line.length
    # The pale top edge remains visible from directly above.
    def point(t,d,z):
        x,y=line.interpolate(t).coords[0]
        a,b=line.interpolate(max(t-.182,0.)).coords[0]
        e,f=line.interpolate(t+.182).coords[0]
        angle=atan2(f-b,e-a)
        return (x-sin(angle)*d,y+cos(angle)*d,s.z(x,y)+m.DEPTH+z)
    from century_road import SHELL
    def course(start,end,l,r,bottom,top,mat):
        rim.add([point(t,d,h) for d in (l,r) for t,h in
                 ((start,bottom),(end,bottom),(end,top),(start,top))],SHELL,mat)
    cuts=np.linspace(0.,length,round(length/.346)+1)
    for j,(a,b) in enumerate(zip(cuts,cuts[1:])):
        course(a,b,-.371,.371,-.202,.321,"clay")
        course(a+.003,b-.003,-.403,-.211,.311,.409,"terracotta")
        course(a+.003,b-.003,.211,.403,.311,.409,"terracotta")
        for t in np.linspace(a,b,3,endpoint=False):
            x,y,z=point(t+.024,g.uniform(-.063,.063),.496)
            shade=1 if id0 in (0,6,7) else 0 if id0 in (1,3,5,8) else 4
            green.oval(x,y,z,.339,.312,.194,f"leaf{shade}_1",6,4,g,.391)
            for i in range(10):
                angle=g.random()*pi*2
                r=.294*g.random()**.5
                shoot=(x+r*cos(angle),y+r*sin(angle),z+.211-r*.139+g.uniform(-.042,.04))
                spray(green,g,shoot,angle,g.randint(1,3),shade,.117)
        x,y,z=point((a+b)/2,0.,-.18)
        dx,dy,_=point(b,0.,0.)
        c.obstacle(key,x,y,b-a+.044,.78,z,.926,atan2(dy-y,dx-x))
    for t in (0.,length-.159):course(t,t+.159,-.212,.212,.314,.409,"terracotta")


def seat(c,s,key,a,b):
    """Recessed dark wooden slats between sections of planting."""
    p=c.part(key,"seating")
    x,y=(np.array(a)+np.array(b))*.5
    e,f=np.array(b)-a
    angle=atan2(f,e)
    length=np.hypot(e,f)-.092
    z=s.z(x,y)+m.DEPTH
    with p.at(x,y,z,angle):
        for i in (-1,1):
            u=(length*.5-.224)*i
            for j in (-1,1):
                p.box(u,j*.154,.136,.081,.071,.553,"rail")
                p.box(u,j*.154,.018,.152,.117,.086,"iron")
            p.box(u,0,.407,.084,.488,.067,"iron")
            p.tube((u,.158,.413),(u,.257,.828),.031,"iron",7)
        for t in range(4):
            p.box(0.,-.195+.117*t,.458,length,.107,.061,"timber" if t%2 else "mahogany")
        for j in range(2):
            p.box(0.,.196+.021*j,.643+j*.127,length,.061,.103,"mahogany")
    c.obstacle(key,x,y,length,.481,z-.147,1.064,angle)


def furniture(c,s,key):
    rand=Random(20422)
    for j,vertices in enumerate(m.BEDS):bed(c,s,key,j,vertices,rand)
    for i in (0,1,2,4,5):seat(c,s,key,m.BEDS[i][-1],m.BEDS[i+1][0])
    fixtures=c.part(key,"cabinets")
    for x,y,angle in m.BOXES:
        z=s.z(x,y)+m.DEPTH
        with fixtures.at(x,y,z,angle):
            fixtures.box(0.,0.,.391,.967,.41,.952,"porcelain")
            fixtures.box(0.,0.,.14,1.,.459,.191,"slate")
            fixtures.box(0.,0.,.875,1.023,.498,.078,"pale")
            fixtures.box(0.,-.209,.553,.014,.021,.582,"stone")
            for i in (-1,1):
                fixtures.box(.227*i,-.212,.597,.316,.032,.091,"ink")
                fixtures.box(.11*i,-.213,.451,.053,.032,.071,"iron")
        c.obstacle(key,x,y,1.,.47,z-.109,1.082,angle)
    d=c.part(key,"covers")
    for x,y,length,width in m.PADS:
        z=s.z(x,y)
        with d.at(x,y,z,.002):
            d.box(0,0,-.126,length,width,.361,"slate")
            d.box(0,0,.054,length-.088,width-.081,.026,"iron")
            for j in (-1,1):
                d.box(.284*length*j,0,.069,.158,.053,.019,"metal")
        c.obstacle(key,x,y,length,width,z-.119,.207)
    # The loosely aligned flagstones fade into the trees east of no. 12.
    p=c.part(key,"stepping")
    for x,y in m.STONES:
        count=rand.randint(7,11)
        r=rand.uniform(.603,.756)
        coords=[]
        for j in range(count):
            a=2*pi*j/count
            coords.append((x+r*rand.uniform(.802,1.088)*cos(a),
                           y+.539*rand.uniform(.68,.936)*sin(a)))
        z=s.z(x,y)
        p.prism(coords,z-.231,z+.074,rand.choice(("gneiss","flag_grey","foundation")))
    # Red insets lie across the northern access to each plaza.
    for region in [((-371.213,-228.689),(-369.688,-229.997)),
                   ((-315.365,-276.949),(-313.316,-276.273))]:
        strip=LineString(region).buffer(.286,cap_style="flat")
        cover(s,p,strip,"terracotta",m.DEPTH+.013)


def shield(c,s,key):
    """Two clipped layers in the form seen on 2_d, with gaps kept open."""
    from arbor import spray
    body=c.part(key,"topiary")
    detail=c.part(key,"sprays",1)
    random=Random("summer lawn")
    for row,(stroke,width,height,shade) in enumerate(m.TOPIARY):
        line=v.spline(stroke,.13)
        n=int(ceil(line.length/.203))
        ring=[]
        for j in range(n+1):
            t=line.length*j/n
            x,y=line.interpolate(t).coords[0]
            a,b=line.interpolate(max(0.,t-.214)).coords[0]
            u,w=line.interpolate(t+.214).coords[0]
            angle=atan2(w-b,u-a)
            side=(-sin(angle),cos(angle))
            z=s.z(x,y)
            fresh=[]
            for k,(off,q) in enumerate([(-.44,-.292),(-.51,.44),(-.459,.923),
                    (-.337,1.),(.0,1.021),(.343,1.),(.47,.893),(.5,.313),(.428,-.202)]):
                d=off*width+random.uniform(-.034,.033)
                f=(x+d*side[0],y+d*side[1],z+q*height+random.uniform(-.049,.031))
                fresh.append(f)
                if 2<=k<=6:
                    spray(detail,random,f,angle+(1 if k>3 else -1)*1.421,
                          random.randint(1,4),shade,.126)
            if j==0:
                body.panel(fresh,f"leaf{shade}_1")
            else:
                for k in range(len(fresh)-1):
                    col=2 if k in (2,3,4,5) else 0
                    tone=min(4,col+random.choice((0,0,1,1,2)))
                    body.panel((ring[k],fresh[k],fresh[k+1],ring[k+1]),f"leaf{shade}_{tone}")
            ring=fresh
            if j%4==1:c.obstacle(key,x,y,.916,width,z-.103,height+.143,angle)
        body.panel(ring[::-1],f"leaf{shade}_1")
