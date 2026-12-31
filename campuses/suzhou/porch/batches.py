"""Make the 59 stops, 53 shared daylight frames and 76 studio sheets resumable.

Use exclusive, short, self-contained renders. Accept a fragment only after
its receipt is closed. In particular never infer a camera order or a raw
RGB hash from existing JPEGs after an interruption. The joined outputs use
the normal gallery, plate, and arrival checks.
"""
import argparse
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(HERE),str(BASE/'atlas'),str(BASE/'film')]
from exchange8 import settings
from records import digest,require,read
from daylight import batches,gate
from revisit import lens
import frame
import details
import plates
from fixtures import catalog


def write(path,data):
    with path.open('x',encoding='utf-8') as f:
        json.dump(data,f,allow_nan=False,ensure_ascii=False,indent=1)
        f.write('\n')


def stamp(folder):
    table={}
    for path in sorted(folder.rglob('*')):
        require(not path.is_symlink(),path)
        if not path.is_dir():
            require(path.is_file() and path.stat().st_size>0,path)
            table[path.relative_to(folder).as_posix()]=digest(path)
    require(table,'empty installment')
    return table


def ready(folder,label,params,draw):
    # The child creates a fresh directory. Interrupted outputs have no
    # "checked" sibling and stay in place, even if a later job succeeds.
    for i in range(1,100):
        path=folder/f'{label}_{i:02}'
        done=path.with_suffix('.checked')
        if not path.exists():
            require(not done.exists() and not path.is_symlink(),path)
            draw(path)
            record=dict(input=params,files=stamp(path))
            receipt=path.with_suffix('.json')
            write(receipt,record)
            os.link(receipt,done)
        if done.exists():
            require(not path.is_symlink() and not done.is_symlink() and
                    read(done)==dict(input=params,files=stamp(path)),('partial changed',path))
            return path
    raise RuntimeError('too many attempts')


def link(src,dest):
    require(not src.is_symlink() and src.is_file() and not dest.is_symlink(),src)
    if dest.exists():
        require(dest.is_file() and digest(src)==digest(dest),('existing picture differs',dest))
    else:
        dest.parent.mkdir(parents=True,exist_ok=True)
        os.link(src,dest)


def camera_run(out,folders,scene,names,params,day):
    """Concatenate run records only when each camera string and pixel receipt agree."""
    w,h,spp,threads=[params[k] for k in ('width','height','spp','jobs')]
    ext='png' if day else 'jpg'
    fields=dict(width=w,height=h,spp=spp,motion=False,threads=threads,sun=1.,ambient=1.,
                exposure=1.,stills=ext,crf=None,source_sha256=params['scene'])
    keys=[]
    rgb={}
    layout=(folders[0]/'layout.txt').read_bytes()
    out.mkdir()
    with (out/'layout.txt').open('xb') as f:f.write(layout)
    with (out/'camera.txt').open('x') as cameras:
        for folder in folders:
            run=read(folder/'run.json')
            frames=run.pop('frames')
            hashes=run.pop('rgb24_sha256')
            lines=(folder/'camera.txt').read_text().splitlines()
            require(run==fields and frames and set(frames)==hashes.keys() and
                    (folder/'layout.txt').read_bytes()==layout,('capture settings',folder))
            for name,line in zip(frames,lines,strict=True):
                require(name not in rgb and name in names and
                        line==lens(scene['cameras'][name]),('camera',name))
                path=folder/(name+'.'+ext)
                with Image.open(path) as image:
                    require(image.size==(w,h) and image.mode=='RGB' and
                            image.format==('PNG' if day else 'JPEG'),name)
                    image.load()
                    if day:require(hashlib.sha256(image.tobytes()).hexdigest()==hashes[name],name)
                keys.append(name)
                rgb[name]=hashes[name]
                print(line,file=cameras)
                link(path,out/path.name)
    require(names==keys,'camera sequence')
    write(out/'run.json',dict(**fields,frames=names,rgb24_sha256=rgb))
    if day:
        write(out/'source.json',dict(renderer=params['renderer'],model=params['mesh'],
              scene=params['scene'],camera=digest(out/'camera.txt'),layout=digest(out/'layout.txt'),
              run=digest(out/'run.json'),frame=digest(BASE/'film/frame.py')))


