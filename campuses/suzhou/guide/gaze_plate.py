"""Rebuild six comparisons at the recorded eyes and independently re-cast them."""
from argparse import ArgumentParser
from pathlib import Path
import math
import mmap
import sys

import numpy as np
from PIL import Image,ImageChops,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from gaze import (VIEWS,tracks,measure,pose,fixed,read,digest,require,write)
from view_source import scene
from paired import (BRICK,TEAL,PAGE,DARK,MUTED,LINE,WINE,plate,renders,text)

LABELS={'Landing':'文正楼 · 楼梯折返','Spiral':'天枢楼 · 回旋梯',
        'Gallery':'天枢楼 · 阅览连桥','Approach':'文正楼 · 转角之前',
        'Door':'文正楼 · 长廊入口','Turn':'文正楼 · 转入长廊'}


def inspect_scan(data):
    # Every fixed contact plus the two real-time sampling schedules and four
    # frame-time caps for a software viewer. A rate of zero is the pose test.
    speeds={(0,0),(1,30),(8,30),(1,12),(8,12),(1,0),(2,0),(4,0),(8,0)}
    slots={(k,r,f) for r,f in speeds for k in ['desktop','portrait']}
    rows=data['cases']
    require(len(rows)==len(slots) and
            {(c['view'],c['rate'],c['fps']) for c in rows}==slots,'coverage')
    for c in rows:
        for k in ('before','after'):
            m=c[k]
            require(0<=m['axis_150']<=m['axis_200']<=c['count'] and
                    0<=m['central_90']<=m['central_150']<=45*c['count'] and
                    m['central_90']<=m['near_90'] and m['central_150']<=m['near_150'] and
                    0<=m['near_90']<=m['near_150']<=m['near_200']<=375*c['count'] and
                    0<m['mean_capped_centre']<=6.0001,'inconsistent counts')
        after=c['after']
        require(after['axis_200']==after['central_150']==after['near_90']==0 and
                2<=after['centre_min']<=50,
                ('centre',c['view'],c['rate'],c['fps']))
    for rate,fps in speeds:
        fixed=[r for r in rows if (r['rate'],r['fps'])==(rate,fps)]
        require(fixed[0]['count']==fixed[1]['count']>0,'paired gates')
        for k in ['before','after']:
            for key in ['centre_min','axis_150','axis_200']:
                require(fixed[0][k][key]==fixed[1][k][key],'paired axes')
    require(data['positions']==sum(c['count'] for c in rows if c['view']=='desktop')
            ==sum(c['count'] for c in rows if c['view']=='portrait') and
            data['gates']==4 and data['rays']==1500*data['positions'],'positions')


def cameras(a,doc,browser):
    movement,inputs=tracks(a.site,a.contacts)
    shots=read(a.render/'comparison.json')
    for k,v in inputs.items():
        require(doc[k]==shots[k]==v,('current input',k))
    require(doc['positions']==len(movement) and doc['scanner']==digest(a.scanner) and
            doc['layout']==digest(a.links/'layout.txt'),'ray inputs')
    pause=shots['browser_pause']
    require(pause['viewer']==digest(a.viewer)==browser['sha256'] and
            pause['sample']==browser['entry']['middle'] and
            browser['part']=='entrance' and not browser.get('issues') and
            not browser.get('network'),'walk record')
    reference=pause['sample']
    require(reference['key']=='return' and reference['step']==275 and reference['rate']==8
            and not reference['running'],'unexpected stop')
    cams={}
    rays=[]
    pairs={}
    for key,part,step in VIEWS:
        r=fixed(movement,part,step)
        matches=[v for v in doc['sample'] if v['part']==part and v['step']==step]
        require(len(matches)==1,'absent stop')
        v=matches[0]
        require(v['distance']==r[5] and v['eye']==r[6:9].tolist(),'wrong position')
        if key=='Door':
            require(math.dist(reference['eye'],v['eye'])<1e-6 and
                    abs(reference['walk']-v['distance'])<1e-6,'different stop')
        pairs[key]=v
        for index,label in [(9,'Old'),(11,'New')]:
            deg=math.degrees(r[index])
            require(v[label.lower()+'_deg']==deg,'wrong angle')
            cams[key+label]=dict(pose(r,index),part=part,step=step,yaw_deg=deg)
            rays.append([*r[6:9],r[index],r[10],1.6])
    hits,stamp=measure(np.asarray(rays),a.scanner,a.site,a.links/'layout.txt')
    for j,(key,part,step) in enumerate(VIEWS):
        for i,label in enumerate(('old','new')):
            require(hits[2*j+i,1]==pairs[key][label+'_m'],'rechecked axis')
    return cams,pairs,stamp,movement


