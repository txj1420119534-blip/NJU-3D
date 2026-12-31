"""Paving between the north lane, the skew elevation and the curved road."""
from math import ceil
from types import SimpleNamespace
import numpy as np
import shapely as sh
import seven as b
import seven_east as e
import seven_yard as y
import ribbons
from seven_shell import LEVEL,facade,axis

KEY=y.KEY


def pavement(c,s):
    outline=e.edge()
    if not isinstance(outline,sh.Polygon) or not outline.is_valid:
        raise ValueError("A single apron on the near side of the road is required")
    p=c.part(KEY,"rear_apron")
    # Refine on the diagonals of the underlying terrain grid. A face
    # never spans both sides of a crease in the original terrain.
    n=max(1,ceil(s.step/1.841))
    x0,y0,x1,y1=outline.bounds
    step=s.step/n
    def span(q,lo,hi):
        k=np.floor((lo-q)/step)
        return q+(k+np.arange(ceil((hi-lo)/step)+4))*step
    grid=SimpleNamespace(X=span(s.X[0],x0,x1),Y=span(s.Y[0],y0,y1),step=step)
    xy,faces=ribbons.triangulate(grid,outline)
    ground=ribbons.ground(s,xy)
    xyz=np.c_[xy,e.level(xy,ground)].astype("f4").astype(float)
    p.add(xyz.tolist(),faces.tolist(),"concrete")
    road=e.verge.axis().buffer(3.069).intersection(sh.box(-433.,-112.,-409.,-86.))
    c.seven["terrace"]=dict(points=xyz.tolist(),index=faces.tolist(),bounds=outline.bounds,
                             road=list(road.exterior.coords),offset=e.verge.HEIGHT)
    pairs=faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _,k,count=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True,return_index=True)
    ends=pairs[k[count==1]]
    # Lower the retaining wall to meet the bank even under the high ledge.
    q=c.part(KEY,"rear_foundation")
    for a,d in ends:
        A,D=xyz[a],xyz[d]
        q.panel([A,(*A[:2],ground[a]-.168),(*D[:2],ground[d]-.168),D],"foundation")
    s.reserve.append(outline.buffer(.13))
    return e.prepare(c.seven["terrace"])


def edge(c):
    p=c.part(KEY,"rear_guard")
    k=c.part(KEY,"rear_rails",1)
    with p.at(b.X,b.Y,0.,b.YAW),k.at(b.X,b.Y,0.,b.YAW):
        # Exact guard detail under the tree crowns is unknown. Follow
        # the part of the apron exposed above the lower kitchen yard.
        chain=[*e.OUTLINE[-4:],e.SOUTH]
        for a,d in zip(chain,chain[1:]):
            with facade(a,d,p,k) as n:
                p.block(-.045,n+.045,-.071,.118,7.451,7.729,"aggregate")
                p.block(-.027,n+.027,-.047,.078,8.52,8.601,"iron")
                k.block(.0,n,-.017,.047,7.788,7.831,"rail")
                count=ceil(n/.135)
                for i in range(count):
                    thick=i%10==0
                    w=.051 if thick else .022
                    k.box(i*n/count,.016,8.131,w,w,.874,"iron" if thick else "rail")
                p.box(n,.016,8.131,.054,.054,.874,"iron")
            u,v=np.mean([a,d],axis=0)
            span,angle=axis(a,d)
            c.obstacle(KEY,*b.world(u,v),span,.237,2.73,5.901,b.YAW+angle)


def threshold(c):
    p=c.part(KEY,"staff_step")
    a,d,_=e.DOOR
    with p.at(b.X,b.Y,0.,b.YAW),facade(e.START,e.END,p):
        p.block(a-.098,d+.098,-.842,-.419,y.EAST_Z-.088,
                (LEVEL+.048+y.EAST_Z)*.5,"seven_stair")
        p.block(a+.047,d-.046,-.816,-.789,7.638,7.65,"gunmetal")
    n,angle=axis(e.START,e.END)
    c.obstacle(KEY,*e.world((a+d)*.5,.427),d-a+.17,.95,7.396,3.406,b.YAW+angle)


def vantage(c,s,surface):
    def cam(name,title,t,d,a,b,h,lens=23.):
        x,n=e.world(t,d)
        z=e.height(surface,x,n,float(s.z(x,n)))
        c.camera("D7"+name,title,(x,n,z+1.66),(*e.world(a,b),h),lens)
    cam("Bend","北弯 · 林下坡道",3.147,20.85,1.635,5.617,8.791)
    cam("Pavers","后场 · 铺装与弯道",1.713,7.712,.941,16.355,7.319,21.)
    cam("Doorstep","后场 · 门口高差",11.588,4.749,10.147,.274,8.748,20.)
    cam("Rail","后场 · 栏杆与端墙",-4.869,7.295,-6.183,1.731,8.954)
    cam("NJoin","后场 · 北巷交接",34.546,14.287,41.647,17.21,9.624)
    cam("TPlane","后场 · 贴墙向西",1.978,3.328,19.175,3.129,9.875,24.)


