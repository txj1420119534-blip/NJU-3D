"""Revisit the previous whole campus with the N8 camera settings.

Do not re-use similarly named previews or estimate a 2-D alignment. Every
picture looks through the exact N8 gate into one complete assembly. No
foreground object is hidden. Old pixels never use the N8 surface lookup.
"""
from collections import defaultdict
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image,ImageStat

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'film')]
from records import BASE,digest,read,require
from daylight import groups,ENTRY,gate,batches
from frame import prepare
from gallery import save
from pick import SAMPLE


EARLIER=dict(mesh='37c0e9ee3c25122fabf761545efb10bc9766256ace99202a8217973ad245c96b',
             scene='2f40a9fe866da3baced332353870b8e82b4be4502dd668d297802b8205892c5f')


def record(path,doc):
    with path.open('x',encoding='utf-8') as file:
        json.dump(doc,file,ensure_ascii=False,indent=1,allow_nan=False)


def setup(old,new):
    stamps=[]
    for root in (old,new):
        current=dict(mesh=digest(root/'site/mesh.bin'),scene=digest(root/'site/campus.json'))
        source=read(root/'film/source.json')
        require(all(source[k]==v for k,v in current.items()),'unrelated film and site')
        stamps.append(dict(**current,renderer=source['renderer']))
    require(stamps[0]==dict(**EARLIER,renderer=stamps[1]['renderer']),'unrelated parent')
    data=read(new/'site/campus.json')
    batches(data)
    specs={}
    for name,b in groups().items():
        if name not in ENTRY:continue
        for k in b.names():
            cam=data['cameras'][k]
            require(not cam.get('ortho') and k not in specs,k)
            specs[k]=dict(width=b.width,height=b.height,samples=b.samples,pose=cam)
    require(len(specs)==19,'gate count')
    return specs,dict(previous=stamps[0],current=stamps[1])


