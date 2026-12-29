"""Prepare the public street margin beyond the registered campus perimeter.
Street lines and building footprints © OpenStreetMap contributors / ODbL.
Tree positions, roof plant and lane rhythm are contextual approximations.
"""
from pathlib import Path
import sys,json
import numpy as np
import shapely as sh
from pyproj import Transformer
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from neighbours import STREETS,decimal,boundaries,ZIFENG
from skyline6 import TOWER,FLATS


class Ground:
    def __init__(self,raw):
        self.v=np.vstack([np.asarray(m['vertices'])[np.asarray(m['faces'])] for m in raw['apron']])
        self.paved=len(raw['apron'][0]['faces'])
        self.tree=sh.STRtree(sh.polygons(self.v[:,:,:2]))

    def query(self,xy):
        hit=np.full(len(xy),-1,'i')
        i,j=self.tree.query(sh.points(xy),predicate='intersects')
        hit[i]=j
        t=self.v[hit]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        z=t[:,0,2]-np.sum(n[:,:2]*(xy-t[:,0,:2]),axis=1)/n[:,2]
        return z,hit


def margins(metric,apron,out):
    m=json.loads(metric.read_text())
    a=json.loads(apron.read_text())
    surface=Ground(a)
    _,campus=boundaries(m['surface'])
    sh.prepare(campus)
    db=a['towers']
    shells=np.array([sh.Polygon(b['ring']) for b in db])
    built=sh.STRtree(shells)
    trans=Transformer.from_crs(4326,32650,always_xy=True).transform
    start=np.asarray(m['report']['origin'])
    styles=('residential','unclassified','service','living_street','tertiary','secondary',
            'primary','primary_link','secondary_link','tertiary_link','trunk')
    rng=np.random.default_rng(19990521)
    radius=sh.box(-953,-1270,815,748)
    kerbs=[]
    strokes=[]
    for item in json.loads((HERE/'neighbours.geojson').read_text())['features']:
        tags=item['properties']
        kind=tags.get('highway')
        if kind not in styles:continue
        g=sh.transform(sh.geometry.shape(item['geometry']),trans,interleaved=False)
        g=sh.transform(g,lambda p:p-start)
        cut=sh.intersection(g,radius)
        lanes=decimal(tags,'lanes')
        width=min(23,max(1.4,decimal(tags,'width') or (lanes*3.23+.28 if lanes else STREETS[kind])))
        for line in sh.get_parts(cut):
            if line.geom_type!='LineString' or line.length<17:continue
            k=10.21 if width>5 else 12.413
            for i in (-1,1):
                marks=np.arange(rng.uniform(3.5,k),line.length-3.5,k)
                if len(marks)==0:continue
                u=sh.get_coordinates(sh.line_interpolate_point(line,marks))
                d=sh.get_coordinates(sh.line_interpolate_point(line,marks+.47))-u
                d/=np.maximum(.0001,np.linalg.norm(d,axis=1,keepdims=True))
                shift=.5*width+rng.uniform(1.47,3.05,(len(u),1))
                kerbs.extend(u+i*shift*d[:,::-1]*[-1,1])
            if width<5.26:continue
            m0=np.arange(3.31,line.length-3.69,7.84)
            a0=sh.get_coordinates(sh.line_interpolate_point(line,m0))
            b0=sh.get_coordinates(sh.line_interpolate_point(line,m0+3.74))
            for j in ([-.239,0.,.239] if width>11 else [0.]):
                d=b0-a0
                offset=d[:,::-1]*[-1,1]*(j*width/3.74)
                strokes.extend(np.c_[a0+offset,b0+offset,np.full(len(a0),j)])
    # Use far groups as backdrop. The first 10 m beyond the boundary are
    # reserved for real interfaces and entrances; never resample the campus.
    clumps=rng.uniform([-843,-1100],[743,681],(618,2))
    centres=np.repeat(clumps,rng.integers(3,9,len(clumps)),axis=0)
    groups=centres+rng.normal(0,13.,centres.shape)
    trees=np.vstack([kerbs,groups])
    z,id0=surface.query(trees)
    p=sh.points(trees)
    far=(np.arange(len(p))>=len(kerbs))
    distance=sh.distance(campus,p)
    keep=(id0>=surface.paved)&(distance>np.where(far,39.,10.))&(distance<720)
    i,_=built.query(p,predicate='dwithin',distance=4.2)
    keep[i]=False
    dist=cKDTree(trees)
    for i in np.nonzero(keep)[0]:
        if not keep[i]:continue
        other=np.asarray(dist.query_ball_point(trees[i],6.45 if far[i] else 5.97))
        keep[other[other>i]]=False
    n=int(keep.sum())
    tree_rows=np.c_[trees[keep],z[keep],rng.uniform(0,6.28,n),rng.uniform(.68,1.36,n),
                    rng.integers(0,21,n)].round(4)
    # Centreline paint follows both endpoints on the TIN, with a third guard
    # at the midpoint. Reject any stripe leaving the paved class or plot.
    paths=np.asarray(strokes)
    a0,b0=paths[:,:2],paths[:,2:4]
    xy=np.concatenate([a0,b0,.5*(a0+b0)])
    h,ind=surface.query(xy)
    h=h.reshape(3,-1);ind=ind.reshape(3,-1)
    ok=np.all((ind>=0)&(ind<surface.paved),axis=0)
    ok&=abs(h[0]+h[1]-2*h[2])<.033
    ok&=np.linalg.norm(a0-b0,axis=1)>3.51
    ok&=sh.distance(campus,sh.points(.5*(a0+b0)))>.57
    strokes=np.c_[a0,h[0],b0,h[1],paths[:,4]][ok].round(4)
    # Keep equipment inside usable rooftop bands and off special crowns.
    gear=[]
    for shell,b in zip(shells,db):
        if b['group']==ZIFENG or b['id'] in (TOWER,FLATS) or b['area']<133:continue
        if shell.distance(campus)>594:continue
        lo,hi=b['z']
        if hi-lo<5.:continue
        safe=shell.buffer(-1.18)
        if safe.is_empty:continue
        ring=np.asarray(shell.exterior.coords)
        edges=np.diff(ring,axis=0)
        run=edges[np.argmax(np.linalg.norm(edges,axis=1))]
        direction=np.arctan2(run[1],run[0])
        ca,sa=np.cos(direction),np.sin(direction)
        rot=np.array([[ca,sa],[-sa,ca]])
        top=b['ground']+hi
        count=min(9,1+int(b['area']//395))
        boxes=[]
        for j in range(count*6):
            if len(boxes)>=count:break
            at=(np.array(safe.representative_point().coords)[0] if not j else
                     rng.uniform(np.array(safe.bounds[:2]),np.array(safe.bounds[2:])))
            u,v=(rng.uniform(3.72,8.27),rng.uniform(2.21,4.115)) if not j else rng.uniform([1.15,.974],[3.311,2.76])
            rect=(np.array([[-u,-v],[u,-v],[u,v],[-u,v]])*.5)@rot+at
            box=sh.Polygon(rect)
            if safe.covers(box) and not any(q.distance(box)<.761 for q in boxes):
                boxes.append(box)
                gear.append([*at,top,direction,u,v,rng.uniform(1.41,3.94) if not j else rng.uniform(.4,1.34),b['id']])
    report=dict(trees=n,rows=int((~far&keep).sum()),clumps=int((far&keep).sum()),
                road_paint=len(strokes),rooftops=len(set(i[-1] for i in gear)),units=len(gear),
                closest_tree=round(float(distance[keep].min()),3))
    print(report)
    if report['closest_tree']<=10 or n<125:raise ValueError('Perimeter error')
    with out.open('x') as f:
        json.dump(dict(attribution=a['report']['attribution'],report=report,trees=tree_rows.tolist(),
                       strokes=strokes.tolist(),plant=np.round(gear,5).tolist()),f,
                  ensure_ascii=False,allow_nan=False,separators=(',',':'))
        f.write('\n')


if __name__=='__main__':margins(*map(Path,sys.argv[1:]))
