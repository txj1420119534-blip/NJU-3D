"""Supplement the West Garden plate with a second set of closer 3D cameras."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np
from PIL import Image

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/a) for a in ('exchange','campus','film')]
from geometry import read_model
from check import apply
from catalog import framing,viewset
from plates import jpeg,render,plate,margins

KEY='west_garden'
VIEWS=['Asset_'+k for k in ('View','Plan','Front','Back','Left','Right')]


def need(ok,k):
    if not ok:raise ValueError(k)


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def framing_copy(asset,data,read):
    """Do not alter any triangles, anchor or pose. Fit only to the pond and paths."""
    table={p['key']:p for p in data['parts']}
    points=[]
    pad=None
    for piece in asset['pieces']:
        key=piece['key']
        proto=table[key]
        v,f,m,tr=read(proto)
        need(len(tr)==1 and piece['source_index']==0 and proto['tags']==[55],key)
        coords=apply(v,piece['pose'])
        if key==KEY+'_road':
            far=v[:,1]<-160
            subset=far[f].all(1)
            need(np.array_equal(far[f].any(1),subset) and far.sum()==8 and subset.sum()==6 and
                 all(data['materials'][i][0]=='walk' for i in m[subset]),'approach slab')
            dims=np.ptp(v[far].astype(float),axis=0)
            need(np.max(np.abs(dims-[10.941,3.837,.208]))<.00002,dims)
            pad=coords[far]
            coords=coords[~far]
        points.append(coords)
    need(pad is not None and asset['map_id']==55 and len(points)==5 and
         asset['triangles']==89014,'garden contents')
    a=np.min([v.min(0) for v in points],0)
    b=np.max([v.max(0) for v in points],0)
    need(b[1]-a[1]<44 and pad[:,1].max()<a[1]-65,'detached slab')
    # Check the footprint in the original world position against the access road.
    from garden_frame import APPROACH
    from tech_frame import CENTER
    from civic import xyz
    ref=np.asarray(xyz(CENTER,*APPROACH[0],0))
    p=table['link_forum_w']
    v,f,materials,tr=read(p)
    need(len(tr)==1,'west road')
    flat=apply(v,tr[0])
    vertex=flat[np.linalg.norm(flat[:,:2]-ref[:2],axis=1)<2.]
    need(len(vertex)>0 and np.any(np.abs(vertex[:,2]-.046)<.001),'adjoining west road')
    A=np.asarray([x for x in asset['pieces'] if x['key']==KEY+'_road'][0]['pose'])
    local=np.array([*APPROACH[0],0.])+A[:3]
    need(np.all(local[:2]>pad[:,:2].min(0)) and np.all(local[:2]<pad[:,:2].max(0)) and
         abs(float(pad[:,2].max())+asset['anchor'][2]-.050)<.00001,
         'approach intersection')
    perspective=framing(a,b,asset['forward'][:2],55,points)
    focus=dict(asset,title='西园    /    水榭、桥与岸路近景',
               bounds_m=[a.tolist(),b.tolist()],perspective=perspective)
    # The detached slab is far outside the overhead and side frames. In a
    # front/back parallel projection its strip is visible at the left or
    # right edge. Keep that whole strip with the viewing centre of the
    # original elevation and a slightly tighter field of view.
    focus['elevations']={}
    for name in ('Asset_Front','Asset_Back'):
        old=viewset(asset)[name]
        x0,x1=[p[0] for p in asset['bounds_m']]
        focus['elevations'][name]=dict(old,ortho=float((x1-x0)*1.075))
    detail=dict(subject_m=focus['bounds_m'],all_m=asset['bounds_m'],
                approach_m=[pad.min(0).tolist(),pad.max(0).tolist()],
                approach_anchor=ref.tolist(),adjacent_vertices=len(vertex),
                pad_top_m=.050,path_m=.046,triangles=asset['triangles'])
    return focus,detail


def shoot(root,out,ray):
    source=root/'site'
    data,read=read_model(source)
    catalogue=root/'blend/catalog.json'
    asset=json.loads(catalogue.read_text())['bundles'][KEY]
    focus,group=framing_copy(asset,data,read)
    out.mkdir()
    width=1536
    images=render(ray,data,read,focus,width,9,1)
    cameras=viewset(focus)
    before=viewset(asset)
    need(list(images)==VIEWS and set(cameras)==set(VIEWS),'angles')
    group.update(model=sha(source/'mesh.bin'),scene=sha(source/'campus.json'),
                 catalogue=sha(catalogue),renderer=sha(ray),id=asset['id'],views={},
                 width=width,height=width*9//16,spp=9)
    print('bounds',group['subject_m'],group['approach_anchor'],flush=True)
    for key,image in images.items():
        file=out/(key+'.jpg')
        edges=margins(image)
        large=cameras[key]
        ratio=before[key]['ortho']/large['ortho'] if 'ortho' in large else None
        jpeg(image,file,95)
        group['views'][key]=dict(camera=large,margin=edges,ratio=ratio,sha256=sha(file))
        print(key,edges,ratio,flush=True)
        need(min(edges)>=1 and (ratio is None or ratio>1.),key)
    page=out/'plate.jpg'
    jpeg(plate(focus,images,tile=720),page,94)
    group['plate_sha256']=sha(page)
    with (out/'index.json').open('x') as f:json.dump(group,f,indent=1,ensure_ascii=False,allow_nan=False)
    print('plate',group['plate_sha256'])


def inspect_frames(root,out):
    """Recompute every gate, including the position of the separate road slab."""
    catalogue=root/'blend/catalog.json'
    asset=json.loads(catalogue.read_text())['bundles'][KEY]
    source=root/'site'
    focus,bounds=framing_copy(asset,*read_model(source))
    meta=json.loads((out/'index.json').read_text())
    original=viewset(asset)
    revised=viewset(focus)
    film=json.loads((root/'film/source.json').read_text())
    need(meta['model']==sha(source/'mesh.bin')==film['mesh'] and
         meta['scene']==sha(source/'campus.json')==film['scene'] and
         meta['renderer']==film['renderer'] and meta['catalogue']==sha(catalogue) and
         meta['id']==asset['id'] and all(meta[k]==v for k,v in bounds.items()),'sources')
    need((meta['width'],meta['height'],meta['spp'])==(1536,864,9) and
         list(meta['views'])==VIEWS,'garden views')
    for key in [*VIEWS,'plate']:
        file=out/(key+'.jpg')
        sheet=key=='plate'
        row=None if sheet else meta['views'][key]
        expected=meta['plate_sha256'] if sheet else row['sha256']
        need(not file.is_symlink() and sha(file)==expected,file)
        with Image.open(file) as im:
            need(im.format=='JPEG' and im.mode=='RGB' and
                 im.size==((1522,1518) if sheet else (1536,864)),file)
            im.load()
            if sheet:continue
            # Silhouette edges can move a few pixels in lossy JPEG.
            edges=margins(im)
            need(min(edges)>=32 and max(abs(u-v) for u,v in
                 zip(edges,row['margin'],strict=True))<=5,('edge',file))
        cam=revised[key]
        scale=original[key]['ortho']/cam['ortho'] if 'ortho' in cam else None
        need(row['camera']==cam and row['ratio']==scale and
             (scale is None or scale>1.),('pose',key))
    return meta


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ['root','out']:ap.add_argument(k,type=Path)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--shoot',type=Path)
    mode.add_argument('--inspect',action='store_true')
    a=ap.parse_args()
    if a.shoot:shoot(a.root,a.out,a.shoot)
    print('checked',inspect_frames(a.root,a.out)['plate_sha256'])
