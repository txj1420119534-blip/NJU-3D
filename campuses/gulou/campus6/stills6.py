"""Expose the Gulou VI print negatives from the verified 3D scene.

Use --proof before starting a long set. An exposure that has a film frame
number must be identical to the corresponding row of that camera table.
Other cameras are independent, including the portrait countershot. No
enlargement or image-space motion is used when producing large prints.
"""
from pathlib import Path
import argparse,csv,json,os,math,sys,time,hashlib
import subprocess as sp
from collections import defaultdict
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from travelling6 import digest

SHEET=HERE/'stills6.csv'
SHOW={'balcony','stalls'}


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def sheet(take):
    cameras=take/'camera.txt'
    table=cameras.read_text().splitlines()
    edit=read(take/'edit.json')
    if edit['hash']!=digest(cameras) or len(table)!=edit['frames']:raise ValueError('Timeline')
    names=[]
    with SHEET.open(encoding='utf8') as fd:rows=list(csv.DictReader(fd))
    for i,t in enumerate(rows,1):
        key=t['name']
        if key in names or not key.isalpha() or not key.isascii():raise ValueError(key)
        names.append(key)
        t['index']=i
        t['passes']=int(t['passes'])
        if t['passes']<1 or t['gate'] not in ('wide','flat'):raise ValueError(key)
        if t['frame']:
            frame=t['frame']=int(t['frame'])
            if not 0<=frame<len(table) or t['pose']!=table[frame]:raise ValueError(('Retimed',key))
        else:t['frame']=None
        p=[float(x) for x in t['pose'].split()]
        if len(p)!=16 or not all(map(math.isfinite,p)) or min(p[5:8])<=0:raise ValueError(key)
        t['filename']=f'{i:02d}-{key}'
    return rows


def common(o):
    inputs=dict(scene=o.stage/'survey.geo',maps=o.maps,field=o.field,irradiance=o.stage/'front.light',
                detail=o.stage/'film.bin',cameras=o.take/'camera.txt',plates=SHEET)
    stamp={k:digest(v) for k,v in inputs.items()}
    check=read(o.take/'sweep.json')
    if (check['poses_sha256']!=stamp['cameras'] or check['geometry_sha256']!=stamp['scene']
            or check['failures']):raise ValueError('Unverified camera sheet or incompatible stage')
    return inputs,stamp


def carry(o,mode,stamp,env):
    for tag in ['NJU_LEAVES','NJU_RIDER','NJU_PROJECTION']:env.pop(tag,None)
    if mode=='show':
        path=o.take/'lamp/slides.bin'
        meta=read(path.with_name('projection.json'))
        stamp['slides']=digest(path)
        if stamp['cameras']!=meta['track'] or stamp['slides']!=meta['projection']:
            raise ValueError('Unverified projection')
        env['NJU_PROJECTION']=str(path)
    if mode in ['rider','portrait']:
        rider=o.portrait if mode=='portrait' else o.rider
        if not (o.leaves and rider):raise ValueError('Provide rider and leaf paths')
        meta=read(rider.with_suffix('.json'))
        stamp['rider']=digest(rider)
        stamp['leaves']=digest(o.leaves)
        leaf=read(o.leaves.with_name('gust.json'))
        if (meta['rider']!=stamp['rider'] or stamp['cameras']!=meta['track']
                or stamp['leaves']!=leaf['flight'] or stamp['cameras']!=leaf['script']):
            raise ValueError('Motion asset')
        if mode=='portrait' and not (meta.get('portrait_head') and meta.get('grips')):
            raise ValueError('No portrait detail')
        env['NJU_RIDER']=str(rider)
        env['NJU_LEAVES']=str(o.leaves)


