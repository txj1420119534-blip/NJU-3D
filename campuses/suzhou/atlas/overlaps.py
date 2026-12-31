"""Compile an optional, non-overlapping top skin for a Cycles study copy.

The assembled SJ01, the editable source Blend and its exchange counterparts
are read-only. The patch only trims duplicated, upward facing and opaque
areas of the same material. An optional, separately checked finish rule
handles lab flooring and the intersection of two peripheral field grids.
No surface is raised, buried, or retinted.
"""
import argparse
from collections import defaultdict,Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'campus'))
from geometry import read_model,smooth_surface
from check import apply

HEIGHT_EPS=1.e-7
MIN_AREA=.001
MIN_Z=-.084


def digest(path):
    with path.open('rb') as stream:return file_digest(stream,'sha256').hexdigest()


def require(test,reason):
    if not test:raise ValueError(reason)


def candidates(scene,streams,finishes=False):
    """Only static singleton opaque meshes with metric UVs.

    Moving cab and door components must not be trimmed against the building.
    Regional ground and outlying stock buildings are outside this study.
    """
    opaque=np.array([r[3] not in ('glass','clear','coated','screen','water')
                     and not smooth_surface(r[0],r[3]) for r in scene['materials']])
    blocks=[]
    for i,g in enumerate(scene['parts']):
        if g['instances']!=1 or g['key'].startswith('lift_'):continue
        fields=finishes and g['key']=='fields'
        if not fields and g['group'] in ('08_land','12_context'):continue
        v,f,m,t=streams(g)
        sel=np.flatnonzero(opaque[m] & (np.ptp(v[:,2][f],axis=1)<HEIGHT_EPS))
        if not len(sel):continue
        w=apply(v.astype('f8'),t[0])[f[sel]]
        x,y,z=w.transpose(2,0,1)
        area=.5*np.sum(x*np.roll(y,-1,axis=1)-y*np.roll(x,-1,axis=1),1)
        low=-.099 if fields else MIN_Z
        keep=(area>MIN_AREA)&(z.min(1)>=low)&(np.ptp(z,axis=1)<HEIGHT_EPS)
        if not keep.any():continue
        ids=sel[keep]
        info=np.column_stack((np.full(len(ids),i),ids,m[ids],z[keep,0]))
        blocks.append((w[keep,:,:2],info))
    xy,meta=[np.vstack(a) for a in zip(*blocks,strict=True)]
    shapes=sh.polygons(xy)
    valid=sh.is_valid(shapes)
    # Later parts retain the top where they overlap an earlier part. The
    # material, orientation and elevation must still agree on both sides.
    return shapes[valid],meta[valid]


def finish_groups(scene,meta):
    """Allow specific later finishes within a single part, never between buildings."""
    ids=np.zeros(len(meta),dtype=np.int32)
    names={f'public_{n}' for n in range(17,21)}
    for i,g in enumerate(scene['parts']):
        if g['key']=='fields':
            sel=np.flatnonzero(meta[:,0]==i)
            names_seen={scene['materials'][int(m)][0] for m in meta[sel,2]}
            require(names_seen=={'crop','meadow','ochre_grass','fallow'} and
                    np.all(abs(meta[sel,3]+.098)<HEIGHT_EPS),'unexpected field materials')
            ids[sel]=i+1
        elif g['key'] in names:
            sel=np.flatnonzero((meta[:,0]==i)&np.isin(meta[:,1],[1,19]))
            require([scene['materials'][int(m)][0] for m in meta[sel,2]]==['stone','terrazzo']
                    and np.all(abs(meta[sel,3]-.061)<HEIGHT_EPS),g['key'])
            ids[sel]=i+1
    require(len(np.unique(ids))==6,'missing finish')
    return ids


def overlaps(shapes,meta,ids):
    # Restrict queries by elevation, then AABB, material and positive area.
    order=np.argsort(meta[:,3],kind='stable')
    starts=np.r_[0,np.flatnonzero(np.diff(meta[order,3])>=HEIGHT_EPS)+1,len(order)]
    covers=defaultdict(list)
    for l,r in zip(starts,starts[1:]):
        if r-l<2:continue
        idx=order[l:r]
        items=shapes[idx]
        i,j=idx[sh.STRtree(items).query(items)]
        same=(meta[i,2]==meta[j,2])|((ids[i]>0)&(ids[i]==ids[j]))
        take=(i<j)&(abs(meta[i,3]-meta[j,3])<HEIGHT_EPS)&same
        i,j=i[take],j[take]
        if not len(i):continue
        a,b,c,d=sh.bounds(shapes[i]).T
        e,f,g,h=sh.bounds(shapes[j]).T
        take=(np.minimum(c,g)-np.maximum(a,e))*(np.minimum(d,h)-np.maximum(b,f))>MIN_AREA
        i,j=i[take],j[take]
        if not len(i):continue
        take=sh.area(sh.intersection(shapes[i],shapes[j]))>MIN_AREA
        for p,q in zip(i[take],j[take],strict=True):
            covers[int(p)].append(int(q))
    return {k:sorted(v) for k,v in sorted(covers.items())}


