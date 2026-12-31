"""Install the north entrance study over a verified immutable SJ01 input.

The lightweight workset is for quick visual iteration. Only a full install
can be sent to the exchange, collision, film and web steps.
"""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import fit_colonnade, fit_water, cameras, WATER_HALF, station
from geometry import Scene, read_model
from replacement import KEYS, LEVELS, JOINT, arcade, reflecting_pool, letters, wenzheng, recess
from brick import KEYS as TILES, skins
import blades
import beds
import bundle
import screen
import garden
import nameplate

NEW=TILES+beds.KEYS


def digest(path):
    with path.open('rb') as fp:
        return file_digest(fp,'sha256').hexdigest()


def index(src):
    out={p['key']:p for p in src['parts']}
    if len(out)!=len(src['parts']):
        raise ValueError('duplicate keys')
    return out


def make(src,read,target,outer,yard):
    old=index(src)
    scene=Scene(src['seed'])
    col,water=fit_colonnade(),fit_water()
    parts=[]
    revised=KEYS+screen.KEYS if outer else KEYS
    for key in revised:
        desc=old[key]
        label=desc['label']
        if key=='wenzheng_bays':
            label='文正楼 | 两层通窗、侧墙及遮阳'
        parts.append(scene.east(key,label,tags=desc['tags'],level=desc['lod']))
    dims=blades.cameras(scene,col)
    shape=bundle.install(scene,col,water) if outer else None
    arcade(parts[0],read(old[KEYS[0]]),col,dims,shape,yard)
    reflecting_pool(parts[1],read(old[KEYS[1]]),water,shape)
    letters(parts[2],read(old[KEYS[2]]),water)
    wenzheng(*parts[3:6],col)
    recess(parts[6],read(old[KEYS[6]]))
    if outer:
        screen.rebuild(parts[6],parts[7:],read(old['tianshu_read']),shape)
    cameras(scene,col,water)
    scene.meta['porch']=dict(levels_m=LEVELS,piers_y_m=station(col).tolist(),
        clear_m=col[9],trim_m=col[10],
        pool=[water[10],57.-WATER_HALF,water[11],57.+WATER_HALF],
        revised=list(revised),brick=skins(scene,col,JOINT,dims),measure='estimated',
        blade_m=dims.tolist(),beds=beds.place(scene,dims),
        hedge_rows=list(beds.PREVIOUS))
    if outer:scene.meta['porch']['screen_m']=shape.summary()
    if yard:
        labels=[old[k]['label'] for k in garden.KEYS]
        site=scene.meta['porch']
        site['garden']=garden.place(scene,parts[1],read(old['link_east_inner']),labels)
        site['revised'].extend(garden.KEYS)
        site['beds']=garden.undergrowth(scene)
        nameplate.raised(parts[0],dims)
        garden.cameras(scene)
    scene.save(target)
    return read_model(target)


def record(read,p):
    return b''.join(a.tobytes() for a in read(p))


def compare(before,a,after,b):
    for key in ('key','asset_id','tags','group','lod','instances'):
        if before[key]!=after[key]:
            raise ValueError((before['key'],key))
    if not np.array_equal(a(before)[3],b(after)[3]):
        raise ValueError(before['key']+' placement')


def select(p):
    return ((p['group']=='01_nanyong' and set(p['tags']) & {9,10,11,44}) or
            p['key'] in NEW or
            p['key'] in {'ground','lawns','garden_axis','lawn_walk','scholar_lawn',
                         'gate_verge','field_canopy','river','library_walk','link_east_main',
                         'link_east_court','link_east_loop','link_east_inner'})


