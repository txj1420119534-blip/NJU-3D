"""The Scholars' Grove in V265 and G07.

All coordinates are manually sampled controls, in full-resolution pixels
after applying near(). See notes/scholars-01.md for registration, scale and
failure cases. The two fitted cameras share six foreground observations.
"""
from pathlib import Path
from math import cos,sin
from functools import lru_cache
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import tri,apply,shaft
from photogates import command
from trailcheck import clearance
from geometry import read_model,uv,mapxy,wing,AXIS,rotate,SCALE
from ring_road import ROT,BASE
from terrain import Terrain
from lizefront import observations,anchor,INIT,WEIGHT,UV,SCALE as IMP
from forumfit import project
from scholar_frame import grade,DAY,DUSK,basin
import phonefit
import hall_frame as H


@lru_cache(maxsize=1)
def old_grid():
    return Terrain(grade_grove=False)


points,_=observations()
h=np.array([anchor(H.CENTRE,*q) for q in phonefit.object_points()])


def index(q):
    return np.array(uv(*(BASE+ROT@q[:2])))


def ground(u,v):
    return (np.array(mapxy(u,v))-BASE)@ROT


def photo(c,p):
    return project(c[:8],np.array(p),trial=True,roll=c[8])
r=np.array([*points[:10],*h[:3],*h[15:]])
obs=np.array([*([452.,928.]+np.array([[55,76],[515,76],[48,92],[514,92],[512,161],[591,154],[590,192],[633,7],[766,6],[625,5]])*1763/881),
                                                    *([2180.,1071.]+np.array([[153,50],[249,87],[602,87],[305,107],[546,107],[346,114],[508,114],[347,163],[506,163]])*950/780)])
init=np.r_[ground(886.,898.),52.,166.,-5.3,2834.,1920.,1080.,.0]
scale=np.array([76.,62.,12.,9.,4.,418.,51.,42.,.021])
sigma=np.array([4,4,5,5,11,13,10,17,17,22,15,8,9,12,12,9,10,9,10])


def score(c,p=r,o=obs):return np.r_[(c-init)/scale, ((photo(c,p)-o)/sigma[:,None]).ravel()]

ob2=np.array([*(UV+observations()[1][:10]*IMP),
                                *([2910.,1216.]+np.array([[158.,121.],[326.,149.],[602.,129.],
                        [376.,160.],[564.,147.],[411.,165.],[538.,156.],[411.,211.],[538.,199.]])*1110./810)])


def score2(c):
    return np.r_[(c-INIT)/WEIGHT,((photo(c,r)-ob2)/sigma[:,None]).ravel()]


def ray(c,p):
    az,el=np.radians(c[3:5])
    b=np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)])
    r=np.array([np.sin(az),-np.cos(az),0])
    a=np.cross(r,b)
    r,a=r*cos(c[8])+a*sin(c[8]),a*cos(c[8])-r*sin(c[8])
    return b+(p[0]-c[6])*r/c[5]-(p[1]-c[7])*a/c[5]


# Paired paths read from high resolution crops.
vPts=np.array([[429,142],[414,249],[411,192],[605,151],[810,199],[300,181],[365,184],[567,141],[621,129],[950,166],[104,152],[305,114]])
gPts=np.array([[514,128],[737,214],[591,177],[661,103],[914,98],[411,198],[518,174],[569,116],[628,82],[990,54],[237,209],[381,122]])


def near(p,k):return p*2+np.array([[1520,1300],[2900,1593]])[k]


# Pairs of road axes, apparent curve point, and backdrop controls.
idn=[0,1,2,3,5,6,7,8]
P=vPts[idn]
Q=gPts[idn]
tgt=np.array([[779.,822.],[813.,830.],[794.,822.],[779.,802.],[795.,842.],
                                                        [792.,833.],[777.,810.],[775.,796.]])


# Registered to the bright area and both contours only approximately
SIGH=np.array([5,4,6,8,8,8,6,7])
TRUE=np.array([[0,1,2,3,5,6,7,8,10,11,12,13,14,15,16,17,18]])[0]


def plot(q):
    return np.vstack([np.r_[ground(x,y),grade(x,y)]for x,y in q])


def cylinder(c,p,k=0.):
    uv0=photo(c,p)
    dx=(uv0[:,0]-c[6])/c[5]
    dxr=np.arctan(dx)*c[5]+c[6]
    dyr=(uv0[:,1]-c[7])/np.sqrt(1.+dx*dx)+c[7]
    return uv0+(np.c_[dxr,dyr]-uv0)*k


def view(c):
    return old_grid().ground(*(BASE+ROT@c[:2]))


