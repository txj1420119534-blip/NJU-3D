"""Academic rings, lecture fan, public research platforms and lab courtyards."""
from math import pi,sin,cos,hypot,ceil
from geometry import rect,ring,arc,mapxy,rotate,lerp,SCALE
from facade import block,glazed,hip,local,ribbon


def shade_bank(p,x,y,z,w,d,n=8,axis=False):
    """Saw-tooth louvres, trusses and plenum. Preserve the roof silhouette."""
    p.box('slate',x,y,z+.186,w,d,.31)
    for i in (-1,1):
        if not axis:
            p.box('cloud',x,y+i*(d/2-.2),z+.824,w,.31,1.57)
        else:p.box('cloud',x+i*(w/2-.2),y,z+.824,.31,d,1.57)
    for j in range(n):
        t=(j+.5)/n-.5
        if axis:
            p.box('alum',x,y+t*d,z+1.057,w-.41,.45,1.94)
            p.box('pearl',x,y+t*d,z+1.996,w-.44,.66,.17)
        else:
            p.box('alum',x+t*w,y,z+1.057,.45,d-.41,1.94)
            p.box('pearl',x+t*w,y,z+1.996,.66,d-.44,.17)
    for i in (-1,0,1):
        if not axis:p.box('steel',x,y+i*d*.431,z+1.94,w+.42,.183,.21)
        else:p.box('steel',x+i*w*.431,y,z+1.94,.183,d+.42,.21)


def lab(s,p,x,y,w,d,n=5,fh=4.28,skin='ivory',pane='graphite',roof='service',
        z=0,shade=True,accent=None,end=False,base=True):
    """Alternating metal and masonry bars, operable bay proportions estimated."""
    if base:s.avoid(p,rect(x,y,w+.7,d+.7))
    top=z+n*fh
    p.box('inside',x,y,z+n*fh/2,w-.84,d-.84,n*fh-.14)
    p.box('stone',x,y,z+.07,w+.52,d+.52,.28)
    p.box('tar',x,y,top-.026,w,d,.14)
    corners=rect(x,y,w,d)
    for k,(a,b) in enumerate(zip(corners,corners[1:]+corners[:1])):
        L=hypot(b[0]-a[0],b[1]-a[1]);short=L<26
        A=pi/2*k
        if end and short:
            p.wall(skin,a,b,z,top+.64,.45)
            t=local(a,b,L*.5,.26)
            p.box('vision',*t,z+(top-z)*.5,2.64,.12,top-z-.74,A)
            p.box('charcoal',*t,z+(top-z)*.5,.07,.14,top-z-.74,A)
            continue
        p.wall(skin,a,b,z,top+.64,.45)
        for i in range(n):
            y0=z+fh*i
            length=L-2.54
            if length<=0:continue
            p.box(pane,*local(a,b,L/2,.262),y0+.585*fh,length,.068,fh*.54,A)
            if shade:p.box('alum',*local(a,b,L/2,.42),y0+.86*fh,length+.29,.673,.144,A)
            p.box('pearl' if skin=='ivory' else skin,*local(a,b,L/2,.389),y0+.318*fh,length+.41,.48,.169,A)
            count=round(length/2.87)
            for j in range(count+1):
                large=j%4==0
                p.box('steel' if not large else skin,*local(a,b,1.27+j*length/count,.32),
                      y0+.592*fh,.081 if not large else .41,.166,fh*.577,A)
        p.wall('steel',a,b,top+.641,top+.731,.521)
        if accent and (not short or k in (0,2)):
            t=L*.43 if k<2 else L*.57
            length=min(L*.37,16.6)
            for i in (-1,1):
                p.box(accent,*local(a,b,t+i*length/2,.693),z+(top-z)/2,.69,1.46,top-z,.5*pi*k)
            for i in range(1,n+1):
                p.box(accent,*local(a,b,t,.72),z+fh*i-.47,length+.741,1.57,.97,A)
    if roof=='service':
        if w>d:shade_bank(p,x,y,top,w*.82,d*.62,min(38,round(w*.32)))
        else:shade_bank(p,x,y,top,w*.61,d*.82,min(38,round(d*.32)),True)
    elif roof=='green':
        p.box('moss',x,y,top+.217,w-1.56,d-1.56,.34)
        p.box('base',x+w*.28,y+d*.21,top+1.12,5.53,6.1,2.04)
    else:
        p.box('sand',x-w*.19,y+d*.2,top+1.06,min(w*.52,11.8),min(d*.43,8.2),2.11)
        p.box('tar',x-w*.19,y+d*.2,top+2.19,min(w*.52,11.8)+.67,min(d*.43,8.2)+.67,.22)
    return top


