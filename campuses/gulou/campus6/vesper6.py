"""Blue-hour counterpart of the W47 garden photograph. The optional daylight
receipt checks the same geometry, viewpoint and image dimensions. No image
pixels or photographs enter the renderer.
"""
import argparse,hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
from PIL import Image,ImageCms
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stills6 import read,digest
from geometry6 import Stage


def fit_panes(stage,target):
    """Transfer the 54 window strips and the two rows of stepped curtain
    walls by world-space bounds. Edge caps never emit. Keep the underlying
    mullions and the recessed faces from backdrop6.high and .block."""
    base=Stage(stage)
    inst,=[i for i,obj in enumerate(base.objects) if obj[1]=='gulou_urban_north_context_06']
    xyz,indices,slots=base.geo[base.ids[inst]]
    transform=base.instances[inst]
    p=xyz@transform[:,:3].T+transform[:,3]
    labels={m['label']:j for j,m in enumerate(base.palette)}
    rows=[]
    totals={'band':0,'screen':0,'apartment':0}
    for name in ['day_glass','curtain_glass']:
        key=labels['gulou_skyline06_'+name]
        selected=np.flatnonzero(slots==key)
        if not len(selected) or len(selected)%2:raise ValueError('North glass panels')
        for a,b in selected.reshape(-1,2):
            halves=p[indices[[a,b]]]
            lo,hi=halves.min(axis=1),halves.max(axis=1)
            if hi[:,2].max()-lo[:,2].min()<.005:continue
            if not (np.allclose(lo[0],lo[1],rtol=0,atol=.0001)
                    and np.allclose(hi[0],hi[1],rtol=0,atol=.0001)):
                raise ValueError('Glazing triangulation changed')
            quad=np.unique(halves.reshape(-1,3),axis=0)
            if len(quad)!=4:raise ValueError('Pane corner count')
            span=hi[0]-lo[0]
            width=np.linalg.norm(span[:2])
            height=span[2]
            if height<.5 or width<.5:continue
            mid=(lo[0]+hi[0])*.5
            axis=quad[-1,:2]-quad[0,:2]
            if abs(np.linalg.norm(axis)-width)>.0001:raise ValueError('Facade angle')
            axis/=width
            if name=='curtain_glass':
                rows_z=round(height/1.46)
                cols=max(3,round(width/1.434))
                kind='screen'
            elif abs(width-5.293)<.001:
                rows_z,cols=1,4
                kind='apartment'
            else:
                rows_z,cols=1,(6 if width>6 else 4)
                kind='band'
            totals[kind]+=1
            rows.append((a,b,*mid,*axis,width,height,cols,rows_z))
    if totals['band']!=54 or not totals['screen'] or not totals['apartment']:
        raise ValueError(totals)
    with target.open('x',encoding='ascii') as f:
        print(inst,len(rows),file=f)
        for row in rows:print(*row,file=f)
    return totals


def run(o):
    if (o.width%16 or not 320<=o.width<=5120 or not 1<=o.samples<=128
        or not -.75<=o.hour<=2 or not 0<=o.wet<=1 or not -3<=o.ev<=4
        or not -1<=o.balance<=1 or not 0<=o.chroma<=2):
        raise ValueError('Check lens, stock and weather')
    old=read(o.lawn/'summer.json')
    light=read(o.light/'source.json')
    files={'scene':o.stage/'survey.geo','materials':o.stage/'survey.parts.json',
           'detail':o.stage/'film.bin','irradiance':o.stage/'front.light',
           'maps':o.maps,'field':o.field,'renderer':o.renderer,
           'layer':o.lawn/'survey.geo','index':o.lawn/'survey.parts.json',
           'planting':o.lawn/'trees.txt','bed_sha256':o.lawn/'bed.bin',
           'plants':o.lawn/'summer.json','panes':o.light/'panes.bin',
           'fixtures':o.light/'lamps.txt','plan':o.light/'source.json'}
    book={k:digest(f) for k,f in files.items()}
    if (not old['full'] or old['camera']!='W47_eye' or not old['tailored']
        or book['scene']!=old['source'] or book['scene']!=light['source']
        or any(book[k]!=old[k] for k in ['layer','index','planting','bed_sha256'])
        or any(book[k]!=light[k] for k in ['materials','panes','fixtures'])):
        raise ValueError('The two lighting and planting plans need a common base')
    pose=old['pose'].split()
    if len(pose)!=16 or not all(map(math.isfinite,map(float,pose))):raise ValueError('W47 pose')
    pose[8:11]=[str(o.ev),str(o.balance),str(o.chroma)]
    dim=(o.width,o.width*3//4)
    if o.sun:
        ref=read(o.sun)
        scene=ref['scene']
        if (ref['photo']!='W47' or scene['source']!=book['scene']
            or any(scene[k]!=book[k] for k in ('detail','layer','index','planting'))
            or (ref['width'],ref['height'])!=dim
            or ref['view'].split()[:8]!=pose[:8] or ref['view'].split()[11:]!=pose[11:]
            or ref['file']!=o.sun.with_suffix('.png').name
            or ref['sha256']!=digest(o.sun.with_suffix('.png'))):
            raise ValueError('Use the matching summer plate and lens')
        book['daylight']=digest(o.sun)
    o.out.mkdir(exist_ok=False,parents=True)
    lens=o.out/'lens.txt'
    lens.write_text(' '.join(pose)+'\n',encoding='ascii')
    glazing=o.out/'glazing.txt'
    panels=fit_panes(o.stage,glazing)
    book['glazing']=digest(glazing)
    print(panels,flush=True)
    cmd=[o.renderer.resolve(),o.stage,o.maps,o.field,o.light,o.lawn,lens,
         *map(str,[o.width,o.samples,o.hour,o.wet]),glazing]
    env={k:v for k,v in os.environ.items() if not k.startswith('NJU_')}
    now=time.monotonic()
    with (o.out/'lens.log').open('xb') as log:
        raw=subprocess.check_output(cmd,stderr=log,env=env)
    if len(raw)!=dim[0]*dim[1]*3:raise ValueError('Truncated plate')
    im=Image.frombytes('RGB',dim,raw)
    icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    file=o.out/'north.png'
    with file.open('xb') as f:im.save(f,'PNG',icc_profile=icc,compress_level=4)
    with Image.open(file) as check:
        if check.size!=dim or check.tobytes()!=raw:raise ValueError('Negative')
    receipt=dict(name='north',title='北大楼 · 暮色',photo='W47',source=book,
                 pose=' '.join(pose),width=dim[0],height=dim[1],samples=o.samples,
                 height_metres=old['height'],hour=o.hour,wet=o.wet,panels=panels,
                 pixels=hashlib.sha256(raw).hexdigest(),file=file.name,sha256=digest(file))
    with file.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(receipt,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print(file.name,dim,round(time.monotonic()-now,2),receipt['pixels'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','maps','field','light','lawn','renderer','out'):
        p.add_argument(name,type=Path)
    p.add_argument('--sun',type=Path)
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--samples',type=int,default=4)
    p.add_argument('--hour',type=float,default=.2)
    p.add_argument('--wet',type=float,default=.91)
    p.add_argument('--ev',type=float,default=.72)
    p.add_argument('--balance',type=float,default=-.08)
    p.add_argument('--chroma',type=float,default=.983)
    run(p.parse_args())
