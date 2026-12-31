"""Select a matched full view and details. Inputs are campus renders, never F video."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from flight_sheet import Image,ImageDraw,read,text,plate,TEAL,WINE,PAGE,MUTED
from revision import digest,require,write
from prism_views import cameras
from hill_views import LIT

MODELS=['0beec36b3b2e97b96c0c4faaf0de71de98b02daa154db776745449ae6ce365be',
        '47c94fdcf86debcc7ad5183a6734663ce3e715cf8c1f9d3ba5ebc593a940853e']
FRAMES=[(35,None,'F35   从天窗向北'),(29,(536,91,960,353),'F29   窗脚'),
        (65,(522,106,960,376),'F65   树影'),(75,(520,151,960,422),'F75   近树后方')]


def make(left,right,out):
    records=[]
    poses,size=cameras('field')
    for path,mesh in zip((left,right),MODELS,strict=True):
        rec=read(path/'field.json')
        run=read(path/'field/run.json')
        require(rec['poses']==poses and rec['size']==size and rec['assembly']['mesh']==mesh and
                run['spp']==4 and run['frames']==list(poses) and
                [run[k] for k in ('sun','ambient','exposure')]==list(LIT),'render')
        for name,h in rec['pictures'].items():
            require(Path(name).name==name and digest(path/'field'/name)==h,'render file')
        records.append(rec)
    require(records[0]['gate']==records[1]['gate'] and
            records[0]['pictures']['camera.txt']==records[1]['pictures']['camera.txt'],'poses')
    out.mkdir()
    height=120+sum(360+29 if box is None else 395+29 for _,box,_ in FRAMES)+40
    im=Image.new('RGB',(1360,height),PAGE)
    g=ImageDraw.Draw(im)
    text(g,30,40,'南雍楼   /   草坡与斜窗',33,WINE,True)
    text(g,1330,40,'同机位实渲      4 样本 / 像素',21,MUTED,anchor='rm')
    for x,t,c in ((30,'长树池版    等里程分格',WINE),(690,'斜窗版    主压条沿坡错位',TEAL)):
        text(g,x,91,t,23,c,True)
    y=120
    data=[]
    for frame,box,label in FRAMES:
        name=f'Lawn{frame:02}.jpg'
        views=[]
        h=360 if box is None else 395
        for j,path in enumerate((left,right)):
            with Image.open(path/'field'/name) as photo:
                require(list(photo.size)==size,'photo size')
                photo=photo.crop(box) if box else photo
                views.append(np.array(photo,dtype=np.int16))
                width=round(photo.width*h/photo.height)
                require(abs(width-640)<3,'aspect')
                x=30+j*660
                im.paste(photo.resize((width,h),Image.Resampling.LANCZOS),(x,y))
        n=int((np.abs(views[1]-views[0]).max(2)>12).sum())
        require(n>1000,'small difference')
        g.rectangle((30,y-1,212,y+34),fill=WINE)
        text(g,121,y+16,label,17,PAGE,True,anchor='mm')
        data.append(dict(name=name,bounds=list(box) if box else None,change_gt12=n,
                         sources=[q['pictures'][name] for q in records]))
        y+=h+29
    text(g,30,height-28,'首行为完整画幅，其余三行等比取景。树池和相机未动。压条、折角及玻璃反射均为模型推定。',18,MUTED)
    page=plate(im,out/'hill-prism.jpg')
    page['size']=list(page['size'])
    doc=dict(page=page,frames=data,code=digest(Path(__file__)))
    write(out/'index.json',doc)
    require(read(out/'index.json')==doc,'plate record')
    print(page,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('left','right','out'):cli.add_argument(k,type=Path)
    make(**vars(cli.parse_args()))
