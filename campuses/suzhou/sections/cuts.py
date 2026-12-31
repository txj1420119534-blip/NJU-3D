"""Cut the actual frozen SJ01 triangles and keep their complete address.

The files contain no images or survey reproductions. Each segment is a
model-space measurement, in metres. No rounding/snap for the CAD source.
"""
import argparse
from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from schedule import EDITIONS,DIRECTIONS,planes,to_local,to_world,project,aligned,building,valid


def sha(p):
    with p.open('rb') as src:return file_digest(src,'sha256').hexdigest()


def check(ok,why):
    if not ok:raise ValueError(why)


def put(path,obj):
    with path.open('x',encoding='utf8') as fp:
        json.dump(obj,fp,ensure_ascii=False,indent=1,allow_nan=False)
        fp.write('\n')


def slice_triangles(xyz,tri,axis,t):
    """At a vertex, include the incoming edge from below the cut.

    Coplanar surfaces and zero-length contacts have no independent line.
    A shared horizontal edge can be returned by both incident triangles.
    Keep both, so each original SJ01 face can be found by its own address.
    """
    i=DIRECTIONS[axis][0]
    a=xyz[:,i]
    if t<=a.min() or t>a.max():return None,None
    below=(a<t)[tri]
    hit=np.where((below[:,0]!=below[:,1]) | (below[:,1]!=below[:,2]))[0]
    if not len(hit):return None,None
    edges=below[hit]!=np.roll(below[hit],-1,axis=1)
    f=tri[hit]
    p,q=xyz[f[edges]],xyz[np.roll(f,-1,axis=1)[edges]]
    alpha=((t-p[:,i])/(q[:,i]-p[:,i]))[:,None]
    cuts=(p+alpha*(q-p)).reshape(-1,2,3)
    uv=project(cuts,axis)
    good=np.sum((uv[:,1]-uv[:,0])**2,axis=1)>1.e-18
    if not good.any():return None,None
    return uv[good],hit[good]


def triangles(faces):
    mask=faces[:,2]!=faces[:,3]
    tri=np.concatenate((faces[:,:3],faces[mask][:,[0,2,3]]))
    orig=np.r_[np.arange(len(faces)),np.flatnonzero(mask)]
    side=np.r_[np.zeros(len(faces),np.uint32),np.ones(mask.sum(),np.uint32)]
    return tri,orig,side


def on_edge(points,world,which):
    """Distance to the nearest finite ORIGINAL triangle edge, in 3D.

    Independent of the cutting plane, station, local pose and projection.
    The edge endpoints are fetched again from the source assembly.
    """
    p=points[:,:,None,:]
    a=world[which][:,None]
    v=np.roll(a,-1,axis=2)-a
    u=p-a
    t=(u*v).sum(3)/np.maximum((v*v).sum(3),1.e-24)
    err=u-v*t.clip(0,1)[...,None]
    return float(np.sqrt((err*err).sum(3).min(2).max()))


def layers(key,materials):
    classes=['solid','detail','glass','plants','access','water','lift','links','car']
    if key.startswith('lift_'):return ['lift']*len(materials)
    if key.startswith(('garage_vehicle','canteen_17_guest')):return ['car']*len(materials)
    if (key in ('nanyong_bridges','ridge_links','ridge_high','ridge_pair','library_bridges')
        or key.startswith('canteen_17_bridge')):return ['links']*len(materials)
    if key.startswith(('stair_','atrium_stair','atrium_turn','garage_ramps','library_stairs',
            'garden_access','ridge_stand','stand_tiles','well_landing','canteen_17_steps')):
        return ['access']*len(materials)
    detail=any(w in key for w in ('book','seat','study','letter','desk','tables','light',
                           'fittings','station','table','booth','chair','stack','round','furniture'))
    result=[]
    for name,_,_,texture in materials:
        if name in ('water','lake','pond','lagoon'):layer='water'
        elif texture in ('glass','clear','coated','screen') or name in ('vision','graphite','jade','veilglass','silver_frit','screen','clerestory'):layer='glass'
        elif name in ('leaf','linden','fir','box','gan','flax','green','maple','ginkgo','reed',
                      'bark','grass','grass_dark','fern','lawn','spring','reedbed','flower',
                      'turf','moss','bloom','lime','roof_plant','green_sward'):layer='plants'
        else:layer='detail' if detail else 'solid'
        check(layer in classes,layer)
        result.append(layer)
    return result