def splice(src,a,insert,b,out,local,swap,source_hash,outer,yard):
    updated=index(insert)
    revised=KEYS+screen.KEYS if outer else KEYS
    if yard:revised+=garden.KEYS
    new=NEW+garden.ADDED if yard else NEW
    attached=set(garden.ATTACHED) if yard else set(beds.PREVIOUS)
    if (insert['frame']!=src['frame'] or insert['materials']!=src['materials']
        or updated.keys()!=set(revised+new) or set(src['cameras']) & set(insert['cameras'])
        or set(new).intersection(index(src))):
        raise ValueError('incompatible site')
    out.mkdir(exist_ok=False)
    data=src.copy()
    data['cameras']=src['cameras']|insert['cameras']
    meta=data['meta']=src['meta'].copy()
    meta['photo_gates']=src['meta']['photo_gates']|insert['meta']['photo_gates']
    if local:
        meta['workset']=True
    if swap:
        meta['porch']=insert['meta']['porch']
        meta['forecourt']=src['meta']['forecourt']|dict(pool=meta['porch']['pool'])
        if outer:
            front=meta['porch']['screen_m']
            meta['forecourt'].update(east_pleat=front['east'],west_pleat=front['west'],
                pitch=front['pitch'],sill=front['sill'],roof=front['crest']+.072)
    counts=Counter()
    rows=data['parts']=[]
    preserved=sha256()
    changed={}
    plants={}
    additions={}
    slices={}

    def old_records(desc):
        key=desc['key']
        v,f,m,t=a(desc)
        if swap:
            if key in beds.PREVIOUS:
                t=beds.move(key,(v,f,m,t))[3]
            if yard and key in attached:
                t=garden.positions(key,t)
        if key in slices:t=t[slices[key]]
        return v,f,m,t

    with (out/'mesh.bin').open('xb') as f:
        for old in src['parts']+([updated[k] for k in new] if swap else []):
            key=old['key']
            extension=outer and old['key'] in {'court_shell','court_dress','court_corner',
                                                'court_west','court_headers'}
            if yard and (key in garden.LOCAL or key in garden.ADDED):
                extension=True
                if local and key in garden.LOCAL and old['group']=='07_landscape_assets':
                    selected=garden.local_rows(key,a(old)[3])
                    if not len(selected):continue
                    slices[key]=selected
            if local and not select(old) and not extension:
                continue
            if key in new:
                p=old.copy()
                payload=record(b,p)
                additions[key]=sha256(payload).hexdigest()
            elif swap and key in attached:
                p=old.copy()
                before=a(old)[3]
                after=old_records(old)
                if key in slices:before=before[slices[key]]
                p['instances']=len(before)
                payload=b''.join(f.tobytes() for f in after)
                plants[key]=np.flatnonzero((before!=after[3]).any(1)).tolist()
                if not plants[key] or (not yard and len(plants[key])!=6):
                    raise ValueError('placement revision '+key)
            elif swap and key in updated:
                p=updated[key].copy()
                compare(old,a,p,b)
                payload=record(b,p)
                changed[key]=[sha256(record(a,old)).hexdigest(),sha256(payload).hexdigest()]
                if changed[key][0]==changed[key][1]:
                    raise ValueError('identical replacement '+key)
            else:
                p=old.copy()
                if key in slices:p['instances']=len(slices[key])
                payload=record(old_records,old)
                preserved.update(payload)
            p['offset']=f.tell()
            f.write(payload)
            n=p['instances']
            rows.append(p)
            counts.update(parts=1,polygons=p['faces']*n,instances=n,
                          unique_triangles=p['triangles'],triangles=p['triangles']*n)
    if swap and (changed.keys()!=set(revised) or additions.keys()!=set(new)):
        raise ValueError(changed.keys())
    if not local:
        if plants.keys()!=attached:
            raise ValueError('missing placements')
        extras=sum(updated[k]['instances'] for k in additions)
        for k,delta in [('parts',len(additions)),('instances',extras)]:
            if counts[k]!=src['summary'][k]+delta:
                raise ValueError(k)
    data['summary']=dict(counts)
    (out/'campus.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
    # Read back the file. Check each untouched record byte for byte, even
    # where a preceding replacement shifted the following record's offset.
    check,c=read_model(out)
    before=index(src)
    for p in check['parts']:
        key=p['key']
        use_new=key in changed or key in additions
        expected=record(b,updated[key]) if use_new else record(old_records,before[key])
        if record(c,p)!=expected:
            raise ValueError('changed in write '+key)
    info=dict(input=source_hash,mesh=digest(out/'mesh.bin'),catalogue=digest(out/'campus.json'),
              summary=counts,changed=changed,added=additions,
              plants=plants,preserved=len(rows)-len(changed)-len(additions)-len(plants),
              preserved_sha256=preserved.hexdigest(),preview=local)
    if slices:info['subset']={k:ids.tolist() for k,ids in slices.items()}
    (out/'splice.json').write_text(json.dumps(info,indent=1)+'\n')
    print(out,dict(counts),info['preserved'],info['mesh'],flush=True)


def run(site,out,local=False,outer=False,yard=False):
    outer=outer or yard
    src,a=read_model(site)
    if src['format']!=1 or 'porch' in src['meta'] or 'workset' in src['meta']:
        raise ValueError('requires an original full site')
    base={name:digest(site/name) for name in ('campus.json','mesh.bin')}
    out.mkdir(parents=True,exist_ok=False)
    insert,b=make(src,a,out/'inserts',outer,yard)
    if local:
        splice(src,a,insert,b,out/'before',True,False,base,outer,yard)
    splice(src,a,insert,b,out/'site',local,True,base,outer,yard)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--local',action='store_true')
    p.add_argument('--screen',action='store_true',help='Include folded hall and lawn revisions.')
    p.add_argument('--garden',action='store_true',help='Include --screen and the west garden and street.')
    args=p.parse_args()
    run(args.input,args.out,args.local,args.screen,args.garden)