def preflight(old,new,out,picker):
    # Unlike a centered frustum probe, pick.cpp accepts a full 12-column
    # calibration including roll, gate dimensions and principal point.
    specs,identity=setup(old,new)
    out.mkdir()
    site=old/'site'
    data=read(site/'campus.json')
    prepare(site,out/'layout.txt',data)
    table=['sky']
    for p in data['parts']:table.extend([p['key']]*p['instances'])
    require(len(table)==data['summary']['instances']+1,'instance count')
    with (out/'projections.txt').open('x') as file:
        for spec in specs.values():
            c=spec['pose']
            params=[spec['width'],spec['height'],*c['eye'],*c['target'],c['lens'],
                    *c.get('offset',(0.,0.)),c.get('roll',0.)]
            require(len(params)==12,'camera fields')
            print(*params,file=file)
    with (out/'projections.txt').open('rb') as file,(out/'rays.log').open('xb') as log:
        with subprocess.Popen([picker,site/'mesh.bin',out/'layout.txt','1'],
                              stdin=file,stdout=subprocess.PIPE,stderr=log) as proc:
            for k,spec in specs.items():
                w,h=spec['width'],spec['height']
                block=proc.stdout.read(w*h*SAMPLE.itemsize)
                require(len(block)==w*h*SAMPLE.itemsize,('short read',k))
                rays=np.frombuffer(block,dtype=SAMPLE).reshape(h,w)
                part=rays['id']
                z=rays['z']
                require(int(part.max())<len(table) and np.isfinite(z).all() and
                        np.all((part==0)==(z==0)) and (z>=0).all(),('bad projection',k))
                core=np.bincount(part[h//3:h*2//3,w//3:w*2//3].ravel())
                most=core.argsort()[::-1][:3]
                placed=part!=0
                detail=dict(pixels=w*h,covered=int(placed.sum()),nearest_m=float(z[placed].min()),
                            centre_parts=[dict(key=table[i],placement=int(i),hits=int(core[i]))
                                          for i in most if core[i]],
                            centre_m=float(z[h//2,w//2]),close=int(np.count_nonzero(placed&(z<.6))),
                            rays_sha256=hashlib.sha256(block).hexdigest())
                spec['earlier']=detail
                print(k,round(detail['nearest_m'],3),round(detail['centre_m'],3),detail['close'],
                      detail['centre_parts'][0]['key'],flush=True)
            require(not proc.stdout.read(1) and proc.wait()==0,'projection count')
    record(out/'survey.json',dict(**identity,views=specs,picker=digest(picker),
           implementation=digest(HERE/'pick.cpp'),layout=digest(out/'layout.txt'),
           angles=digest(out/'projections.txt')))


def lens(c):
    # Same order as frame.run. A zero principal point is required for
    # a nonzero roll even if the shift key is missing in the camera.
    fields=[*c['eye'],*c['target'],c['lens'],c.get('ortho',0)]
    if c.get('roll') or 'offset' in c:fields.extend(c.get('offset',(0.,0.)))
    if c.get('roll'):fields.append(c['roll'])
    require(len(fields) in (8,10,11) and fields[7]==0 and np.isfinite(fields).all(),c)
    return ' '.join(map(str,fields))


def by_gate(specs):
    runs=defaultdict(list)
    for key,s in specs.items():
        runs[(s['width'],s['height'],s['samples'])].append(key)
    return runs


def verify_plan(old,new,folder):
    specs,identity=setup(old,new)
    doc=read(folder/'survey.json')
    require(all(doc[k]==v for k,v in identity.items()) and list(doc['views'])==list(specs)
            and doc['implementation']==digest(HERE/'pick.cpp') and
            doc['layout']==digest(folder/'layout.txt') and
            doc['angles']==digest(folder/'projections.txt'),'different preflight')
    for k,s in specs.items():
        copy=doc['views'][k].copy()
        rays=copy.pop('earlier')
        require(copy==s and rays['pixels']==s['width']*s['height'] and
                0<=rays['close']<rays['covered']<=rays['pixels'] and
                0<rays['nearest_m']<=rays['centre_m'] and rays['centre_parts'],k)
    return specs,identity


def shoot(old,new,folder,out,tool,threads,only):
    specs,identity=verify_plan(old,new,folder)
    original=identity['previous']
    require(digest(tool)==original['renderer'],'different renderer')
    runs=by_gate(specs)
    if only:
        require(len(set(only))==len(only) and set(only)<={gate(d) for d in runs},'unknown gate')
    out.mkdir(exist_ok=bool(only))
    for dims,keys in runs.items():
        name=gate(dims)
        if only and name not in only:continue
        dest=out/name
        dest.mkdir()
        print(name,*keys,flush=True)
        w,h,spp=dims
        with (dest/'camera.txt').open('x') as inputs:
            for key in keys:print(lens(specs[key]['pose']),file=inputs)
        cmd=[tool,old/'site/mesh.bin',folder/'layout.txt',dest/'camera.txt',
             str(w),str(h),str(spp),str(threads),'1','1','1']
        hashes={}
        with (dest/'renderer.log').open('xb') as log:
            with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log) as process:
                try:
                    for key in keys:
                        buf=process.stdout.read(w*h*3)
                        require(len(buf)==w*h*3,('short frame',key))
                        hashes[key]=hashlib.sha256(buf).hexdigest()
                        image=Image.frombytes('RGB',(w,h),buf)
                        with (dest/(key+'.png')).open('xb') as f:
                            image.save(f,format='PNG',compress_level=3)
                        print(key,w,h,spp,flush=True)
                    require(not process.stdout.read(1) and process.wait()==0,'frame count')
                finally:
                    if process.poll() is None:process.kill()
        require(digest(tool)==original['renderer'],'renderer changed')
        record(dest/'run.json',dict(**identity,angles=digest(dest/'camera.txt'),
               survey=digest(folder/'survey.json'),width=w,height=h,samples=spp,
               frames=keys,rgb24_sha256=hashes,threads=threads,sun=1.,ambient=1.,
               exposure=1.,motion=False,renderer_source=digest(BASE/'film/preview.cpp')))
    verify_plan(old,new,folder)


def raw(path,size,expected):
    require(path.is_file() and not path.is_symlink(),path)
    with Image.open(path) as im:
        require(im.size==size and im.mode=='RGB' and im.format=='PNG' and
                hashlib.sha256(im.tobytes()).hexdigest()==expected,('unexpected RGB',path))
        light=ImageStat.Stat(im.convert('L'))
        require(4<light.mean[0]<251 and light.stddev[0]>4,('luminance',path))
        return im.copy()


def difference(a,b):
    # One thresholded RGB statistic for finding visual changes. It does
    # not estimate registration quality, geometric error or realism.
    require(a.size==b.size and a.mode==b.mode=='RGB','unequal images')
    d=np.abs(np.asarray(a,dtype=np.int16)-np.asarray(b,dtype=np.int16))
    return dict(max_channel=int(d.max()),mean_abs=round(float(d.mean()),5),
                over16=int((d.max(axis=2)>16).sum()),pixels=a.width*a.height)


def same_gate(spec,line):
    require([float(x) for x in line.split()]==[float(x) for x in lens(spec['pose']).split()],
            'lens, shift, roll or position changed')


def verify_batch(doc,identity,specs,keys,folder,run,renderer_source):
    dims={k:specs[keys[0]][k] for k in ('width','height','samples')}
    require(run['threads'] in range(1,5) and run['rgb24_sha256'].keys()==set(keys),'earlier frames')
    expected=dict(**identity,angles=digest(folder/'camera.txt'),survey=doc,
                  **dims,frames=keys,rgb24_sha256=run['rgb24_sha256'],threads=run['threads'],
                  sun=1.,ambient=1.,exposure=1.,motion=False,renderer_source=renderer_source)
    require(run==expected,'earlier settings')
    for key,line in zip(keys,(folder/'camera.txt').read_text().splitlines(),strict=True):
        same_gate(specs[key],line)


def check_current(key,spec,current,where,entry):
    run=read(where/'run.json')
    size=(spec['width'],spec['height'])
    capture=entry['capture']
    marker=where/('run.json' if capture['gate']=='back' else 'source.json')
    require(entry['pose']==spec['pose'] and entry['lighting']=='daylight' and
            (capture['width'],capture['height'])==(run['width'],run['height'])==size and
            capture['samples']==run['spp']==spec['samples'] and
            [run[k] for k in ('sun','ambient','exposure')]==[1.,1.,1.] and
            run['stills']=='png' and run['motion'] is False and
            run['source_sha256']==current['scene'] and capture['source']==digest(marker) and
            run['rgb24_sha256'][key]==capture['rgb24_sha256'],('new settings',key))
    if capture['gate']=='back':
        require(run['inputs']['camera.txt']==digest(where/'camera.txt') and
                run['inputs']['layout.txt']==digest(where/'layout.txt') and
                run['mesh']==current['mesh'] and run['renderer']==current['renderer'],key)
    else:
        src=read(marker)
        require(src['camera']==digest(where/'camera.txt') and src['layout']==digest(where/'layout.txt')
                and src['model']==current['mesh'] and src['renderer']==current['renderer']
                and src['run']==digest(where/'run.json'),key)
    lines=(where/'camera.txt').read_text().splitlines()
    require(len(lines)==len(run['frames']) and run['frames'].count(key)==1,('projection list',key))
    same_gate(spec,lines[run['frames'].index(key)])
    path=where/(key+'.png')
    require(digest(path)==entry['png_sha256'],('new PNG',key))
    return raw(path,size,capture['rgb24_sha256'])


def assemble(old,new,folder,captures,current,out):
    specs,identity=verify_plan(old,new,folder)
    survey=read(folder/'survey.json')
    fingerprint=digest(folder/'survey.json')
    render=digest(BASE/'film/preview.cpp')
    src=new/'gallery/index.json'
    gallery=read(src)
    require(len(gallery['items'])==75 and not gallery['preview'] and
            gallery['render_source']==render and gallery['frame_source']==digest(BASE/'film/frame.py')
            and (gallery['model'],gallery['scene'],gallery['renderer'])==
            tuple(identity['current'][k] for k in ('mesh','scene','renderer')),'different gallery')
    atlas={row['camera']:row for row in gallery['items']}
    require(len(atlas)==75 and specs.keys()<=atlas.keys(),'missing comparisons')
    out.mkdir()
    pairs={}
    for dims,keys in by_gate(specs).items():
        where=captures/gate(dims)
        receipt=where/'run.json'
        run=read(receipt)
        verify_batch(fingerprint,identity,specs,keys,where,run,render)
        for key in keys:
            entry=atlas[key]
            g=entry['capture']['gate']
            require(g in (gate(dims),'back') and entry['file']==key+'.jpg' and
                    digest(new/'gallery'/entry['file'])==entry['sha256'],key)
            dest=new/'sections/back' if g=='back' else current/g
            after=check_current(key,specs[key],identity['current'],dest,entry)
            path=where/(key+'.png')
            before=raw(path,dims[:2],run['rgb24_sha256'][key])
            delta=difference(before,after)
            prior=survey['views'][key]['earlier']
            file=key+'.jpg'
            pairs[key]=dict(**specs[key],file=file,sha256=save(before,out/file,96),
                            png_sha256=digest(path),rgb24_sha256=run['rgb24_sha256'][key],
                            run=digest(receipt),earlier=prior,change=delta,after=entry['sha256'],
                            current_rgb24=entry['capture']['rgb24_sha256'])
            print(key,'pixels changed over 16',delta['over16'],'mean',delta['mean_abs'])
    require(pairs.keys()==specs.keys() and digest(folder/'survey.json')==fingerprint,'pair count')
    with (out/'sightlines.json').open('xb') as dst:
        dst.write((folder/'survey.json').read_bytes())
    require(digest(out/'sightlines.json')==fingerprint,'different old rays')
    record(out/'index.json',dict(**identity,gallery=digest(src),preflight=fingerprint,
           threshold=16,engine=render,items=pairs))
    print(len(pairs),'pairs',digest(out/'index.json'))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('old',type=Path,help='Previous SJ01 whole campus')
    ap.add_argument('new',type=Path,help='N8 whole campus')
    ap.add_argument('plan',type=Path)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe',type=Path,metavar='PICKER')
    mode.add_argument('--shoot',type=Path,metavar='RENDERER')
    mode.add_argument('--assemble',type=Path,metavar='CURRENT_RAW')
    ap.add_argument('--captures',type=Path,help='Previous SJ01 renders at N8 gates')
    ap.add_argument('--out',type=Path,help='Earlier images and comparison report')
    ap.add_argument('-j',type=int,choices=range(1,5),default=1)
    ap.add_argument('--only',nargs='+')
    args=ap.parse_args()
    if args.only and not args.shoot:ap.error('--only needs --shoot')
    if args.probe:
        if args.out or args.captures:ap.error('probe uses a new plan folder')
        preflight(args.old,args.new,args.plan,args.probe)
    elif args.shoot:
        if args.out or not args.captures:ap.error('shoot needs --captures')
        shoot(args.old,args.new,args.plan,args.captures,args.shoot,args.j,args.only)
    else:
        if not args.captures or not args.out:ap.error('assembly needs --captures and --out')
        assemble(args.old,args.new,args.plan,args.captures,args.assemble,args.out)
