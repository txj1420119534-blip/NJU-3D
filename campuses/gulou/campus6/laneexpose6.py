"""Probe or expose the seven 4K camera moves on the approved road track.

An earlier proof or sweep never authorizes a different camera file. The
original route, character and wind are verified independently of the new
clock. Complete shots can be resumed in place without changing their hashes.
"""
from pathlib import Path
import argparse,hashlib,json,os,sys,subprocess as sp
from itertools import groupby
from PIL import Image,ImageCms
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lane6 import WIDTH,HEIGHT,FPS,CUTS,FIRST,rd,sha
from develop6 import capture,store,report


def source(o):
    src=o.cut/'camera.txt'
    rows=src.read_bytes().splitlines(keepends=True)
    q=rd(o.cut/'edit.json')
    sweep=rd(o.cut/'sweep.json')
    rider=rd(o.rider.with_suffix('.json'))
    if not o.probe and not rider.get('drive',{}).get('pivots'):
        raise ValueError('Use the axle-centred kit for motion')
    leaves=rd(o.leaves.with_name('gust.json'))
    records=dict(camera=o.exe,geometry=o.stage/'survey.geo',maps=o.maps,field=o.field,
                 rig=o.stage/'rig.json',emulsion=o.stage/'film.bin',lighting=o.stage/'front.light',
                 track=src,check=o.cut/'sweep.json',rider=o.rider,route=o.route,leaves=o.leaves)
    data={k:sha(p) for k,p in records.items()}
    if getattr(o,'surface',None) or os.environ.get('NJU_SURFACE6'):
        from stockcheck6 import identify
        identify(o.exe,data,getattr(o,'surface',None))
    os.environ.pop('NJU_PAINT6',None)
    if getattr(o,'paint',None):
        from stripe6 import setup
        if o.only!=['entrance']:raise ValueError('Only retake the opening with this layer')
        setup(o.paint,o.stage,os.environ,o.exe,data,data['geometry'])
    track=np.loadtxt(src)
    if (q['fps']!=FPS or q['frames']!=576 or len(rows)!=576 or q['hash']!=data['track']
        or q['rig']!=data['rig'] or sweep['poses_sha256']!=q['hash']
        or sweep['geometry_sha256']!=data['geometry'] or sweep['frames']!=len(rows)
        or sweep['failures'] or sweep['measurements_sha256']!=sha(o.cut/'rays.csv')
        or q['rider']!=data['rider'] or q['route']!=data['route']
        or q['source']!=rider['track'] or rider['rider']!=data['rider'] or not rider['grips']
        or leaves['script']!=q['source'] or leaves['flight']!=q['leaves'] or data['leaves']!=q['leaves']
        or q['clock_start']!=FIRST or q['clearance']['closest_axial_bound_m']<.42
        or track.shape!=(576,16) or not np.all(np.isfinite(track))
        or np.max(abs(track[:,11]*FPS-FIRST-np.arange(len(rows))))>1e-5):
        raise ValueError('Camera, sweep or physical assets')
    pos=0
    if len(q['shots'])!=len(CUTS):raise ValueError('Cut count')
    for i,(t,(name,title,frames)) in enumerate(zip(q['shots'],CUTS)):
        if ((t['name'],t['title'],t['frames'])!=(name,title,frames) or t['first']!=pos or t['stop']!=pos+frames
            or t['clock_first']!=pos+FIRST or not np.all(track[pos:pos+frames,-1]==i)):
            raise ValueError('Camera boundaries')
        pos+=frames
    if pos!=len(rows) or q['proof']!=sha(o.cut/'proof.txt'):raise ValueError('Camera sheet')
    os.environ.update(NJU_PASSES=str(o.samples),NJU_RIDER=str(o.rider.resolve()),
                      NJU_LEAVES=str(o.leaves.resolve()),OMP_WAIT_POLICY='PASSIVE')
    os.environ.pop('NJU_PROJECTION',None)
    return rows,q,data


