"""True scale A3 drawings from the original 35 or expanded 48 model cuts."""
import argparse
import csv
from math import cos,sin,degrees
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cuts import sha,put
from dxf import read as source_lines,load
from schedule import EDITIONS,ENTRANCE,building
import entry_pages
from ink import (Press,INK,BODY,NOTE,TEAL,RED,GOLD,PAPER,WHITE,LIGHT,PALE,require)

# Visual hierarchy is not a structural classification. It describes what
# the model depicts and retains even the short treads and window mullions.
KEY={
 'car':('#94a09e',.102),'detail':('#82918e',.105),'plants':('#789166',.10),
 'water':('#397c99',.18),'solid':(INK,.135),'glass':('#24848a',.135),
 'access':(RED,.185),'links':(RED,.205),'lift':(GOLD,.21)
}
SIGN={'nanyong':'08  /  南雍楼','library':'04  /  图书馆','canteen_17':'37  /  十七食堂',
      'tianshu':'09  /  天枢楼','wenzheng':'10  /  文正楼'}
PAGE={'nanyong':800,'library':550,'canteen_17':400,'tianshu':500,'wenzheng':275}
COURTS=[('west_north','西北院'),('west_mid','西中院'),('west_south','西南院'),
        ('ridge_light','中央光廊'),('east_north','东北院'),('east_mid','东中院'),('east_south','东南院')]
SHAFT={'west':'西廊','north':'东侧北翼','south':'东侧南翼','well':'下沉庭院','report':'报告厅',
       'library':'南厅','stacks':'北厅','seventeen':'北厅'}
LETTERS={'west':'W','north':'N','south':'S','well':'C','report':'H',
         'library':'S','stacks':'N','seventeen':'N'}
# The prose describes cut geometry only. No room, door or route is inferred
# from a line gap. It is especially easy to confuse the two basement labels.
READING={
 'N01':('对照下排座席与前区的门厅。','报告厅电梯记作 B2，沿 D1 查看座席的连续升高。'),
 'N02':('观察车库柱列、坡道与地面交通的关系。','这是车库地坪的参考面，没有单独的轿厢停靠。'),
 'N03':('在下沉庭院的 B1 看梯厅与室外边界。','报告厅后排的 B1 比这里高约 0.81 m。'),
 'N04':('从报告厅后区进入座席，前区在更低处。','前后区的相对高差约为 3.93 m，参看 D1。'),
 'N05':('七个编号对应步行导览中的庭院顺序。','向东越过山脊，可从东中院下方穿过。'),
 'N06':('对照西廊与坡顶教室所在的标高。','覆土坡面连续起伏，只在部分位置被平面切到。'),
 'N07':('查看采光槽两侧与悬梯出口的关系。','过街廊与四层连桥位于不同的标高。'),
 'N08':('两条横桥在这一层跨过中央山脊。','在 B1、B2 对照桥下的不同屋面高度。'),
 'N09':('五层教学翼仍然分立，中央花园在下方。','局部屋面设备及吊顶位置采用推定尺寸。'),
 'L01':('南北两个梯厅在局部同一条轴线上。','沿 E1 纵向查看两处楼板开口。'),
 'L02':('二层接入室外平台和走廊。','平台实际找坡和排水构造未实测。'),
 'L03':('观察平台、室外活动区和楼内交通的交接。','底图仅显示被水平面切到的边界。'),
 'L04':('由两侧梯厅转入上层阅览空间。','家具是为检验通行尺度而布置的重复单元。'),
 'L05':('阅览区与竖向楼梯、书架分开建模。','书架位置与藏书布置采用推定模数。'),
 'L06':('沿外层遮阳构件核查立面厚度。','局部遮阳与外窗节距参考外部摄影。'),
 'L07':('对照南北开间与核心筒的相对位置。','室内隔断、门位和座椅均可在模型中修改。'),
 'L08':('八层是本轮两座图书馆电梯的最高停站。','屋面和女儿墙高度单独示于 E1、E2。'),
 'C01':('首层两厅错位，中间留出通道。','沿 F1 斜向切开，查看平台与外檐。'),
 'C02':('两厅在二层由共用平台衔接。','外楼梯和北厅电梯分别在平台两侧接入。'),
 **entry_pages.NOTE
}


def read(src,book,spec):
    return entry_pages.tint(book,spec,source_lines(src,book,spec))


def signed(z):
    return ('±' if abs(z)<.0005 else '−' if z<0 else '+')+f'{abs(z):.3f}'


def scale_bar(p,x,y,den,n=20):
    w=n*1000./den
    for j in range(4):
        p.rect(x+j*w/4,y-1.8,w/4,1.8,INK if j%2==0 else PAPER,INK,.17)
    p.txt(x,y-3.3,'0',8.7,INK)
    p.txt(x+w,y-3.3,str(n)+' m',8.7,INK,anchor='r')