def build(c,s):
    surface=pavement(c,s)
    tile_beds(c)
    edge(c)
    shade(c,s)
    threshold(c)
    vantage(c,s,surface)


def tile_beds(c):
    """Drive all the relief, including the fan around the bend, from
    the exported triangle planes. The light strips are low stone boards.
    They do not introduce additional steps on the path.
    """
    data=c.seven["terrace"]
    tri=np.asarray(data["points"])[data["index"]]
    faces=sh.polygons(tri[:,:,:2])
    tree=sh.STRtree(faces)
    A=tri[:,0]
    N=np.cross(tri[:,1]-A,tri[:,2]-A)
    def clipped(p,shape,mat,dz,sides=False):
        idx=tree.query(shape,predicate="intersects")
        patches,a=sh.get_parts(sh.intersection(faces[idx],shape),return_index=True)
        ok=sh.area(patches)>1.e-7
        local,i=sh.get_parts(sh.constrained_delaunay_triangles(patches[ok]),return_index=True)
        if not len(local):return
        xy=sh.get_coordinates(sh.orient_polygons(local)).reshape(-1,4,2)[:,:3]
        xy=xy.astype("f4").astype(float)
        # Collapse slivers created at the boundary, before doing any
        # indexed or edge work. Use the position on the actual plane.
        l=xy[:,1]-xy[:,0]
        r=xy[:,2]-xy[:,0]
        keep=(l[:,0]*r[:,1]-l[:,1]*r[:,0])>1.2e-7
        k=idx[a[ok][i[keep]]]
        pts,unique,back=np.unique(xy[keep].reshape(-1,2),axis=0,return_index=True,
                                  return_inverse=True)
        f=back.reshape(-1,3)
        h=k[unique//3]
        z=A[h,2]-((pts-A[h,:2])*N[h,:2]).sum(axis=1)/N[h,2]
        xyz=np.c_[pts,z+dz]
        if sides:
            pairs=f[:,[0,1,1,2,2,0]].reshape(-1,2)
            _,ix,n=np.unique(np.sort(pairs,axis=1),axis=0,return_index=True,return_counts=True)
            edges=pairs[ix[n==1]]
            rim,order=np.unique(edges,return_inverse=True)
            i,j=edges.T
            a,b1=order.reshape(-1,2).T+len(xyz)
            xyz=np.vstack([xyz,xyz[rim]-[.0,.0,dz+.003]])
            f=np.vstack([f,np.c_[i,a,b1],np.c_[i,b1,j]])
        p.add(xyz.tolist(),f.tolist(),mat)
    q=c.part(KEY,"rear_joints")
    p=c.part(KEY,"rear_stones")
    for group,course in enumerate(e.TILES):
        rows=list(e.courses(course))
        shape=sh.union_all(rows)
        clipped(q,shape,"flame_seam" if group<2 else "flame_bed",.0023)
        for i,ring in enumerate(rows):
            colour=("flame_light","flame_bed","flame_gray","flame_warm","flame_bed")
            tone=colour[(i*3+group)%len(colour)]
            if group==2:tone="flame_gray" if i!=11 else "flame_light"
            clipped(p,ring.buffer(-(.038 if group<2 else .016),join_style="mitre"),
                    tone,.0071,True)


def shade(c,s):
    from math import tau
    from random import Random
    from rowtree import tree
    from landscape import hedge
    rng=Random(520412)
    # Reuse the two existing tree meshes. The narrow, upright crowns
    # on the low bank need a shorter horizontal reach at the windows.
    slender=c.part(KEY,"rear_evergreen")
    tree(slender,Random(523971),3,False)
    slender.vertices[:]=[(x*.713,n*.713,z*1.044) for x,n,z in slender.vertices]
    laurel=c.part(KEY,"laurel")
    wide=c.part(KEY,"street_tree")
    for i,(t,d,q) in enumerate(e.SHADE):
        if i in (5,31,32,33):p=slender
        else:p=wide if i in (0,4,9,12,16,19,21,24,26,30) else laurel
        x,n=e.world(t,d)
        z=s.z(x,n)
        c.instance(p,x,n,z-.081,rng.random()*tau,q)
        c.obstacle(KEY,x,n,.471*q,.471*q,z-.356,3.356*q)
    bush=c.part(KEY,"rear_shrubs")
    hedge(bush,Random(52711),"hedge2")
    for a,d in [((8.564,10.85),(17.88,10.707)),((19.88,11.19),(27.2,11.83)),
                ((27.613,12.085),(31.27,14.652)),((-4.427,11.266),(-4.441,14.927)),
                ((-9.766,5.41),(-9.574,8.324)),((6.019,12.67),(7.48,17.95)),
                ((-10.845,-.607),(-15.215,-2.776))]:
        for t,h in np.linspace(a,d,ceil(np.linalg.norm(np.subtract(a,d))/.931)+1):
            x,n=e.world(t+rng.uniform(-.165,.165),h+rng.uniform(-.166,.166))
            c.instance(bush,x,n,s.z(x,n)-.143,rng.random()*tau,rng.uniform(.436,.758))
