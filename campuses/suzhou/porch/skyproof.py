"""Publish matched campus views and source-space residuals, without source images."""
import argparse
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import sys

from PIL import Image,ImageDraw,ImageFont
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from skyviews import Audit,gates,digest
from ridgeline import LEFT,RIGHT,EAST,RIDGE

SETS=[
    ('crest',['LinkG08','LeftG08','RightG08'],1452,968,9),
    ('hill',['AboveA09','SightA09'],1350,610,9),
    ('outer',['EastBank','CanalRows','RidgeToday','SouthBend'],1122,748,6)]


def read(path):
    return json.loads(path.read_text())


def require(cond,why):
    if not cond:raise ValueError(why)


def collect(before,after,trial,report):
    cameras=None
    positions={}
    runs={}
    frames={}
    for key,site,name in [('old',before,'pre'),('new',after,'now')]:
        linked=report['comparisons'][key]
        model=read(site/'splice.json')
        require(not model['preview'] and
                model['mesh']==linked['mesh']==digest(site/'mesh.bin') and
                model['catalogue']==linked['scene']==digest(site/'campus.json'),'stale comparison')
        shots=json.loads(json.dumps(gates(Audit(site))))
        if cameras is None:cameras=shots
        require(shots==cameras and all(shots[k]==v for k,v in report['cameras'].items()),'changed gate')
        for group,tags,w,h,spp in SETS:
            root=trial/(name+'-'+group)
            met=read(root/'source.json')
            src=root/'site'
            require(met==dict(mesh=linked['mesh'],catalogue=linked['scene'],gates=shots) and
                    digest(src/'mesh.bin')==linked['mesh'] and
                    read(src/'campus.json')==dict(read(site/'campus.json'),cameras=shots),root)
            render=root/'images'
            run=read(render/'run.json')
            valid=dict(frames=tags,width=w,height=h,spp=spp,sun=1.,ambient=1.,exposure=1.,
                       motion=False,stills='png',source_sha256=digest(src/'campus.json'))
            require(all(run[k]==v for k,v in valid.items()),render)
            marks=digest(render/'camera.txt')
            require(marks==positions.setdefault(group,marks),'moved view')
            runs[root.name]=run
            for k in tags:
                with Image.open(render/(k+'.png')) as im:
                    require(im.mode=='RGB' and im.size==(w,h) and
                            sha256(im.tobytes()).hexdigest()==run['rgb24_sha256'][k],k)
                    frames.setdefault(k,[]).append(im.copy())
    differences={}
    for k,(old,new) in frames.items():
        delta=np.abs(np.asarray(old,dtype=np.int16)-np.asarray(new,dtype=np.int16)).max(axis=2)
        n=int(np.count_nonzero(delta>=16))
        require(n>0 or k=='SightA09','missing change '+k)
        differences[k]=dict(changed=int(np.count_nonzero(delta)),contrast16=n)
    for pair in report['comparisons'].values():
        for key,marks in [('left',LEFT),('right',RIGHT),('air',EAST),('raised',EAST)]:
            view=pair['views'][key]
            require([row[:2] for row in view['columns']]==[list(e) for e in marks.items()],key)
            if key in ('left','right'):
                rms=sqrt(sum((a-b)**2 for _,a,b,*_ in view['columns'])/len(marks))
                require(round(rms,3)==view['difference']['rms_px'],'wrong distance')
    return frames,dict(cameras=cameras,requests=positions,runs=runs,differences=differences)


INK='#1d3038'
TEAL='#096f6a'
RED='#963245'
LIGHT='#465b65'
GREY='#c9d1ce'


class Plate:
    def __init__(self,images,font,title,subtitle,number,height):
        self.im=Image.new('RGB',(1568,height),'#f7f6f1')
        self.g=ImageDraw.Draw(self.im)
        self.font=font
        self.images=images
        self.h=height
        self.text(42,29,title,44)
        self.text(1526,41,'苏州校区    /    远景核查    0'+str(number)+'   ·   03',22,RED,'rt')
        self.text(43,97,subtitle,22)
        self.g.line((42,141,1526,141),fill=GREY,width=2)
        self.text(42,height-42,'NJU-3D     苏州 01     /     SJ01  整校实渲',18,LIGHT)
        self.text(1526,height-42,'左列   修订前       ·       右列   修订后',18,LIGHT,'rt')

    def text(self,x,y,txt,size=23,tone=INK,anchor='lt'):
        font=ImageFont.truetype(self.font,size,index=2)
        box=self.g.textbbox((x,y),txt,font=font,anchor=anchor)
        require(box[0]>10 and box[2]<1558 and box[3]<self.h-7,txt)
        self.g.text((x,y),txt,fill=tone,font=font,anchor=anchor)

    def pair(self,y,key,title,comment=''):
        self.text(42,y,key,23,TEAL)
        self.text(236,y,title,23)
        self.text(1526,y+2,comment,20,LIGHT,'rt')
        for j,img in enumerate(self.images[key]):
            h=round(img.height/img.width*732)
            self.im.paste(img.resize((732,h),Image.Resampling.LANCZOS),(42+752*j,y+42))
        return y+42+h

    def graph(self,x,y,name,side,stats):
        runs=[stats[k]['views'][side] for k in ('old','new')]
        labels=[p['difference']['rms_px'] for p in runs]
        vals=np.array([a[:3] for a in runs[0]['columns']])
        shift=vals[:,2]-vals[:,1]
        new=np.array([a[2]-a[1] for a in runs[1]['columns']])
        self.text(x,y,name+'   /   '+str(len(vals))+' 个采点',23)
        self.text(x+732,y+2,f'RMS    {labels[0]:.1f}   →   {labels[1]:.1f} px',20,TEAL,'rt')
        xx=np.linspace(x+90,x+700,len(new))
        for ticks in [-200,-100,0,100]:
            yy=y+188+ticks*.5
            self.text(x+62,yy,str(ticks),18,LIGHT,'rm')
            self.g.line((x+80,yy,x+715,yy),fill=LIGHT if not ticks else GREY,width=2)
        for points,tone in [(shift,RED),(new,TEAL)]:
            ps=[(float(t),float(y+188+d*.5)) for t,d in zip(xx,points)]
            self.g.line(ps,fill=tone,width=3)
            for a,b in ps:self.g.ellipse((a-4,b-4,a+4,b+4),fill=tone)
        self.text(xx[0],y+275,'x = '+str(vals[0,0]),18,LIGHT)
        self.text(xx[-1],y+275,'x = '+str(vals[-1,0])+' px',18,LIGHT,'rt')

    def save(self,out,job,key):
        path=out/(key+'.jpg')
        self.im.save(path,quality=91,subsampling=0,optimize=True)
        job[key]=digest(path)