def north(p,x,y,a):
    # Grid north in the local frame, y inverted for the page.
    d=np.array([sin(a),-cos(a)])
    r=np.array([-d[1],d[0]])
    tip=np.array([x,y])+d*7.
    tail=np.array([x,y])-d*6.
    p.poly([tip,tail-r*2.6,[x,y]],INK,INK,.19)
    p.poly([tip,tail+r*2.6,[x,y]],PAPER,INK,.19)
    p.txt(x,y+12.1,'格网北',8.7,BODY,True,'c')


def title(p,code,name,extra):
    p.begin(code,name)
    p.txt(16,12,'NJU-3D    /    SUZHOU     01',9.5,RED,True)
    p.txt(77,12,'南京大学苏州校区    /    建筑模型平剖面',9,NOTE)
    p.txt(404,12,extra,9.7,BODY,True,'r',178)
    p.txt(16,26,name,23.7,INK,True,'l',310)
    p.txt(404,26,code,20.5,RED,True,'r',70)
    p.line(16,31,404,31,INK,.32)


def end(p,detail='校核用模型截线。层高、室内布置和构造含推定。',back='00'):
    p.line(16,278.5,404,278.5,LIGHT,.23)
    p.txt(16,287.6,'回封面' if back=='01' else '回目录',9.5,TEAL,True)
    p.link((14,282,33,291),back)
    p.txt(37,287.6,detail,9.25,BODY,limit=219)
    p.txt(372,287.6,'A3  ·  原大打印     /     长度单位 m     /     仅供模型校核',8.85,NOTE,False,'r')
    p.txt(404,288,f'{p.number:02d}',11,INK,True,'r')
    p.end()


def legend(p,x,y):
    for j,(name,tint) in enumerate([('实体',INK),('玻璃',KEY['glass'][0]),('楼梯及桥',RED),('电梯',GOLD)]):
        u=x+[0,31,62,104][j]
        p.line(u,y-1.3,u+7,y-1.3,tint,.68)
        p.txt(u+9.6,y,name,9.2,BODY)


def frame(s,dx,dy):
    def xyz(u,v):
        return (dx+s*u,dy-s*v)
    return xyz


def plate(p,drawing,pt,dim=False):
    lines,_,types=drawing
    xy=np.zeros_like(lines)
    xy[...,0],xy[...,1]=pt(lines[...,0],lines[...,1])
    require(xy[...,0].min()>7 and xy[...,0].max()<413 and
            xy[...,1].min()>32 and xy[...,1].max()<276,'drawing extends outside frame')
    for category,(color,width) in KEY.items():
        p.lines(xy[types==category].reshape(-1,4),'#768e94' if dim else color,
                width*(.77 if dim else 1.))


def grid(p,pt,x0,x1,y0,y1,pitch):
    grid=[]
    for i in range(x0,x1+1,pitch):grid.append((*pt(i,y0),*pt(i,y1)))
    for i in range(y0,y1+1,pitch):grid.append((*pt(x0,i),*pt(x1,i)))
    p.lines(grid,PALE,.135)
    p.line(*pt(0,y0),*pt(0,y1),LIGHT,.16,[1.3,1.7])
    p.line(*pt(x0,0),*pt(x1,0),LIGHT,.16,[1.3,1.7])
    x,y=pt(0,0)
    p.circle(x,y,1.1,PAPER,NOTE,.25)

def plan_frame(key):
    den=PAGE[key]
    s=1000./den
    if key=='nanyong':
        return frame(s,130+s*20,153-s*77),(-105,65,-170,15,20)
    if key=='library':
        return frame(s,130,153),(-60,60,-45,45,15)
    if key=='tianshu':
        return frame(s,130+s*18.,153),(-50,15,-50,53,10)
    if key=='wenzheng':
        return frame(s,130,153-s*2.5),(-28,28,-17,13,5)
    return frame(s,130+s*14.5,153+s*37),(-45,15,0,80,10)


def badge(p,x,y,s,fill):
    p.circle(x,y,3.22,fill,PAPER,.45)
    p.txt(x,y+1.08,s,8.4,WHITE,True,'c',5.6)


