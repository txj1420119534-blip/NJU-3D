"""Historical exhibition by the B entrance, October 2009. Headings only.
The original faces, artwork, logos and exhibition text are not reproduced.
"""
from math import cos, sin, pi
from random import Random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from detailing import rounded, tube
from lending import area
from model import Batch, place
from observation import exhibit, SHOW_W, SHOW_D, SHOW_H
from surface import finish

ROOM = 'Du Xia | Alumni exhibition'


def plaque():
    from stacks import label
    g=Batch()
    depth=SHOW_D
    for j in range(22):
        z=SHOW_H*(j+.5)/22
        g.box('graphite',SHOW_W/2,depth/2,z,SHOW_W,depth,SHOW_H/22-.003)
    for x in (.63,1.434,2.23):
        g.box('rubber',x,-.0009,SHOW_H/2,.005,.002,SHOW_H-.004)
    # Photograph held by glass studs. Its place is indicated by frosted glass.
    g.box('frost',2.891,-.031,1.814,.294,.043,.382)
    for x in (2.775,3.007):
        for z in (1.652,1.975):
            tube(g,'silver',(x,.005,z),(x,-.062,z),.011,9)
    g.finish('exhibition_wall')
    place(ROOM,'exhibition_wall',*exhibit(0,0,0),pi/2)
    font_path=Path('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc')
    if font_path.is_file():
        font=bpy.data.fonts.load(str(font_path))
        for j,(w,h,y,text) in enumerate([
                (1.055,.151,2.231,'百年南大树芳华'),(.909,.081,2.081,'— 南京大学杰出校友展览')]):
            label(Matrix.Rotation(pi/2,3,'Z')@Matrix.Rotation(pi/2,3,'X'),
                  exhibit(3.014-w*.5,-.008,y),text,h,'exhibit_'+str(j),'ivory',font,
                  width=w,section=ROOM)
        bpy.data.fonts.remove(font)


def pot():
    rng=Random(1031)
    g=Batch()
    for h,r,s,t in [(0,.128,.101,.037),(.037,.101,.071,.281),
                    (.318,.074,.147,.077),(.395,.147,.223,.177),(.572,.236,.229,.042)]:
        g.post('ceramic',0.,0.,h,r,t,24,s)
    g.post('loam',0.,0.,.603,.208,.023,24)
    for j in range(20):
        a=2*pi*j/20
        tube(g,'ceramic',(.117*cos(a),.117*sin(a),.378),
             (.211*cos(a),.211*sin(a),.564),.014)
    for j in range(53):
        a=2.4*j
        r=rng.uniform(.02,.211)
        h=rng.uniform(.72,.854)-.29*r
        x=r*cos(a)
        y=r*sin(a)
        tube(g,'leaf',(x*.6,y*.6,.611),(x,y,h),.0035,5)
        for i in range(3):
            b=j+i*2*pi/3
            start=Vector((x,y,h-.077))
            side=Vector((-sin(b),cos(b),0))*.017
            q=Vector((cos(b),sin(b),rng.uniform(-.36,.43)))*.116
            leaf=[start,start+.6*q-side,start+q,start+.6*q+side]
            g.solid(rng.choice(('leaf','leaf2','canopy')),leaf,[u+Vector((0,0,.004)) for u in leaf])
        if j%3==1:
            for i in range(8):
                b=a+i*pi/4
                g.post('blossom',x+.014*cos(b),y+.014*sin(b),h,.01,.029,5,.017)
            g.post('golden',x,y,h+.007,.018,.027,9)
    g.finish('marigold')
    for x,y in ((-.385,.273),(.927,-.363),(-.513,1.01)):
        place(ROOM,'marigold',*exhibit(x,y,0.))
    for x,y in ((.234,-.314),(1.653,-.223)):
        place(ROOM,'palm',*exhibit(x,y,0.),x).scale=(.52,.52,.60)


def gallery():
    g=Batch()
    g.box('joinery',2.846,-.632,.024,.701,.736,.047)
    g.box('joinery',2.846,-.922,.492,.683,.117,.913)
    # Tilted reading stand looking towards visitors from the gates.
    g.curtain('joinery',(2.503,-.934),(3.19,-.934),(2.503,-.458),(3.19,-.458),.936,1.480,.073)
    g.curtain('slip',(2.542,-.948),(3.146,-.948),(2.542,-.518),(3.146,-.518),.993,1.445,.021)
    g.box('silver',2.849,-.98,.949,.699,.112,.042)
    g.box('latte',2.76,3.043,1.948,7.486,.124,3.899)
    for j in range(11):
        z=.169+j*.337
        g.box('oak',2.767,2.977,z,7.461,.006,.011)
    for i in range(7):
        x=-.09+i*.831
        g.box('slip',x,2.946,1.779,.682,.024,1.116)
        g.box(('wine','card','cover','ink')[i%4],x,2.921,1.853,.634,.034,.915)
        g.box('brass',x,2.917,1.133,.411,.013,.076)
    for x in (.351,2.612,4.877):
        g.box('oak',x,1.68,.232,.491,.567,.473)
        rounded(g,'black_hide',x,2.086,.097,1.643,.712,.371,.09)
        rounded(g,'black_hide',x,2.393,.12,1.661,.173,.684,.071)
    g.box('white',2.32,.948,3.946,8.261,4.46,.168)
    for y in (.154,2.356):
        g.box('silver',2.282,y,3.804,8.261,.076,.121)
        for i in range(6):
            x=-1.19+1.292*i
            g.post('silver',x,y,3.698,.022,.116,10)
            g.post('white',x,y,3.581,.084,.137,14)
            g.post('light',x,y,3.576,.079,.017,14)
    g.finish('archive')
    place(ROOM,'archive',*exhibit(0.,0.,0.),pi/2)
    area('archive',exhibit(1.761,1.257,3.519),124.,(2.91,5.71))
    area('plaque',exhibit(1.96,-1.18,3.419),87.,(.97,3.851),(.966,.957,.937),(-.481,0.,-.71))


def build():
    finish('graphite','46464b',.63,.014,.21,43.)
    finish('ceramic','dad7d3',.204,.02,.046,37.)
    finish('blossom','f48215',.52)
    finish('golden','ffc124',.53)
    plaque()
    pot()
    gallery()
