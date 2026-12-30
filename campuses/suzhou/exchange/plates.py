"""CPU renders of the exact local asset instances and standalone cameras.

Linux review utility. Keep one compact asset at a time in anonymous memory.
The review light follows the camera. No terrain, skyline or borrowed facades.
"""
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys,time

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/k) for k in ('campus','film')]
from catalog import bundles,viewset
from geometry import read_model
from frame import SURF
from stops import face,WINE,MUTED,DARK,PAGE

VIEWS={'Asset_View':'整体','Asset_Plan':'俯视','Asset_Front':'正立面','Asset_Back':'背立面',
       'Asset_Left':'左侧','Asset_Right':'右侧','Asset_River':'沿河长面',
       'Asset_Return':'宿舍侧长面','Asset_Court':'院侧斜视'}


@contextmanager
def stream(name):
    with os.fdopen(os.memfd_create(name),'w+b') as f:
        yield f,Path('/proc')/str(os.getpid())/'fd'/str(f.fileno())


def render(tool,data,read,asset,width,spp,jobs,order=None):
    if width%16 or min(width,spp,jobs)<1:raise ValueError('width must be a positive multiple of 16')
    height=width*9//16
    table={p['key']:p for p in data['parts']}
    poses=defaultdict(list)
    for p in asset['pieces']:poses[p['key']].append(p['pose'])
    cams=viewset(asset,details=bool(order))
    keys=order or [k for k in VIEWS if k in cams]
    if len(set(keys))!=len(keys) or not set(keys)<=set(cams):raise ValueError(keys)
    with stream('mesh') as (m,mesh),stream('layout') as (l,layout),stream('views') as (v,filename):
        def line(out,*values):
            out.write((' '.join(map(str,values))+'\n').encode())
        line(l,'SJ01',len(data['materials']),len(poses))
        for name,color,r,kind in data['materials']:
            line(l,name,int(color,16),r,SURF.index(kind))
        total=0
        for key,tr in poses.items():
            p=table[key]
            line(l,key,m.tell(),p['vertices'],p['faces'],len(tr),p['lod'])
            for buf in read(p)[:3]:m.write(buf)
            m.write(np.asarray(tr,dtype='<f4'))
            total+=len(tr)*p['triangles']
        if total!=asset['triangles']:raise ValueError('incomplete asset')
        for key in keys:
            c=cams[key]
            params=[*c['eye'],*c['target'],c['lens'],c.get('ortho',0)]
            params.extend(c.get('offset',(0.,0.) if c.get('roll') else ()))
            if c.get('roll'):params.append(c['roll'])
            line(v,*params)
        for f in (m,l,v):f.flush()
        cmd=[tool,mesh,layout,filename,str(width),str(height),str(spp),str(jobs),
             '.74','1.38','1.03','studio']
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as job:
            pictures={}
            for key in keys:
                buf=job.stdout.read(width*height*3)
                if len(buf)!=width*height*3:
                    raise ValueError(('short image',asset['id'],key,job.stderr.read()))
                pictures[key]=Image.frombytes('RGB',(width,height),buf)
            if job.wait()!=0:raise ValueError(job.stderr.read())
            message=job.stderr.read().decode()
            if f'triangles {total}\n' not in message:raise ValueError(message)
    return pictures


def margins(pic):
    """Check the actual rendered silhouettes, including isolated roof trim."""
    a=np.asarray(pic).astype(np.int16)
    bg=a[0,0]
    mask=np.max(abs(a-bg),axis=2)>6
    y,x=np.where(mask)
    if len(x)<16:raise ValueError('empty view')
    return [int(x.min()),int(y.min()),int(pic.width-1-x.max()),int(pic.height-1-y.max())]


def jpeg(pic,path,quality=93):
    with path.open('xb') as f:
        pic.save(f,format='JPEG',quality=quality,subsampling=0,optimize=True)


def plate(asset,images,tile=592):
    """Two columns. Projection is fitted afresh for each elevation."""
    w,h=tile,tile*9//16
    gap,pad,cap=18,32,52
    lines=(len(images)+1)//2
    right=pad+2*w+gap
    sheet=Image.new('RGB',(right+pad,147+(h+cap)*lines),PAGE)
    d=ImageDraw.Draw(sheet)
    title=face('Noto Serif CJK SC:style=Bold',32)
    label=face('Noto Sans CJK SC:style=Bold',18)
    note=face('Noto Sans CJK SC',16)
    number=f"{asset['map_id']:02}" if asset['map_id'] else '附'
    d.text((pad,38),number+'     '+asset['title'],font=title,anchor='lm',fill=DARK)
    d.text((right,41),asset['id'],font=label,anchor='rm',fill=WINE)
    d.line([pad,75,right,75],fill=WINE,width=2)
    for i,(key,pic) in enumerate(images.items()):
        x=pad+(i%2)*(w+gap)
        y=99+(i//2)*(h+cap)
        sheet.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        d.text((x,y+h+19),VIEWS[key],font=label,fill=DARK,anchor='lm')
        d.text((x+w,y+h+19),key,font=note,fill=MUTED,anchor='rm')
    y=sheet.height-29
    d.line([pad,y-22,right,y-22],fill='#c9c7c5')
    d.text((pad,y),'南京大学苏州校区   /   单独布光 · 各图独立取景，比例不同',font=note,anchor='lm',fill=MUTED)
    d.text((right,y),'模型实渲    ·    © OpenStreetMap contributors  /  ODbL 1.0',font=note,anchor='rm',fill=MUTED)
    return sheet


def main(args):
    data,read=read_model(args.model)
    groups=bundles(data,read)
    start=time.monotonic()
    args.out.mkdir(parents=True,exist_ok=False)
    items={}
    for key in args.keys or groups:
        a=groups[key]
        folder=args.out/key
        folder.mkdir()
        images=render(args.tool,data,read,a,args.width,args.samples,args.jobs)
        record={}
        for camera,pic in images.items():
            image=folder/(camera+'.jpg')
            edge=margins(pic)
            if min(edge)<1:raise ValueError(('camera clips bounds',key,camera,edge))
            jpeg(pic,image)
            record[camera]=dict(file=image.name,edge_px=edge,
                                sha256=hashlib.sha256(image.read_bytes()).hexdigest())
        page=folder/'plate.jpg'
        jpeg(plate(a,images),page,90)
        items[key]=dict(title=a['title'],id=a['id'],views=record,
                        plate_sha256=hashlib.sha256(page.read_bytes()).hexdigest())
        print(key,len(images),'views',round(time.monotonic()-start,2),flush=True)
    with (args.out/'index.json').open('x') as f:
        json.dump(dict(width=args.width,spp=args.samples,studio=True,items=items),
                  f,ensure_ascii=False,indent=1)
        f.write('\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('tool','model','out'):cli.add_argument(name,type=Path)
    cli.add_argument('--keys',nargs='+')
    cli.add_argument('-w','--width',type=int,default=960)
    cli.add_argument('-s','--samples',type=int,default=6)
    cli.add_argument('-j','--jobs',type=int,default=4)
    main(cli.parse_args())