def plan(p,book,src,spec,index):
    code=spec['code']
    key=spec['asset']
    obj=book['assets'][key]
    z=spec['base']
    den=PAGE[key]
    pt,ranges=plan_frame(key)
    title(p,code,SIGN[key]+'    /    '+spec['title'],
          f'平面     ·     1 ∶ {den}     /     切面 Z = {signed(spec["value"])} m')
    grid(p,pt,*ranges)
    plate(p,read(src,book,spec),pt)
    if code=='N05':
        lookup={t['key']:t['xy'] for t in obj['courts']}
        for j,(k,name) in enumerate(COURTS,1):
            x,y=pt(*lookup[k])
            badge(p,x,y,str(j),TEAL)
    if key in ENTRANCE:
        for i,u,v,_ in entry_pages.PIN[code]:
            badge(p,*pt(u,v),str(i),TEAL)
    served=[]
    for shaft in obj['lifts']:
        levels=shaft['levels']
        if not any(abs(value-z)<.001 for value in levels):continue
        k=shaft['key']
        badge(p,*pt(*shaft['xy']),LETTERS[k],GOLD)
        served.append(LETTERS[k]+' '+SHAFT[k])
    north(p,238.5,48.,obj['anchor'][3])
    scale_bar(p,19.,268.,den,10 if key in ('canteen_17','wenzheng') else 20)
    p.line(251,39,251,270,LIGHT,.19)
    x=263
    p.txt(x,47,'读图位置',10,TEAL,True)
    p.txt(x,62,signed(z)+' m',22.25,INK,True)
    p.txt(402,61,'参考面  /  '+spec['label'],10.8,BODY,True,'r',59)
    for j,txt in enumerate(READING[code]):
        p.txt(x,74+j*6.7,txt,10.6,BODY,limit=138)
    p.line(x,88,403,88,LIGHT,.19)
    p.txt(x,97,'楼层索引',10,TEAL,True)
    p.txt(402,97,'点击可跳转',9,NOTE,anchor='r')
    levels=sorted([s for s in book['slices'] if s['asset']==key and s['axis']=='z'],
                  key=lambda s:-s['base'])
    pitch=8.8
    for i,item in enumerate(levels):
        active=item['code']==code
        y=108+i*pitch
        if active:p.rect(x-2,y-5.5,143,7.6,PALE)
        tint=TEAL if active else NOTE
        p.txt(x,y,item['code'],10.1,tint,True)
        p.txt(x+21,y,item['title'],10,INK,active)
        p.txt(366,y,signed(item['base']),9.6,tint,active,'r')
        p.txt(402,y,'切面  '+signed(item['value']),8.8,tint,anchor='r',limit=32)
        if not active:p.link((x-1,y-5,403,y+1.5),item['code'])
    if key=='canteen_17':
        p.txt(x,139,'沿河斜切    /    F1',10.2,RED,True)
        for j,tx in enumerate(('两座厅的轮廓随河岸错开。斜切坐标系从楼栋','坐标逆时针旋转 30.96°，同一张剖面穿过','北厅、连接平台与南厅。')):
            p.txt(x,149+j*6.3,tx,10.2,BODY,limit=137)
        p.link((x-1,132,403,164),'F1-F2')
    if key in ENTRANCE:
        for j,(view,cap) in enumerate(entry_pages.VIEWS[code]):
            p.image(book['photos'][view],x+72*j,133,67.2,37.8)
            p.txt(x+72*j,178,cap,9.55,BODY,limit=67)
    p.line(x,187,403,187,LIGHT,.19)
    p.txt(x,196,'平面定位' if key in ENTRANCE else '本参考面的停站',10,TEAL,True)
    if key in ENTRANCE:
        names='       '.join(str(i)+' '+label for i,_,_,label in entry_pages.PIN[code])
        p.txt(x,204.5,names,10,INK,limit=138)
    elif served:
        for j in range(0,len(served),3):
            p.txt(x,204.5+j*2.1,'      '.join(served[j:j+3]),10,INK,limit=137)
    else:p.txt(x,204.5,'没有相同高度的独立停站。',10,BODY)
    if code=='N05':
        for j,group in enumerate((list(enumerate(COURTS,1))[:4],list(enumerate(COURTS,1))[4:])):
            p.txt(x,220+j*6.2,'     '.join(str(i)+' '+title for i,(_,title) in group),9.35,TEAL,limit=139)
    elif key in ENTRANCE:
        pairs=('G1-G2','G3-G4') if key=='tianshu' else ('H1-H2','H3-H4')
        for j,(heading,target) in enumerate(zip(('沿纵向查看','沿横向查看'),pairs)):
            a=x+j*72
            p.txt(a,219,heading+'   '+target+'   →',9.55,RED,True,limit=65)
            p.link((a-1,213,a+65,221),target)
        p.txt(x,228,'青色圆点标示阅读位置。室内分隔和通行设施均含推定。',9.4,BODY,limit=139)
    else:
        p.txt(x,220,'金色字母表示停站位置，与截面上的门扇分开标记。',9.4,BODY,limit=139)
        p.txt(x,226.5,'断线也可能是切面离开了网格，不能据此推断通行。',9.4,BODY,limit=139)
    p.line(x,234,403,234,LIGHT,.19)
    legend(p,x,244)
    p.txt(x,256,f'原始截线 {spec["segments"]:,} 条     /     {code}.dxf',9.3,NOTE)
    p.txt(x,267,'查看剖切位置',10,RED,True)
    p.txt(402,267,index+'   →',10.1,RED,True,'r')
    p.link((x,261,403,270),index)
    end(p,'平面取参考面上方 1.21 m。细部颜色按模型构件分组。')