def sheets(out,folders,scene,keys,params,detail):
    docs=[read(d/'index.json') for d in folders]
    header=dict(width=params['width'],spp=params['spp'])
    if detail:header.update(height=params['height'],source=params['scene'])
    else:header.update(studio=True)
    frames=[]
    items={}
    out.mkdir()
    for folder,doc in zip(folders,docs,strict=True):
        batch=doc.pop('items')
        if detail:
            names=[s for k in batch for s in catalog.DETAILS[k].split()]
            require(doc.pop('total_pairs')==len(names),folder)
            frames.extend(names)
        require(doc==header,('index settings',folder))
        for k,value in batch.items():
            require(k in keys and k not in items,('unknown or duplicate asset',k))
            items[k]=value
            if detail:
                expected={'pair.jpg':value['pair_sha256']}
                for shot in value['cameras'].values():
                    expected[Path(shot['local']).name]=shot['local_sha256']
                    require(digest(folder/shot['campus'])==shot['campus_sha256'],k)
            else:
                expected={'plate.jpg':value['plate_sha256']}
                for shot in value['views'].values():
                    require(min(shot['edge_px'])>0,k)
                    expected[shot['file']]=shot['sha256']
            require(set(expected)=={p.name for p in (folder/k).iterdir()},k)
            for name,sha in expected.items():
                require(Path(name).name==name and digest(folder/k/name)==sha,(k,name))
                link(folder/k/name,out/k/name)
    require(list(items)==keys,'item sequence')
    if detail:
        require(len(frames)==len(set(frames))==57,'detail coverage')
        camera_run(out/'campus',[p/'campus' for p in folders],scene,frames,params,False)
        header['total_pairs']=len(frames)
    write(out/'index.json',dict(**header,items=items))


def run(root,tool,bank,out,task,jobs,count):
    site=root/'site'
    source=read(root/'film/source.json')
    params=dict(scene=digest(site/'campus.json'),mesh=digest(site/'mesh.bin'),renderer=digest(tool))
    require(all(source[k]==v for k,v in params.items()),'wrong model or binary')
    modules=[Path(__file__),BASE/'film/frame.py',BASE/'film/preview.cpp',HERE/'fixtures.py',
             BASE/'exchange/plates.py',BASE/'exchange/details.py',BASE/'campus/catalog.py']
    day=task=='day'
    detail=task=='details'
    direct=task in ['stops','day']
    if day:modules.extend([BASE/'atlas/daylight.py',BASE/'atlas/gallery.py'])
    params.update(task=task,width=1280,height=720,spp=16 if day else 9,jobs=jobs,count=count,
                  scripts={str(k.relative_to(BASE)):digest(k) for k in modules})
    bank.mkdir(exist_ok=True)
    require(not bank.is_symlink() and not out.is_symlink(),'unsafe destination')
    with (nullcontext() if direct else settings(site,use_bpy=False)) as info:
        scene=read(site/'campus.json') if direct else info[0]
        if task=='stops':names=[f'At{i:02}' for i in range(1,60)]
        elif day:names=batches(scene)[(1280,720,16)]
        elif detail:names=list(catalog.DETAILS)
        else:names=list(catalog.bundles(scene,info[1]))
        require(names and len(set(names))==len(names) and (detail or len(names)==
                {'stops':59,'day':53,'studio':76}[task]),'inventory')
        schedule=bank/'schedule.json'
        if not schedule.exists():write(schedule,dict(**params,names=names))
        require(read(schedule)==dict(**params,names=names),'changed settings')
        folders=[]
        for start in range(0,len(names),count):
            keys=names[start:start+count]
            def capture(path):
                if direct:
                    frame.run(SimpleNamespace(tool=tool,model=site,out=path,cameras=keys,
                        width=1280,height=720,samples=params['spp'],threads=jobs,motion=False,
                        movie=False,preview_jpeg=not day,sun=1.,ambient=1.,exposure=1.))
                else:
                    (details if detail else plates).main(SimpleNamespace(tool=tool,model=site,
                        out=path,keys=keys,width=1280,samples=9,jobs=jobs))
            receipt=dict(start=start,keys=keys,schedule=digest(schedule))
            folder=ready(bank,f'part_{start:02}',receipt,capture)
            folders.append(folder)
            print('checked',task,start+len(keys),'/',len(names),folder.name,flush=True)
        require(source['scene']==digest(site/'campus.json') and source['mesh']==digest(site/'mesh.bin')
                and source['renderer']==digest(tool),'input changed')
        def merge(path):
            if direct:camera_run(path,folders,scene,names,params,day)
            else:sheets(path,folders,scene,names,params,detail)
        merged=ready(bank,'complete',dict(schedule=digest(schedule),
                     receipts=[digest(d.with_suffix('.checked')) for d in folders]),merge)
        # Reconcile an interrupted first take only after checking every common image.
        out.mkdir(exist_ok=True)
        target=stamp(merged)
        known=stamp(out) if any(out.iterdir()) else {}
        for key,sha in known.items():
            if not key.endswith('renderer.log'):
                require(target.get(key)==sha,('preserved output differs',key))
        marker='source.json' if day else 'run.json' if direct else 'index.json'
        for key in sorted(target,key=lambda k:k==marker):
            link(merged/key,out/key)
        print('matching previous files',len(known),'published',len(target),digest(out/marker))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['root','tool','bank','out']:ap.add_argument(key,type=Path)
    ap.add_argument('task',choices=['stops','studio','details','day'])
    ap.add_argument('--jobs','-j',type=int,choices=range(1,5),default=1)
    ap.add_argument('--count',type=int,choices=range(1,9),default=2)
    run(**vars(ap.parse_args()))
