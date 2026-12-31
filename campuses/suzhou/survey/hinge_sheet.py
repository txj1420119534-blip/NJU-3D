"""Select a matched full view and details. Inputs are campus renders, never F video."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from flight_sheet import Image,ImageDraw,read,text,plate,TEAL,WINE,PAGE,MUTED
from revision import digest,require,write
from hinge_views import cameras
from hill_views import LIT

LEFT='47c94fdcf86debcc7ad5183a6734663ce3e715cf8c1f9d3ba5ebc593a940853e'
RIGHT='8e68f6bd9df0222af8a59c8ce162cd9124e685958dd83937bb3395c263e642a7'
FRAMES=[(35,None,'F35   桥北的草坡'),(0,(480,0,960,270),'F00   阶梯上方'),
        (22,(480,102,960,372),'F22   桥底回折'),(35,(608,0,960,198),'F35   檐下开窗')]


def check(folder,key,mesh):
    poses,size=cameras(key,None)
    rec=read(folder/(key+'.json'))
    path=folder/key
    run=read(path/'run.json')
    require(rec['poses']==poses and rec['size']==size==[960,540] and
            rec['assembly']['mesh']==mesh and run['spp']==4 and not run['motion'] and
            run['frames']==list(poses) and
            [run[k] for k in ('sun','ambient','exposure')]==list(LIT),'render')
    for name,h in rec['pictures'].items():
        require(Path(name).name==name and digest(path/name)==h,'render file')
    return rec


def make(approach,field,right,out):
    early=check(approach,'approach',LEFT)
    late=check(field,'field',LEFT)
    both=check(right,'fold',RIGHT)
    require(early['gate']==late['gate']==both['gate'] and
            early['assembly']==late['assembly'],'lighting and assembly')
    require(all(both['poses'][k]==v for rec in (early,late) for k,v in rec['poses'].items()),
            'fixed camera')
    size=both['size']
    def before(i):return approach/'approach' if i<25 else field/'field'
    def left_hash(i):return (early if i<25 else late)['pictures'][f'Lawn{i:02}.jpg']
    def right_hash(i):return both['pictures'][f'Lawn{i:02}.jpg']
    out.mkdir()
    height=120+len(FRAMES)*(360+29)+40
    im=Image.new('RGB',(1360,height),PAGE)
    g=ImageDraw.Draw(im)
    text(g,30,40,'南雍楼   /   连桥两侧的折窗',33,WINE,True)
    text(g,1330,40,'同机位实渲      4 样本 / 像素',21,MUTED,anchor='rm')
    for x,t,c in ((30,'斜窗版    上窗以斜条分格',WINE),(690,'折窗版    菱格、外翻小窗和薄檐',TEAL)):
        text(g,x,91,t,23,c,True)
    y=120
    data=[]
    for frame,box,label in FRAMES:
        name=f'Lawn{frame:02}.jpg'
        views=[]
        h=360
        for j,path in enumerate((before(frame),right/'fold')):
            with Image.open(path/name) as photo:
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
                         sources=[q(frame) for q in (left_hash,right_hash)]))
        y+=h+29
    text(g,30,height-28,'首行为完整画幅，其余三行等比取景。树池和相机未动。折线、外翻角度及檐口厚度为估计值。',18,MUTED)
    page=plate(im,out/'hill-hinge.jpg')
    page['size']=list(page['size'])
    doc=dict(page=page,frames=data,code=digest(Path(__file__)))
    write(out/'index.json',doc)
    require(read(out/'index.json')==doc,'plate record')
    print(page,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('approach','field','right','out'):cli.add_argument(k,type=Path)
    make(**vars(cli.parse_args()))
