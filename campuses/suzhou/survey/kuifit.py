"""Recheck the stored mesh against surface indicators and the eastern walk.

Positive counts, not sensor values or image pixels. Contains modified
Copernicus Sentinel data (2026). See notes/kuixing-01.md for the grid,
sample filtration and limitations. OSM footpath data under ODbL 1.0.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import shaft,tri,apply
from geometry import read_model,uv,mapxy,GRID,AXIS,rotate
from photogates import command
from terrain import water_shapes,LAKE
from trailcheck import clearance


# Col, row in a 60 x 60 local grid, valid positive dates, total valid dates.
SIGNALS=[
    (16,17,1,4),(15,18,1,5),(13,19,3,6),(14,19,3,5),(15,19,5,5),
    (13,20,3,4),(14,20,4,5),(15,20,5,5),(12,21,1,4),(13,21,4,4),
    (14,21,5,5),(15,21,4,5),(11,22,1,4),(12,22,3,4),(13,22,4,4),
    (14,22,5,5),(15,22,4,5),(11,23,1,4),(12,23,3,4),(13,23,4,4),
    (14,23,4,5),(15,23,5,5),(12,24,2,6),(13,24,1,6),(14,24,3,6),(15,24,3,6)]


def sample(directory):
    """Optional replay from private local 600 m squares. No network needed."""
    days=['20260731','20260802','20260914','20261009','20261014',
          '20261110','20261130','20261220','20261228']
    def band(k):
        return np.stack([np.load(next(Path(directory).glob(f'kui-{k}-*_{day}_*.npy')))
                        for day in days]).astype(float)
    g,n,r,c=map(band,('green','nir','red','scl'))
    valid=np.isin(c.repeat(2,axis=1).repeat(2,axis=2),[4,5,6])
    y,x=np.indices(g.shape[1:])
    U,T=uv(16.705+x*10.,-440.293-y*10.)
    area=(980.<=U)&(U<1093.)&(816.<T)&(T<1004.)
    score=(valid&(g>n)).sum(axis=0)
    count=valid.sum(axis=0)
    obs=[tuple(map(int,(i,j,score[j,i],count[j,i])))
         for j,i in zip(*np.where(area&(score>0)))]
    assert obs==SIGNALS
    V=np.nanmedian(np.where(valid,(n-r)/(n+r),np.nan),axis=0)
    mask=sh.contains_xy(water_shapes()['kui'],16.705+10.*x,-440.293-10.*y)
    return dict(days=days,n=int(area.sum()),valid=[int(np.sum(area&v)) for v in valid],
                scores=[int(np.sum(area&v&(a>b))) for a,b,v in zip(g,n,valid)],
                medians=[float(np.median(V[a])) for a in
                         (area&mask&(T<918.),area&mask&(T>=918.),area&(score>=2))])


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    parts={p['key']:p for p in meta['parts']}
    def load(k):
        v,f,_,poses=read(parts[k])
        return np.vstack([apply(v,t)[tri(f)] for t in poses])
    bounds=(62.,-772.,341.,-470.)
    lake=load('kui')
    water=shaft(lake,bounds)
    bank=shaft(load('kui_bank'),bounds)
    land=shaft(np.vstack([load(k) for k in ('ground','zhuangli')]),bounds)
    hill=shaft(load('link_east_wood'),bounds)
    ramp=shaft(load('wet_approach'),bounds)
    info=meta['meta']['kuixing']
    outline=sh.union_all(sh.polygons(lake[:,:,:2]))
    legacy=water_shapes(True)['kui']
    assert abs(outline.area-info['footprint'])<.02
    rows=[]
    for i,j,h,n in SIGNALS:
        x,y=16.705+i*10.,-440.293-j*10.
        z=water(x,y)
        base=max(land(x,y).max(initial=-999.),bank(x,y).max(initial=-999.))
        rows.append(dict(cell=[i,j],positive=h,valid=n,
                   old=bool(sh.contains_xy(legacy,x,y)),wet=bool(len(z)),
                   visible_surface=bool(len(z) and base<z[-1]),xy=[x,y]))
    stats=[]
    for i in range(1,6):
        v=[r for r in rows if r['positive']>=i]
        stats.append(dict(threshold=i,n=len(v),
             **{k:sum(r[k] for r in v) for k in ['old','wet','visible_surface']}))
    roads=[]
    for name in ('link_east_wood','link_crest','link_s_lake','wet_approach'):
        road=load(name)
        r=sh.points(road[:,:,:2].reshape(-1,2))
        roads.append((name,float(sh.distance(outline,r).min())))
    submerged=[]
    for k,v in parts.items():
        if not k.startswith('leaf_'):continue
        pts=read(v)[3]
        ids=np.where(sh.contains_xy(outline,pts[:,0],pts[:,1]))[0]
        if len(ids):submerged.append([k,ids.tolist()])
    samples=[]
    link=np.array(info['link'])
    travel=0
    def xy(u,v):return np.add(mapxy(1073.,922.),rotate(u,v,GRID))
    for l,r in zip(link[:-1],link[1:]):
        for frac in (.11,.48,.88):
            X,Y,h=l*(1.-frac)+r*frac
            for s in (-.825,0.,.825):
                x,y=xy(X,Y+s)
                floor=ramp(x,y)
                z=max(floor.max(initial=-99.),hill(x,y).max(initial=-99.))
                assert z>-.129,(X,Y,z)
                samples.append([*rotate(x,y,-AXIS),z])
                travel+=1
    for road in info['approach']:
        for u,v,_ in road:
            x,y=xy(u,v)
            z=hill(x,y).max(initial=-99.)
            assert z>-.129,(u,v,z)
            samples.append([*rotate(x,y,-AXIS),z])
    head=clearance(meta,read,np.array(samples))
    shrub=clearance(meta,read,np.array(samples),'shrub_')
    assert stats[1]['visible_surface']==stats[1]['n']==20
    assert not submerged and not (head['hits'] or shrub['hits'])
    assert min(d for name,d in roads)>9.
    print('kuixing',stats[1],roads,'submerged',submerged,'blocked',head['hits'],shrub['hits'])
    return dict(areas={k:info[k] for k in ('footprint','open_guide','reeds','length')},
        counts={k:info[k] for k in ('trees','willows','rushes','moved','ground','understorey') if k in info},
        rows=rows,statistics=stats,roads=roads,submerged=submerged,head=head,shrub=shrub,
        surface_probes=travel)


if __name__=='__main__':
    command(run)