def plate(o,source,stamp,sequence,tag):
    w,h,n,mode=tag
    exe=o.mist if mode=='portrait' else o.film
    if not exe:raise ValueError('Missing exposure program')
    spec=stamp.copy()
    spec['renderer']=digest(exe)
    env=os.environ.copy()
    carry(o,mode,spec,env)
    env.pop('NJU_PAINT6',None)
    if getattr(o,'paint',None):
        from stripe6 import setup
        if o.only!=['gate']:raise ValueError('Wet pavement correction is for the gate')
        setup(o.paint,o.stage,env,exe,spec,spec['scene'])
    folder=o.out/(sequence[0]['filename']+'.log')
    txt=folder.with_suffix('.txt')
    with txt.open('x',encoding='ascii') as fp:
        for t in sequence:fp.write(t['pose']+'\n')
    args=[exe.resolve(),source['scene'],o.maps,txt,str(w),str(h),str(n),o.field,
        source['irradiance'],'0',str(len(sequence))]
    if getattr(o,'courtyard',None):
        from develop6 import garden
        if o.only!=['rabe']:raise ValueError('Use the garden layer only on the Rabe plate')
        spec['courtyard']=garden(o.courtyard,spec['scene'],spec['cameras'])
        args.extend(['0',o.courtyard])
    if getattr(o,'brass',None):
        from develop6 import museum
        if o.only!=['lion']:raise ValueError('Use the museum insert only on the lion plate')
        spec['brass']=museum(o.brass,spec['scene'],spec['cameras'])
        args.extend(['0',o.brass])
    if getattr(o,'arts',None):
        from develop6 import arts
        if o.only!=['east']:raise ValueError('Use the door insert only on the east plate')
        spec['arts']=arts(o.arts,spec['scene'],spec['cameras'])
        args.extend(['0',o.arts])
    if mode=='portrait':
        spec.update(aerosol=o.mist_density,grid=[168,85] if o.proof else [408,145])
        args.extend(map(str,[spec['aerosol'],*spec['grid'],0]))
    print('Exposing',tag,[t['name'] for t in sequence],flush=True)
    before=time.monotonic()
    with folder.open('xb') as log, sp.Popen(args,env=env,stdout=sp.PIPE,stderr=log) as stream:
        for t in sequence:
            frame=stream.stdout.read(w*h*3)
            if len(frame)!=w*h*3:raise ValueError(('Short exposure',t['name'],folder))
            im=Image.frombytes('RGB',(w,h),frame)
            rgb=hashlib.sha256(frame).hexdigest()
            del frame
            image=o.out/(t['filename']+'.png')
            with image.open('xb') as file:im.save(file,format='PNG',compress_level=4)
            del im
            with Image.open(image) as pic:
                if pic.size!=(w,h) or hashlib.sha256(pic.tobytes()).hexdigest()!=rgb:raise ValueError('Print changed')
            after=time.monotonic()
            record=dict(**t,source=spec,mode=mode,file=image.name,proof=o.proof,
                        pixel_sha256=rgb,sha256=digest(image),bytes=image.stat().st_size,
                        width=w,height=h,samples=n,seconds=round(after-before,3))
            before=after
            with image.with_suffix('.json').open('x',encoding='utf8') as file:
                json.dump(record,file,ensure_ascii=False,allow_nan=False,indent=2)
            print(image.name,record['bytes'],record['seconds'],record['sha256'],flush=True)
        if stream.stdout.read(1) or stream.wait():raise ValueError('Excess pixels or capture error')
    if 'paint' in spec:
        from stripe6 import checklog
        checklog(folder,spec['paint'])


def run(o):
    rows={r['name']:r for r in sheet(o.take)}
    src,checks=common(o)
    if len(set(o.only))!=len(o.only):raise ValueError('Duplicate capture')
    batches=defaultdict(list)
    for key in o.only or rows:
        t=rows[key]
        mode={'track':'rider','return':'portrait'}.get(key,'show' if key in SHOW else 'normal')
        w=o.width if o.proof else 3840
        if w<320 or w%64:raise ValueError('Use multiples of 64')
        h=w*27//64 if t['gate']=='wide' else w*9//16
        n=o.passes if o.proof else t['passes']
        if not 1<=n<=128:raise ValueError('Exposure count')
        batches[w,h,n,mode].append(t)
    o.out.mkdir(exist_ok=False,parents=True)
    for group,selection in batches.items():
        plate(o,src,checks,selection,group)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('stage','maps','field','take','film','out'):p.add_argument(key,type=Path)
    for key in ('rider','leaves','portrait','mist'):p.add_argument('--'+key,type=Path)
    p.add_argument('--courtyard',type=Path)
    p.add_argument('--paint',type=Path)
    p.add_argument('--brass',type=Path)
    p.add_argument('--arts',type=Path)
    p.add_argument('--mist-density',type=float,default=.00445)
    p.add_argument('--only',nargs='+',default=[])
    p.add_argument('--proof',action='store_true')
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--passes',type=int,default=3)
    run(p.parse_args())
