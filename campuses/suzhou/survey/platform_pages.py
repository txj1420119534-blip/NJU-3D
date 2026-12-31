"""Review four west campus façades against the whole, unchanged N8 scene.

Re-evaluate both sets of rays. All coordinates on the small diagram are in
the library frame. Positive Y is *nearly* north. The north arrow corrects it.
"""
from argparse import ArgumentParser
from math import sin,cos
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'guide')]
from platform_banks import GRID,SCREENS,W,verify,identity,read_model,require,MODEL,SCENE
from platform_cameras import station,inspect,write,digest,envelope
from library_frame import W as LW,D as LD
from paired import text,plate,prepare,read,TEAL,WINE,PAGE,LINE,LIGHT,DARK,BRICK,MUTED

NUMBERS=range(17,21)
TITLES={17:'东 A',18:'东 B',19:'西 A',20:'西 B'}
MELON='#efbd50'


def norm(obj):
    return json.loads(json.dumps(obj,allow_nan=False))


def camera_line(c):
    values=[*c['eye'],*c['target'],c['lens'],c.get('ortho',0)]
    values.extend(c.get('offset',(0.,0.) if c.get('roll') else ()))
    if c.get('roll'):
        values.append(c['roll'])
    return ' '.join(map(str,values))+'\n'


def proof(base,out,cameras,layout):
    d=read(out/'run.json')
    keys=d['frames']
    require(d['source_sha256']==digest(base/'campus.json') and not d['motion']
            and d['stills']=='jpg' and not d['crf'] and d['threads']==1
            and keys==list(cameras) and list(d['rgb24_sha256'])==keys,'views')
    require((out/'camera.txt').read_text()==''.join(camera_line(cameras[k]) for k in keys)
            and digest(out/'layout.txt')==layout,'camera ray inputs')
    for k in keys:
        with Image.open(out/(k+'.jpg')) as im:
            require(im.size==(d['width'],d['height']) and im.mode=='RGB','format')
            im.verify()
    return d


def check(site,tool,outer,lanes,stills,root):
    identity(site)
    data,blocks=read_model(site)
    with TemporaryDirectory(dir=root) as t:
        tmp=Path(t)/'layout.txt'
        prepare(site,tmp,data)
        layout=digest(tmp)
    raw=read(outer/'geometry.json')
    exact=read(lanes/'audit.json')
    for is_lane,bank,rec in [(False,outer,raw),(True,lanes,exact)]:
        name,code,record,images,field,report,tag=(
            ('Lane','platform_banks.py','receipt.json','output','audit','audit.json','views')
            if is_lane else
            ('Outer','platform_cameras.py','render.json','images','source','geometry.json','cameras'))
        require(rec['code']==digest(HERE/code) and rec['scene']==SCENE and rec['mesh']==MODEL,'origin')
        if is_lane:
            require(rec['imports']==raw['code'],'mixed projections')
        captured=read(bank/record)
        require(captured['tool']==digest(tool) and captured[field]==digest(bank/report),'render input')
        model=bank/'model'
        views=bank/'views'
        shots=rec[tag]
        require(list(shots)==[name+str(i) for i in NUMBERS],'camera set')
        require((model/'mesh.bin').samefile(site/'mesh.bin') and not shots.keys()&data['cameras'].keys()
                and read(model/'campus.json')==dict(data,cameras=data['cameras']|shots),'model differs')
        files=[k+'.jpg' for k in shots]+['layout.txt','camera.txt','run.json']
        require(captured[images]=={f:digest(views/f) for f in files},'image set')
        run=proof(model,views,shots,layout)
        settings=[run[k] for k in ('width','height','spp','sun','ambient','exposure')]
        require(settings==([1280,720,9] if is_lane else [640,360,3])+[.82,1.26,1.073],'sampling')
    cameras={f'At{k:02}':data['cameras'][f'At{k:02}'] for k in range(1,60)}
    d=proof(site,stills,cameras,layout)
    require((d['width'],d['height'],d['spp'])==(1280,720,9),'walk view')
    checks={}
    for i in NUMBERS:
        a='Outer'+str(i)
        b='Lane'+str(i)
        shot,targets=station(i)
        original=inspect(data,blocks,shot,targets)
        front,results=verify(i,data,blocks)
        require(norm([shot,original])==[raw['cameras'][a],raw['subjects'][a]],a)
        require(norm([front,results])==[exact['views'][b],exact['results'][b]],b)
        require(results['marked']==len(results['first'])==28,'miss')
        beyond=[j for j,v in enumerate(results['first']) if v['depth_m']>11.]
        require(all(results['first'][j]['material']=='clear' and j%4==3 for j in beyond)
                and beyond==([] if i==19 else [3]),'review deep hit')
        paths=[outer/'views'/(a+'.jpg'),lanes/'views'/(b+'.jpg'),stills/f'At{i}.jpg']
        arrival=data['meta']['arrivals'][str(i)]
        require(arrival['key']==f'At{i}' and
                abs(cameras[f'At{i}']['eye'][2]-arrival['level']-1.63)<1e-5,'walking height')
        expected=[{'research_3':22},{'public_18':1},{'research_4_b':23},
                  {'leaf_2_l1':1,'public_20':1}]
        require(original['blocked']==expected[i-17],'check occlusion text')
        checks[str(i)]=dict(label=TITLES[i],outer=original['clear'],occluders=original['blocked'],
             arrival=arrival,
             first=results['marked'],rear=beyond,xz=results['xz'],hits=results['first'],
             local_eye=results['local_eye'],sign=results['sign'],screen=SCREENS[i],
             cameras=[shot,front,cameras[f'At{i}']],images={f.name:digest(f) for f in paths})
    identity(site)
    return checks