def build(before,after,trial,profile,out,font):
    report=read(profile)
    images,job=collect(before,after,trial,report)
    job['profile']=digest(profile)
    old,new=[report['comparisons'][s]['views'] for s in ('old','new')]
    counts=lambda k:new[k]['at_marks'].get(RIDGE,0)
    require(new['air']['at_marks']==old['air']['at_marks']=={'dorm_27_d':16} and
            new['air']['centre_part']=='dorm_27_d','A09 occluder')
    out.mkdir()
    p=Plate(images,font,'入口两侧的山脊','G08    /    同一全景相机与两个局部视窗。校内几何、相机和曝光保持不变。',1,1956)
    y=p.pair(166,'LinkG08','南雍楼及两侧远景','全幅视野，向东南')
    y=p.pair(y+32,'LeftG08','东侧水系尽端及科创大厦',
             f'19 个采点中 {counts("left")} 个看到山脊')
    y=p.pair(y+32,'RightG08','东侧山体和玻璃厅后方',
             f'14 个采点中 {counts("right")} 个看到山脊')
    p.text(42,y+35,'校外建筑高度与层数仍为估算，左侧高层只在环境尺度上参与遮挡。采点误差及第二组相机见下页。',22,LIGHT)
    p.save(out,job,'skyline')
    p=Plate(images,font,'早期航拍机位的遮挡',
            'A09    /    从宿舍和交流中心外缘估计机位，再检查近期模型的遮挡。暗色视野为宿舍墙面。',2,1514)
    y=p.pair(166,'SightA09','历史机位，模型 Z = 33.05 m',
             f'27 号甲栋挡住 16 处，中心视线前向深度 {new["air"]["centre_depth_m"]:.2f} m')
    y=p.pair(y+34,'AboveA09','对照机位，仅将 Z 提到 56 m',
             f'16 列视线中 {counts("raised")} 列看到山脊')
    p.text(42,y+47,'G08   /   采点处的轮廓偏差',29)
    p.text(1186,y+49,'●   修订前',22,RED)
    p.text(1379,y+49,'●   修订后',22,TEAL)
    p.g.line((42,y+94,1526,y+94),fill=GREY,width=2)
    for i,(label,side) in enumerate([('画面左侧','left'),('画面右侧','right')]):
        p.graph(42+i*752,y+120,label,side,report['comparisons'])
    p.text(42,y+448,'纵轴为原图中的像素差，向下为正，零线对应照片轮廓。横轴从左至右，采点之间的折线仅作引导。',20,LIGHT)
    p.save(out,job,'sky-gates')
    p=Plate(images,font,'水系两岸与校外住区','沿水岸、住区和西侧鸟瞰检查建筑高低与山体远近。远景体量按公开资料推定。',3,2540)
    y=p.pair(166,'EastBank','东侧水道及低层组团','保留河沟间距和内部道路')
    y=p.pair(y+36,'CanalRows','东南侧住区','按多时相卫星影像复核行列')
    y=p.pair(y+36,'RidgeToday','西侧山地上空','通往教学区的视线')
    y=p.pair(y+36,'SouthBend','东西两区与庄里山','山体取自地表高程数据，包含林冠的影响')
    p.text(42,y+30,'校园以外的房屋与绿化用于远观。各自的屋顶、进深、层高、外窗和立面均未逐栋实测。',22,LIGHT)
    p.save(out,job,'sky-houses')
    with (out/'review.json').open('x') as f:
        f.write(json.dumps(job,indent=1,ensure_ascii=False,allow_nan=False)+'\n')
    print(job['differences'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('before','after','trial','profile','out'):p.add_argument(key,type=Path)
    p.add_argument('--font',default='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    build(**vars(p.parse_args()))
