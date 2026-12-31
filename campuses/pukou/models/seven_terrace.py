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
    edge(c)
    threshold(c)
    vantage(c,s,surface)