def angle(a):
    return (a+180)%360-180


def floorplan(spec,doc,row,movement):
    # Same nearest storey and even-odd filled polylines as IndoorSections.
    # The arrows indicate direction only. Their lengths are not distances.
    pos=np.array(row['eye'][:2])
    height=row['eye'][2]-1.63
    levels=doc['buildings'][spec['building']]
    f=min(reversed(levels),key=lambda t:abs(t['z']-height))
    k=3
    w,h=332,330
    centre=np.array((w/2,h/2))
    scale=24
    def point(p):
        return tuple(np.rint(k*(centre+(p-pos)*[scale,-scale])).astype(int))
    size=(w*k,h*k)
    base=Image.new('RGB',size,'#e5e9e5')
    mask=Image.new('1',size,0)
    for seq in f['fill']:
        ring=np.array(seq).reshape(-1,2)*.01
        layer=Image.new('1',size,0)
        ImageDraw.Draw(layer).polygon([point(v) for v in ring],fill=1)
        mask=ImageChops.logical_xor(layer,mask)
    base.paste('#f8faf5',(0,0,*size),mask)
    draw=ImageDraw.Draw(base)
    for a,b in np.array(f['lines']).reshape(-1,2,2)*.01:
        draw.line((point(a),point(b)),fill='#8e9d9a',width=k*2)
    # Plot the actual footsteps, not a smoothed path through a wall.
    seq=movement[(movement[:,0]==row['part'])&(movement[:,1]==0)]
    seq=seq[abs(seq[:,5]-row['distance'])<6.5]
    require(len(seq)>=2 and np.min(abs(seq[:,5]-row['distance']))<1.e-7,'route imprint')
    points=[point(p) for p in seq[:,6:8]]
    for thickness,fill in ((7,'white'),(4,'#667c9b')):
        draw.line(points,fill=fill,width=k*thickness,joint='curve')
    for x,y in points[::5]:
        draw.ellipse((x-3*k,y-3*k,x+3*k,y+3*k),fill='white',outline='#324e73',width=k)
    for label,colour,m in [('old',BRICK,3.15),('new',TEAL,4.9)]:
        m=min(m,.94*row[label+'_m'])
        d=math.radians(row[label+'_deg'])
        v=np.array([math.sin(d),math.cos(d)])
        right=np.array([v[1],-v[0]])
        tip=pos+v*m
        head=min(1.,m/1.7)
        for thickness,fill in [(8,'white'),(5,colour)]:
            draw.line((point(pos),point(tip-v*.56*head)),fill=fill,width=k*thickness)
        draw.polygon([point(tip),point(tip-head*(.87*v-.40*right)),point(tip-.69*head*v),
                      point(tip-head*(.87*v+.40*right))],fill=colour)
    x,y=point(pos)
    draw.ellipse((x-8*k,y-8*k,x+8*k,y+8*k),fill=DARK,outline='white',width=2*k)
    draw.rectangle((9*k,283*k,101*k,320*k),fill=PAGE)
    draw.rectangle((17*k,300*k,65*k,304*k),fill=DARK)
    draw.rectangle((288*k,8*k,324*k,64*k),fill=PAGE)
    draw.rectangle((270*k,284*k,324*k,321*k),fill=PAGE)
    draw.polygon([(306*k,12*k),(297*k,39*k),(306*k,33*k),(315*k,39*k)],fill=DARK)
    out=base.resize((w,h),Image.Resampling.LANCZOS)
    g=ImageDraw.Draw(out)
    text(g,70,301,'2 m',14,DARK,True)
    text(g,306,51,'北',14,DARK,True,anchor='mm')
    text(g,315,306,f['label'],20,DARK,True,anchor='rm')
    return out,dict(floor=f['label'],z=f['z'],foot_m=height,cut_m=f['z']+doc['cut'],
                    steps=[int(seq[0,3]),int(seq[-1,3])])