def link(m,x,y,w,d,z,closed=True,skin='ivory'):
    m.box(skin,x,y,z-.26,w,d,.52)
    if closed:
        m.box('roof',x,y,z+3.47,w,d,.234)
        for i in (-1,1):
            if w>d:
                a=(x-w/2,y+i*d*.477);b=(x+w/2,y+i*d*.477)
            else:
                a=(x+w*.477*i,y-d/2);b=(x+w*.477*i,y+d/2)
            glazed(m,a,b,z,z+3.36,2.4,'jade','steel',cross=1)
    else:
        m.box('walk',x,y,z+.083,w,d,.14)
        area=rect(x,y,w,d)
        for k,(a,b) in enumerate(zip(area,area[1:]+area[:1])):
            if (not k%2)==(w>d):
                m.rail((*a,z+.126),(*b,z+.126),1.12,1.71)


def public_platforms(s,park):
    for side,u in [(-1,352),(1,511)]:
        for near,v in [(-1,861),(1,814)]:
            id=(19 if side<0 else 17)+int(near==1)
            w=51.3 if side<0 else 69.27
            label='公共科研平台'+('东' if side>0 else '西')+('A' if near<0 else 'B')
            key='public_'+str(id)
            p=s.site('04_science',key,label,u,v,tags=(id,))
            lab(s,p,0,0,w,29.,5,4.29,'ivory','graphite','service',end=True)
            for i in (-1,1):
                p.box('stone',w*.406*i,-14.83,10.72,1.44,1.23,21.33)
            p.slab('step',-8.-w*.43,-17,w*.5+3,-14.6,-.17,.01)
            if near<0:link(p,side*w*.26,26.55,5.24,24.3,9.98,True)
            else:
                p.box('ivory',0,-17.27,4.24,15.69,6.95,.46)
                for i in (-1,1):
                    p.box('steel',i*6.76,-19.5,2.03,.24,.23,4.12)
            for i in range(4):
                park.local(p,'bike',-4+i,-16.1,.012,1.25)
    # Dining hall overlooks the lake.
    p=s.site('04_science','canteen_19','十九食堂 | 丽泽湖西岸',570,848,tags=(39,))
    s.avoid(p,rect(0,0,33,55))
    block(p,0,0,27.36,47.,0,3,4.57,'glass','stone','bronze',2.3)
    for i in (-1,1):
        p.box('cloud',0,i*23.,13.91,32.2,3.26,.44)
        for j in range(19):
            p.box('teak',14.47*i,-23+j*2.52,6.94,.74,.171,13.69)
    hip(p,0,0,29.37,48.75,14.36,1.31,2.1,'roof',False)


def labs_south(s,park):
    p=s.site('04_science','research_3','科研综合体三 | 井院与东侧塔楼',544,947,tags=(14,))
    for side in (-1,1):
        lab(s,p,-9.9,42.1*side,94.1,29.9,5,4.59,accent='rouge')
    # Upper service towers with projected metal frames at the corner.
    lab(s,p,50.42,0,24.43,114.1,6,4.61,'cloud','vision','service',end=True)
    lab(s,p,-61.43,0,12.69,111.,4,4.58,'ivory','jade','plain',end=True)
    link(p,-8.,-.6,83.,5.12,9.17,False)
    for x in (-40.,-.45,24.69):
        p.box('lightbrick',x,-.6,4.62,.559,.61,9.22)
    p.box('walk',-.3,0,-.062,117.,53.1,.20)
    for j in range(6):
        p.box('clay',67.44,-44+j*16.9,7.84,8.55,16.13,15.69)
        p.box('roof',67.44,-44+j*16.9,15.82,9.3,16.83,.33)
    # Detached red annexes at the east bank. Keep water clear at the north.
    for i in range(3):
        q=s.site('04_science',f'research_3_annex_{i}','科研综合体三 | 湖畔配楼',634,925+i*27,tags=(14,))
        block(q,0,0,23.,18.,0,3,4.18,'glass','rouge','graphite',1.61)
        hip(q,0,0,24.,17.92,13.16,.744,1.66,'winery',False)
        s.avoid(q,rect(0,0,26,21))
    p=s.site('04_science','research_4','科研综合体四 | 六栋科研楼及连廊',287,906,tags=(15,))
    # A, B, C, D, E, F. The south face is warmer, without exposed fins.
    entries=[(31,-72,111,28,5), (47,-33.41,49,46,5), (3.51,-11,31.37,27,4),
             (-46,-12,62,30,4), (-64,52,28,91,4), (-8.1,88,83,29,4)]
    for i,(x,y,w,d,h) in enumerate(entries):
        lab(s,p,x,y,w,d,h,4.23,'limestone' if i in (0,1,3) else 'ivory',
            'bronze' if i==0 else 'graphite','service' if i in (0,1,3,5) else 'green',
            shade=i not in (0,3),accent='winery' if i in (1,3) else None)
    link(p,-13,-10,5.6,5.41,8.46)
    link(p,12,33.14,5.86,78.47,8.46,False)
    for j in range(4):
        p.box('slate',12.,9+j*17,4.13,.74,.75,8.3)
    p=s.site('04_science','vivarium','动物房',228,964,tags=(16,))
    lab(s,p,0,0,29.61,58.78,4,4.42,'cloud','jade',end=True)
    p.box('ivory',0,0,18.66,26.31,36.64,1.69)


