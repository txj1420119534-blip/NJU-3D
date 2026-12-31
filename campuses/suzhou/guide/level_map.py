"""North-up map of the exact step-free links used in the ground simulation."""
from argparse import ArgumentParser
from collections import Counter
import json
import math
import mmap
from pathlib import Path
import sys

from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from level import (adjacency,assemble,audit,digest,load,original,require,write)
from paired import (DARK,LINE,MUTED,PAGE,WINE,plate,text)

# Each ID names one non-trivial component and its legend. The IDs themselves
# and their reachability are recomputed, not inferred from these captions.
GROUPS={
 3: ('#255782','教学楼、科研与南门'),
 5: ('#007060','西区运动场与生活区'),
 7: ('#8c3151','门诊部与北侧生活区'),
 8: ('#9e4e13','南雍楼与东区运动场'),
 9: ('#674096','天枢楼、文正楼与东门'),
 17:('#983c22','公共科研平台东组'),
 19:('#13646c','公共科研平台西组'),
 21:('#583b87','科创大厦与餐厅'),
 35:('#9b4926','学术交流中心与两园')}
# The two closest station eyes are 4.17 m apart. Move only the label and
# show a leader to the real point. These offsets are in pixels.
OFFSETS={11:(0,-8),36:(0,8),17:(-4,-29),18:(18,-21),19:(-8,-12),23:(10,8),42:(-14,-11),
         24:(21,-12),43:(-21,12),25:(-3,0),34:(3,0),32:(-8,0),41:(0,8),26:(7,0)}
TAG=b'<script id="data" type="application/json">'


def data(viewer,base):
    with viewer.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        a=buf.find(TAG)
        b=buf.find(b'</script>',a)
        require(a>=0 and 0<b-a<8_000_000 and buf.find(TAG,a+1)==-1,'viewer header')
        meta=json.loads(buf[a+len(TAG):b])
    require(meta['guide']==base and meta['model']==base['model'],'viewer graph')
    require(sorted(r['id'] for r in meta['marks'])==list(range(1,60)),'place IDs')
    return meta


def sets(graph,checked):
    direct,all_pairs=adjacency(graph)
    ids=sorted(set(a for a,b in direct))
    require(checked['mode']=='links' and checked['stations']==ids and
            set(direct)=={(r['a'],r['b']) for r in checked['rows']},'missed link')
    members={}
    for a in ids:
        group=sorted([a]+[b for b in ids if (a,b) in all_pairs])
        k=min(group)
        require(k in GROUPS and members.get(k,group)==group,'group labels')
        members[k]=group
    require(set(members)==set(GROUPS) and sum(map(len,members.values()))==len(ids),
            'component list')
    counts=Counter()
    owner={i:k for k,group in members.items() for i in group}
    for e in graph['edges']:
        a,b=e['a'],e['b']
        require(owner[a]==owner[b],'split link')
        counts[owner[a]]+=1
    return [dict(first=k,label=label,colour=colour,ids=members[k],edges=counts[k])
            for k,(colour,label) in GROUPS.items()]


def plan(graph,basemap,groups):
    factor=2
    w,h=1580,1312
    scale=1.12
    def xy(p):
        return (scale*(p[0]+897),scale*(352-p[1]))
    def pixel(p):
        return tuple(round(factor*t) for t in xy(p))
    def line(points,ink,width):
        draw.line([pixel(p) for p in points],fill=ink,width=round(factor*width),joint='curve')
    out=Image.new('RGB',(w*factor,h*factor),'#e7ebdf')
    draw=ImageDraw.Draw(out)
    for ring in basemap['shores']:draw.polygon([pixel(p) for p in ring],fill='#9fc9d6')
    for v in basemap['roads']:line(v,'#fffdf6',6.1)
    for ring in basemap['buildings']:
        draw.polygon([pixel(p) for p in ring],fill='#b6bdb9',outline='#a5afaa',width=factor)
    for x in range(-800,501,200):line([(x,-850),(x,370)],'#d1d6d0',.7)
    for y in range(-800,351,200):line([(-900,y),(525,y)],'#d1d6d0',.7)
    colours={s:g['colour'] for g in groups for s in g['ids']}
    stops={int(k):v for k,v in graph['stops'].items()}
    for weight in (10,5):
        for r in graph['edges']:
            seq=[stops[r['a']],*r['via'],stops[r['b']]]
            require(all(0<xy(p)[0]<w and 0<xy(p)[1]<h for p in seq),'link outside map')
            line(seq,'white' if weight==10 else colours[r['a']],weight)
    labels={}
    for k,p in sorted(stops.items()):
        x,y=xy(p)
        a,b=OFFSETS.get(k,(0,0))
        u,v=round(x+a),round(y+b)
        require(20<=u<=w-20 and 20<=v<=h-20,'cropped place')
        require(all(math.dist((u,v),prev)>38 for prev in labels.values()),('overlap',k))
        labels[k]=(u,v)
        if math.hypot(a,b)>15:
            i,j=pixel(p)
            ink=colours.get(k,DARK)
            draw.line([(i,j),(factor*u,factor*v)],fill=ink,width=factor*2)
            draw.ellipse((i-3*factor,j-3*factor,i+3*factor,j+3*factor),fill=ink)
    for k,(u,v) in labels.items():
        x,y=u*factor,v*factor
        for rad,fill in [(19,'white'),(16,colours.get(k,'#78827d')),(14,None if k in colours else PAGE)]:
            d=rad*factor
            if fill:draw.ellipse((x-d,y-d,x+d,y+d),fill=fill)
        text(draw,x,y-factor,f'{k:02}',17*factor,'white' if k in colours else DARK,True,anchor='mm')
    im=out.resize((w,h),Image.Resampling.LANCZOS)
    g=ImageDraw.Draw(im)
    g.rectangle((w-90,26,w-28,124),fill=PAGE)
    g.polygon([(w-59,36),(w-74,83),(w-59,74),(w-44,83)],fill=DARK)
    text(g,w-59,102,'北',18,DARK,True,anchor='mm')
    g.rectangle((w-381,h-69,w-23,h-19),fill=PAGE)
    g.rectangle((w-365,h-48,w-141,h-41),fill=DARK)
    g.rectangle((w-252,h-47,w-142,h-42),fill='white')
    text(g,w-122,h-46,'200 m',20,DARK,True)
    return im


