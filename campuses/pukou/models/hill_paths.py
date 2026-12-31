"""Walkable stone and pebble routes between the eastern dorms and Xishan Rd."""
from math import ceil,cos,sin,tau,hypot
from random import Random

import numpy as np
import shapely as sh

import dining as d
import trail as g


def local(c,key,label,detail=0):
    p=c.part(key,label,detail)
    return p


def solid(p,ring,drop,mat):
    """An upward polygon closed with a skirt. The bottom can be below soil."""
    n=len(ring)
    bottom=[(x,y,z-drop) for x,y,z in ring]
    faces=[tuple(range(n)),tuple(range(n*2-1,n-1,-1))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,i+n,j+n,j))
    p.add(ring+bottom,faces,mat)


def along(q,v,z=0.):
    return (q[0]+q[3]*v,q[1]+q[4]*v,q[2]+z)


def slab(a,b,lo,hi,z=0.):
    return [along(a,lo,z),along(b,lo,z),along(b,hi,z),along(a,hi,z)]


class Path:
    """Arc distance measured at the centre, across distance in metres."""
    def __init__(self,rows):
        self.rows=rows
        self.d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(rows[:,:2],axis=0),axis=1))]
        self.w=np.linalg.norm(rows[:,3:],axis=1)
        self.length=self.d[-1]

    def at(self,x):
        j=min(len(self.rows)-2,max(0,int(self.d.searchsorted(x)-1)))
        f=(x-self.d[j])/(self.d[j+1]-self.d[j])
        return self.rows[j]+f*(self.rows[j+1]-self.rows[j])

    def point(self,x,v,z=0.):
        q=self.at(x)
        return along(q,v/hypot(*q[3:]),z)

    def ground(self,p,mat,dz):
        for a,b in zip(self.rows,self.rows[1:]):
            solid(p,slab(a,b,-1.,1.,dz),.678,mat)


def flags(p,r,path,step):
    """Uneven exposed stones. Clip bedding and joints separately in the path frame."""
    left=np.c_[path.d,path.w]
    right=np.c_[path.d,-path.w]
    face=sh.Polygon(np.r_[right,left[::-1]])
    seeds=[(step*(k+r.uniform(-.427,.427)),step*(j*.84+r.uniform(-.35,.35)))
           for k in range(-1,ceil(path.length/step)+2) for j in range(-6,7)]
    for cell in sh.voronoi_polygons(sh.MultiPoint(seeds)).geoms:
        item=cell.intersection(face)
        if item.is_empty or item.area<.008:continue
        item=item.buffer(-r.uniform(.009,.017),join_style="bevel").simplify(.009)
        if item.is_empty or item.geom_type!="Polygon" or item.area<.008:continue
        item=sh.orient_polygons(item)
        rim=list(item.exterior.coords)[:-1]
        if len(rim)<3:continue
        # A narrow secondary arris catches the light at a shallow angle.
        mid=item.centroid.coords[0]
        z=r.uniform(-.002,.0041)
        # Reduce the arris depth on very narrow fragments. The underlying
        # slope and the local bevel both contribute to the contact normal.
        depth=min(.0042,item.exterior.distance(item.centroid)*.053)
        nodes=[path.point(u,v,z-depth) for u,v in rim]
        lid=[path.point(u*.887+mid[0]*.113,v*.887+mid[1]*.113,z) for u,v in rim]
        pos=path.point(*mid,z+r.uniform(.0001,.0019))
        n=len(nodes)
        low=[(x,y,t-.047) for x,y,t in nodes]
        # Preserve winding even when a thin corner was cut off by the verge.
        area=np.cross(np.subtract(lid,pos),np.subtract(np.roll(lid,-1,axis=0),pos))[:,2]
        if area.min()<4.e-6:continue
        faces=[]
        for i in range(n):
            j=(i+1)%n
            faces.extend(((n+i,n+j,n*3),(i,j,j+n,i+n),(i,i+2*n,j+2*n,j)))
        faces.append(tuple(range(3*n-1,2*n-1,-1)))
        p.add(nodes+lid+low+[pos],faces,"hill_chip"+str(r.choice((0,1,2,3,4,5,6,7,8,4,1,2))))


