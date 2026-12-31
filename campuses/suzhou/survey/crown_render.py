"""Render a southern cut-out for fitting or recompose the complete N8 render.

No source image is read. Crops are off-centre, true 3D cameras. The render
rays and full-gate locations of controls are checked independently.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stair_native as native
from geometry import NAMES,read_model
from crown import renew,KEYS
from stair_replay import identity,digest,write,render,cameras,shot
from stair_frame import MODEL,SCENE,require
from crown_fit import CHECKS

LIT=(.32,1.62,1.18)
# All offsets & dimensions in pixels in the indicated camera gate.
WINDOWS={
    'A15':(510,44,268,573),
    'A13':(540,286,220,216),
    'V127':(860,245,308,380),
    'F6900':(568,0,392,378),
    'F7000':(586,0,374,420),
    'F7100':(548,0,412,405),
    'F7200':(442,0,518,399)}


def gates():
    views=cameras()
    widths={k:(960,540) for k in views}
    for (k,size,c),_ in CHECKS:
        x,y,z,a,e,f,u,v,r=c
        src=shot((x,y,z,a,e,f*960/size[0],0.))
        src.update(roll=r,offset=[u/size[0]-.5,(v-size[1]/2)/size[0]])
        views[k]=src
        widths[k]=size
    require(views['A15']==cameras(True)['Angle15'],'A15 gate')
    return views,widths


def crop(cam,size,box):
    w,h=size
    x,y,width,height=box
    require(x>=0 and y>=0 and x+width<=w and y+height<=h,'outside image')
    ox,oy=cam.get('offset',[0.,0.])
    offset=[(w*(.5+ox)-x-width/2)/width,(h/2+w*oy-y-height/2)/width]
    new=dict(cam,offset=offset,lens=cam['lens']*w/width)
    for i,j in [(0.,0.),(width/2,height/2),(width,height)]:
        ray=np.array([i+x-w*(.5+ox),j+y-h/2-w*oy])/(w*cam['lens'])
        other=np.array([i-width*(.5+offset[0]),j-height/2-width*offset[1]])/(width*new['lens'])
        require(np.max(abs(ray-other))<1.e-12,'crop ray mismatch')
    return new


def streams(groups,edition,full,site,extra):
    if full:
        info,parts=read_model(site)
        for p in info['parts']:
            label=p['key']
            if label in extra:
                yield extra[label]
            elif edition!='before' and label in groups[native.ADD]:
                yield groups[native.ADD][label]
            else:
                yield p,parts(p)
        if edition!='before':
            yield extra['south_cheek'] if extra else groups[native.ADD]['south_cheek']
        return
    # Include only the context in the editable foreground. Coalesce the
    # placements of each plant prototype, preserving order and indices.
    current=groups[native.COMMON]|groups[native.DROP if edition=='before' else native.ADD]|extra
    plants={}
    for k,(p,a) in current.items():
        if '@' not in k:
            yield p,a
            continue
        plants.setdefault(p['key'],[]).append((p,a))
    for k,pieces in plants.items():
        p,a=pieces[0]
        where=np.vstack([blocks[3] for _,blocks in pieces])
        yield dict(p,instances=len(where),placement_indices=[row[0]['source_index'] for row in pieces]),(*a[:3],where)


def prepare(data,folder,edition,full,site,tint):
    mats,_,groups=data
    require([x[0] for x in mats]==NAMES,'material order')
    require(edition in ('before','wall','fold'),'edition')
    if edition=='fold':
        extra,design=renew(groups[native.COMMON]|groups[native.ADD],tint=tint)
        require(set(extra)==KEYS,'changes')
    else:
        extra,design={},{}
    folder.mkdir()
    out=[]
    check=sha256()
    with (folder/'mesh.bin').open('xb') as f:
        for p,blocks in streams(groups,edition,full,site,extra):
            v,faces,mi,poses=blocks
            require(p['vertices']==len(v) and p['faces']==len(faces)==len(mi)
                    and p['instances']==len(poses) and faces.max()<len(v) and mi.max()<len(mats),
                    'packing '+p['key'])
            rec=dict(p,offset=f.tell())
            out.append(rec)
            for block in blocks:
                f.write(block.tobytes())
                check.update(block.tobytes())
    keys=[p['key'] for p in out]
    require(len(keys)==len(set(keys)),'duplicate prototype')
    record=dict(mesh=check.hexdigest(),parts=len(out),placed=sum(p['instances'] for p in out),
                polys=sum(p['faces'] for p in out),design=design)
    if full:
        require(len(out)==1132+int(edition!='before'),'edition size')
        if edition!='fold':
            require(record['mesh']==(MODEL if edition=='before' else native.TRIAL),'original drift')
    views,sizes=gates()
    write(folder/'campus.json',dict(parts=out,materials=mats,cameras=views))
    require(digest(folder/'mesh.bin')==record['mesh'],'mesh stream')
    return record


def trial(a):
    require(a.zoom in (1,2,3) and 0<a.spp<=36,'render scale')
    identity(a.site)
    data=native.read(a.site,a.stage)
    views,sizes=gates()
    keys=a.views or list(WINDOWS)
    if a.clipped:
        views={k:crop(views[k],sizes[k],WINDOWS[k]) for k in keys}
        sizes={k:tuple(u*a.zoom for u in WINDOWS[k][2:]) for k in keys}
    else:
        views={k:views[k] for k in keys}
        sizes={k:sizes[k] for k in keys}
    gateset={}
    for key in keys:
        gateset.setdefault(sizes[key],[]).append(key)
    a.out.mkdir()
    out=dict(model=MODEL,scene=SCENE,trial=native.TRIAL,whole=a.whole,clipped=a.clipped,
             cameras=views,sizes=sizes,regions={k:WINDOWS[k] for k in keys} if a.clipped else {},
             inputs={f.name:digest(f) for f in [Path(__file__),HERE/'crown.py',HERE/'crown_fit.py',
                     HERE/'stair_native.py',HERE/'return_glass.py',a.tool]},spp=a.spp,sun=LIT,editions={})
    for edition in a.editions:
        require(edition in ('before','wall','fold'),'group')
        dest=a.out/edition
        dest.mkdir()
        with TemporaryDirectory(dir=a.out,prefix='local-') as work:
            folder=Path(work)/'model'
            doc=prepare(data,folder,edition,a.whole,a.site,a.tint)
            info=json.loads((folder/'campus.json').read_bytes())
            info['cameras']=views
            cropped=folder.parent/'gates'
            cropped.mkdir()
            (cropped/'mesh.bin').symlink_to((folder/'mesh.bin').resolve())
            write(cropped/'campus.json',info)
            doc.update(site=digest(cropped/'campus.json'),checks={})
            write(dest/'source.json',doc)
            print(edition,doc['parts'],doc['placed'],doc['mesh'],flush=True)
            for (w,h),selected in gateset.items():
                bank=dest/selected[0]
                render(cropped,a.tool,bank,selected,w,h,a.spp,LIT)
                run=json.loads((bank/'run.json').read_bytes())
                require(run['source_sha256']==doc['site'] and run['frames']==selected,'camera set')
                doc['checks'][bank.name]={p.name:digest(p) for p in sorted(bank.iterdir())
                                         if p.suffix in ('.jpg','.txt','.json')}
                print(edition,selected,w,h,flush=True)
            out['editions'][edition]=doc
            write(dest/'done.json',doc)
    identity(a.site)
    write(a.out/'manifest.json',out)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for k in ('site','stage','tool','out'):
        p.add_argument(k,type=Path)
    p.add_argument('--whole',action='store_true')
    p.add_argument('--clipped',action='store_true')
    p.add_argument('--editions',nargs='+',default=['before','fold'])
    p.add_argument('--views',nargs='+')
    p.add_argument('--tint',default='sky')
    p.add_argument('--spp',type=int,default=3)
    p.add_argument('--zoom',type=int,default=1)
    trial(p.parse_args())
