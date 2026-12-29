"""Assess batched and scalar dusk kernels on identical three-frame camera moves.

This is a temporal rendering test. The separate start/centre/end still tests
in bluecut6.py use different camera times and have no accumulation history.
"""
import argparse,os,sys,subprocess,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest


def sequence(cut):
    edit=json.loads((cut/'edit.json').read_text(encoding='utf8'))
    track=cut/'camera.txt'
    if digest(track)!=edit['hash'] or len(edit['shots'])!=9:raise ValueError('Camera digest')
    lines=track.read_bytes().splitlines(keepends=True)
    frames=[]
    for i,s in enumerate(edit['shots']):
        start=s['first']+s['frames']//2
        for k in range(3):
            f=start-1+k
            frames.append((f"{i+1:02}-{s['name']}-{k}.png",f,lines[f]))
    return frames,edit


def expose(o):
    frames,edit=sequence(o.cut)
    o.dest.mkdir(parents=True,exist_ok=False)
    sheet=o.dest/'camera.txt'
    sheet.write_bytes(b''.join(r[2] for r in frames))
    args=[o.camera.resolve(),o.stage/'survey.geo',o.maps,sheet,'768','324','0',o.field,
          o.stage/'front.light',o.lights,'.255','.94']
    env=dict(os.environ,NJU_PASSES='2',OMP_NUM_THREADS='1',OMP_WAIT_POLICY='passive',GOMP_SPINCOUNT='0')
    with (o.dest/'log.txt').open('x') as log,subprocess.Popen(
            args,stdout=subprocess.PIPE,stderr=log,env=env) as p:
        for name,f,_ in frames:
            block=p.stdout.read(768*324*3)
            if len(block)!=768*324*3:raise ValueError(name)
            with (o.dest/name).open('xb') as fh:
                Image.frombytes('RGB',(768,324),block).save(fh,format='PNG',compress_level=2)
            print(f,name,hashlib.sha256(block).hexdigest(),flush=True)
        if p.stdout.read(1) or p.wait():raise ValueError('Camera stream')
    with (o.dest/'id.json').open('x') as fp:
        json.dump(dict(camera=digest(o.camera),poses=edit['hash'],lights=digest(o.lights/'source.json')),fp)


def compare(o):
    frames,edit=sequence(o.cut)
    seq=b''.join(r[2] for r in frames)
    for folder in (o.first,o.second):
        if (folder/'camera.txt').read_bytes()!=seq:raise ValueError('Different movement')
    if o.dest.exists() or o.dest.with_suffix('.json').exists():raise FileExistsError(o.dest)
    width,height=656,277
    w=3*width+168
    base=Image.new('RGB',(w,1294),'#121a22')
    draw=ImageDraw.Draw(base)
    def label(x,y,text,size,colour='#dcd6c9',family='Sans-Regular'):
        file='/usr/share/fonts/opentype/noto/Noto'+family.split('-')[0]+'CJK-'+family.split('-')[1]+'.ttc'
        font=ImageFont.truetype(file,size,index=2)
        draw.text((x,y),text,font=font,fill=colour)
    gold='#d7af77'
    label(65,31,'雨歇',58,'#faebce','Serif-Bold')
    label(237,64,'南京大学鼓楼校区        /        九个运动镜头的中间帧        /        低采样试片',25)
    label(w-313,56,'GULOU      06',32,gold)
    stats=[]
    for name,f,_ in frames:
        a,b=(Image.open(folder/name).convert('RGB') for folder in (o.first,o.second))
        if a.size!=b.size or a.size!=(768,324):raise ValueError('Aperture')
        d=np.asarray(a,float)-np.asarray(b,float)
        mse=float(np.mean(d*d))
        stats.append(dict(frame=f,mae=float(np.abs(d).mean()),peak=int(np.abs(d).max()),
            changed=int(np.count_nonzero(np.any(d!=0,axis=-1))),
            psnr=float(10*np.log10(255.**2/mse)) if mse else None))
        if name.endswith('-1.png'):
            i=int(name[:2])-1
            x=60+i%3*(width+24);y=159+(i//3)*356
            base.paste(b.resize((width,height),Image.Resampling.LANCZOS),(x,y))
            label(x,y+294,'%02d    %s'%(i+1,edit['shots'][i]['title']),24)
            label(x+536,y+299,'F %04d'%f,19,gold)
    label(60,1237,'雨后灯光及天气为艺术复原。声画取自三维工程。    © OpenStreetMap contributors   ·   ODbL 1.0',20,'#a6b4bd')
    with o.dest.open('xb') as f:base.save(f,format='JPEG',quality=93,subsampling=0)
    with o.dest.with_suffix('.json').open('x') as fp:
        json.dump(dict(sha256=digest(o.dest),poses=edit['hash'],image_size=[768,324],errors=stats),
                  fp,indent=2,allow_nan=False)
    print('Changed pixels',sum(v['changed'] for v in stats),'worst mean error',max(v['mae'] for v in stats))
    if any(v['mae']>.05 or (v['psnr'] is not None and v['psnr']<55.) for v in stats):
        raise ValueError('Inspect divergent images')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    tools=p.add_subparsers(required=True)
    for command,args in [(expose,'stage cut maps field lights camera dest'),(compare,'cut first second dest')]:
        sub=tools.add_parser(command.__name__)
        for k in args.split():sub.add_argument(k,type=Path)
        sub.set_defaults(run=command)
    a=p.parse_args();a.run(a)