def cut(src,assets,out,entrance=False):
    from geometry import read_model
    data,get=read_model(src)
    catalog=json.loads(assets.read_text(encoding='utf8'))['bundles']
    parts={p['key']:(i,p) for i,p in enumerate(data['parts'])}
    materials=data['materials']
    out.mkdir(parents=True)
    fields=('key','label','asset_id','lod','instances','faces')
    version='SZ01-cuts/2' if entrance else 'SZ01-cuts/1'
    book=dict(version=version,mesh=sha(src/'mesh.bin'),scene=sha(src/'campus.json'),
              catalog=sha(assets),unit='m',assets={},slices=[],materials=materials,
              parts={})
    for key in EDITIONS[version]:
        asset=catalog[key]
        anchor=asset['anchor']
        panel={k:asset[k] for k in ('id','anchor','bounds_m','title','map_id','triangles')}
        panel['lifts']=[]
        book['assets'][key]=panel
        specs=list(planes(key,data['meta']))
        chunks=defaultdict(list)
        prep={}
        error=0.
        count=0
        seen=set()
        for item in asset['pieces']:
            token=item['key']
            ix=item['source_index']
            check((token,ix) not in seen,(token,ix))
            seen.add((token,ix))
            j,part=parts[token]
            if token not in prep:
                v,f,m,t=get(part)
                tri,orig,side=triangles(f)
                prep[token]=(v.astype(np.float64),tri,orig,side,m,t)
                book['parts'][j]={k:part[k] for k in fields}
            v,tri,orig,side,mat,instances=prep[token]
            pose=instances[ix].astype(float)
            local=to_world(v*item['pose'][4],item['pose'][:4])
            orig_xyz=to_world(v*pose[4],pose[:4])
            residual=np.max(np.abs(to_world(local,anchor)-orig_xyz))
            check(residual<1.e-8,(token,ix,residual))
            count+=len(tri)
            for spec in specs:
                axis,value=spec['axis'],spec['value']
                uv,hit=slice_triangles(aligned(local,spec),tri,axis,value)
                if uv is None:continue
                world=to_world(building(uv,spec),anchor)
                error=max(error,on_edge(world,orig_xyz,tri[hit]))
                face=orig[hit]
                ref=np.empty((len(hit),5),dtype='<u4')
                ref[:,0:2]=[j,ix]
                ref[:,2]=face
                ref[:,3]=side[hit]
                ref[:,4]=mat[face]
                chunks[spec['code']].append((uv,ref))
        check(count==asset['triangles'] and error<1.e-7,(key,count,error))
        panel['edge_error_m']=error
        panel['placed']=len(seen)
        for lift in data['meta']['lifts']:
            if lift['car'] in prep:
                p=to_local([*lift['xy'],0],anchor)
                panel['lifts'].append(dict(key=lift['key'],title=lift['label'],xy=p[:2].tolist(),
                                           levels=lift['levels'],labels=lift['labels']))
        if key=='nanyong':
            panel['courts']=[dict(key=p['name'],xy=p['local_xy']) for p in data['meta']['courts']]
            panel['levels']=data['meta']['nanyong_floor_m']
        print(key,count,'triangles',len(seen),'instances','max edge error',error,flush=True)
        for spec in specs:
            name=spec['code']
            uv,ref=(np.vstack(col) for col in zip(*chunks[name],strict=True))
            check(len(uv)==len(ref)>0 and np.isfinite(uv).all(),name)
            required={
                'A1':('ridge_deck','ridge_links','report_seats','av_room','ridge_stand'),
                'A2':('atrium_stair','ridge_deck'),
                'B1':('ridge_links','ridge_deck'),
                'B2':('ridge_links','ridge_deck'),
                'B4':('lift_well_shaft','nanyong_bridges'),
                'B5':('lift_report_shaft','garage_drive'),
                'B6':('lift_west_shaft','av_room'),
                'D1':('lift_report_shaft','report_seats'),
                'D2':('lift_well_shaft','atrium_stair'),
                'E1':('lift_library_shaft','lift_stacks_shaft'),
                'E2':('lift_library_shaft','library_levels'),
                'F1':('canteen_17_deck','canteen_17_north','canteen_17_south',
                      'canteen_17_north_roof','canteen_17_south_roof','canteen_17_bridge_roof'),
                'F2':('lift_seventeen_shaft','canteen_17_steps'),
                'G1':('tianshu_return','tianshu'),
                'G2':('gate_garden','tianshu'),
                'G3':('gate_garden','east_forecourt','tianshu'),
                'G4':('tianshu_return','tianshu'),
                'H1':('wenzheng_study','wenzheng'),
                'H2':('wenzheng_study','wenzheng'),
                'H3':('wenzheng_study','wenzheng'),
                'H4':('wenzheng_study','wenzheng'),
            }
            origins={book['parts'][j]['key'] for j in np.unique(ref[:,0])}
            missing=set(required.get(name,()))-origins
            check(not missing,('plane missed its subject',name,missing))
            path=out/(name+'.npz')
            np.savez_compressed(path,segments=uv,addresses=ref)
            length=np.linalg.norm(uv[:,1]-uv[:,0],axis=1)
            spec.update(sha256=sha(path),segments=len(ref),length_m=float(length.sum()),
                        bounds=[uv.min(axis=(0,1)).tolist(),uv.max(axis=(0,1)).tolist()])
            print(name,len(uv),round(length.sum(),2),'m',flush=True)
            book['slices'].append(spec)
    check(valid(book),'cut schedule')
    put(out/'index.json',book)


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('site',type=Path)
    arg.add_argument('catalog',type=Path)
    arg.add_argument('out',type=Path)
    arg.add_argument('--entrance',action='store_true',help='Include Tianshu and Wenzheng')
    args=arg.parse_args()
    cut(args.site,args.catalog,args.out,args.entrance)