def keyplan(p,book,src,key,positions):
    # A full ground plan under the labelled plane limits. The axis labels
    # sit outside the plan and never displace the cuts themselves.
    code='K'+str(1+EDITIONS[book['version']].index(key))
    ground={'nanyong':'N05','library':'L01','canteen_17':'C01',
            'tianshu':'T01','wenzheng':'W01'}[key]
    data=next(v for v in book['slices'] if v['code']==ground)
    title(p,code,SIGN[key]+'    /    剖切位置',
          f'首层底图     ·     1 ∶ {PAGE[key]}     /     局部米制坐标')
    pt,ranges=plan_frame(key)
    asset=book['assets'][key]
    grid(p,pt,*ranges)
    plate(p,read(src,book,data),pt,True)
    north(p,239.,49.,asset['anchor'][3])
    scale_bar(p,19.,268.,PAGE[key],10 if key in ('canteen_17','wenzheng') else 20)
    rows=[v for v in book['slices'] if v['asset']==key and v['axis']!='z']
    for j,r in enumerate(rows):
        name=r['code']
        if r.get('yaw'):
            u,v=building(np.array([[-90.,0.],[10.,0.]]),r)[:,:2]
        elif r['axis']=='x':
            u,v=[r['value'],ranges[3]],[r['value'],ranges[2]]
        else:u,v=[ranges[0],r['value']],[ranges[1],r['value']]
        x,y=pt(*u)
        X,Y=pt(*v)
        tint=RED if r['axis']=='x' else TEAL
        p.line(x,y,X,Y,tint,.34,[5.,1.5,1.,1.5])
        # Alternate end labels for the adjacent bridge and elevator cuts.
        if name in ('B5','B6','A2','H4'):x,y=X,Y
        badge(p,x,y,name,tint)
        p.link((x-4,y-4,x+4,y+4),positions[name])
    x=263
    p.line(251,39,251,270,LIGHT,.19)
    p.txt(x,47,'位置索引',10,TEAL,True)
    p.txt(402,47,'选图号跳转',9.25,NOTE,anchor='r')
    for i,s in enumerate(rows):
        y=61+i*10.5
        name=s['code']
        a='x′' if s.get('yaw') else s['axis']
        tint=RED if a!='y' else TEAL
        p.txt(x,y,name,11,tint,True)
        p.txt(x+17,y,s['title'],10.3,INK,limit=72)
        p.txt(402,y,a+' = '+signed(s['value'])+' m',9.2,BODY,anchor='r')
        p.line(x,y+3.4,403,y+3.4,PALE,.16)
        p.link((x-1,y-5.7,403,y+2.4),positions[name])
    if key in ENTRANCE:
        photo,cap=(('Passage786','沿广场望向折窗与东廊') if key=='tianshu'
                   else ('Wenzheng','站在广场一侧的外廊下'))
        p.image(book['photos'][photo],x,101,139,78.1875)
        p.txt(x,186,cap+'   /   模型实渲',9.3,BODY)
    elif key!='nanyong':
        p.image(book['photos']['MealSky' if key=='canteen_17' else 'SouthAir'],
                x,86,139,78.1875)
        cap='十七食堂与河道' if key=='canteen_17' else '西区科研、生活组团与图书馆'
        p.txt(x,172,cap+'   /   模型实渲',9.3,BODY)
    p.txt(x,199,'剖面视向',10,TEAL,True)
    if key=='canteen_17':
        tx=('F1 从局部 x 轴逆时针转 30.96°，望向 x′ 正方向。','F1 左为西北、右为东南。F2 左为西、右为东。')
    else:tx=('红线沿楼栋纵向，视线朝局部 +x。图左为楼栋北端。','绿线沿楼栋横向，视线朝局部 +y。图左为楼栋西端。')
    for i,t in enumerate(tx):
        p.txt(x,208+i*6.5,t,10.3,BODY,limit=138)
    p.txt(x,226,'所有剖面均以 +Z 朝上，横、竖向同一比例。',9.6,BODY,limit=138)
    p.line(x,234,403,234,LIGHT,.19)
    p.txt(x,245,'分栋到整校',10,TEAL,True)
    X,Y,Z,a=asset['anchor']
    p.txt(x,254,f'原点   ({X:.3f},  {Y:.3f},  {Z:.3f}) m',10,INK,limit=138)
    p.txt(x,263,f'局部 +x 相对格网东逆时针 {degrees(a):+.3f}°',9.35,NOTE,limit=138)
    p.txt(402,270,'首层平面   '+ground+'   →',9.9,RED,True,'r')
    p.link((350,264,403,274),ground)
    end(p,'剖切线沿单个平面连续通过模型。虚线表示位置，图号有内部链接。')

