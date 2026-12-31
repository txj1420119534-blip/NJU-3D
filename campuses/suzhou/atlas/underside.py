"""Extend an audited top-surface study at the two bamboo court corners.

No blanket removal of faces pointing down. The slab, pier shoes, aluminium
returns and mullions occupy one plane at +5.074 m. Keep the continuous slab
soffit and all parts of the other *opaque* undersides outside it. No editing
of glass, planting or small negative reveals. Units in this file are metres.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from overlaps import require, digest, fragments, read_model
from check import apply

SLAB=6922
SOFFIT=5.074
LABELS={'bamboo_wing':{'cloud'},'bamboo_screen':{'alum','pearl'}}


def plane(p,get):
    v,f,m,t=get(p)
    require(len(t)==1 and np.all(t[0,:3]==0) and t[0,4]==1,p['key'])
    cover=np.flatnonzero(np.max(np.abs(v[:,2][f]-SOFFIT),axis=1)<1.e-6)
    coords=apply(v.astype('f8'),t[0])[f[cover]]
    table={}
    for i,q in zip(cover,coords,strict=True):
        shape=sh.Polygon(q[:,:2])
        require(shape.is_valid and not shape.exterior.is_ccw,(p['key'],i))
        table[int(i)]=shape
    return table,m,t[0]


def extend(site,patch,target):
    layers=json.loads(patch.read_text())
    require(layers['version']=='SZ01-Cycles-caps/1' and
            'underside' not in layers and 'finish_pairs' in layers['stats'] and
            digest(site/'mesh.bin')==layers['model'] and
            digest(site/'campus.json')==layers['scene'],'input')
    scene,get=read_model(site)
    entries={p['key']:p for p in scene['parts'] if p['key'] in LABELS}
    require(entries.keys()==LABELS.keys(),'missing wing')
    shapes,slots,_=plane(entries['bamboo_wing'],get)
    require(set(shapes)=={3350,6814,SLAB} and
            scene['materials'][slots[SLAB]][0]=='walk','slab changed')
    mask=shapes[SLAB]
    stats=layers['stats']
    ids={}
    controlled=Counter()
    removed=0.
    for key,labels in LABELS.items():
        p=entries[key]
        asset=p['asset_id']
        ids[asset]=[]
        records=layers['edits'].setdefault(asset,[])
        shapes,slots,pose=plane(p,get)
        for face,shape in shapes.items():
            label=scene['materials'][slots[face]][0]
            if label not in labels:continue
            area=shape.intersection(mask).area
            require(area>.001 and not any(row[0]==face for row in records),face)
            # GEOS returns upward triangles from fragments(). Reverse in
            # local XY to preserve the downward normal and metric UV basis.
            cap,delta,move=fragments(shape,mask,pose)
            require(bool(cap)==(label=='alum') and len(cap)<=2,(label,face,cap))
            ids[asset].append(face)
            records.append([face,label,SOFFIT,[tri[::-1] for tri in cap]])
            controlled[label]+=1
            removed+=area
            stats['source_faces']+=1
            stats['new_triangles']+=len(cap)
            stats['pairs']+=1
            stats['original_m2']+=shape.area
            stats['remaining_m2']+=shape.area-area
            stats['redundant_m2']+=area
            stats['max_edge_shift_m']=max(stats['max_edge_shift_m'],move)
            stats['sum_symmetric_difference_m2']+=delta
            for attr,k,d in [('area_by_object_m2',key,area),('material_counts',label,1)]:
                m=stats[attr]
                m[k]=m.get(k,0)+d
    require(controlled=={'cloud':2,'pearl':9,'alum':6},controlled)
    stats['objects']=len(layers['edits'])
    layers['underside']=dict(face_ids=ids,soffit_m=SOFFIT,materials=controlled,
                              slab_face=SLAB,trimmed_m2=removed,base=digest(patch))
    with target.open('x',encoding='utf8') as f:
        json.dump(layers,f,separators=(',',':'),allow_nan=False)
    print(layers['underside'])
    print(stats['objects'],stats['source_faces'],stats['new_triangles'],digest(target))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('site','patch','target'):parser.add_argument(arg,type=Path)
    extend(**vars(parser.parse_args()))