def local(xy,t):
    x,y,_,a,s=map(float,t)
    sn,cs=np.sin(a),np.cos(a)
    return ((xy-[x,y]) @ np.array([[cs,-sn],[sn,cs]]))/s


def fragments(src,mask,pose):
    """Clip, triangulate and emulate Blender float32 storage before use."""
    visible=sh.difference(src,mask)
    if visible.is_empty:return [],0.,0.
    parts=sh.get_parts(sh.constrained_delaunay_triangles(visible))
    if not len(parts):
        require(visible.area<1.e-9,('empty cap',visible.area))
        return [],visible.area,0.
    pts=sh.get_coordinates(sh.orient_polygons(parts)).reshape(-1,4,2)[:,:3,:]
    local_xy=local(pts,pose).astype('f4')
    # Quantisation cannot turn a narrow remnant into an inverted triangle.
    a,b,c=local_xy.astype('f8').transpose(1,0,2)
    cross=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
    local_xy=local_xy[cross>1.e-10]
    xyz=np.pad(local_xy.astype('f8'),((0,0),(0,0),(0,1)))
    full=apply(xyz,pose)[...,:2]
    after=sh.union_all(sh.polygons(full)) if len(full) else sh.Polygon()
    err=sh.symmetric_difference(visible,after).area
    boundary=sh.length(visible)
    require(err<=2.e-8+boundary*.00018,('cap area changed',err,boundary))
    # Compare local float roundoff as well as the resulting area. Tiny
    # degenerate tails can collapse onto an existing trim line.
    shift=float(np.max(np.linalg.norm(pts[cross>1.e-10]-full,axis=-1))) if len(full) else 0.
    require(shift<.00018,('edge changed',shift))
    return local_xy.tolist(),float(err),shift


def prepare(src,project,target,finishes=False):
    scene,get=read_model(src)
    shapes,meta=candidates(scene,get,finishes)
    print('opaque tops',len(shapes),flush=True)
    ids=finish_groups(scene,meta) if finishes else np.zeros(len(meta),'i4')
    covers=overlaps(shapes,meta,ids)
    print('overlapping',sum(map(len,covers.values())),'pairs',len(covers),'faces',flush=True)
    poses={}
    edits=defaultdict(list)
    tally=Counter()
    before=after=trimmed=shift=error=0.
    area_by=defaultdict(float)
    special=Counter()
    for i,js in covers.items():
        part_id,f,m,z=meta[i]
        g=scene['parts'][int(part_id)]
        key=g['key']
        if key not in poses:poses[key]=get(g)[3][0]
        blockers=sh.union_all(shapes[js]) if len(js)>1 else shapes[js[0]]
        cap,delta,move=fragments(shapes[i],blockers,poses[key])
        removed=sh.intersection(shapes[i],blockers).area
        changed=np.array(js)[meta[js,2]!=m]
        if len(changed):
            require(ids[i]>0 and np.all(ids[changed]==ids[i]),'unapproved material change')
            special[key]+=len(changed)
        require(removed>0,'not a duplicate')
        code=scene['materials'][int(m)][0]
        edits[g['asset_id']].append([int(f),code,float(z),cap])
        tally[code]+=1
        area_by[key]+=removed
        before+=shapes[i].area
        after+=shapes[i].area-removed
        trimmed+=removed
        error+=delta
        shift=max(shift,move)
    stats=dict(objects=len(edits),source_faces=len(covers),pairs=sum(map(len,covers.values())),
               new_triangles=sum(len(v[3]) for rows in edits.values() for v in rows),
               original_m2=before,remaining_m2=after,redundant_m2=trimmed,
               max_edge_shift_m=shift,sum_symmetric_difference_m2=error,
               seen=len(shapes),material_counts=dict(tally),area_by_object_m2=dict(area_by))
    require(len(edits)>3 and trimmed>80 and shift<.00018 and error<trimmed*.001,
            ('check visible surface',trimmed,shift,error))
    document=dict(version='SZ01-Cycles-caps/1',model=digest(src/'mesh.bin'),
                  scene=digest(src/'campus.json'),project=digest(project),
                  min_area_m2=MIN_AREA,z_tolerance_m=HEIGHT_EPS,stats=stats,edits=edits)
    if finishes:
        require(set(special)=={'fields','public_17','public_18','public_19','public_20'}
                and all(n==1 for k,n in special.items() if k!='fields'),'finish coverage')
        stats['finish_pairs']=dict(special)
    with target.open('x',encoding='utf8') as f:
        json.dump(document,f,separators=(',',':'),allow_nan=False)
    print('reduction',trimmed,'error',error,'max shift',shift,flush=True)
    print('sha256',digest(target),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('project',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--finishes',action='store_true')
    args=p.parse_args()
    prepare(args.site,args.project,args.out,args.finishes)