def listlines(ids):
    return ['   '.join(f'{n:02}' for n in ids[i:i+7]) for i in range(0,len(ids),7)]


def sheet(graph,meta,groups,proof):
    panel=plan(graph,meta['map'],groups)
    out=Image.new('RGB',(2090,1530),PAGE)
    g=ImageDraw.Draw(out)
    text(g,37,40,'南京大学苏州校区     /     N8     /     01–59',23,WINE,True)
    text(g,37,102,'无台阶试走路线',44,DARK,True)
    text(g,475,104,'同一色组内的实线为已逐段往返的路线。空心圆保留原编号，尚无此模式下的核验路线。',22,MUTED)
    text(g,2048,42,'室外编号之间     /     模型验证',21,MUTED,anchor='rm')
    out.paste(panel,(37,156))
    x=1657
    text(g,x,171,f"{len(proof['stations'])} 个点    {len(graph['edges'])} 条线    {len(groups)} 组",27,DARK,True,405)
    text(g,x,221,f"双向合计 {proof['metres']/1000:.2f} km   ·   {proof['stride_count']:,} 步",21,MUTED,False,400)
    y=269
    for item in groups:
        g.line((x,y,2050,y),fill=LINE,width=2)
        g.rectangle((x,y+21,x+11,y+46),fill=item['colour'])
        text(g,x+27,y+32,item['label'],23,DARK,True,302)
        text(g,2050,y+32,f"{item['edges']} 段",19,MUTED,anchor='rm')
        y+=72
        for ln in listlines(item['ids']):
            text(g,x+27,y,ln,21,item['colour'],True,350)
            y+=32
        y+=6
    require(y<1350,'legend overflow')
    g.line((x,y,2050,y),fill=LINE,width=2)
    text(g,x,y+32,'尚未接通',22,MUTED,True)
    for i,ln in enumerate(listlines(sorted(set(range(1,60))-set(proof['stations'])))):
        text(g,x,y+77+i*33,ln,21,MUTED,False,388)
    require(y+114<1468,'note overflow')
    text(g,37,1498,'标号对应行走起点，密集处只移开标号。不同组在图上靠近或相交不能换线。路线可能包含草地、门厅和坡面。',19,MUTED)
    text(g,2048,1498,'本图不能用于实地导航或无障碍认定。',19,WINE,True,anchor='rm')
    return out


def build(site,links,source,scan,viewer,out):
    base=original(site,links)
    routes=load(source)
    graph=assemble(base,routes['origin'],routes['edges'])
    require(load(scan/'paths.json')==graph,'different routes')
    proof=audit(site,links,scan)
    groups=sets(graph,proof)
    meta=data(viewer,base[0])
    image=sheet(graph,meta,groups,proof)
    out.mkdir()
    compiled=dict(source=digest(source),viewer=digest(viewer),scan=load(scan/'scan.json'),
                  links=proof,groups=groups,plate=plate(image,out/'level-links.jpg'))
    write(out/'level-links.json',compiled)
    print(compiled['plate'])


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    for name in ['site','links','source','scan','viewer','out']:
        args.add_argument(name,type=Path)
    build(**vars(args.parse_args()))