def section(p,book,src,r,y):
    name=r['code']
    key=r['asset']
    obj=book['assets'][key]
    cross=r['axis']=='y'
    axis='x′' if r.get('yaw') else r['axis']
    if key=='nanyong':
        u,U=(-100,80) if cross else (-10,170)
        den,zmin,zmax=500,-10.,27.
        base=[-8.03491,-4.102564] if name in ('A1','A2','D1','B5') else [-6.163712]
        if name in ('B4','D2'):base=[-4.91]
        marks=base+obj['levels']
    elif key=='library':
        u,U=-65,65
        den,zmin,zmax=500,-1.5,45.5
        marks=obj['lifts'][0]['levels']
    elif key=='tianshu':
        u,U=(-52,64) if cross else (-54,54)
        den,zmin,zmax=350,-2.,27.
        marks=[.031,5.21,10.89]
    elif key=='wenzheng':
        u,U=(-28,28) if cross else (-14,20)
        den,zmin,zmax=(175 if cross else 160),-1.,13.5
        marks=[.038,2.329,4.62,9.425]
    elif not cross:
        u,U=-90,10
        den,zmin,zmax=300,-3.5,15.
        marks=obj['lifts'][0]['levels']
    else:
        u,U=-48,-6
        den,zmin,zmax=180,-1.5,13.7
        marks=obj['lifts'][0]['levels']
    s=1000./den
    centre=y+55
    X=210.-s*(u+U)*.5
    Z=centre+s*(zmax+zmin)*.5
    pt=frame(s,X,Z)
    a,b=pt(u,0.)[0],pt(U,0.)[0]
    title=r['title']
    dark=TEAL if cross else RED
    p.txt(16,y,name,14.3,dark,True)
    p.txt(31,y,title,13.5,INK,True,limit=80)
    p.txt(110,y,r['note'],10.4,BODY,limit=176)
    p.txt(362,y,axis+' = '+signed(r['value'])+' m',10.4,BODY,False,'r',70)
    p.txt(404,y,f'1 ∶ {den}',10.5,INK,True,'r')
    # Co-height levels are reference guides, not an inferred continuous slab.
    for n in marks:
        x,y0=pt(u,n)
        dense=abs(n)<.1
        tone=NOTE if dense else LIGHT
        p.line(a-1,y0,b+1,y0,tone,.16 if dense else .14,[1.5,1.55])
        p.line(a-4,y0,a-1,y0,tone,.22)
        p.txt(a-5.5,y0+1.04,signed(n),8.35,INK if dense else BODY,dense,'r',17)
    pitch=5 if key in ('canteen_17','wenzheng') else 10
    for j in range(u-u%pitch,U+1,pitch):
        if j<u:continue
        x=pt(j,0.)[0]
        if x<b+1:p.line(*pt(j,zmin),*pt(j,zmax),PALE,.115)
    plate(p,read(src,book,r),pt)
    left,right=('西北','东南') if r.get('yaw') else ('西','东') if cross else ('北','南')
    p.txt(16,y+108,'楼栋'+left,8.7,BODY,True)
    p.txt(404,y+108,'楼栋'+right,8.7,BODY,True,'r')
    p.line(a,y+104,b,y+104,LIGHT,.14)
    for j in range(u-u%(pitch*2),U+1,pitch*2):
        if j<u:continue
        x=pt(j,0.)[0]
        if x<33 or x>387:continue
        p.line(x,y+103.2,x,y+104.9,NOTE,.22)
        p.txt(x,y+108.6,str(j),8.1,NOTE,anchor='c')


def pair(p,book,src,code,rows,keycode):
    name=rows[0]['asset']
    title(p,code,SIGN[name]+'    /    '+rows[0]['code']+' 与 '+rows[1]['code']+' 剖面',
          '模型切面     ·     Z 向上     /     水平和竖向比例一致')
    section(p,book,src,rows[0],42)
    p.line(16,156,404,156,PALE,.17)
    section(p,book,src,rows[1],164)
    p.txt(343,287.6,'返回剖切位置   '+keycode+'   →',9.2,TEAL,True,'r')
    p.link((287,282,345,291),keycode)
    p.line(16,278.5,404,278.5,LIGHT,.23)
    p.txt(16,287.6,'回目录',9.5,TEAL,True)
    p.link((14,282,33,291),'00')
    p.txt(37,287.6,'左侧虚线为楼层参照。底轴为剖面局部距离，单位 m。',9.2,BODY,limit=200)
    p.txt(380,287.6,'A3   /   原大打印',8.85,NOTE,False,'r')
    p.txt(404,288,f'{p.number:02d}',11,INK,True,'r')
    p.end()


