"""Provisional study layout, separately replaceable with a library survey."""
from math import pi
from random import Random
from civic import xyz
from geometry import GRID
from library import part
from library_frame import CENTER,Z,TOP,READING
from library_access import STOPS
from entrance import library as study_table


def shelves(s):
    """One two-sided bay. Blocks of bindings group neighbouring books by colour."""
    m=s.part('02_library','library_stack','图书馆 | 双面书架',proto=True,tags=(4,))
    rng=Random(402)
    tones=('paper','brass','lilac','limestone','rouge','oak','denim',
           'paper','teak','iron','scarlet','bluecoat','fir','cloud')
    for x in (-1.159,0.,1.159):
        m.box('oak',x,0.,1.014,.065,.667,2.028)
    m.box('teak',0.,0.,1.,2.324,.026,2.)
    m.box('iron',0.,0.,.048,2.301,.57,.096)
    for i in range(6):
        z=.123+.374*i
        m.box('oak',0.,0.,z,2.373,.664,.042)
        if i==5:break
        for j in (-1,1):
            for u in (-1.123,.041):
                x=u
                for t in range(5):
                    w=rng.uniform(.089,.212)
                    h=rng.uniform(.23,.331)
                    m.box(rng.choice(tones),x+w/2,.169*j,z+.021+h/2,w-.009,.267,h)
                    if t%2:
                        m.box('paper',x+w/2,.305*j,z+.073,w-.026,.011,.021)
                    x+=w
    return m


def foyer(s,park):
    m=part(s,'library_reception','借还台、导览屏与迎宾照明')
    for k in (-1,1):
        x,y=k*7.424,-20.266
        m.box('iron',x,y,Z+.085,6.442,1.081,.17)
        m.box('teak',x,y,Z+.564,6.594,1.209,.891)
        for i in range(38):
            m.box('cedar',x-3.206+i*.1732,y-.624,Z+.577,.103,.076,.863)
        m.box('alabaster',x,y,Z+1.039,6.824,1.49,.112)
        m.box('light',x,y-.672,Z+.954,6.718,.054,.036)
        for d in (-1.33,1.33):
            m.box('anodized',x+d,y,Z+1.21,.072,.185,.257)
            m.box('iron',x+d,y,Z+1.426,.756,.08,.397)
            m.box('screen',x+d,y+.044,Z+1.426,.719,.025,.354)
            m.box('paper',x+d-.678,y-.152,Z+1.145,.31,.422,.1,d*.1)
        for j in range(13):
            u=x-3.94+.657*j
            m.box('oak',u,y,Z+3.652,.108,3.485,.245)
            m.box('light',u+.315,y,Z+3.626,.098,2.751,.078)
            for d in (-.96,.96):
                m.box('anodized',u,y+d,Z+4.107,.035,.037,.925)
        park.local(m,'human',x-k*1.287,y+1.171,Z,k*.64,conf=3+k)
        park.local(m,'human',x+k*1.475,y-1.44,Z,-k*.32,conf=4+k)
        # Information kiosks beside the laterally offset alcoves.
        for d in (-1,1):
            u,v=k*15.732,d*11.822
            m.box('graphite',u,v,Z+1.161,.508,1.876,2.31)
            m.box('brass',u-k*.216,v,Z+1.561,.208,1.671,1.193)
            m.box('screen',u-k*.327,v,Z+1.558,.028,1.59,1.093)
            for j in range(7):
                m.box('pearl',u-k*.349,v+.529-j*.169,Z+1.57,.038,.061,.967)
        # A pair of free-standing reference islands under the atrium.
        m.circlewall('oak',k*6.75,5.21,3.021,2.861,.76,Z,Z+.414,
                     lo=-pi/4,hi=1.238*pi,n=27)
        m.circlewall('denim',k*6.75,5.21,3.018,2.859,.813,Z+.413,Z+.526,
                     lo=-pi/4,hi=1.238*pi,n=27)
        m.cylinder('teak',k*6.75,5.21,Z,Z+.684,1.73,24)
        m.cylinder('terrazzo',k*6.75,5.21,Z+.681,Z+.764,1.825,32)
        for l in range(5):
            m.box('paper' if l%2 else 'winery',k*6.75,5.21,Z+.781+l*.034,.421,.583,.036,l*.167)
        for i in range(10):
            m.box('brass',k*(2.604+i*.139),0.,Z+.003,.026,28.97,.008)


def furniture(s,park):
    foyer(s,park)
    stack=shelves(s)
    pod=s.part('02_library','library_study','图书馆 | 阅览桌与台灯',proto=True,tags=(4,))
    study_table(pod,0.,0.,0.)
    for u in (-.983,.983):
        pod.box('brass',u,0.,1.011,.042,.043,.389)
    pod.box('iron',0.,0.,1.233,2.217,.127,.088)
    pod.box('light',0.,0.,1.196,2.172,.136,.048)
    m=part(s,'library_columns','书厅柱列与顶灯')
    for k in (-1,1):
        for x in (-28.978,-15.527,-4.929,4.929,15.527,28.978):
            m.cylinder('alabaster',x,k*26.173,Z,TOP-.291,.395,12)
        for x in (15.527,28.978):
            for y in (-14.36,0.,14.36):
                m.cylinder('alabaster',x*k,y,Z,TOP-.34,.386,12)
        for i,z in enumerate(STOPS):
            if i==2:continue
            h=STOPS[i+1] if i<7 else TOP-.127
            for j in range(3):
                m.box('opal',k*(18.614+4.625*j),0.,h-.728,.161,29.832,.081)
                m.box('teak',k*(18.614+4.625*j),0.,h-.587,.322,29.865,.257)
            for y in (-18.283,18.283):
                m.box('light',k*11.72,y,h-.683,22.48,.177,.143)
            for j in range(4):
                y=-12.43+j*8.293
                for x in (23.754,26.733):
                    stack.add(*xyz(CENTER,k*x,y,z),GRID+pi/2)
                    stack.add(*xyz(CENTER,k*x,y+2.414,z),GRID+pi/2)
            for u in (5.816,11.339,17.741,23.618):
                pod.add(*xyz(CENTER,k*u,20.532,z),GRID)
            if z>=READING:
                for u in (5.816,11.339,17.741,23.618):
                    for y in (-28.991,28.991):
                        pod.add(*xyz(CENTER,k*u,y,z),GRID)
                for y in (-11.536,-6.047,-.562,4.928,10.418):
                    pod.add(*xyz(CENTER,k*31.094,y,z),GRID+pi/2)
                park.local(m,'human',k*8.12,-25.251,z,i+.92,conf=(i+k)%6)
                park.local(m,'human',k*22.891,18.798,z,-.235*i,conf=i%6)
    for k in (-1,1):
        for y in (-2.032,3.989,9.36):
            park.local(m,'human',k*21.832,y,Z,pi*k/2,conf=int(y)%6)