def terr(c,p):
    rays=c[:3]+np.array([.04,.115,.231,.388,.546,.732,.941])[:,None]*(p-c[:3])
    return np.array([v[2]-view(v)for v in rays])


def costgp(Z,mode=0.):
    a,b,k=Z[:9],Z[9:18],Z[18]
    U=Z[19:].reshape(-1,2)
    X=plot(U)
    one=(photo(a,r)-obs)/sigma[:,None]
    two=(cylinder(b,r,k)-ob2)/sigma[:,None]
    j=(photo(a,X)-near(P,0))/np.array([14.,12.,17.,15.,28.,23.,22.,23.])[:,None]
    l=(cylinder(b,X,k)-near(Q,1))/np.array([22.,14.,23.,14.,38.,37.,28.,26.])[:,None]
    groundp=[]
    for camera in (a,b):
        groundp.extend([(camera[2]-view(camera)-4.4)/5.67,min(0.,camera[2]-view(camera)-1.67)/.51])
        for v in (X[0],X[1],X[5],X[7]):
            groundp.extend(np.minimum(terr(camera,v)-1.23,0.)/.81)
    return np.r_[one[TRUE].ravel(),two[TRUE].ravel(),j[[0,1,2,4,5,7]].ravel(),l[[0,1,2,4,5,7]].ravel(),((U-tgt)/SIGH[:,None]).ravel(),(a-init)/scale,(b-INIT)/WEIGHT,groundp,(k-mode)/.00001]


def angular_back(c,p):
    theta=(p[0]-c[6])/c[5]
    return np.array([np.tan(theta)*c[5]+c[6], (p[1]-c[7])/np.cos(theta)+c[7]])


def gpfit(option=1):
    res=least_squares(score,init,x_scale=scale,loss='soft_l1').x
    res2=least_squares(score2,INIT,x_scale=WEIGHT,loss="soft_l1").x
    code=lambda Z:costgp(Z,option)
    p=least_squares(code,np.r_[res,res2,float(option),tgt.ravel()],x_scale=np.r_[scale,WEIGHT,.38,[8]*16],loss="soft_l1",max_nfev=125,ftol=1.e-7)
    z=p.x
    return z[:9],z[9:18],z[19:].reshape(-1,2),float(p.cost)


def at_ground(c,pt,layer=grade):
    vec=ray(c,pt)
    def e(a):
        here=c[:3]+vec*a
        return here[2]-layer(*index(here))
    return index(c[:3]+vec*(e(0.)/(e(0.)-e(1.))))


def plane(c,i,pt):
    pixel=near(np.array(pt),i)
    return at_ground(c,angular_back(c,pixel) if i else pixel)


def analyse(mode):
    a,b,U,cost=gpfit(mode)
    held=[]
    for i in (3,4,7):
        p=plane(a,0,vPts[i])
        q=plane(b,1,gPts[i]) if mode else at_ground(b,near(gPts[i],1))
        held.append(dict(name=('seat-start' if i==3 else 'seat-mid' if i==4 else 'bend'),
                        dusk=p.tolist(),day=q.tolist(),separation=float(SCALE*np.linalg.norm(q-p))))
    err=[]
    for px in [photo(a,r)-obs,cylinder(b,r,mode)-ob2]:
        dist=np.linalg.norm(px,axis=1)
        err.append(dict(all_px=dist.tolist(),rms=float(np.sqrt(np.mean(dist[TRUE]**2))),
                        maximum=float(dist.max())))
    return dict(cost=cost,gates=[a.tolist(),b.tolist()],foreground=U.tolist(),held=held,background=err)


