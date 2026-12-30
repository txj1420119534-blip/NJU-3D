"""Re-expose selected frame numbers or complete cuts from the portable scene.

Use stock6.sh on an extracted Blender volume to build the local ray tracer
and scene. No downloads or file replacements are made by this command.
This is the H assembly and the shipped J timeline. A retake set can carry
its own materials, exposure and geometry on top of the base assembly.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,subprocess as sp,sys
from PIL import Image,ImageCms
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import rd,digest,FPS
from develop6 import garden,museum,arts

HERE=Path(__file__).resolve().parent
MOTION={'NJU_LEAVES':'drop.txt','NJU_RIDER':'rider.bin','NJU_PROJECTION':'slides.bin'}


def read_volume(root,stock):
    seen={}
    for line in (root/'SHA256SUMS.txt').read_text('utf8').splitlines():
        signature,rel=line.split('  ',1)
        p=root/rel
        if (not re.fullmatch('[0-9a-f]{64}',signature) or Path(rel).is_absolute()
           or not p.resolve().is_relative_to(root.resolve()) or rel in seen
           or digest(p)!=signature):raise ValueError(('Check volume',rel))
        seen[rel]=signature
    data=root/'数据'
    required={'Gulou-Film.blend','campus.blend'}|{'数据/'+p for p in [
        'metric.json','rig.json','edit.json','camera.txt','sweep.json','gust.json','projection.json',
        'rider.json','film.audit.json',*MOTION.values()]}
    if not required<=seen.keys() or sum(k.endswith('.blend') for k in seen)!=12:
        raise ValueError('Incomplete Blender volume')
    take=rd(data/'edit.json')
    route=take['hash']
    audit=rd(data/'film.audit.json')
    sweep=rd(data/'sweep.json')
    if (seen['数据/camera.txt']!=route or seen['数据/rig.json']!=take['rig'] or
        take['rig']!=digest(stock/'rig.json') or audit['sha256']!=seen['Gulou-Film.blend'] or
        seen['数据/metric.json']!=digest(stock/'metric.json') or
        sweep['geometry_sha256']!=digest(stock/'survey.geo') or
        route!=sweep['poses_sha256'] or sweep['failures'] or
        take['frames']!=5742 or take['fps']!=FPS or len(take['shots'])!=52):
        raise ValueError('Different scene or camera path. Measure the edited scene separately.')
    for file,k,v,media in [('gust','script','flight','drop.txt'),('rider','track','rider','rider.bin'),
                           ('projection','track','projection','slides.bin')]:
        record=rd(data/(file+'.json'))
        if record[k]!=route or record[v]!=seen['数据/'+media]:raise ValueError(file)
    return data,take,sweep,len(seen)


def expose(o):
    data,book,sweep,count=read_volume(o.unpacked,o.stock)
    exe=(o.exe or o.stock/'film6').resolve()
    maps=o.maps or o.stock/'maps.bin'
    field=o.field or o.stock/'light.field'
    fill=o.stock/'front.light'
    records=(exe,maps,fill,o.stock/'film.bin',o.stock/'survey.parts.json')
    if not os.access(exe,os.X_OK) or any(not p.is_file() or not p.stat().st_size for p in records):
        raise ValueError('Incomplete camera stock')
    if o.field and not o.field.is_file():raise ValueError('Explicit field does not exist')
    out=o.out
    if out.exists():raise FileExistsError(out)
    sheet={s['name']:s for s in book['shots']}
    if (o.only and (not set(o.only)<=sheet.keys() or len(set(o.only))!=len(o.only)) or
        o.frames and (len(set(o.frames))!=len(o.frames) or not all(0<=i<book['frames'] for i in o.frames))
        or o.width%64 or not 128<=o.width<=8192 or not 1<=o.samples<=256):
        raise ValueError('Check shot, frame or sampling settings')
    if o.only and (o.samples>16 or o.width%128):raise ValueError('Use a multiple of 128 for motion')
    if o.arts:
        if o.courtyard or o.brass:raise ValueError('Choose one local insert')
        if o.only and not set(o.only)<={'east','inscription'} or o.frames and any(
            not sheet['east']['first']<=i<sheet['inscription']['stop'] for i in o.frames):
            raise ValueError('Arts exterior only')
        arts(o.arts,sweep['geometry_sha256'],book['hash'])
    if o.brass:
        if o.courtyard:raise ValueError('Choose one local insert')
        if o.only and not set(o.only)<={'lion','lintel'} or o.frames and any(
            not sheet['lion']['first']<=i<sheet['lintel']['stop'] for i in o.frames):
            raise ValueError('Door inserts only')
        museum(o.brass,sweep['geometry_sha256'],book['hash'])
    if o.courtyard:
        special=sheet['rabe']
        if o.only and o.only!=['rabe'] or o.frames and any(
            not special['first']<=i<special['stop'] for i in o.frames):raise ValueError('Courtyard is an insert')
        garden(o.courtyard,sweep['geometry_sha256'],book['hash'])
    print(count,'assets,',book['frames'],'camera positions,',len(sheet),'cuts',book['hash'],flush=True)
    out.mkdir(parents=True)
    report=dict(track=book['hash'],geometry=sweep['geometry_sha256'],manifest=digest(o.unpacked/'SHA256SUMS.txt'),
                renderer=digest(exe),atlas=digest(maps),lighting=digest(fill),finish=digest(o.stock/'film.bin'))
    if o.courtyard:report['courtyard']=digest(o.courtyard/'courtyard.json')
    if o.brass:report['museum']=digest(o.brass/'brass.json')
    if o.arts:report['arts']=digest(o.arts/'arts.json')
    environment=os.environ.copy()
    environment.update({k:str((data/f).resolve()) for k,f in MOTION.items()})
    if not o.verify and not field.is_file():
        # When no irradiance field exists, build it by tracing a small plate.
        # This path is never used with an arbitrary external filename.
        with (out/'field.log').open('xb') as log:
            pixels=sp.check_output([exe,o.stock/'survey.geo',maps,data/'camera.txt','128','54','1',
                                     field,fill,'246','1'],env=environment,stderr=log)
        if len(pixels)!=128*54*3 or not field.stat().st_size:raise ValueError('Empty irradiance field')
        with (out/'field.png').open('xb') as f:Image.frombytes('RGB',(128,54),pixels).save(f,format='PNG')
    if field.is_file():report['field']=digest(field)
    if o.only:
        flags=['--leaves',str(data/'drop.txt'),'--rider',str(data/'rider.bin'),
               '--projection',str(data/'slides.bin')]
        if o.courtyard:flags+=['--courtyard',str(o.courtyard)]
        if o.brass:flags+=['--brass',str(o.brass)]
        if o.arts:flags+=['--arts',str(o.arts)]
        sp.run([sys.executable,'-I',HERE/'develop6.py',o.stock,data,out/'clips','--exe',exe,'--maps',maps,
                '--field',field,'--lights',fill,'--size',str(o.width),str(o.width*27//64),
                '--passes',str(o.samples),'--crf',str(o.crf),*flags,'--only',*o.only],check=True)
        report['shots']=o.only
    elif o.frames:
        w,h=o.width,o.width*27//64
        rows=(data/'camera.txt').read_text().splitlines()
        if len(rows)!=book['frames']:raise ValueError('Track length')
        poses=out/'positions.txt'
        with poses.open('x') as f:
            for n in o.frames:f.write(rows[n]+'\n')
        images=[]
        args=[exe,o.stock/'survey.geo',maps,poses,str(w),str(h),str(o.samples),field,fill]
        if o.courtyard:args+=['0',str(len(o.frames)),'0',o.courtyard]
        if o.brass:args+=['0',str(len(o.frames)),'0',o.brass]
        if o.arts:args+=['0',str(len(o.frames)),'0',o.arts]
        profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        with (out/'frames.log').open('xb') as log,sp.Popen(args,stdout=sp.PIPE,stderr=log,env=environment) as stream:
            for n in o.frames:
                path=out/f'F{n:04d}.png'
                raw=stream.stdout.read(w*h*3)
                if len(raw)!=w*h*3:raise ValueError(('Missing plate',n))
                with path.open('xb') as f:
                    Image.frombytes('RGB',(w,h),raw).save(f,format='PNG',icc_profile=profile)
                with Image.open(path) as im:
                    if im.tobytes()!=raw:raise ValueError('Raster changed')
                item=dict(frame=n,file=path.name,sha256=digest(path),raw=hashlib.sha256(raw).hexdigest(),
                          camera=rows[n],samples=o.samples,width=w,height=h)
                images.append(item)
                print('Re-exposed',path,item['sha256'],flush=True)
            if stream.stdout.read(1) or stream.wait():raise ValueError('Wrong exposures')
        report['images']=images
    with (out/'replay.json').open('x',encoding='utf8') as f:
        json.dump(report,f,indent=1,ensure_ascii=False,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['unpacked','stock','out']:p.add_argument(k,type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--verify',action='store_true')
    mode.add_argument('--frames',nargs='+',type=int)
    mode.add_argument('--only',nargs='+')
    p.add_argument('--width',default=2048,type=int)
    p.add_argument('--samples',default=4,type=int)
    p.add_argument('--crf',default=12,type=int,choices=range(0,32))
    for k in ['exe','maps','field','courtyard','brass','arts']:p.add_argument('--'+k,type=Path)
    expose(p.parse_args())
