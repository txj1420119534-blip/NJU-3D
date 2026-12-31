"""Check the western opening directly on triangle meshes.

Each slab is projected only once per horizontal position. Also use
underside rays at irregular positions, and deliberately re-insert the
former upper slab in a separate in-memory negative test.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.stats import qmc
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_form import court,N,S,OLD,WEST,DECK,LAWN,centre,edge,root,require
from slot_rails import CROSS,HALL,SILL,SHADE
from slot_site import verify,read,digest,rev,tri,PARENT

WINDOW=sh.box(-13.33,-111.33,-3.86,-89.86)


def select(pair,key,names=None):
    data,get=pair
    v,f,m,t=get(key)
    require(len(t)==1 and np.all(t[0,:3]==0.) and t[0,4]==1.,'local frame')
    if names:
        ids=[i for i,item in enumerate(data['materials']) if item[0] in names]
        require(len(names)==len(ids),'material set')
        f=f[np.isin(m,ids)]
    shapes=v[tri(f)].astype(float)
    x,y,X,Y=WINDOW.bounds
    return shapes[((shapes[:,:,:2].max(1)>[x,y])&
                   (shapes[:,:,:2].min(1)<[X,Y])).all(1)]


def covers(t):
    if not len(t):return sh.Polygon()
    polys=sh.polygons(t[:,:,:2])
    return sh.union_all(polys[sh.area(polys)>1.e-11])


def mask(pair):
    opening=court()
    lining=select(pair,'atrium_lining',['paper','oak','light'])
    slab=select(pair,DECK,['stone'])
    turf=select(pair,LAWN,['hill_fescue'])
    bay=select(pair,HALL,['ivory'])
    top=bay[np.abs(bay[:,:,2]-SILL).max(1)<.00001]
    expected=opening.difference(sh.box(WEST-.1,-CROSS,OLD,-N+.1))
    actual=covers(top)
    values={k:float(covers(p).intersection(opening).area)
            for k,p in [('deck',slab),('soil',turf),('soffit',lining)]}
    values['shelf_error']=float(actual.symmetric_difference(expected).area)
    values['shelf_m2']=float(actual.area)
    return values


def scan(pair):
    from check import shaft
    rows=[]
    for k in (HALL,DECK,LAWN,'atrium_lining',SHADE):
        rows.append(select(pair,k))
    bounds=court().bounds
    probe=shaft(np.vstack(rows),bounds)
    region=court().difference(sh.box(WEST-.1,-CROSS,OLD,-N+.1)).buffer(-.368)
    a,b,c,d=region.bounds
    xy=qmc.Sobol(2,seed=31697,scramble=True).random_base2(12)*[c-a,d-b]+[a,b]
    xy=xy[sh.contains_xy(region,*xy.T)]
    ceilings=[]
    missed=[]
    for x,y in xy:
        u=probe(x,y)
        if not np.any(np.abs(u-SILL)<.0001):missed.append([x,y])
        higher=u[(u>SILL+.021)&(u<root(-y)+1.34)]
        if len(higher):ceilings.append([x,y,higher[0]])
    return dict(count=len(xy),unsupported=len(missed),blocked=len(ceilings),examples=ceilings[:4])


def rail(pair):
    # Centre of handrail in XY. Resolve the physical top of the
    # manufactured 61 mm rail rather than its ideal survey line.
    from check import shaft
    import slot_form
    high=shaft(select(pair,DECK,['alum']),WINDOW.bounds)
    d=np.linspace(N+.27,S-.27,529)
    err=[]
    for s in d:
        h=high(centre(s),-s)
        require(len(h)>=2,('top rail',s))
        err.append(float(max(h)-slot_form.height(s)))
    require(max(map(abs,err))<.002,'recovered handrail')
    return dict(stations=len(d),min_m=min(err),max_m=max(err))


def check(site,parent,folder,out):
    require(digest(parent/'campus.json')==PARENT,'original roof')
    previous=rev.model(site,parent)
    revised=verify(site,folder)
    left=mask(previous)
    right=mask(revised)
    print('areas',left,right,flush=True)
    require(left['deck']>35 and left['soil']>35 and left['soffit']>35 and left['shelf_error']>110,
            'negative control')
    require(max(right[k] for k in ('deck','soil','soffit','shelf_error'))<.001,
            'court and shelf')
    positive=scan(revised)
    negative=scan((revised[0],lambda k:previous[1](k) if k==DECK else revised[1](k)))
    print('vertical',positive,negative,flush=True)
    require(positive['count']==negative['count']>2100 and
            positive['unsupported']==positive['blocked']==negative['unsupported']==0 and
            negative['blocked']>530,'vertical penetration')
    bar=rail(revised)
    result=dict(original=left,revised=right,shelf=positive,negative=negative,top=bar,
                versions=[read(k/'assembly.json') for k in (parent,folder)],test=digest(Path(__file__)))
    rev.write(out,result)
    require(rev.read(out)==result,'area readback')
    print('guard',bar,digest(out),flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for k in ('site','parent','folder','out'):p.add_argument(k,type=Path)
    check(**vars(p.parse_args()))
