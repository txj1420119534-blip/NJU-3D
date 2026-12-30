"""Compare both canal banks, held-out S2 centroids and two roof ends.
Input photographs are private. See notes/health-01.md for pixel conventions.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from photogates import command
from clubfit import stats
from pufit import hidden
from scipy.optimize import least_squares
from courtfit import image
from stand_frame import AIR
def crop(p): return (image(AIR,p)-[3020.,35.])*783/290
def shed(p):
    x,y,w,d,a,h=p
    c,s=np.cos(a),np.sin(a)
    at=lambda l,k,z:(x+l*c-k*s,y+l*s+k*c,z)
    return [(x,y,h),at(0,d,h),at(-w,0,h),at(-w,d,h),
            (x,y,0.),at(-w,0,0.),at(-w,d,0.)]
STATION=[361.474,327.861,44.082,20.17,.315,6.4]
WORKS=[387.352,350.112,8.825,14.618,.325,6.08]
STRIPS=np.array([[298.,346.],[223.,298.],[296.,409.]])
CORNERS=np.array([[677.,299.],[614.,256.],[570.,304.],[511.,263.],[674.,378.],[574.,375.],[512.,348.]])
def solve():
 def cost(q):return np.r_[(q-STATION)/[3.5,4.15,.82,.9,.024,1.275],
                            (crop(shed(q))[[0,1,4]]-STRIPS).ravel()/7.1]
 def low(q):return np.r_[(q-WORKS)/[4.49,5.77,1.04,1.23,.039,1.03],
                            (crop(shed(q))[:5]-CORNERS[:5]).ravel()/6.14]
 return least_squares(cost,STATION).x.round(6),least_squares(low,WORKS).x.round(6)

from scipy.interpolate import CubicSpline
from surroundings import records
from health_frame import STATION as HALL,WORKS as LOW
from north_bend import ROAD,BEND,centre,xy
from terrain import canal_line
from check import apply,tri
from geometry import uv,SCALE,GRID,mapxy,read_model
from north_frame import ORIGIN
# Positive green vs near-infrared weighted centroids, brightest >0.05.
S=np.array([[327.66,250.41],[337.07,275.40],[346.83,285.36],[356.64,293.79],
            [366.35,306.02],[376.15,314.51],[385.98,321.93],[395.75,331.48],
            [405.60,337.86],[415.38,347.27],[425.14,357.51],[435.02,362.67],
            [464.42,388.45],[474.18,398.68],[513.59,423.99],[523.62,423.1]])
# M1 north and south banks. Read in the east half of the turn.
NORTH=np.array([[349.9,304.4],[364.8,320.6],[383.2,336.9],[404.5,354.4],
                [425.9,368.0],[449.4,389.8],[471.6,405.2],[495.,418.8],[521.5,434.6]])
SOUTH=np.array([[353.7,272.],[365.7,285.2],[384.,302.3],[402.,321.1],
                [424.6,338.6],[443.8,353.5],[458.7,368.9],[483.9,388.5],[510.8,397.1]])
def axis():
 a=next(w for w in records('waterway') if w['id']==896837761)['p']
 return (np.array([uv(x,y) for x,y in a])-ORIGIN)*[SCALE,-SCALE]


def centroids(green,nir):
    """Optional independent recomputation on the survey/README S2 grid."""
    from geometry import FIT,rotate
    x,y=mapxy(*ORIGIN)
    r,c=np.mgrid[1620:1710,1770:1935]
    X=232005.+c*10.-FIT['E0']-x
    Y=3488995.-r*10.-FIT['N0']-y
    xx,yy=rotate(X,Y,-GRID)
    g,n=green[r,c].astype(float),nir[r,c].astype(float)
    weight=(g-n)/(g+n+.1)
    u,v=axis()[14:22].T
    out=[]
    for col in range(1844,1865):
        y0=np.interp(xx[c==col].mean(),u,v)
        I=(c==col)&(weight>.012)&(abs(yy-y0)<25.)&(yy>230)&(yy<458)
        if I.any() and weight[I].max()>.05:
            out.append(np.average(np.c_[xx[I],yy[I]],weights=weight[I],axis=0))
    return np.array(out).round(2)


def fit():
 ax=axis()
 x=[338.329,353.,369.,396.,425.,459.,494.,520.,542.,573.]
 q0=np.array([287.,309.,333.,357.,387.,411.,421.,424.,425.])
 def line(q):return CubicSpline(x,[258.481,*q],bc_type=((1,1.87),(1,-.174)))
 def obj(q):
  F=line(q)
  def dist(a,b=0):
   r,s=a.T
   return (s-F(r))/np.sqrt(1.+F(r,1)**2)-b
  return np.r_[np.maximum(0,dist(ROAD)+12.65)/.42,
               np.minimum(0,dist(np.array([[392.472794,346.199242]]))-12.3)/.19,
               dist(ax[16:21])/3.9,dist(S[2::2])/4.16,dist(NORTH,10.14)/4.18,
               (q-q0)/[4.,5.,5.,5.,5.,5.,5.,3.5,1.59],np.diff(F(np.arange(346.,550.,6.),1))/.284]
 q=least_squares(obj,q0).x
 return np.c_[x,[258.481,*q]].round(5)

def surface(meta,read,key,labels,window):
    """Union the actual triangles at this corner, including the road verges."""
    v,f,m,t=read(next(p for p in meta['parts'] if p['key']==key))
    codes=[i for i,r in enumerate(meta['materials']) if r[0] in labels]
    p=apply(v,t[0])[tri(f[np.isin(m,codes)]),:2]
    patches=sh.polygons(p)
    mask=(sh.area(patches)>1.e-7)&sh.intersects(patches,window)
    return sh.union_all(patches[mask],grid_size=.0001).intersection(window)


def margins(meta,read):
    window=sh.Polygon(xy([(310.,250.),(565.,250.),(565.,466.),(310.,466.)]))
    water=surface(meta,read,'river',['water'],window)
    view=sh.Polygon(xy([(400,311),(525,311),(525,425),(400,425)]))
    pave=surface(meta,read,'link_east_loop',['asphalt','step','walk'],view)
    assert pave.area>800 and water.area>2000
    def distances(p):
        return dict(gap_m=round(water.distance(p),4),wet_m2=round(water.intersection(p).area,3))
    checks={'east_loop':distances(pave)}
    margin=surface(meta,read,'bank_site',['base','walk','step'],window)
    assert margin.area>480.
    checks['bank_site']=distances(margin)
    parts=meta['meta']['bank_silhouettes']
    poly={k:sh.Polygon(xy(p)) for k,p in parts.items()}
    for k,p in poly.items():checks[k]=distances(p)
    print('bank',checks,flush=True)
    assert min(d['gap_m'] for d in checks.values())>.85
    hospital=[sh.Polygon(xy(p)) for p in meta['meta']['health']['outline']]
    clinic=sh.union_all(hospital)
    assert abs(sum(i.area for i in hospital)-clinic.area)<.002
    checks['interbuilding_gap_m']=round(sh.union_all(list(poly.values())).distance(clinic),4)
    assert checks['interbuilding_gap_m']>3.
    windows=sh.Polygon(xy([(240.,237.),(330.,237.),(330.,332.),(240.,332.)]))
    link=surface(meta,read,'link_clinic',['asphalt','step','walk','stone'],windows)
    checks['clinic_road_m']=round(link.distance(clinic),4)
    print('clinic',checks['clinic_road_m'],checks['interbuilding_gap_m'],flush=True)
    assert link.area>294 and checks['clinic_road_m']>.61
    counts={}
    for p in meta['parts']:
        if not p['key'].startswith(('leaf_','person_','shrub_')):continue
        t=read(p)[-1]
        wet=sh.contains_xy(water,t[:,0],t[:,1])
        if wet.any():counts[p['key']]=int(wet.sum())
    assert not counts,counts
    checks['wet_instances']=counts
    checks['planting_adjustments']=meta['meta']['bank_cull']
    def rms(line,banks):
        # Pair by side. Nearest boundary alone would match several north
        # controls to the old south bank across the water.
        north,south=[],[]
        for shape in sh.get_parts(banks):
            pts=sh.get_coordinates(shape)
            for a,b in zip(pts,pts[1:]):
                q=(a+b)*.5
                r=line.project(sh.Point(q))
                p=np.array(line.interpolate(max(0.,r-.1)).coords[0])
                u,v=np.array(line.interpolate(r+.1).coords[0])-p
                x,y=q-p
                (north if u*y-v*x>0 else south).append([a,b])
        d={}
        for key,pts in [('map_n',NORTH),('map_s',SOUTH),('sat_fit',S[2::2]),('sat_hold',S[3::2])]:
            g=sh.MultiLineString(north if key=='map_n' else south) if key.startswith('map') else line
            v=sh.distance(sh.points(xy(pts)),g)
            d[key]=[round(float(np.mean(v**2)**.5),3),v.round(3).tolist()]
        return d
    line=canal_line()
    old=rms(line,line.buffer(10.14,quad_segs=5).simplify(.86).intersection(window).boundary)
    after=rms(centre(line),water.boundary)
    print('RMS',[(k,old[k][0],after[k][0]) for k in old],flush=True)
    assert after['sat_hold'][0]<3 and all(old[k][0]>after[k][0] for k in old)
    return dict(old=old,after=after,clearance=checks)


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    assert np.allclose(fit(),BEND,atol=.000007,rtol=0.)
    A,B=solve()
    assert np.allclose([A,B],[HALL,LOW],atol=.000005,rtol=0)
    c,s=np.cos(GRID),np.sin(GRID)
    def nearest(key,targets):
        v,f,m,t=read(next(p for p in meta['parts'] if p['key']==key))
        pts=apply(v,t[0])
        local=(pts[:,:2]-mapxy(*ORIGIN))@np.array([[c,-s],[s,c]])
        verts=np.c_[local,pts[:,2]]
        dist=np.linalg.norm(verts[:,None]-targets,axis=2)
        return verts[np.argmin(dist,axis=0)],dist.min(axis=0)
    a,u=nearest('bank_hall',np.array(shed(A))[[0,1,4]])
    b,v=nearest('bank_shed',shed(B))
    world=np.vstack([a,b])
    diff=(crop(world)-np.vstack([STRIPS,CORNERS]))*290/783
    mask=hidden(meta,read,'HealthFlight',AIR,ORIGIN,(3020.,35.,290.,163.125),world)
    result=dict(station=a.tolist(),shed=b.tolist(),frame=stats(diff[:8]),hold=stats(diff[8:]),
                nearest=np.r_[u,v].tolist(),hidden=mask)
    print('V125',[(k,round(result[k]['rms'],3)) for k in ('frame','hold')],
          np.r_[u,v].round(5),mask,flush=True)
    assert max(result['nearest'])<.001
    result.update(margins(meta,read))
    return result


if __name__=='__main__':
    command(run)