def cover(p,book,src,home):
    extra='tianshu' in book['assets']
    plans=sum(r['axis']=='z' for r in book['slices'])
    p.begin('01','七院与山脊')
    p.txt(16,15,'NJU-3D     /     SUZHOU     01',11.2,RED,True)
    p.txt(404,15,'南京大学苏州校区      /      建筑模型平剖面',10.4,BODY,True,'r')
    p.line(16,22,404,22,INK,.32)
    p.image(book['photos']['RidgeAbove'],16,31,259.2,145.8)
    p.txt(288,48,'七院与山脊',30.3,INK,True,limit=114)
    p.txt(288,61,'南雍楼  /  图书馆  /  十七食堂',12.7,TEAL,True)
    if extra:
        p.txt(288,68,'天枢楼  /  文正楼',12.7,TEAL,True)
    lines=['两道四层连桥跨在同一标高，桥下的空间',
           '却有不同的高度。翻到 B1 和 B2 两张剖面，',
           '可以看到中央山脊向南落下，在南桥下面',
           '留出更高的通行空间。']
    for i,tx in enumerate(lines):p.txt(288,81+i*7.35,tx,11.7,BODY,limit=115)
    p.line(288,117,404,117,LIGHT,.26)
    p.txt(288,134,str(plans),24,INK,True)
    p.txt(304,134,'张平面',10.4,NOTE)
    p.txt(343,134,str(len(book['slices'])-plans),24,INK,True)
    p.txt(359,134,'道剖面',10.4,NOTE)
    p.txt(288,151,'查看目录与五处位置   →' if extra else '查看目录与三处位置   →',12.1,RED,True)
    p.link((286,141,402,157),'00')
    p.txt(288,110.5,'对照南北两桥   B1–B2   →',10.3,TEAL,True)
    p.link((286,105,402,114),'B1-B2')
    p.txt(288,172,'从南侧俯看东翼与采光面   /   '+('Embree' if extra else 'Cycles')+' 实渲',9.4,NOTE)
    p.txt(16,192,'A1    山脊纵剖   →',12.6,INK,True)
    p.link((14,185,68,196),'A1-A2')
    p.txt(404,192,'楼栋北端在左    /    1 ∶ 500',10,NOTE,True,'r')
    r=next(v for v in book['slices'] if v['code']=='A1')
    pt=frame(2.,50.,242.)
    for j in (-8.03491,0.,5.25,13.79):
        a,y=pt(-10,j)
        p.line(a,y,390,y,LIGHT,.155,[1.5,1.5])
        p.txt(a-3,y+1.05,signed(j),8.6,BODY,True,'r')
    plate(p,read(src,book,r),pt)
    scale_bar(p,16,272,500,20)
    p.txt(404,271,'原始工程坐标与现场高程的关系尚未实测。',9.45,NOTE,False,'r')
    end(p,'画面和截线均来自重建模型。请勿用于施工、疏散或现场寻路。')