def pebbles(p,r,path):
    """Staggered small stones over continuous bedding. Batch by material."""
    # Worn cobbles have a broad top and six exposed flanks. The rim is
    # bedded into the gravel. Use one shared radial fan per stone.
    cells=[([],[]) for _ in range(10)]
    du=.084
    dv=.055
    for i,u in enumerate(np.arange(.055,path.length-.031,du)):
        q=path.at(u)
        room=hypot(*q[3:])-.173
        if room<.047:continue
        for j in range(-int(room/dv),int(room/dv)+1):
            v=(j+(i%2)*.473+r.uniform(-.114,.114))*dv
            if abs(v)>room:continue
            k=u+r.uniform(-.015,.015)
            angle=r.uniform(-.43,.43)
            a,b=cos(angle),sin(angle)
            wide=r.uniform(.032,.048)
            slim=r.uniform(.020,.029)
            nodes,faces=cells[r.randrange(10)]
            ix=len(nodes)
            peak=r.uniform(.0009,.0041)
            # Small flat in the middle, darker gaps towards the edge.
            nodes.append(path.point(k,v,peak))
            for l in range(6):
                t=l*tau/6.+r.uniform(-.124,.124)
                x=wide*cos(t)*r.uniform(.826,1.076)
                y=slim*sin(t)*r.uniform(.883,1.066)
                nodes.append(path.point(k+a*x-b*y,v+a*y+b*x,-.0053))
                faces.append((ix,ix+1+l,ix+1+(l+1)%6))
    for j,(nodes,faces) in enumerate(cells):
        p.add(nodes,faces,"hill_chip"+str(j))


def edge(p,r,path,fork):
    for i in range(ceil(path.length/.684)):
        start=.684*i
        length=min(path.length-start,.684)
        if length<.029:continue
        knots=np.linspace(start+.003,start+length-.003,5)
        for v in (-1.,1.):
            rows=[path.at(x) for x in knots]
            mat=r.choice(("hill_rim","hill_rim","hill_sand","hill_rim","granite"))
            for a,b in zip(rows,rows[1:]):
                # Stop the inside border just short of the shared paving.
                if fork and v<0. and b[0]>75.84:continue
                def band(q):
                    w=hypot(*q[3:])
                    inner=max(-.99,1.-.143/max(.018,w))
                    return [along(q,t,.0067) for t in sorted((v,v*inner))]
                aa,ab=band(a)
                ba,bb=band(b)
                solid(p,[aa,ba,bb,ab],.131,mat)


def dressed(p,r,a,b,lo,hi,rise,mat):
    """Worn nosing and varying depth of dark stone over the lighter joint."""
    mid=(lo+hi)*.5
    nose=r.uniform(-.026,-.013)
    # Section parameters are fractions of the row spacing and half-width.
    # Six vertices let the two exposed arrises break at different positions.
    def rim(t,cut,offset):
        left=lo+offset
        right=hi-offset
        return [(t,left+cut),(t+cut*1.527,left),(.992,left),
                (.992,right),(t+cut*1.314,right),(t,right-cut)]
    dz=r.uniform(-.0018,.0018)
    edge=r.uniform(.008,.017)
    outlines=[rim(nose+.022,edge,.016),rim(nose,edge,.004),
              rim(nose+.003,edge*1.19,.006),rim(nose+.047,edge*1.7,.013)]
    exposure=r.uniform(.503,1.063)
    profile=[-rise*(exposure+r.uniform(-.113,.113)) for _ in range(6)]
    nodes=[]
    for j,ring in enumerate(outlines):
        for k,(t,v) in enumerate(ring):
            z=(dz,dz-r.uniform(.0037,.0052),profile[k],profile[k]-.019)[j]
            nodes.append(along(a+(b-a)*t,v,z))
    faces=[tuple(range(6)),tuple(range(23,17,-1))]
    for j in (0,6,12):
        for i in range(6):
            k=j+(i+1)%6
            faces.append((i+j,i+j+6,k+6,k))
    p.add(nodes,faces,mat)