def clip(im,path,x,y,w,h):
    with Image.open(path) as src:
        require(src.width*h==w*src.height,'frame ratio')
        im.paste(src.resize((w,h),Image.Resampling.LANCZOS),(x,y))


def base(heading,subtitle,page):
    im=Image.new('RGB',(2272,1572),PAGE)
    g=ImageDraw.Draw(im)
    text(g,64,46,'南京大学苏州校区     /     西区     /     公共科研平台',23,WINE,True)
    text(g,2208,46,f'建筑核对     /     N8      ·      {page}    /    2',22,MUTED,False,500,'rm')
    g.line((64,82,2208,82),fill=LINE,width=2)
    text(g,64,143,heading,47,DARK,True,1430)
    text(g,64,204,subtitle,25,MUTED,False,2056)
    return im,g


def radial(g,p,r,fill):
    x,y=p
    g.ellipse((x-r,y-r,x+r,y+r),fill=fill)


def fronts(checks,views):
    im,g=base('四座平台的外立面','相机在各自楼间空隙内。画幅横宽均为 88 米，立面保持原始方向。A 从南看，B 从北看。',1)
    x0,y0=1912,136
    bar=round(10*1056/W)
    g.line((x0,y0,x0+2*bar,y0),fill=DARK,width=5)
    for j in range(3):
        x=x0+j*bar
        g.line((x,y0-7,x,y0+7),fill=DARK,width=3)
        text(g,x,y0+28,str(10*j)+(' m' if j==2 else ''),19,DARK,False,90,'mm')
    for i in NUMBERS:
        c=checks[str(i)]
        _,width,_,_,height,_=c['screen']
        east=i<19
        x=64+1088*(i%2==0)
        y=260+599*(not east)
        heading=f"{i}    {c['label']}    /    "+('北面' if i%2==0 else '南面')
        text(g,x,y+14,heading,29,WINE,True,390)
        text(g,x+1056,y+14,f'顶屏宽约 {abs(width):.1f} m      上沿 Z 约 {height:.1f} m',21,MUTED,False,584,'rm')
        # The source plane covers Z=-10.25 to 39.25. Clip the page,
        # never the source, at the local zero line to omit below-grade rods.
        k=1056/W
        require(k==12 and c['local_eye'][2]==14.5,'line scales')
        top=int(round((14.5+W*9/32)*k))
        z=y+53
        with Image.open(views/f'Lane{i}.jpg') as snap:
            pic=snap.resize((1056,594),Image.Resampling.LANCZOS)
            im.paste(pic.crop((0,0,pic.width,top)),(x,z))
        g.line((x,z+top,x+1055,z+top),fill=TEAL,width=3)
        text(g,x,z+top+28,'Z  0.00 m',18,TEAL,True,166)
        for j in c['rear']:
            X,Z=c['xz'][j]
            tx=round(x+528+c['sign']*(X-c['local_eye'][0])*k)
            ty=round(z+top-Z*k)
            radial(g,(tx,ty),10,DARK)
            radial(g,(tx,ty),7,MELON)
        msg=('底层一道视线穿过前开口' if c['rear'] else '28 道视线均在前段命中')
        text(g,x+1056,z+top+28,msg,19,MUTED,False,660,'rm')
    g.line((64,1460,2208,1460),fill=LINE,width=2)
    radial(g,(78,1508),11,DARK)
    radial(g,(78,1508),8,MELON)
    text(g,112,1508,'黄点标记先遇后排玻璃的 3 处视线。绿线为模型零标高，以下不列。顶屏尺寸和楼高取自估算模型，未实测。',23,DARK,False,2040)
    return im


