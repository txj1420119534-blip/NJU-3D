"""Joint local reading of V125 and G07, checked against saved vertices.
V125 crop starts at (2790,1096) at 1.5x. G07 starts at (2167,1264), 1:1.
Both station poses are locked, including the inferred shift of the panorama.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from geometry import read_model
from check import apply
from threefit import rot
from stand_frame import AIR,ORIGIN
from three_frame import PARAM as q
from lize_frame import PAN,daylight
from courtfit import image
from pufit import hidden
from clubfit import stats
from photogates import command
from canalfit import surface
import dining_frame as d

VA=np.array([2790.,1096.])
GA=np.array([2167.,1264.])


def dv(pts):return (image(AIR,rot(pts,q))-VA)*1.5
def dg(pts):return image(PAN,pts)-GA


# Plan from the guide maps plus soft height and radius priors.
P0=np.array([66.57,126.,98.,194.,104.3,133.6,107.22,151.8,102.41,175.15,16.6,
  69.,129.,89.,155.,80.3,171.9,20.6,
  78.,177.9,92.,190.,20.4])
P1=np.array([1.45,2.,2.3,2.744,2.01,2.88,1.65,4.2,1.8,4.18,1.32,1.2,1.65,1.4,2.71,1.1,2.18,1.19,1.83,2.1,1.8,2.329,1.19])


def refs(p):
    x,y,u,v,m,f,b,r,h,t,z,a,s,i,ly,k,ty,c,l,ey,ex,ny,j=p
    V=[
        (x,v-3,z,162,89),(x+1.5,v,z,177,76),(u-1.5,v,z,484,89),
        (u,v-3,z,498,101),(h,t,z,529,170),(b,r,z,568,239),
        (a,ty,c,178,115),(k,ty,c,298,122),(i,ly,c,377,186),
        (l,ny,j,289,67),(ex-3.,ny,j,386,67),(ex,ny-2.92,j,418,79),(ex,ey,j,420,104),(l,ey,j,281,105)]
    G=[
        (x+1.7,y,z,58,119),(m,f,z,96,149),(b,r,z,210,148),(h,t,z,398,136),(u,v-3.,z,556,128),
        (a,s,c,79,92),(i,s,c,100,102),(k,ty,c,340,95),(i,s,z,100,134),(k,ty,z,340,126),
        (l,ey,j,395,103),(l,ny,j,487,95),(ex-3.,ny,j,517,104),(ex,ey,j,444,110),
        (m-3.19,f+1.,.062,115,280),(b-3.12,r,.062,217,279),(u-3.24,v-4.9,.062,548,253)]
    return np.asarray(V),np.asarray(G)


def diff(p):
    a,b=refs(p)
    return dv(a[:,:3])-a[:,3:],dg(b[:,:3])-b[:,3:]


def solve():
    def residual(p):
        a,b=diff(p)
        return np.r_[a.ravel()/4.5,b.ravel()/7.,(p-P0)/P1]
    return least_squares(residual,P0,loss='soft_l1').x

def furniture(meta,read):
    """Check every transformed instance using its own projected convex hull."""
    wall=sh.Polygon([d.point(x,y,0.)[:2] for x,y in d.shell()])
    rows={z:[] for z in d.LEVELS[:3]}
    v,f,m,t=read(next(p for p in meta['parts'] if p['key']=='canteen_19_hall'))
    alloy=next(i for i,row in enumerate(meta['materials']) if row[0]=='alloy')
    faces=apply(v,t[0])[f[m==alloy]]
    pads=sh.union_all(sh.polygons(faces[faces[:,:,2].max(axis=1)<.45,:,:2]),grid_size=.0001)
    assert pads.area>5.
    for part in meta['parts']:
        if part['key'] not in ('canteen_19_table','canteen_19_bench','canteen_19_service'):
            continue
        v,f,m,t=read(part)
        for pose in t:
            z=min(rows,key=lambda h:abs(h-pose[2]))
            assert abs(z-pose[2])<.001
            footprint=sh.convex_hull(sh.MultiPoint(apply(v,pose)[:,:2]))
            assert wall.contains(footprint)
            rows[z].append(footprint)
    result=[]
    for z,row in rows.items():
        a=sh.union_all(row)
        r=sh.distance(np.asarray(row)[:,None],np.asarray(row))
        np.fill_diagonal(r,np.inf)
        result.append(dict(z=z,n=len(row),separation=float(r.min()),
                           pillars=a.distance(pads),glazing=a.distance(wall.boundary)))
        assert len(row)==65 and r.min()>.01 and a.distance(pads)>.125 and a.distance(wall.boundary)>.115
    print('Dining instances',result[0],flush=True)
    return result


def run(model,out=None,tool=None,spp=4):
    p=solve()
    assert np.allclose(d.PARAM,p,rtol=0.,atol=.00004)
    meta,read=read_model(model)
    verts=np.vstack([read(r)[0] for r in meta['parts']
                     if r['key'] in ('canteen_19','canteen_19_roof')])
    tree=cKDTree(verts)
    v,g=refs(d.PARAM)
    ans=dict(estimate=p.tolist(),tolerances=P1.tolist())
    for a,cam,key,crop,obs,limit in [
        (v,AIR,'RefectoryFlight',(2759.,1032.,604.,339.75),VA+v[:,3:]/1.5,4.3),
        (g,daylight(),'LizeWave',(2167.,1264.,641.,360.5625),GA+g[:,3:],13.66)]:
        d0,k=tree.query(a[:,:3])
        pts=rot(verts[k],q)
        err=stats(image(cam,pts)-obs)
        blocked=hidden(meta,read,key,cam,ORIGIN,crop,pts)
        print('Canteen 19',key,len(k),round(err['rms'],4),d0.max(),blocked,flush=True)
        assert d0.max()<.0001 and err['rms']<limit
        ans[key]=dict(nearest=d0.tolist(),matches=err,hidden=blocked)
    view=sh.Polygon([d.point(x,y,0.)[:2] for x,y in [(56.,113.),(128.,113.),
                                                     (128.,221.),(56.,221.)]])
    plate=surface(meta,read,'canteen_19',['base'],view)
    edge=surface(meta,read,'canteen_19',['terrazzo'],view)
    walk=surface(meta,read,'canteen_19_garden',['walk'],view)
    water=surface(meta,read,'lize',['lake'],view)
    sidewalks=sh.union_all([surface(meta,read,'link_'+s,['walk','step','stone','slate'],view)
                            for s in ('dining_e','south','library_n')])
    ans['plan']=dict(footprint=round(plate.area,3),water=round(plate.distance(water),3),
                     terrace_water=round(edge.distance(water),3),
                     promenade_water=round(walk.distance(water),3),
                     promenade_overlap=round(walk.intersection(water).area,4),
                     street=round(plate.distance(sidewalks),3))
    print('Canteen 19',ans['plan'],flush=True)
    assert 1800.<plate.area<2980. and plate.distance(water)>3. and plate.distance(sidewalks)>1.
    assert edge.distance(water)>2.6 and walk.distance(water)>.9
    ans['fixtures']=furniture(meta,read)
    return ans


if __name__=='__main__':
    command(run)