def steps(c,key,side):
    p=local(c,key,side+"_steps")
    q=local(c,key,side+"_risers")
    rows=g.stairs(side)
    r=Random(3211 if side=="South" else 3103)
    with p.at(d.X,d.Y,d.Z,d.ANGLE),q.at(d.X,d.Y,d.Z,d.ANGLE):
        for j,(a,b) in enumerate(zip(rows[1:-1],rows[2:]),1):
            bottom=rows[j-1,2]-.067
            z=a[2]
            rise=z-bottom
            w=hypot(*a[3:])
            t=a.copy()
            incoming=b.copy()
            incoming[2]=z
            # Separate each tread, the fine joints are level with nearby stones.
            solid(p,slab(t,incoming,-1.,1.,-.008),rise+.293,"hill_bed")
            n=r.choice([5,6,7] if side=="South" else [4,5,6])
            edges=[-1.,*(i*2/n-1+r.uniform(-.077,.077) for i in range(1,n)),1.]
            for l,u in zip(edges,edges[1:]):
                mat=r.choice((0,1,2,2,3,5,6,7,7,8))
                dressed(q,r,t,incoming,l,u,z-rows[j-1,2],"hill_chip"+str(mat))
            if side!="South":continue
            # Two sloping flat margins, no handrail is visible in the view.
            for sign in (-1.,1.):
                v0,v1=sorted((sign,sign*(1.+.284/w)))
                lo=a.copy()
                lo[2]=rows[j-1,2]
                hi=incoming
                dz=.013
                solid(p,slab(lo,hi,v0,v1,dz),.532,
                      r.choice(("hill_rim","hill_rim","hill_sand","granite")))


def banks(c,key,s):
    """Local infill under the stairs in addition to the 4/8 m campus mesh."""
    p=local(c,key,"soil")
    s.hill_ground={}
    r=Random(279)
    with p.at(d.X,d.Y,d.Z,d.ANGLE):
        for name,rows in s.c.hill_guide["banks"].items():
            knots=np.array(rows)
            x=knots[:,0]
            stride=ceil((x[-1]-x[0])/.274)
            # Equal spacing avoids sliver triangles where a grade break
            # falls only millimetres from a regular knot.
            last=None
            sampled=[]
            for t in np.linspace(x[0],x[-1],stride+1):
                v,h,w=[np.interp(t,x,q) for q in knots[:,1:].T]
                points=[]
                for k in range(-27,28):
                    y=v+k*.247
                    base=s.z(*d.world(t,y))-d.Z
                    z=g.shoulder((t,v,h,w),y,base)
                    fade=min(1.,max(0.,min(t-x[0],x[-1]-t)/1.189))
                    if name=="North" and t<70.:fade=min(1.,(t-x[0])/.698)
                    points.append((t,y,base-.024+fade*(z-base+.024)))
                if last:
                    for j in range(len(last)-1):
                        group="hill_soil"+str(r.choices([0,1,2],[2,6,1])[0])
                        p.panel([last[j],points[j],points[j+1],last[j+1]],group)
                last=points
                sampled.append(points)
            s.hill_ground[name]=np.asarray(sampled)


def stones(c,key):
    p=local(c,key,"stops")
    with p.at(d.X,d.Y,d.Z,d.ANGLE):
        for x,y in g.STOPS:
            z=g.BEND[0][2]+.006
            p.frustum(x,y,z-.034,.183,.176,.064,"hill_grit",24)
            p.oval(x,y,z+.154,.208,.208,.209,"granite",24,14)
            c.obstacle(key,*d.world(x,y),.353,.353,d.Z+z-.07,.488)


def build(c,s):
    key=c.group(g.KEY,"竹山西侧 · 三条林径","road",
                "VR 2-11 / 2-12 / 3-10 / 2-17, 2024 map",d.world(89.,44.),"estimated")
    banks(c,key,s)
    for side in g.FLIGHTS:steps(c,key,side)
    for i,(name,rows) in enumerate(s.hill_paths.items()):
        r=Random(6511+i)
        base=local(c,key,name+"_bed")
        walk=local(c,key,name+"_paving",int(name in ("Fork","Bend")))
        path=Path(rows)
        with base.at(d.X,d.Y,d.Z,d.ANGLE),walk.at(d.X,d.Y,d.Z,d.ANGLE):
            if name in ("Fork","Bend"):
                path.ground(base,"hill_grit",-.0044)
                edge(base,r,path,name=="Fork")
                pebbles(walk,r,path)
            else:
                path.ground(base,"hill_grout",-.008 if name=="Flare" else -.013)
                flags(walk,r,path,.361 if name in ("Flare","Crest") else .414)
    stones(c,key)