def mesh(meta,read):
    """Inspect the 3D surfaces at the paths, and underneath the water plane."""
    from scholar_frame import floor
    from scholar import turns
    from visibility import hits
    parts={p['key']:p for p in meta['parts']}
    pond=basin()
    bound=pond.buffer(100.).bounds
    def surface(key,mat=None):
        v,f,m,poses=read(parts[key])
        if mat:
            i=[a[0] for a in meta['materials']].index(mat)
            f=f[m==i]
        return shaft(np.vstack([apply(v,t)[tri(f)] for t in poses]),bound)
    grass=surface('zhuangli')
    water=surface('scholar_pond','lake')
    bank=surface('scholar_pond','earth')
    tread=surface('scholar_paths')
    ng=meta['meta']['south_hill']
    site=ng['scholar']
    holes=[]
    lows=[]
    footing=[]
    lengths={}
    for key,(width,line,d,A,N) in turns(ng['spine']):
        lengths[key]=line.length
        for i in range(len(A)-1):
            for a in (.251,.751):
                p=A[i]*(1.-a)+A[i+1]*a
                n=N[i]*(1.-a)+N[i+1]*a
                for k in (-.754,0.,.754):
                    x,y=p+n*width*k
                    z=tread(x,y).max(initial=-100.)
                    g=grass(x,y).max(initial=-100.)
                    if z<g or abs(z-floor(x,y))>.024:holes.append([key,i,a,k])
                    lows.append(float(z-g))
                    footing.append([*rotate(x,y,-AXIS),z])
    mid=pond.buffer(-1.867)
    x,y,X,Y=mid.bounds
    clear=[]
    import shapely as sh
    for u in np.arange(x,X,.577):
        for v in np.arange(y,Y,.573):
            if not sh.contains_xy(mid,u,v):continue
            z=water(u,v)
            assert len(z) and abs(z[-1]-site['water'])<.002
            clear.append(float(z[-1]-max(grass(u,v).max(initial=-1.),bank(u,v).max(initial=-1.))))
    head=[clearance(meta,read,np.array(footing),prefix) for prefix in ('leaf_','shrub_')]
    sight={}
    targets=[]
    for k in ['centre','up','over','down','lip']:
        for q in ng['scholar'][k][1::9]:
            targets.append([*wing(*q[:2]),q[2]+.021])
    from scholar_seat import axis,ZF
    for t in np.linspace(0.,9.,8):targets.append([*axis(t,.24),ZF+.234])
    for key,c in [('GroveFilm',DUSK),('GroveDay',DAY)]:
        eye=meta['cameras'][key]['eye']
        assert np.allclose(eye,[*(BASE+ROT@c[:2]),c[2]],atol=.002,rtol=0.)
        detail=hits(meta,read,eye,targets)
        sight[key]=dict(open=sum(not p['blocked'] for p in detail),all=len(targets),detail=detail)
    print('grove',len(footing),'gap',len(holes),'pond',len(clear),
          'head',head,'visible',[a['open'] for a in sight.values()])
    assert clear and min(clear)>.02 and not holes and min(lows)>.071
    assert not any(row['hits'] for row in head),head
    return dict(samples=len(footing),walk_lengths=lengths,ground_separation=min(lows),
                interior_samples=len(clear),head=head,views=sight,pond=site['pond'],
                lights=site['lights'],seat=site['seat'],trees=len(site['trees']),scrub=site['scrub'],
                cover=site['low'],shoulder=site['shoulder'],bank=site['bank'])



# Crop locations and local pixels read from open water in the backdrop.
# Include near-bank samples which may miss the shoreline at these very
# shallow vertical angles. None of these has been used in the pose fit.
WATER_GATES=[(0,[1084.,1280.],1212/731,[[318,29],[374,22],[456,18],[492,37],[556,38],[608,32],[609,12],[578,18],[267,33]]),
          (1,[1810.,1422.],1588/990,[[121,170],[172,150],[246,151],[359,151],[433,125],[524,106],[579,98],[610,85],[650,67],[648,134],[710,131],[741,139],[795,137],[387,101]])]


def lake_targets(meta,read):
    import shapely as sh
    from visibility import hits
    from terrain import LAKE,water_shapes
    lake=water_shapes()['lize']
    groups={}
    for i,origin,k,samples in WATER_GATES:
        c=np.array([DUSK,DAY][i])
        eye=np.array([*(BASE+ROT@c[:2]),c[2]])
        lines=[]
        report=[]
        for px in samples:
            p=origin+np.array(px)*k
            uv0=at_ground(c,angular_back(c,p) if i else p,lambda u,v:LAKE)
            x,y=mapxy(*uv0)
            lines.append([x,y,LAKE])
            report.append(dict(uv=uv0.tolist(),outside_m=lake.distance(sh.Point(x,y))))
        sight=hits(meta,read,eye,lines)
        for row,target,hit in zip(report,lines,sight):
            row.update(hit)
            near=target+(eye-target)*(hit['foreground_m']/hit['distance_m'])
            row['first']=[*uv(*near[:2]),near[2]]
        groups[['dusk','day'][i]]=report
    return groups


def run(model,out=None,tool=None,spp=4):
    single=analyse(0)
    split=analyse(1)
    assert np.max(np.abs(np.array(split['gates'])-[DUSK,DAY]))<.019
    assert split['cost']<single['cost'] and max(v['separation'] for v in split['held'][:2])<4.
    meta,read=read_model(model)
    return dict(rectilinear=single,panorama=split,mesh=mesh(meta,read),lake=lake_targets(meta,read))


if __name__=='__main__':
    command(run)