def probe(o,cmd,doc,inputs,names):
    frames=o.frames or [j for t in doc['shots'] if t['name'] in names for j in t['probes']]
    if not frames or len(set(frames))!=len(frames) or min(frames)<0 or max(frames)>=576:
        raise ValueError('Probe frames')
    n=o.width*o.height*3
    icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    records=[]
    with (o.out/'probe.log').open('xb') as log,sp.Popen([*cmd,'probe',*map(str,frames)],
            stdout=sp.PIPE,stderr=log) as process:
        for j in frames:
            b=process.stdout.read(n)
            if len(b)!=n:raise EOFError(('Lens failed',j))
            path=o.out/f'F{j:04}.png'
            with path.open('xb') as f:
                im=Image.frombytes('RGB',(o.width,o.height),b)
                im.save(f,format='PNG',icc_profile=icc,compress_level=2)
            records.append(dict(file=path.name,index=j,clock=j+FIRST,sha256=sha(path),
                                pixels=hashlib.sha256(b).hexdigest()))
            print(path.name,'clock',j+FIRST,flush=True)
        if process.stdout.read(1) or process.wait()!=0:raise ValueError('Unexpected exposure count')
    store(o.out/'probes.json',dict(inputs=inputs,width=o.width,height=o.height,
           passes=o.samples,shutter_degrees=136,images=records))


def main(o):
    if o.width<256 or o.width%128 or o.width>4096 or o.samples<1 or o.samples>16:
        raise ValueError('Image size or samples')
    o.height=o.width*27//64
    if o.frames and not o.probe:raise ValueError('Use --probe for individual exposures')
    passes=o.schedule or [o.samples]*len(CUTS)
    if o.probe and o.schedule:raise ValueError('Use a single exposure setting for a test')
    if not o.probe and (o.width!=WIDTH or o.height!=HEIGHT or min(passes)<3 or max(passes)>16):
        raise ValueError('Master must be photographed at 3840 x 1620, 3 or more samples')
    rows,doc,data=source(o)
    names=o.only or [t[0] for t in CUTS]
    if len(set(names))!=len(names) or not set(names)<={k[0] for k in CUTS}:raise ValueError('Shot')
    o.out.mkdir(exist_ok=not o.probe,parents=True)
    cmd=[o.exe.resolve(),o.stage/'survey.geo',o.maps,o.cut/'camera.txt',
         str(o.width),str(o.height),o.field,o.stage/'front.light']
    if o.probe:return probe(o,cmd,doc,data,names)
    table={}
    for i,t in enumerate(doc['shots']):
        if t['name'] not in names:continue
        settings=dict(size=[WIDTH,HEIGHT],passes=passes[i],format='yuv444p',preset='fast',crf=12)
        key=hashlib.sha256(b''.join(rows[t['first']:t['stop']])).hexdigest()
        table[i]=dict(clip=f"{i+1:02}-{t['name']}.mp4",shot=t,settings=settings,
                      inputs=data,poses=key,shutter_degrees=136)
    todo=list(report(o.out,table))
    # Restart exactly on an edit, never in the middle of a shutter or
    # exposure history. Let the fast spokes use extra temporal strata.
    for _,items in groupby(enumerate(todo),lambda x:(x[1]-x[0],passes[x[1]])):
        batch=[x[1] for x in items]
        settings=table[batch[0]]['settings']
        start=table[batch[0]]['shot']['first']
        end=table[batch[-1]]['shot']['stop']
        capture(cmd+[start,end-start],o.out,{i:table[i] for i in batch},settings,o.field)
    if list(report(o.out,table)):raise ValueError('Incomplete roll')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['stage','cut','route','rider','leaves','maps','field','exe','out']:p.add_argument(k,type=Path)
    p.add_argument('--probe',action='store_true')
    p.add_argument('--width',type=int,default=WIDTH)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--schedule',type=int,nargs=len(CUTS),metavar='N',
                   help='master samples per pixel, in edit order, including any skipped shots')
    p.add_argument('--only',nargs='+')
    p.add_argument('--frames',nargs='+',type=int)
    p.add_argument('--paint',type=Path)
    p.add_argument('--surface',type=Path,help='Optional matched surface.bin')
    main(p.parse_args())