def local(g,ox,oy,s,c,selected):
    from platform_cameras import world
    from platform_banks import rotation
    def pos(x,y):
        return ox+x*s,oy-y*s
    def box(x,y,X,Y,fill):
        a,b=pos(min(x,X),max(y,Y))
        e,f=pos(max(x,X),min(y,Y))
        g.rectangle((a,b,e,f),fill=fill)
    box(-LW/2,-LD/2,LW/2,LD/2,'#e3e2d9')
    text(g,ox,oy,'图书馆',18,MUTED,True,86,'mm')
    for j in NUMBERS:
        a,b,u,v,_,_=envelope(j)
        box(a,u,b,v,WINE if j==selected else '#b4bbb6')
        text(g,*pos((a+b)/2,(u+v)/2),str(j),16,'white' if j==selected else DARK,True,44,'mm')
    origin=np.array(world([0.,0.,0.]))
    for cam,r,colour in zip(c['cameras'],[8,9,8],[BRICK,TEAL,'#30558d'],strict=True):
        a,b=[(np.asarray(cam[k])-origin)[:2]@rotation(GRID) for k in ('eye','target')]
        v=b-a
        end=a+v/np.linalg.norm(v)*16.
        g.line([pos(*a),pos(*end)],fill=colour,width=4)
        radial(g,pos(*a),r+2,'white')
        radial(g,pos(*a),r,colour)
    dn=sin(GRID),cos(GRID)
    u,v=ox-226,oy-84
    g.line((u,v,u+dn[0]*46,v-dn[1]*46),fill=DARK,width=3)
    text(g,u,v-66,'北',17,DARK,True,44,'mm')
    g.polygon([(u,v-49),(u-6,v-33),(u+6,v-33)],fill=DARK)
    length=50*s
    g.line((ox-226,oy+143,ox-226+length,oy+143),fill=DARK,width=3)
    text(g,ox-225,oy+121,'50 m',16,DARK,False,74)


def approaches(checks,outer,stills):
    im,g=base('从连桥到楼间','每列保留原画幅。右图按图书馆局部坐标绘制，点为相机，短线指向视线方向。仅标楼体范围。',2)
    for x,col,key in [(64,'#30558d','编号起点   /   眼高 1.63 米'),(608,BRICK,'楼外斜视   /   眼位 Z 31.50 米'),(1152,TEAL,'楼间正交   /   眼位 Z 14.50 米')]:
        radial(g,(x+11,265),9,col)
        text(g,x+36,265,key,23,DARK,True,482)
    text(g,1694,265,'连桥标高与斜视遮挡',23,DARK,True,481)
    for i in NUMBERS:
        c=checks[str(i)]
        z=299+308*(i-17)
        clip(im,stills/f'At{i}.jpg',64,z,512,288)
        clip(im,outer/f'Outer{i}.jpg',608,z,512,288)
        g.rectangle((1152,z,1663,z+287),fill=LIGHT)
        local(g,1391,z+145,1.29,c,i)
        text(g,1694,z+39,f"{i}    {c['label']}    /    "+c['arrival']['title'],28,WINE,True,506)
        text(g,1694,z+95,'脚下 Z  '+format(c['arrival']['level'],'.3f')+' m',23,DARK,False,490)
        text(g,1694,z+149,f"斜视无提前遮挡   {c['outer']} / 28",23,DARK,False,503)
        text(g,1694,z+203,'平行线先遇本栋   28 / 28',23,TEAL,True,483)
        desc={17:'科研楼 3 遮住 22 点',18:'本栋凸出部分遮住 1 点',
              19:'科研楼 4 乙部遮住 23 点',20:'近树与本栋各遮住 1 点'}
        text(g,1694,z+257,desc[i],21,MUTED,False,494)
    return im


def build(a):
    a.out.mkdir()
    checks=check(a.site,a.tool,a.outer,a.lanes,a.stills,a.out)
    imgs=[]
    for name,im in [('Fronts',fronts(checks,a.lanes/'views')),
                    ('Ways',approaches(checks,a.outer/'views',a.stills))]:
        imgs.append(plate(im,a.out/(name+'.jpg')))
    rep=dict(mesh=MODEL,scene=SCENE,code=digest(Path(__file__)),tool=digest(a.tool),
             source=[digest(a.outer/'geometry.json'),digest(a.lanes/'audit.json')],
             width_m=W,grid_rad=GRID,surveys=checks,pages=imgs)
    write(a.out/'results.json',rep)
    require(read(a.out/'results.json')==norm(rep),'readback')
    print('reviewed',sum(c['first'] for c in checks.values()),imgs)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','tool','outer','lanes','stills','out'):
        cli.add_argument(key,type=Path)
    build(cli.parse_args())
