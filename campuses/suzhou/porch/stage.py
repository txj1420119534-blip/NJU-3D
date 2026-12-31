"""Install the reviewed reading, dining and entrance pieces over a jointed site."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from gardencheck import Audit
from assemble import digest,index,record
from geometry import Scene,read_model
import panel
import readers

# Small, local contact workset. It can rule a candidate out, not prove
# whole-scene clearance. Always test again on a complete installation.
SAMPLE={'bike','lift_stacks_shaft','hall_foyer','tianshu_read','east_mid_garden',
        'shrub_1_close','bench','atrium_study','atrium_islands','lecture_d_seat',
        'residence_seat','entry_seat','dorm_25_a_public','dorm_25_b_public',
        'dorm_27_b_public','dorm_27_c_public','dorm_27_d_public','community',
        'canteen_18','west_tribune','hall_floor','dorm_28_a_public','dorm_26_a_foyer',
        'dorm_26_b_foyer','dorm_26_c_public','atrium_turn','ring_plaza',
        'canteen_17_table','dorm_27_a'}
READERS={'sitting_'+str(i) for i in (0,2,3,6)}
DINERS={'canteen_17_guest_'+str(i) for i in range(6)}
DESKS={'community','canteen_18'}
ACCESSORIES={'court_letters','entry_seat'}
FIGURES=('person_','sitting_','canteen_17_guest_')


def revised(prior,target,align):
    scene=Scene(prior.meta['seed'])
    changes=readers.placements(align)
    keys={k for k,i in changes}|READERS|DINERS|DESKS|ACCESSORIES
    info=dict(estimated=True,aisles=align,
              transforms=[[k,i,u,v,r] for (k,i),(u,v,r) in sorted(changes.items())],
              frame='forward_m, left_m, yaw_delta_rad in previous local axes',
              reposed=sorted(READERS|DINERS),trestles={})
    if not align:info.pop('aisles')  # retain the archived trial's catalogue
    for key in sorted(keys):
        desc=prior.parts[key]
        p=scene.part(desc['group'],key,desc['label'],level=desc['lod'],
                     tags=desc['tags'],proto=True)
        v,f,m,t=source=prior.data(key)
        p.transforms=readers.transform(key,t,changes).tolist()
        if key in DINERS:
            readers.diner(p,int(key.rsplit('_',1)[1]))
        elif key in READERS:
            readers.book(p,int(key.rsplit('_',1)[1]))
        elif key in DESKS:
            info['trestles'][key]=readers.trestles(p,source)
        elif key=='entry_seat':
            info['coffee_table_vertices']=readers.tea(p,source)
        elif key=='court_letters':
            info['panel']=panel.replace(p,source)
        else:
            p.verts(v)
            p.faces.extend(f.ravel())
            p.mat.extend(m)
    scene.save(target)
    batch,read=read_model(target)
    if (batch['frame']!=prior.meta['frame'] or batch['materials']!=prior.meta['materials']
            or set(index(batch))!=keys):
        raise ValueError('registration')
    for q in batch['parts']:
        k=q['key']
        old=prior.parts[k]
        if any(q[a]!=old[a] for a in ('key','group','asset_id','tags','lod','instances')):
            raise ValueError('catalogue '+k)
        a,b=read(q)[3],prior.data(k)[3]
        edits=set(np.flatnonzero((a!=b).any(axis=1)))
        if edits!={i for name,i in changes if name==k} or not np.array_equal(a[:,[2,4]],b[:,[2,4]]):
            raise ValueError('placements '+k)
    return index(batch),read,info


def build(parent,out,sample=False,before_aisles=False):
    prior=Audit(parent)
    previous=json.loads((parent/'splice.json').read_text())
    if (previous['preview'] or previous['mesh']!=digest(parent/'mesh.bin')
            or previous['catalogue']!=digest(parent/'campus.json')
            or 'reading_landing' not in prior.meta['meta'] or 'readers' in prior.meta['meta']):
        raise ValueError('requires the installed landing')
    out.mkdir()
    swap,stream,info=revised(prior,out/'pieces',not before_aisles)
    if (set(swap)&previous['added'].keys()
            or set(swap)&previous['plants'].keys()!={'person_3','person_5'}
            or set(swap)&previous['changed'].keys()!={'court_letters'}):
        raise ValueError('previous edit')
    dest=out/'site'
    dest.mkdir()
    totals=Counter()
    preserved=sha256()
    untouched=0
    parts=[]
    changed=previous['changed'].copy()
    plants=previous['plants'].copy()
    with (dest/'mesh.bin').open('xb') as f:
        for k,old in prior.parts.items():
            if sample and k not in SAMPLE|swap.keys() and not k.startswith(FIGURES):
                continue
            if k in swap:
                p=swap[k].copy()
                buf=record(stream,p)
                if k in plants:
                    # The approach study moved one other walker of each
                    # type. Preserve those rows and track both sets of IDs.
                    a,b=prior.raw(old),stream(p)
                    ids=set(np.flatnonzero((a[3]!=b[3]).any(1)).tolist())
                    if ids.intersection(plants[k]) or any(
                            not np.array_equal(x,y) for x,y in zip(a[:3],b[:3])):
                        raise ValueError('prior approach edits '+k)
                    plants[k]=sorted(set(plants[k])|ids)
                else:
                    before=sha256(record(prior.raw,old)).hexdigest()
                    original,pre=changed.get(k,(before,before))
                    if pre!=before:raise ValueError('stale '+k)
                    changed[k]=[original,sha256(buf).hexdigest()]
                    if changed[k][1] in (original,pre):raise ValueError('identical '+k)
            else:
                p=old.copy()
                buf=record(prior.raw,p)
                if not any(k in previous[g] for g in ('changed','added','plants')):
                    preserved.update(buf)
                    untouched+=1
            p['offset']=f.tell()
            f.write(buf)
            parts.append(p)
            n=p['instances']
            totals.update(parts=1,polygons=n*p['faces'],instances=n,
                          triangles=n*p['triangles'],unique_triangles=p['triangles'])
    if not sample and (len(parts)!=len(prior.parts)
            or totals['instances']!=prior.meta['summary']['instances']
            or untouched!=previous['preserved']-len(swap)+3):
        raise ValueError('inventory')
    meta=prior.meta['meta']|dict(readers=info)
    if sample:meta['workset']=True
    data=dict(prior.meta,parts=parts,summary=dict(totals),meta=meta)
    with (dest/'campus.json').open('x') as f:
        f.write(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
    check=Audit(dest)
    for k,p in check.parts.items():
        expected=record(stream,swap[k]) if k in swap else record(prior.raw,prior.parts[k])
        if record(check.raw,p)!=expected:raise ValueError(k)
    log=dict(previous,parent={k:previous[k] for k in ('catalogue','mesh')},
             preview=sample,mesh=digest(dest/'mesh.bin'),catalogue=digest(dest/'campus.json'),
             changed=changed,plants=plants,summary=dict(totals),preserved=untouched,
             preserved_sha256=preserved.hexdigest())
    with (dest/'splice.json').open('x') as f:
        f.write(json.dumps(log,indent=1)+'\n')
    print(log['summary'],log['mesh'],log['catalogue'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--sample',action='store_true',help='limited contact trial only')
    parser.add_argument('--before-aisles',action='store_true',help='omit four changes of heading')
    build(**vars(parser.parse_args()))
