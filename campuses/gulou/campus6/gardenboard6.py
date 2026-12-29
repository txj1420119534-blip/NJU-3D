"""Lay out two independent render passes in their fitted 90° camera frames."""
from pathlib import Path
import argparse,hashlib,json,math,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest


def read(root,key):
    rec=json.loads((root/(key+'.json')).read_text(encoding='utf8'))
    file=root/(key+'.png')
    im=Image.open(file)
    if (rec['sha256']!=digest(file) or im.size!=(rec['side'],rec['side']) or
            hashlib.sha256(im.tobytes()).hexdigest()!=rec['rgb']):raise ValueError(key)
    return im,rec


def marks(rec):
    fit=rec['survey']
    d=np.concatenate(list(fit['control'].values()))
    e=np.concatenate(list(fit['held'].values()))
    a,b=(float(np.sqrt(np.mean(np.sum(x**2,axis=1)))) for x in [d,e])
    if abs(a-fit['rms_px'])>.01:raise ValueError('Camera report')
    return a,b


def pull(o):
    w=680
    page=Image.new('RGB',(2*w+132,1356),'#161e1e')
    draw=ImageDraw.Draw(page)
    def text(x,y,s,size=22,ink='#e6e3d9',serif=False):
        font='NotoSerifCJK-Bold.ttc' if serif else 'NotoSansCJK-Regular.ttc'
        f=ImageFont.truetype('/usr/share/fonts/opentype/noto/'+font,size,index=2)
        if draw.textbbox((x,y),s,font=f)[2]>page.width-24:raise ValueError(('Overflow',s))
        draw.text((x,y),s,font=f,fill=ink)
    accent='#dfb06e'
    pale='#b8c3bb'
    text(53,34,'鼓楼    /    走进拉贝旧居',42,serif=True)
    text(1210,51,'GULOU    ·    06',27,accent)
    text(56,109,'两次独立反求机位   /   水平视角 90°   /   参照南京大学校园全景 VR08 与基建处图录 51a',23,pale)
    values=[]
    for i,root in enumerate([o.base,o.corrected]):
        x=54+i*(w+24)
        front,d=read(root,'front')
        v=marks(d)
        values.append(v)
        text(x,182,['01     原住宅与补建庭院','02     按南立面、平面和现场全景校正'][i],24,accent)
        page.paste(front.resize((w,w),Image.Resampling.LANCZOS),(x,231))
        text(x,934,'入口与檐角   %.1f px        灯柱、楼板与台阶   %.1f px'%v,21)
        for k,key in enumerate(['niche','gate']):
            view,info=read(root,key)
            if d['source']!=info['source']:raise ValueError('Different negative')
            view=view.resize((334,334),Image.Resampling.LANCZOS)
            page.paste(view.crop((0,54,334,290)),(x+k*346,997))
    text(56,1259,'数值为 768 像素参照图上的平面投影均方根误差，不能换算成现场测量精度。侧图分别朝西、朝东。',20,pale)
    text(56,1297,'院界、陈设和雕塑轮廓含推定。全部画面由三维模型渲染。                                  © OpenStreetMap contributors  ·  ODbL 1.0',18,pale)
    with o.out.open('xb') as f:page.save(f,format='JPEG',quality=95,subsampling=0)
    print(o.out,values,digest(o.out))


def reopened(o):
    roots=(o.base,o.corrected)
    data=[json.loads((root/'reopened.json').read_text()) for root in roots]
    if (data[0]['source']!=data[1]['source'] or any(
          r['meshes']!=2348 or r['camera_frames']!=90 or r['max_position_m']>.0002 for r in data)
          or len(data[1]['house_only'])!=8 or 'house_only' in data[0]):
        raise ValueError('Use the same Rabe import for both reviews')
    page=Image.new('RGB',(1728,1990),'#f4f1e9')
    draw=ImageDraw.Draw(page)
    def label(x,y,msg,size=23,col='#183431',bold=False):
        font='NotoSerifCJK-Bold.ttc' if bold else 'NotoSansCJK-Regular.ttc'
        f=ImageFont.truetype('/usr/share/fonts/opentype/noto/'+font,size,index=2)
        if draw.textbbox((x,y),msg,font=f)[2]>page.width-28:raise ValueError(msg)
        draw.text((x,y),msg,font=f,fill=col)
    label(53,26,'拉贝旧居    /    院内与院外',43,bold=True)
    label(1256,50,'GULOU     06       /       GLB     ·     CYCLES',22)
    label(53,100,'同一份房屋与院落实例在 Blender 中重新导入。上排保留庭院，下方四幅单独检查房屋几何。',23)
    for i,(name,subtitle) in enumerate(zip(
        ['film','south','south','east','roof','rear'],
        ['电影机位    F1960','从南向北    /    院墙和树冠','南面    /    门廊与阳台','东面    /    侧窗与后翼',
         '西南上空    /    坡屋面和天窗','东北上空    /    后门和烟囱'])):
        j=int(i>1)
        root=roots[j]
        p=root/(name+'.png')
        rec,=[q for q in data[j]['pictures'] if q['file']==p.name]
        if digest(p)!=rec['sha256']:raise ValueError(name)
        x=54+i%2*820
        y=[161,161,565,565,1221,1221][i]
        label(x,y,f'{i+1:02}    '+subtitle,23,'#8f512b')
        with Image.open(p) as raw:
            ratio=3/4 if j else 27/64
            if raw.height!=raw.width*ratio or raw.width<800:raise ValueError(name)
            photo=raw.convert('RGB').resize((800,int(800*ratio)),Image.Resampling.LANCZOS)
            page.paste(photo,(x,y+41))
    label(54,1890,'背面、院界、内装及材料颜色含推定。交换件以平涂材质检查轮廓，未携带摄影光场。',21)
    label(54,1927,'© OpenStreetMap contributors   ·   ODbL 1.0       /       建筑参考南京大学基本建设处图录 51a、50b 和学校全景 VR08',20)
    with o.out.open('xb') as f:page.save(f,format='JPEG',quality=94,subsampling=0)
    print(o.out,digest(o.out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('base','corrected','out'):p.add_argument(name,type=Path)
    p.add_argument('--imports',action='store_true')
    o=p.parse_args()
    (reopened if o.imports else pull)(o)
