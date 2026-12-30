"""Short local adjustment to the campus loop by the track and Zhi.

Input road centres © OpenStreetMap contributors. See survey/NOTICE.txt.
The original survey references and landscaping sampler remain untouched.
"""
import numpy as np
import shapely as sh
from shapely.ops import substring
from geometry import GRID,mapxy,rotate
from civic import xyz
from tech_frame import CENTER
from terrain import chaikin

NEW=[(-32.96,114.49),(-43.81,115.41),(-52.83,122.61),(-74.58,140.327),
     (-90.361,155.543),(-103.48,168.583),(-111.667,175.314),
     (-112.065,182.423),(-111.942,192.201),(-112.21,202.229),
     (-112.473,209.616),(-114.866,223.073)]
LANE=[(-105.733,217.923),(-103.681,221.103),(-98.882,223.483),(-92.147,223.722),
      (-85.896,222.272),(-77.118,217.831),(-59.564,206.905),(-32.189,189.872),
      (-17.757,180.13),(-12.217,174.298),
      (-10.218,166.747),(-13.331,152.175),(-19.477,131.19),
      (-21.531,127.422),(-25.476,125.73),(-45.614,125.731),
      (-52.065,132.461),(-64.721,144.649),(-73.684,151.628),(-78.50,153.854),
      (-85.296,161.831),(-93.135,170.526),(-102.537,177.90),(-104.631,178.998)]


def metric(p):
    x,y=mapxy(*CENTER)
    return rotate(p[0]-x,p[1]-y,-GRID)


def realign(path,d,A,N):
    """Retain the station count so river, lawn and dashed-line indexing stay stable."""
    local=np.array([metric(q) for q in A])
    def index(x,y):
        k=int(np.argmin(np.linalg.norm(local-[x,y],axis=1)))
        assert np.linalg.norm(local[k]-[x,y])<1.
        return k
    a,b=index(-22.39,114.49),index(-118.64,233.81)
    way=chaikin([A[a],*[xyz(CENTER,x,y,0.)[:2] for x,y in NEW],A[b]],3)
    centre=sh.LineString(way)
    pre=substring(path,0.,d[a])
    post=substring(path,d[b],path.length)
    path=sh.LineString([*pre.coords,*way[1:-1],*post.coords])
    lengths=np.linspace(0.,centre.length,b-a+1)
    points=sh.get_coordinates(sh.line_interpolate_point(centre,lengths))
    A[a:b+1]=points
    d=np.r_[d[:a],d[a]+lengths,d[b+1:]-d[b]+d[a]+centre.length]
    assert np.all(np.diff(d)>.95) and abs(d[-1]-path.length)<1.e-3
    tangents=A[a+1:b+2]-A[a-1:b]
    N[a:b+1]=tangents[:,::-1]*[-1.,1.]/np.linalg.norm(tangents,axis=1)[:,None]
    return path,d,A,N,centre


def verge(A,standard):
    local=np.array([metric(q) for q in A])
    on=(local[:,0]>-129.)&(local[:,0]<-91.)
    t=np.clip((np.abs(local[:,1]-191.7)-16.76)/10.2,0.,1.)
    return np.where(on,.539+(standard-.539)*t,standard)[:,None]


def skip_light(x,y):
    u,v=metric((x,y))
    return -126.<u<-27. and 115.<v<225.
