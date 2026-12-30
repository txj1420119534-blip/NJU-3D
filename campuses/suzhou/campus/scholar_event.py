"""The unveiling, November 2023. Independent, local historical asset.

This object is never inserted into the campus or assumed to be permanent.
Origin at the centre of the pale stonework on the lawn. Face is -Y.
"""
from math import sin,cos,pi,radians,tan
from signs import relief

BACK=(3.506,.246,1.294)
FACE=(2.689,.15,1.048)
MOVE=(.802,-.1968,.7805)
LIGHT=(4.914,.292,.039,2.722)
FILM=(-.080619,-14.028225,1.27483,90.28331,-.909196,6622.17011,1918.19872,1076.23101,-.005142845)
GROUP=(-.733936,-17.332445,1.460136,84.167999,-.740616,5962.60833,2923.59520,1352.3639,.03038444)


def assembly(s):
    def part(key,label):
        return s.part('10_places','event_'+key,'院士林 · 揭牌 | '+label,tags=(51,))
    a=part('stone','基座与两层石板')
    a.box('porphyry',0.,0.,.061,3.461,.321,.169)
    a.box('cloud',0.,0.,.791,*BACK)
    a.box('porphyry',*MOVE,*FACE)
    # The separate gold and white texts are typeset approximations.
    # Blank enamel and spare inscription margin. No attributed handwriting.
    b=part('type','立体排字及空白色板')
    def line(mat,key,x,y,z,w,h,d):
        relief(b,mat,key,x,y,z,d,w,h,source='garden-signs.json',south=True)
    line('gilt','grove',.69,-.33,.933,.958,.873,.069)
    line('line','trees',.815,-.298,.484,.447,.454,.031)
    line('mulberry','university',-1.18,-.141,.692,.809,.921,.021)
    line('mulberry','nju',-1.18,-.136,.524,.194,.199,.016)
    b.box('pearl',-1.18,-.133,1.015,.359,.024,.422)
    b.box('mulberry',-1.18,-.152,1.015,.336,.021,.399)
    b.box('merlot',1.898,-.282,.681,.091,.03,.091)
    c=part('lights','两侧立灯')
    w,u,y,h=LIGHT
    for i in (-1,1):
        x=u+i*w
        c.box('base',x,y,.019,.36,.348,.155)
        c.box('alloy',x,y,.849,.228,.232,1.577)
        c.box('slate',x,y,2.118,.152,.161,.963)
        c.box('alloy',x,y,h-.0525,.231,.234,.105)
        for j in (-1,1):
            c.box('alloy',x+j*.095,y,2.112,.039,.231,1.103)
            c.box('steel',x,y+j*.096,2.198,.157,.023,.068)
            for a in range(6):
                c.box('alloy',x+(a-2.5)*.023,y+j*.096,1.886,.008,.036,.515)
    # Static folds on the lawn after the unveiling, not a garment
    # simulation. The lower skin keeps the rolled edge visible.
    m=part('cloth','揭下的红绸')
    n,k=214,18
    points=[]
    for i in range(n+1):
        t=i/n
        x=4.183*t-1.96
        spread=sin(t*pi)**.44
        for j in range(k+1):
            u=j/k
            v=(u-.5)*(.147+.267*spread+.065*sin(31*t))
            p=x+.024*sin(7*u+t*14)
            q=-.514+.046*cos(19*t)+.051*sin(27*t)+v
            g=sin(pi*u)**.49
            h=.016+g*(.037+.029*sin(5.1*pi*u-.87*sin(17*t)+t*7)+
                      .022*sin(74*t+u*7+.4*sin(47*t))+.014*cos(109*t+13*u))
            points.append((p,q,max(.008,h+.024*g-.006)))
    size=len(points)
    base=m.verts(points+[(x,y,z-.009)for x,y,z in points])
    faces=[]
    for i in range(n):
        for j in range(k):
            u=i*(k+1)+j
            v=u+k+1
            faces.extend([(u,v,v+1,u+1),(u+size,u+1+size,v+1+size,v+size)])
    for line in [range(0,size,k+1),range(size-1,-1,-k-1),range(size-k-1,size),range(k,-1,-1)]:
        faces.extend((i,i+size,j+size,j) for i,j in zip(line,line[1:]))
    m.index(base,faces,'scarlet')


def example(s,park):
    s.meta.update(study='grove_event',local_only=True)
    assembly(s)
    # Context to compare proportions only. Excluded from the asset.
    q=s.part('00_study','sample_base','试装草地与混凝土面')
    q.slab('ochre_grass',-48.,-48.,48.,48.,-.322,.0)
    q.slab('walk',-21.,-30.,21.,-1.319,-.036,.004)
    q.slab('hill',-44.,12.,44.,41.,-.24,1.9)
    rng=s.rng
    for i in range(8):
        park.put('tree',(i-3.5)*2.46+.27,2.38,0.,k=.661,conf=i%3,mode='sapling')
    for j in range(6):
        for i in range(17):
            park.put('tree',(i-8)*3.17+rng.uniform(-.738,.34),7.62+3.81*j,0.,
                     k=rng.uniform(1.,1.57),conf=[0,1,4,0,2][i%5],mode='spec')
    for j in range(4):
        for i in range(33):
            park.put('shrub',(i-16)*1.678+rng.uniform(-.62,.5),6.94+2.01*j,.0,
                     k=rng.uniform(1.11,2.28),conf=[0,1,4,0,2][i%5],mode='spec')
    for i in range(29):
        park.put('tree',(i-14)*1.04+rng.uniform(-.29,.33),5.46+rng.uniform(-.6,.85),-.32,
                 k=rng.uniform(.32,.678),conf=[0,1,4,0,2][i%5],mode='spec')
    for key,label,cam,w,h in [
            ('UnveilFilm','V131.4',FILM,3840,2160),
            ('UnveilGroup','合影裁幅',GROUP,5454,2350)]:
        x,y,z,az,el,f,a,b,r=cam
        target=x+cos(radians(az)),y+sin(radians(az)),z+tan(radians(el))
        s.camera(key,'院士林 · 2023 年揭牌 · '+label,(x,y,z),target,36*f/w,
                 offset=((a-w/2)/w,(b-h/2)/w),roll=r)
    for key,title,p,q,lens in [
        ('Unveil','正面',(.213,-14.54,.875),(.213,0.,.777),102.),
        ('UnveilLeft','侧前',(-3.543,-4.108,1.384),(.087,.0,.795),32.71),
        ('UnveilRight','金字与凸缘',(2.926,-2.71,1.262),(.817,-.271,.828),34.3),
        ('UnveilLawn','揭牌与灯',(-2.876,-18.73,1.439),(0.,0.,1.451),50.2),
        ('UnveilBack','背面',(2.713,1.99,1.769),(.413,.0,.71),21.2),
        ('UnveilDetail','排字厚度',(-.819,-1.714,.449),(.292,-.27,.821),28.63)]:
        s.camera(key,'院士林 · 2023 年揭牌 · '+title,p,q,lens)
