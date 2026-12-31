"""Ground support, protected opening and real sightlines into the planting.

The path is in local Nanyong coordinates. At x=-4 the route turns a
little south to avoid the column at (0.399,-102.828). No proxies, alpha
cutout or point sampling for clearance. Keep all glazing in collision.
"""
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from court_lower import HALL,TREE,outline,SILL,BED
from court_stage import verify,PARENT
from slot_void import covers,select
from turn_gate import lens
from pool_walk import AXES
from finite import chunks,SegmentTree,transform
from revision import model,digest,require,read,write,checked
from check import tri

PATH=[(-16.76,-103.20),(-4.08,-103.20),(-1.62,-104.12),(1.25,-104.12)]
RADIUS=.456
BOTTOM=.024
HEAD=2.22


def stream(data,get):
    bounds=np.array(list(product([-18.,2.65],[-112.5,-90.3],[-.25,8.4])))@AXES.T
    t,g=[],[]
    for pts,groups in chunks(data,get,bounds.min(0),bounds.max(0),False):
        a=pts@AXES
        inside=((a.min(1)<[2.65,-90.3,8.4])&(a.max(1)>[-18.,-112.5,-.25])).all(1)
        if inside.any():
            t.append(a[inside])
            g.append(groups[inside])
    return np.vstack(t),np.vstack(g)


def crossing(data,t,labels):
    lo,hi=t.min(1),t.max(1)
    names=np.array([p['key'] for p in data['parts']])[labels[:,0]]
    def label(i):
        index,instance,face,side,mat=map(int,labels[i])
        return [str(names[i]),instance,face,side,data['materials'][mat][0]]
    # Horizontal top faces within 15 mm of the public floor. Exclude
    # furniture, trim and kick plates from candidate supporting geometry.
    contact=((lo[:,2]>=-.0001)&(hi[:,2]<=.015)&(np.ptp(t[:,:,2],1)<.00001)&
             np.isin(names,['hall_floor','nanyong_slabs']))
    support=covers(t[contact])
    hazard=(hi[:,2]>=BOTTOM)&(lo[:,2]<=HEAD)
    results=[]
    for a,b in zip(PATH[:-1],PATH[1:],strict=True):
        A=np.minimum(a,b)-RADIUS
        B=np.maximum(a,b)+RADIUS
        sep=np.maximum(lo[:,:2]-B,A-hi[:,:2]).max(1)
        nearest=int(np.argmin(np.where(hazard,sep,np.inf)))
        gap=sh.box(*A,*B).difference(support).area
        require(gap<.0001 and sep[nearest]>0.,('clear band',gap,sep[nearest],label(nearest)))
        results.append(dict(box=np.r_[A,B].tolist(),margin_m=float(sep[nearest]),
                            gap_m2=float(gap),closest=label(nearest)))
    # This triangular face lies completely inside the straightened band
    # and extends through the entire tested height.
    case=(hazard&(names=='atrium_slot')&(lo[:,0]>.09)&(hi[:,0]<.705)&
          (hi[:,1]<-103.20+.456)&(lo[:,1]>-103.20-.456)&
          (lo[:,2]<=BOTTOM)&(hi[:,2]>=HEAD))
    require(case.any(),'straight shortcut')
    return dict(path=[list(a) for a in PATH],length_m=sh.LineString(PATH).length,
                radius=RADIUS,z=[BOTTOM,HEAD],segments=results,
                unsupported_limit_m2=.0001,floor=int(contact.sum()),
                straight=label(np.flatnonzero(case)[0]))


def shelf(pair):
    t=select(pair,HALL,['ivory'])
    top=t[abs(t[:,:,2]-SILL).max(1)<.00001]
    return float(covers(top).intersection(outline()).area)


def tree(pair):
    data,get=pair
    v,f,m,t=get(TREE)
    require(len(t)==12,'tree index')
    w=transform(v,t[11])
    a=w@AXES
    x0,y0,z0=a.min(0)
    x1,y1,z1=a.max(0)
    cover=sh.box(x0,y0,x1,y1)
    gap=outline().boundary.distance(cover)
    require(outline().contains(cover) and gap>.58 and z0<.222 and z1<5.,'tree boundary')
    body=data['meta']['lower_court']['tree']
    require(np.linalg.norm(np.subtract(body['local'],BED))<.00001,'root')
    upper=tri(f)
    ends=w[upper].mean(1)
    ids=np.flatnonzero(ends[:,2]>z1-1.54)
    pts=ends[ids[np.linspace(0,len(ids)-1,173,dtype=int)]]
    return pts,dict(instance=11,bounds=[a.min(0).tolist(),a.max(0).tolist()],gap_m=gap,
                    bed=list(BED),extents=np.ptp(a,axis=0).tolist())


def sights(pair,pts,visible):
    eye=lens()['eye']
    rays=SegmentTree(*pair,[eye,*pts],allow_clear=False)
    hits={}
    for q in pts:
        h=rays.cast(eye,q)
        name='miss' if h is None else f"{h['key']}:{h['instance']}/{h['material']}"
        hits[name]=hits.get(name,0)+1
    count=sum(n for name,n in hits.items() if name.startswith(TREE+':11/'))
    print('A20',visible,hits,flush=True)
    require((count>140 if visible else hits.get(HALL+':0/ivory',0)>140 and count==0),
            'occlusion')
    return dict(hits=hits,tree=count)


def check(site,prior,folder,out):
    require(digest(prior/'campus.json')==PARENT,'previous shelf')
    before=model(site,prior)
    current=verify(site,folder)
    t,labels=stream(*current)
    route=crossing(current[0],t,labels)
    print('walk',route,flush=True)
    area=[shelf(pair) for pair in (before,current)]
    require(abs(area[0]-outline().area)<.0001 and area[1]<.0001,'slab opening')
    pts,bed=tree(current)
    print('planting',bed,'opening',area,flush=True)
    # In the negative test replace only the hall slab, keeping this
    # exact tree and all other geometry in place.
    bad=(current[0],lambda k:before[1](k) if k==HALL else current[1](k))
    mask=sights(bad,pts,False)
    result=sights(current,pts,True)
    doc=dict(versions=[read(k/'assembly.json') for k in (prior,folder)],triangles=len(t),
             crossing=route,coverage_m2=area,planting=bed,eye=lens(),blocked=mask,
             actual=result,probe=digest(Path(__file__)))
    doc=checked(doc)
    write(out,doc)
    require(read(out)==doc,'readback')
    print('reveal',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','prior','folder','out'):cli.add_argument(k,type=Path)
    check(**vars(cli.parse_args()))
