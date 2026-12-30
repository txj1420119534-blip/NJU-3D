"""Pair the cropped local views with their original campus cameras.

Run the heavy campus pass once, then render one light studio set at a time.
The projection test visits real piece vertices in both frames. It measures
the model transform only, never fitting error against a photograph.
"""
from pathlib import Path
import argparse,hashlib,json,sys
from types import SimpleNamespace
from math import cos,sin

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus'),str(HERE.parent/'film')]
from catalog import bundles,DETAILS
from check import apply
from geometry import read_model
from plates import render,jpeg
from stops import face,WINE,MUTED,DARK,PAGE
import frame


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project(c,v):
    """Horizontal 36 mm film back. Result in frame widths, X right Y down."""
    if c.get('ortho'):raise ValueError('detail needs a perspective camera')
    eye=np.array(c['eye'])
    forward=np.subtract(c['target'],eye)
    forward/=np.linalg.norm(forward)
    x=np.cross(forward,[0.,0.,1.])
    x/=np.linalg.norm(x)
    roll=c.get('roll',0.)
    x=x*cos(roll)+np.cross(x,forward)*sin(roll)
    d=v-eye
    z=d@forward
    uv=(d@np.array([x,np.cross(forward,x)]).T)*(c['lens']/36)/np.maximum(z[:,None],.001)
    return uv+np.array(c.get('offset',[0.,0.])),z


def registration(data,read,asset,width):
    """Compare local and campus projections of every in-frame model vertex.

    Occlusion and material are intentionally independent of this metric.
    Do not assume a vertex appears in the final image just because it is
    within the frustum. Also bound the rounding error of float32 placements.
    """
    table={p['key']:p for p in data['parts']}
    result={key:dict(frustum_vertices=0,max_px=0.,max_placement32_px=0.)
            for key in asset['details']}
    for link in asset['pieces']:
        v,_,_,tr=read(table[link['key']])
        for start in range(0,len(v),65536):
            src=v[start:start+65536].astype(float)
            placed=apply(src,tr[link['source_index']])
            local=apply(src,link['pose'])
            binary=apply(src,np.asarray(link['pose'],np.float32))
            for key,cam in asset['details'].items():
                stats=result[key]
                ref=data['cameras'][cam['source_camera']]
                uv,depth=project(ref,placed)
                sel=(depth>.068)&(np.abs(uv[:,0])<=.5)&(np.abs(uv[:,1])<=9/32)
                if not np.any(sel):continue
                stats['frustum_vertices']+=int(sel.sum())
                for a,field in [(local,'max_px'),(binary,'max_placement32_px')]:
                    xy,z=project(cam,a[sel])
                    if (z<=0).any():raise ValueError(('behind camera',key))
                    val=float(np.linalg.norm(uv[sel]-xy,axis=1).max())*width
                    if not np.isfinite(val):raise ValueError(('projection',key))
                    stats[field]=max(stats[field],val)
    for k,v in result.items():
        if v['frustum_vertices']<25 or v['max_px']>1e-5 or v['max_placement32_px']>.25:
            raise ValueError(('detail registration',asset['id'],k,v))
    return result


def plate(asset,local,world,tile=544):
    """One matched pair per row, identical fields of view, different light."""
    w,h=tile,tile*9//16
    pad,gap,caption=30,18,47
    right=pad+2*w+gap
    pic=Image.new('RGB',(right+pad,189+(h+caption)*len(world)),PAGE)
    d=ImageDraw.Draw(pic)
    serif=face('Noto Serif CJK SC:style=Bold',31)
    bold=face('Noto Sans CJK SC:style=Bold',19)
    text=face('Noto Sans CJK SC',16)
    def line(x,y,s,font=text,col=MUTED,align='lm'):
        d.text((x,y),s,font=font,fill=col,anchor=align)
    line(pad,40,f"{asset['map_id']:02d}   /   {asset['title']}",serif,DARK)
    line(right,42,asset['id'],text,MUTED,'rm')
    d.line([pad,76,right,76],width=2,fill=WINE)
    line(pad,103,'分栋资产    ·    独立布光',bold,WINE)
    line(pad+w+gap,103,'整校原位    ·    日光',bold,WINE)
    for i,(key,c) in enumerate(asset['details'].items()):
        y=129+i*(h+caption)
        for j,a in enumerate((local[key],world[c['source_camera']])):
            if a.width*9!=a.height*16:raise ValueError(('wrong crop',key,a.size))
            pic.paste(a.resize((w,h),Image.Resampling.LANCZOS),(pad+j*(w+gap),y))
        line(pad,y+h+17,c['label'],bold,DARK)
        line(right,y+h+17,key+'     /     '+format(c['lens'],'.2f')+' mm',text,MUTED,'rm')
    d.line([pad,pic.height-58,right,pic.height-58],width=1,fill='#c9c7c5')
    line(pad,pic.height-31,'苏州校区    /    同视角三维实渲，允许近景裁切')
    line(right,pic.height-31,'© OpenStreetMap contributors   /   ODbL 1.0',text,MUTED,'rm')
    return pic


def main(args):
    data,read=read_model(args.model)
    assets=bundles(data,read)
    keys=args.keys or list(DETAILS)
    cameras=[c for k in keys for c in DETAILS[k].split()]
    if len(set(cameras))!=len(cameras) or args.width%16:raise ValueError('camera list or size')
    args.out.mkdir(parents=True,exist_ok=False)
    campus=args.out/'campus'
    frame.run(SimpleNamespace(tool=args.tool,model=args.model,out=campus,cameras=cameras,
              width=args.width,samples=args.samples,threads=args.jobs,sun=1.,ambient=1.,
              exposure=1.,motion=False,movie=False,preview_jpeg=True))
    records={}
    for k in keys:
        asset=assets[k]
        views=asset['details']
        if [c['source_camera'] for c in views.values()]!=DETAILS[k].split():
            raise ValueError(('missing camera',k))
        folder=args.out/k
        folder.mkdir()
        report=registration(data,read,asset,args.width)
        studio=render(args.tool,data,read,asset,args.width,args.samples,args.jobs,order=list(views))
        full={}
        for name,c in views.items():
            frame_id=c['source_camera']
            original=campus/(frame_id+'.jpg')
            local=folder/(name+'.jpg')
            jpeg(studio[name],local)
            with Image.open(original) as image:full[frame_id]=image.convert('RGB')
            report[name].update(camera=c,local=str(local.relative_to(args.out)),
                    campus=str(original.relative_to(args.out)),local_sha256=file_hash(local),
                    campus_sha256=file_hash(original))
        sheet=folder/'pair.jpg'
        jpeg(plate(asset,studio,full),sheet,91)
        records[k]=dict(title=asset['title'],asset=asset['id'],anchor=asset['anchor'],
                        cameras=report,pair_sha256=file_hash(sheet))
        print(k,len(views),'detail pairs',flush=True)
    with (args.out/'index.json').open('x') as f:
        json.dump(dict(total_pairs=len(cameras),width=args.width,height=args.width*9//16,
            spp=args.samples,source=file_hash(args.model/'campus.json'),items=records),
            f,ensure_ascii=False,indent=1)
        f.write('\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('tool','model','out'):cli.add_argument(name,type=Path)
    cli.add_argument('--keys',nargs='+',choices=list(DETAILS))
    cli.add_argument('-w','--width',type=int,default=960)
    cli.add_argument('-s','--samples',type=int,default=6)
    cli.add_argument('-j','--jobs',type=int,default=4)
    main(cli.parse_args())