def index_page(p,book,home,sets):
    assets=EDITIONS[book['version']]
    extra='tianshu' in assets
    title(p,'00','整校位置与目录','整校正射     /     格网北向上     ·     仅作定位')
    name=book['photos']['Both']
    data=json.loads((home/'site/campus.json').read_text())
    view=data['cameras']['Both']
    require(view['eye'][:2]==view['target'][:2] and not view.get('roll') and view['ortho']>0,name)
    with Image.open(name) as photo:w,h=photo.size
    x,y,width=16.,43.,247.
    height=width*h/w
    p.image(name,x,y,width,height)
    scale=width/view['ortho']
    dx=x+width/2-view['eye'][0]*scale
    dy=y+height/2+view['eye'][1]*scale
    keypin={'nanyong':(21.,-11.),'canteen_17':(16.,-16.),'library':(-22.,13.)}
    if extra:
        sys.path.append(str(Path(__file__).resolve().parents[1]/'film'))
        from stops import entries
        rows={int(row['id']):row for row in entries(data)}
        keypin.update(tianshu=(-21.,13.),wenzheng=(-22.,-11.))
    else:
        with (home/'starts/positions.csv').open(encoding='utf8') as f:
            rows={int(row['id']):row for row in csv.DictReader(f)}
    for j,k in enumerate(assets,1):
        i=int(book['assets'][k]['map_id'])
        target=rows[i]
        X=dx+float(target['map_x_m'])*scale
        Y=dy-float(target['map_y_m'])*scale
        u,v=keypin[k]
        p.line(X,Y,X+u,Y+v,PAPER,1.13)
        p.circle(X,Y,1.5,RED,PAPER,.67)
        p.circle(X+u,Y+v,5.15,RED,PAPER,.68)
        p.txt(X+u,Y+v+1.3,f'{i:02}',10,WHITE,True,'c')
        p.link((X+u-6,Y+v-6,X+u+6,Y+v+6),'K'+str(j))
    p.txt(16,191,'西区在左，东区在右。引线起点为校图编号位置。',10.2,BODY)
    p.txt(263,191,'© OpenStreetMap contributors',8.5,NOTE,False,'r')
    p.link((200,185,264,194),'https://www.openstreetmap.org/copyright')
    p.txt(16,211,'读图方法',12.7,TEAL,True)
    for j,tx in enumerate([
        '先点图号查看剖切位置，再点对应虚线端部的字母和数字进入剖面。页脚可返回本页。',
        '平面标注的是南雍楼北门基准下的米制高度。各栋分别使用本楼坐标，格网北箭头标明旋转。',
        '所有图纸使用 A3 横向版式。打印请选择实际大小，用比例尺检查，避免打印机自动缩放。',
        '模型精度、双层地下空间和原始构件的查找方法见末页。']):
        p.txt(16,223+j*8.3,tx,10.85,BODY,limit=244)
    legend(p,16,268)
    x=277.
    for i,key in enumerate(assets,1):
        s=sets[key]
        Y=([0,44,98,145,185,225] if extra else [0,47,130,204])[i]
        p.txt(x,Y,SIGN[key],12.5 if extra else 14.1,INK,True)
        p.txt(404,Y,'位置 K'+str(i)+'   →',9.6,TEAL,True,'r')
        p.link((x-1,Y-7,404,Y+2),'K'+str(i))
        plan_gap=(28 if i==1 else 20) if extra else 35
        for heading,offset,links in [('剖面',11 if extra else 13,s['pairs']),('平面',plan_gap,s['plans'])]:
            p.txt(x,Y+offset,heading,9.8,NOTE,True)
            for j,(name,ref) in enumerate(links):
                u=x+20+21*(j%5)
                v=Y+offset+(8.1 if extra else 9.5)*(j//5)
                p.txt(u,v,name,9.8,TEAL if heading=='平面' else RED,True)
                p.link((u-1,v-5.3,u+19,v+2.4),ref)
        gap=[0,43.5,35.5,29.,29.,29.][i] if extra else (65 if i==1 else 57 if i==2 else 42)
        p.line(x,Y+gap,404,Y+gap,LIGHT,.18)
    p.txt(x,267,'来源、边界与复核   →',10.5,TEAL,True)
    p.link((x-1,260,404,272),'99')
    end(p,'各建筑在同一坐标系中拆分与复装。校图编号与庭院导览序号分开使用。',back='01')

def credits(p,book):
    plans=sum(r['axis']=='z' for r in book['slices'])
    title(p,'99','数据来源、精度与回查','NJU-3D     /     苏州 01     /     模型审核图')
    def para(x,y,head,lines):
        p.txt(x,y,head,13.1,TEAL,True)
        for j,line in enumerate(lines):p.txt(x,y+11+7.5*j,line,10.55,BODY,limit=181)
    para(16,47,'图纸与模型的关系',[
        '图线从苏州校区三维模型切得。实渲与线稿来自同一次整校装配。',
        '中衡设计公开资料记载南雍楼五层、七处院落与 500 人下沉报告厅。',
        '楼层、屋面和地下标高来自公开比例尺估读、摄影拟合及建模取值。',
        '各栋层站、室内划分、楼梯及无障碍设施包含推定，需现场核实。'])
    para(16,96,'原点与朝向',[
        '东区南雍楼北入口门槛中心为模型原点，门槛上表面记作 ±0.000 m。',
        '采用 WGS 84 / UTM 51N 米制格网，EPSG 32651。X 东、Y 北、Z 上。',
        '估算投影原点 E 250848.295 m，N 3471915.293 m。未给定绝对高程。',
        '9 处道路检核点的水平偏差均方根为 18.831 m。不可直接用于放样。'])
    para(16,145,'截线与读图',[
        f'{plans} 张水平图和 {len(book["slices"])-plans} 道竖直剖面以同一套三角面求交，只画切面所过的实体。',
        '剖面后方的立面不投影进来。扶手和树木若不在平面内，可能只留下短线。',
        '轿厢和门按原工程的初始位置绘出。平面金色字母按对应电梯可停楼层标注。',
        '报告厅 B1 与下沉庭院 B1 高度不同。连桥在另一楼层，指引见 K1。'])
    para(16,194,'线稿回到整校',[
        '二维分图保留各自局部坐标。三维文件把所有截线按楼栋姿态放回整校。',
        'DXF 的 NJU_SZ01 扩展数据依次含图号、行号、原型、实例、面号、',
        '三角形序号和材质号。用截线索引中的 asset_id 与实例号查找原物体。',
        f'本版共 {sum(r["segments"] for r in book["slices"]):,} 条原始线段。长度和层站数据均为米制。'])
    p.txt(16,249,'几何版本    /    mesh.bin    SHA-256',9.4,NOTE,True)
    p.txt(16,258,book['mesh'],9.15,INK,limit=181)
    p.line(207,39,207,267,LIGHT,.18)
    x=220
    p.txt(x,47,'可核对的公开资料',13.1,TEAL,True)
    refs=[
        ('中衡设计  /  《当代建筑》2023 年第 11 期','https://www.artsgroup.cn/zhonghengdongtai/rewenlianjie/2023-12-29/558.html'),
        ('南京大学苏州校区  /  校园地图','https://njusz.nju.edu.cn/68117/list.htm'),
        ('南京大学资产管理处  /  苏州校区地图','https://zcc.nju.edu.cn/dzdt/szxqdt/index.html'),
        ('南京大学苏州校区  /  校园图集','https://njusz.nju.edu.cn/tj_68185/list.htm'),
        ('南京大学苏州校区  /  2023 年东区穿越机影像','https://njusz.nju.edu.cn/c5/39/c67331a640313/page.htm'),
        ('南京大学苏州校区  /  校方宣传片','https://njusz.nju.edu.cn/e6/bc/c67331a845500/page.htm'),
        ('NJU-3D  /  苏州校区测量、许可及原图对应记录',
         'https://github.com/txj1420119534-blip/NJU-3D/tree/dev/suzhou/campus-01/campuses/suzhou/survey')]
    for i,(title_,url) in enumerate(refs):
        y=61+17*i
        p.txt(x,y,title_,10.45,INK,True,limit=178)
        p.txt(x,y+6.45,url,8.35,TEAL,limit=182)
        p.link((x-1,y-5,404,y+8.5),url)
    para(x,190,'底图、字形与再分发',[
        'Map data © OpenStreetMap contributors. ODbL 1.0. openstreetmap.org/copyright',
        'Relative terrain from Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and',
        '© Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS',
        'by the European Union and ESA. All rights reserved. See NOTICE.txt.',
        '再分发时请保留随附的资料许可与地形免责声明。无校方或原作者背书。',
        '排版嵌入 Noto Sans CJK SC 字形子集，SIL Open Font License 1.1。'])
    p.link((x-1,195,404,204),'https://www.openstreetmap.org/copyright')
    p.link((x-1,230,404,241),'https://openfontlicense.org/open-font-license-official-text/')
    end(p,'可点击公开资料链接联网查阅。重建不包含第三方原图。')


def build(home,src,out,study=None):
    book=load(src)
    book['home']=home
    assets=EDITIONS[book['version']]
    extra='tianshu' in assets
    if extra:
        require(study is None,'do not combine editions')
        photos=entry_pages.photos(home,book)
    else:
        photos={k:home/'cycles/air'/(k+'.png') for k in ('SouthAir','RidgeAbove','MealSky')}
        photos['Both']=home/'ortho/Both.jpg'
    if study:
        sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'atlas'))
        from trimcheck import checked
        proof=checked(home,study)
        photos['SouthAir']=study/'air/SouthAir.png'
        require(sha(photos['SouthAir'])==proof['images']['SouthAir']['after'],'wrong study')
    book['photos']=photos
    require(book['mesh']==sha(home/'site/mesh.bin') and book['scene']==sha(home/'site/campus.json'),
            'not the matching model')
    out.mkdir(parents=True)
    p=Press()
    sets={};positions={}
    for k in assets:
        active=[v for v in book['slices'] if v['asset']==k]
        floors=[v for v in active if v['axis']=='z']
        cuts=[v for v in active if v['axis']!='z']
        entries=[]
        for a,b in zip(cuts[::2],cuts[1::2],strict=True):
            code=a['code']+'-'+b['code']
            positions[a['code']]=positions[b['code']]=code
            entries.append((code,code))
        sets[k]=dict(pairs=entries,plans=[(s['code'],s['code']) for s in floors])
    cover(p,book,src,home)
    index_page(p,book,home,sets)
    rows={v['code']:v for v in book['slices']}
    order=['N05','N06','N07','N08','N09','N04','N03','N02','N01']
    for j,k in enumerate(assets,1):
        keyplan(p,book,src,k,positions)
        for code,_ in sets[k]['pairs']:
            pair(p,book,src,code,[rows[c] for c in code.split('-')],'K'+str(j))
        keys=order if k=='nanyong' else [name for name,_ in sets[k]['plans']]
        for code in keys:plan(p,book,src,rows[code],'K'+str(j))
        print('typeset',k,p.number,flush=True)
    credits(p,book)
    pdf=out/'Suzhou-Sections.pdf'
    table=p.save(pdf)
    require(len(table)==(44 if extra else 33),len(table))
    report=dict(version='SZ01-A3/2' if extra else 'SZ01-A3/1',mesh=book['mesh'],scene=book['scene'],
                cuts=sha(src/'index.json'),paper_mm=[420,297],pages=table,
                photos={k:sha(file) for k,file in photos.items()},
                study=sha(study/'capture.json') if study else None,
                sha256=sha(pdf),bytes=pdf.stat().st_size)
    put(out/'plates.json',report)
    print(pdf,len(table),report['sha256'],flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('cuts',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--study',type=Path,help='Use the verified SouthAir re-render on K2')
    args=cli.parse_args()
    build(args.root,args.cuts,args.out,args.study)