def labs_north(s,park):
    for id,u in [(12,257),(13,368)]:
        p=s.site('04_science',f'research_{id-11}','科研综合体'+('一' if id==12 else '二'),u,653,tags=(id,))
        for side in (-1,1):
            # The arms differ across the two complexes even though the
            # pavilions follow the same grid of courtyards.
            front=side*60.62;back=side*24.86
            w=101.44 if id==12 else 93.3
            lab(s,p,0,front,w,17.83,5,4.12,'ivory','vision','service',end=True)
            for lr in (-1,1):
                x=lr*(w/2-8.71)
                lab(s,p,x,41.73*side,17.33,19.82,4,4.12,'sand','jade','green',end=True)
                if id==12:
                    lab(s,p,lr*31.28,back,38.84,15.92,4,4.12,'base','graphite','green')
                else:
                    lab(s,p,-14 if lr==-1 else 34.,back,65.66 if lr==-1 else 25.23,17.3,
                        4+(lr==-1),4.12,'stone','vision','service' if lr==-1 else 'plain')
            if id==13:
                p.box('slate',17.2,41.71*side,10.31,6.32,25.94,20.71)
                p.box('steel',17.2,41.71*side,20.77,6.9,26.8,.22)
            for x in (-28,28):
                park.local(p,'tree',x,42.64*side,-.08,side,k=.87)
        for x in (-40.3,40.3):
            link(p,x,0,6.36,34.5,8.24)
            link(p,x,0,6.23,34.5,12.36,False)
        p.box('walk',0,0,-.08,w+.4,28.53,.164)
        for x in (-30,25):
            p.box('lawn',x,0,.073,31.3,9.6,.16)
            for j in range(4):
                park.local(p,'tree',x-11.1+j*7.23,0,.146,j*.68,k=.82,conf=2)


def teaching(s,park):
    p=s.site('04_science','west_school','西区教学楼 | 两翼、内庭与紫红报告厅',476,655,tags=(3,))
    for side in (-1,1):
        lab(s,p,0,44.11*side,74.1,33.3,5,4.06,'lightbrick','graphite','green',
            accent='winery',end=True)
        if side<0:
            for x in (-27.9,27.9):
                link(p,x,0,6.24,55.,8.12)
                link(p,x,0,6.24,55.,12.18,False)
        p.box('walk',0,side*21,-.05,62,10,.17)
    block(p,-29.2,0,14.4,17.36,0,4,4.07,'glass','lightbrick','sky')
    s.avoid(p,rect(-29.2,0,14.81,18))
    p.box('walk',-37,0,6.13,11.63,17.12,.38)
    for sign in (-1,1):
        p.box('vermilion',-41.4,sign*6.33,3.06,.47,.5,6.1)
    p.box('walk',3.,0,-.074,54.53,43.3,.177)
    p.box('lawn',4.,0,.057,31.5,27.4,.14)
    for j in (0,1):
        for i in range(3):
            park.local(p,'tree',-3+i*8.34,-7.18+13.39*j,.132,i+j,k=.86,conf=i%3)
    p=s.site('04_science','west_hall','西区教学楼 | 环弧报告厅与阶梯花园',568,655,tags=(3,56))
    start=pi*.61;end=pi*1.39;n=36
    outer=arc(0,0,55,55,start,end,n);inner=arc(0,0,35.8,35.8,start,end,n)
    for i in range(n):
        a,b=outer[i],outer[i+1];u,v=inner[i],inner[i+1]
        plate=[a,b,v,u]
        p.prism('roof',plate,13.89,14.43)
        p.prism('walk',plate,5.03,5.36)
        p.prism('walk',plate,-.2,.02)
        glazed(p,a,b,0,14.39,2.07,'graphite','redwood',cross=5)
        glazed(p,u,v,.07,13.89,2.29,'bronze','iron',cross=4)
        p.wall('winery',u,v,13.8,14.97,1.03)
        p.wall('winery',u,v,5.,6.,.56)
        for j in range(2):
            pt=lerp(u,v,.5*j)
            p.box('rouge',*pt,7.17,.48,.48,14.21)
        p.wall('cloud',a,b,14.29,22.72,.63)
        p.wall('alum',a,b,22.65,22.83,.91)
    for i in (0,n):
        p.wall('rouge',outer[i],inner[i],0,14.98,.64)
    for j in range(8):
        rr=16.3+j*1.86
        p.circlewall('lawn' if j%3 else 'step',0,0,rr,rr,1.88,-.128,.19+j*.41,start,end,32)
        p.circlewall('base',0,0,rr-1.86,rr-1.86,.145,-.129,.217+j*.41,start,end,31)
    p.cylinder('walk',0,0,-.18,.019,14.56,40)
    s.avoid(p,outer+list(reversed(inner)))
    s.avoid(p,arc(0,0,32,32,pi/2,pi*1.5,21)+[(0,0)])


def build(s,park):
    public_platforms(s,park)
    labs_south(s,park)
    labs_north(s,park)
    teaching(s,park)
