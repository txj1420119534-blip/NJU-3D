"""Yanxi Road. G05/G06 image line errors and real mesh support tests.

OSM road © OpenStreetMap contributors, ODbL 1.0, survey/NOTICE.txt.
The original comparison uses the former smoothed centreline. Curb
observations are unsigned point-to-curve distances in the two gates.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import tri,shaft
from geometry import read_model
from gym_frame import OBLIQUE,FRONT
from gym_ground import approach,parking_shape
from gym_lane import mouth,site,cross,Y,X,HALF,Z,ENDS,WEST,ENTRY,PAVE
from huqiufit import dist
from forumfit import project
from transport import observed,chaikin
from photogates import command

def g06(p):return np.asarray(p)*1240/1536+[0,1445*1240/3950]
def g05(p):return np.asarray(p)*798/1197+[0,265]
# upper stripe centre based on near-side white line. West and east edges, dash ends.
west=g06([(102,213),(146,155),(166,112),(166,99),(157,77),(144,68),(125,61),(87,55),(55,53)])
east=g06([(1107,207),(1012,184),(946,169),(823,143),(711,118),
          (596,98),(485,76),(392,60),(335,53),(278,46),(235,42),(190,39)])
dash=g06([(571,199),(508,163),(460,138),(431,124),(406,110),
          (382,101),(362,93),(349,87),(331,81),(317,77),(300,73),(285,69),(274,66),(263,63),(217,54),(182,48)])
apron=g06([(1503,203),(1419,188),(1344,174),(1277,156),
           (1180,134),(1137,118),(1117,102),(1126,92),(1166,81),(1248,64),(1321,50),(1382,43)])
north=g05([(201,129),(232,114),(267,95),(290,81),(308,67),(315,56),(303,46),(278,39),(250,36),(210,35)])
south=g05([(1013,129),(972,112),(942,99),(905,79),(888,64),(885,55),(904,46),(932,40),(969,36),(1001,35)])


def image(p,c=OBLIQUE,z=Z):
    return project(c[:8],np.c_[p,np.full(len(p),z)],roll=c[8],trial=True)


def lanes(p):
    t=np.gradient(p,axis=0)
    v=HALF*np.c_[-t[:,1],t[:,0]]/np.linalg.norm(t,axis=1)[:,None]
    return p+v,p,p-v


def compare(bands):
    # The road turns behind the oblique camera at its southern end.
    return [dist(m,image(q[q[:,1]>OBLIQUE[1]-2])) for m,q in zip((west,dash,east),bands)]


def solve():
    # Fixed width, weak position and curvature constraints outside the photo.
    prior=np.array([-65.98,-66.94,-66.45,-66.6,-67.82,-70.66,-71.69,
                    -71.77,-70.2,-66.49,-62.1,-61.59])
    yy=np.linspace(-108.,85.,721)
    def err(v):
        f=np.c_[CubicSpline(Y,v,bc_type='natural')(yy),yy]
        a,b,c=compare(lanes(f))
        return np.r_[(prior-v)*[1.14,.75,.68,.68,.54,.71,1.92,2.,2.,2.,2.,2.],
                     a[1::2]/2,b[1::2]/2,c[1::2]/2,np.diff(f[::34,0],n=2)/.6]
    sol=least_squares(err,prior,x_scale='jac')
    f=CubicSpline(Y,sol.x,bc_type='natural')
    def arc(sign,y,d,stop):
        x=f(stop)
        k=f(stop,1)
        h=1./np.hypot(k,1.)
        r=(stop-y-sign*d+HALF*h*k)/(sign-h*k)
        a=x-(HALF+r)*h
        b=y+sign*(r+d)
        t=np.linspace(-np.pi*.5*sign,-np.arctan(k),97)
        return np.c_[a+np.cos(t)*r,b+np.sin(t)*r]
    def second(p):
        d0=dist(north,image(arc(1,*p[:3]),FRONT))
        d1=dist(south,image(arc(-1,*p[:2],p[3]),FRONT))
        return np.r_[d0[1::2],d1[1::2],(p-[-1.,3.4,13.,-16.])/[.26,.41,3.,3.]]
    fit=least_squares(second,[-1.,3.4,13.,-16.])
    assert max(abs(sol.x-X))<.002
    assert max(abs(fit.x-[WEST,ENTRY,ENDS[1],ENDS[-1]]))<.01
    return sol.x.round(6).tolist(),fit.x.round(6).tolist()


def stats(e):
    def rms(d):return round(float(np.sqrt((d*d).mean())),3)
    return dict(count=len(e),all_px=rms(e),odd_px=rms(e[1::2]),
                even_px=rms(e[::2]),max_px=round(float(max(e)),3))


def run(model,out=None,tool=None,spp=4):
    knots=solve()
    meta,get=read_model(model)
    parts={p['key']:p for p in meta['parts']}
    road=meta['meta']['gym_lane']
    centre=np.asarray(road['centre'])
    v,f,m,pose=get(parts['gym_lane'])
    assert len(pose)==1 and np.linalg.norm(site(*pose[0,:2]))<.001
    index=cKDTree(v)
    def take(P):
        d,idx=index.query(np.c_[P,np.full(len(P),Z)])
        assert max(d)<.0001
        return v[idx,:2].astype(float)
    old=np.array([site(x,y) for x,y in chaikin(observed(1596831415)[56:69],1)])
    mid=centre[(centre[:,1]>=Y[0])&(centre[:,1]<=Y[-1]),1]
    read=[take(np.array([cross(y,lateral) for y in mid])) for lateral in (-HALF,0.,HALF)]
    errors=compare(read)
    aprons=[stats(dist(m,image(take(np.array(mouth(s)[1:])),FRONT)))
            for m,s in [(north,1),(south,-1)]]
    # All twelve observations were used to shape the paving.
    lawn=get(parts['gym_lawn'])[0]
    glead=np.array(approach().exterior.coords)[:len(apron)]
    d,idx=cKDTree(lawn).query(np.c_[glead,np.full(len(apron),PAVE-.012)])
    assert max(d)<.0001
    leading=stats(dist(apron,image(lawn[idx,:2],OBLIQUE,PAVE)))
    assert leading['all_px']<3.
    # Verify asphalt under the centreline and the two wheel paths.
    tag=next(i for i,m in enumerate(meta['materials']) if m[0]=='asphalt')
    triangles=v[tri(f[m==tag])].astype(float)
    up=shaft(triangles,(-99.,-109.,-56.,83.))
    heights=[]
    for y in np.arange(-105.961,80.95,.239):
        for d in (-2.95,-1.48,0.,1.48,2.95):
            h=up(*cross(y,d))
            assert len(h)
            heights.append(abs(h[-1]-Z))
    assert max(heights)<.001
    # Candidate tree stems and lampposts; the plaza island is excluded.
    street=sh.LineString(centre).buffer(HALF)
    turn=sh.Polygon(mouth(-1)+mouth(1)[::-1])
    cars=sh.union_all([parking_shape(s)[0] for s in (-1,1)]+[street,turn])
    places=[]
    for p in meta['parts']:
        if p['key'].startswith('leaf_') or p['key']=='light':
            for u,v,*_ in get(p)[-1]:
                x,y=site(float(u),float(v))
                if -105.<x<-52. and -108.<y<94.:
                    places.append((p['key'],x,y))
    onroad=[(k,x,y) for k,x,y in places if sh.contains_xy(cars,x,y)]
    assert not onroad,onroad
    assert max(stats(e)['all_px'] for e in errors)<6.
    return dict(solve=knots,lanes=['west','centre','east'],osm=[stats(r) for r in compare(lanes(old))],
                road=[stats(r) for r in errors],g05=aprons,g06_lawn=leading,asphalt_samples=len(heights),
                max_surface_m=float(max(heights)),stems_and_lights=len(places),inside=onroad,
                relocations=road.get('transplants',{}),access=road['parking_estimate'])


if __name__=='__main__':
    command(run)