def view_page(index,names,details,pics,plans):
    title=['文正楼二层长廊','两座阅览楼的转角'][index-1]
    image=Image.new('RGB',(1500,1440),PAGE)
    g=ImageDraw.Draw(image)
    text(g,30,36,'南京大学苏州校区     /     N8     /     室内步行',20,WINE,True)
    text(g,1470,36,f'转向复核      {index:02}   /   02',19,MUTED,anchor='rm')
    text(g,30,84,title,35,DARK,True)
    text(g,1470,85,'眼位、镜头和俯仰相同。下方距离从视点沿画面中心量到首个不透光表面。',19,MUTED,anchor='rm')
    for x,label,col in [(30,'原来朝向',BRICK),(584,'提前转向',TEAL),(1138,'同一点的两条视线',DARK)]:
        text(g,x,133,label,19,col,True)
    for i,key in enumerate(names):
        a=details[key]
        y=155+417*i
        g.line((30,y,1470,y),fill=LINE,width=2)
        text(g,30,y+22,LABELS[key],21,DARK,True,520)
        text(g,584,y+22,f"第 {a['step']} 步     /     平距 {a['distance']:.2f} m     /     视点标高 {a['eye'][2]:.2f} m",
             17,MUTED,False,530)
        change=abs(angle(a['old_deg']-a['new_deg']))
        text(g,1138,y+22,f"视向改变 {change:.1f}°    /    脚下 {a['eye'][2]-1.63:.2f} m",17,DARK,True,332)
        for x,label,col in [(30,'Old',BRICK),(584,'New',TEAL)]:
            picture=pics[key+label].resize((528,330),Image.Resampling.LANCZOS)
            image.paste(picture,(x,y+42))
            m=a[label.lower()+'_m']
            yaw=a[label.lower()+'_deg']%360
            text(g,x,y+392,f'正前方 {m:.2f} m     /     方位角 {yaw:.1f}°',18,col,True,528)
        image.paste(plans[key],(1138,y+42))
        text(g,1138,y+392,'蓝灰线为行迹，棕、绿箭头为前后视向。',16,MUTED,False,332)
    text(g,30,1415,'右图用最近一层的平面作底图，楼梯中段另标脚下高度。箭头仅示方向，方位角从格网北顺时针量取。',17,MUTED)
    text(g,1470,1415,'模型实渲    /    21.5 mm',17,WINE,True,anchor='rm')
    return image


def build(a):
    data=read(a.scan)
    inspect_scan(data)
    browser=read(a.browser)
    cams,samples,trace,movement=cameras(a,data,browser)
    images,proof=renders(a.site,a.tool,a.render,'comparison.json','positions',(1152,720),cams)
    with a.viewer.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        m=scene(buf,read(a.links/'direct1/pathways.json'))
    doc=m['cutmap']
    routes=read(a.contacts/'routes.json')
    require(m['model']==data['model'] and doc['cm'] and
            all(r in m['indoor'] for r in routes),'viewer differs')
    plans,levels={},{}
    for key,part,step in VIEWS:
        plans[key],levels[key]=floorplan(routes[part-1],doc,samples[key],movement)
    pages=[view_page(i,names,samples,images,plans)
           for i,names in enumerate([['Approach','Door','Turn'],['Landing','Spiral','Gallery']],1)]
    a.out.mkdir()
    plates=[plate(im,a.out/f'landing-gaze-{i}.jpg') for i,im in enumerate(pages,1)]
    write(a.out/'evidence.json',dict(scan=data,verification=proof,viewer=digest(a.viewer),
          pause=read(a.render/'comparison.json')['browser_pause']['sample'],
          recast=trace,levels=levels,plates=plates))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ['site','contacts','links','scan','scanner','viewer','browser','tool','render','out']:
        cli.add_argument(name,type=Path)
    build(cli.parse_args())
