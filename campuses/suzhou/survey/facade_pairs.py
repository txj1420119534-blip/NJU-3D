"""Read back two registered campus views and publish only our rendered pixels."""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from flight_sheet import Image,ImageDraw,read,text,plate,TEAL,WINE,PAGE,MUTED
from revision import digest,require,write
from hill_views import LIT


def take(folder,key,views,size,mesh):
    info=read(folder/(key+'.json'))
    root=folder/key
    run=read(root/'run.json')
    require(info['poses']==views and info['size']==size and
            info['assembly']['mesh']==mesh and run['spp']==4 and not run['motion'] and
            [run['width'],run['height']]==size and run['frames']==list(views) and
            [run[k] for k in ('sun','ambient','exposure')]==list(LIT),'camera and render')
    items={'run.json','camera.txt','layout.txt'}|{k+'.jpg' for k in views}
    require(set(info['pictures'])==items and set(run['rgb24_sha256'])==set(views),'files')
    for name in sorted(items):
        require(Path(name).name==name and digest(root/name)==info['pictures'][name],name)
        if name.endswith('.jpg'):
            with Image.open(root/name) as p:
                require(list(p.size)==size and p.mode=='RGB','size or mode')
                p.verify()
    return info,run


def audit(folders,key,expected,meshes,appearance):
    (a,ra),(b,rb)=[take(f,key,*expected,m) for f,m in zip(folders,meshes,strict=True)]
    require(a['pictures']['camera.txt']==b['pictures']['camera.txt'],'camera table')
    if appearance:
        require(a['assembly']==b['assembly'] and ra['source_sha256']==rb['source_sha256'] and
                a['pictures']['layout.txt']==b['pictures']['layout.txt'] and
                a['gate']['after']==b['gate']['before'],'light-only pair')
    else:
        require(a['gate']==b['gate'] and a['assembly']!=b['assembly'] and
                ra['source_sha256']!=rb['source_sha256'],'model-only pair')
    return a,b


def publish(folders,key,records,labels,picks,title,foot,filename,out):
    out.mkdir()
    pitch=412
    h=119+len(picks)*pitch+45
    im=Image.new('RGB',(1360,h),PAGE)
    pen=ImageDraw.Draw(im)
    text(pen,30,41,title,34,WINE,True,max_width=900)
    text(pen,1330,41,'同机位实渲     /     每像素 4 次采样',19,MUTED,anchor='rm')
    for i,label in enumerate(labels):
        text(pen,30+660*i,91,label,22,(WINE,TEAL)[i],True,max_width=640)
    detail=[]
    for j,(name,box,caption) in enumerate(picks):
        y=119+j*pitch
        images=[]
        for i,root in enumerate(folders):
            with Image.open(root/key/(name+'.jpg')) as pic:
                if box:
                    x0,y0,x1,y1=box
                    require(0<=x0<x1<=pic.width and 0<=y0<y1<=pic.height,'crop bounds')
                    pic=pic.crop(box)
                require(pic.width*9==pic.height*16,'aspect')
                images.append(np.array(pic,dtype=np.int16))
                im.paste(pic.resize((640,360),Image.Resampling.LANCZOS),(30+660*i,y))
        diff=np.abs(images[1]-images[0]).max(2)
        n=int((diff>12).sum())
        require(n>50,'no visible difference for '+name)
        text(pen,30,y+381,caption,19,TEAL,max_width=1115)
        text(pen,1330,y+381,'局部' if box else '全幅',18,MUTED,anchor='rm')
        detail.append(dict(frame=name,crop=list(box) if box else None,change_gt12=n,
                           images=[r['pictures'][name+'.jpg'] for r in records]))
    text(pen,30,h-31,foot,18,MUTED,max_width=1300)
    page=plate(im,out/filename)
    page['size']=list(page['size'])
    log=dict(page=page,frames=detail,code=digest(Path(__file__)),
             renders=[digest(root/(key+'.json')) for root in folders])
    write(out/'index.json',log)
    require(read(out/'index.json')==log,'plate index')
    print(page,flush=True)
