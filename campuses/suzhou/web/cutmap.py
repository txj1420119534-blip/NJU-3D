"""Simplified plan lines from the same assembled faces as the floor viewer.

All XY pairs are integer centimetres relative to the campus origin, grid north
up. Only long intersections with substantial upright faces are shown. A lift
is marked at its shaft and does not leave its moving doors on a fixed layer.
"""
from pathlib import Path
import json
import sys

import numpy as np
import shapely as sh

sys.path.append(str(Path(__file__).resolve().parent.parent/'campus'))
sys.path.append(str(Path(__file__).resolve().parent))
from geometry import read_model
from check import apply
from study_data import studies

BLOCKS=('nanyong','library','canteen_17')
CUT=1.21


def sections(pts,z):
    """At most two distinct intersections for the convex faces of SJ01."""
    hz=pts[:,:,2]
    face=pts[(hz.min(1)<z)&(hz.max(1)>=z)&(np.ptp(hz,axis=1)>.35)]
    if not len(face):return []
    dz=face[:,:,2]-z
    below=dz<0
    edges=below!=np.roll(below,-1,axis=1)
    valid=edges.sum(1)==2
    if not valid.any():return []
    a=face[valid]
    b=np.roll(a,-1,axis=1)
    a,b=a[edges[valid]],b[edges[valid]]
    t=(z-a[:,2])/(b[:,2]-a[:,2])
    p=(a[:,:2]+(b[:,:2]-a[:,:2])*t[:,None]).reshape(-1,2,2)
    return p[np.sum((p[:,0]-p[:,1])**2,axis=1)>.26**2]


def slabs(faces,z):
    h=faces[:,:,2]
    # Top surfaces near the landing. The resulting tint is a locator, never
    # used to infer walkability, especially in the sunken hall and car park.
    flat=faces[(np.ptp(h,axis=1)<.025)&(abs(h.mean(1)-z)<.24)][:,:,:2]
    if not len(flat):return []
    x,y=flat.transpose(2,0,1)
    twice=(x*np.roll(y,-1,axis=1)-y*np.roll(x,-1,axis=1)).sum(1)
    return flat[np.abs(twice)>.38]


def area_rings(polys):
    if not polys:return []
    merge=sh.union_all(sh.polygons(np.vstack(polys)),grid_size=.02)
    out=[]
    for poly in sh.get_parts(merge):
        if poly.geom_type!='Polygon' or poly.area<.35:continue
        q=poly.simplify(.045)
        for ring in [q.exterior,*q.interiors]:
            if ring.length>1.7:
                out.append(np.rint(np.asarray(ring.coords)[:-1]*100).astype(int).ravel().tolist())
    return out


def strokes(cuts):
    if not cuts:return []
    ab=np.rint(100*np.vstack(cuts)).astype(np.int32)
    swap=(ab[:,0,0]>ab[:,1,0])|((ab[:,0,0]==ab[:,1,0])&(ab[:,0,1]>ab[:,1,1]))
    ab[swap]=ab[swap,::-1]
    return np.unique(ab.reshape(-1,4),axis=0).ravel().tolist()


def floors(data,streams,catalogue):
    parts={p['key']:p for p in data['parts']}
    blocks=set(BLOCKS)
    if data['meta'].get('porch',{}).get('garden'):
        from entry_walk import inventory
        blocks.update(inventory(data))
    movers=set()
    for car in data['meta']['lifts']:
        movers.update([car['car'],*car['leaves']])
        for pair in car['doors']:movers.update(pair)
    plans={}
    for row in catalogue:
        if row['key'] not in blocks:continue
        values=list(row.get('below',[]))+[(str(i)+'F',z) for i,z in enumerate(row['levels'],1)]
        cuts=[[] for _ in values]
        tiles=[[] for _ in values]
        for key,first,end in row['ranges']:
            if key in movers:continue
            xyz,faces,_,ins=streams(parts[key])
            # Assemblies repeat furniture. Process only the placements
            # belonging to this asset, in limited batches.
            batch=max(1,60000//len(faces))
            for n in range(first,end,batch):
                world=np.concatenate([apply(xyz,p)[faces] for p in ins[n:min(n+batch,end)]])
                lo,hi=world[:,:,2].min(),world[:,:,2].max()
                for i,(_,base) in enumerate(values):
                    z=base+row['anchor'][2]
                    if lo<z+CUT<=hi:
                        lines=sections(world,z+CUT)
                        if len(lines):cuts[i].append(lines)
                    if lo-.24<=z<=hi+.24:
                        polys=slabs(world,z)
                        if len(polys):tiles[i].append(polys)
        result=[]
        for (name,z),lines,tiles_at in zip(values,cuts,tiles,strict=True):
            a=strokes(lines)
            if not a:raise ValueError((row['key'],name,'empty slice'))
            result.append(dict(label=name,z=z+row['anchor'][2],lines=a,fill=area_rings(tiles_at)))
        plans[row['key']]=result
    if set(plans)!=blocks:raise ValueError('Review floor plans')
    return dict(cut=CUT,cm=True,buildings=plans)


if __name__=='__main__':
    model,target=map(Path,sys.argv[1:])
    d,get=read_model(model)
    out=floors(d,get,studies(d,get))
    with target.open('x') as f:json.dump(out,f,ensure_ascii=False,separators=(',',':'))
    for name,rows in out['buildings'].items():
        print(name,[(r['label'],len(r['lines'])//4,len(r['fill'])) for r in rows])
    print(target.stat().st_size)
