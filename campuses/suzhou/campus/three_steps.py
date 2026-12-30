"""Pink stepped projections, by V125. Staircases and access are inferred."""
from math import pi
from three_frame import part,N,EAVE
from three import FLOORS,cover
from facade import glazed

LEFT,RIGHT=27.15,55.83
WEST,EAST=37.482,46.896
LOW,HIGH=39.675,44.351
FRONT=-5.372
OUT,IN=-3.968,-1.806


def run(p,z,h):
    half=(h-z)*.5
    run=HIGH-LOW
    p.stair('step',LOW,OUT,z,run,1.994,half,15,0,'lab_rose',.247)
    p.stair('step',HIGH,IN,z+half,run,1.994,half,15,pi,'lab_rose',.247)
    p.slab('lab_rose',HIGH-.024,-5.012,EAST-.175,-.728,z+half-.304,z+half-.047)
    p.slab('step',HIGH-.016,-5.012,EAST-.175,-.728,z+half-.067,z+half)
    for y in (OUT-.98,OUT+.98):
        p.rail((LOW,y,z+.149),(HIGH,y,z+half+.033),1.116,1.17,'lab_red',True)
    for y in (IN-.976,IN+.976):
        p.rail((HIGH,y,z+half+.173),(LOW,y,h+.026),1.116,1.17,'lab_red',True)
    for y in (-4.954,-.811):
        p.rail((HIGH,y,z+half),(EAST-.224,y,z+half),1.126,1.044,'lab_base',True)
    p.rail((EAST-.219,-4.958,z+half),(EAST-.219,-.806,z+half),1.13,1.032,'lab_base',True)


def hall(p):
    p.slab('terrazzo',LEFT-.057,-5.642,RIGHT+.164,7.031,-.121,FLOORS[0])
    p.slab('cloud',LEFT,6.667,RIGHT,7.114,FLOORS[0],4.928)
    for x,y in ((27.08,27.35),(55.706,56.1)):
        p.slab('lab_base',x,-.565,y,6.785,.056,4.973)
    for start,end in [(LEFT,30.108),(34.308,38.191),(38.191,49.284),(52.883,RIGHT)]:
        glazed(p,(start,-.141),(end,-.141),.066,4.589,1.49,'clear','anodized',cross=1)
        p.slab('lab_red',start,-.28,end,.121,.056,.277)
    p.slab('steel',LEFT,-.295,RIGHT,.037,4.487,4.731)
    for x in (30.108,34.308,49.284,52.883):
        p.box('anodized',x,-.099,2.327,.134,.321,4.632)
    for x in [30.611,38.102,45.747,51.02]:
        p.slab('oak',x-.246,3.674,x+.246,4.197,.05,4.932)
        p.slab('opal',x-.076,.631,x+.076,5.897,4.608,4.69)
    for x in [36.47,41.258]:
        p.box('slate',x,5.937,.321,3.473,.63,.487)
        p.box('oak',x,5.937,.573,3.605,.711,.108)
    for j in range(16):
        p.box('teak',29.393+1.681*j,6.596,2.364,.197,.274,4.713)


def bands(p,z,h,i):
    x=[27.217,27.359,27.517,23.944,30.748][i]
    u=[55.566,55.562,55.892,59.82,59.743][i]
    if i:
        for a,b in [(x,LOW),(EAST-.131,u)]:
            p.slab('lab_red',a,FRONT,b,.086,z-.519,z-.102)
            p.slab('club_tile',a,FRONT+.081,b,.01,z-.117,z)
            p.rail((a,FRONT+.172,z),(b,FRONT+.172,z),1.143,1.31,'lab_base',True)
            for k in (a,b):
                if k in (LOW,EAST-.131):continue
                p.rail((k,FRONT+.183,z),(k,-.171,z),1.136,1.202,'lab_base',True)
        p.slab('lab_red',LOW-.167,-.644,EAST+.102,-.09,z-.258,z)
        p.rail((LOW,-.615,z),(EAST-.147,-.615,z),1.106,1.233,'lab_red',True)
        p.rail((EAST-.051,-5.004,z),(EAST-.051,-.738,z),1.165,1.324,'lab_base',True)
    for j,t in enumerate((x,WEST,EAST,u)):
        width=(1.498 if j in (0,3) else .746)
        if j==0 and i==4:width=.546
        p.box('lab_rose',t,FRONT+.246,(z+h)/2,width,.531,h-z+.344)
        p.box('lab_pink',t,FRONT-.052,(z+h)/2,width+.012,.079,h-z+.359)
        if j in (0,3):
            p.box('lab_red',t,FRONT/2,(z+h)/2,.252,-FRONT,h-z+.025)
        if i==0:p.box('base',t,FRONT+.245,.212,width+.062,.604,.448)
    if i==4:
        p.slab('lab_rose',x-.293,FRONT,u+.76,.614,h-.349,h+.33)
        p.slab('lab_pink',x-.341,FRONT-.073,u+.824,.41,h+.292,h+.457)


def build(s):
    p=part(s,'research_3_terrace','A 座 · 退台外廊')
    cover(s,p,23.536,FRONT-.311,60.651,.583)
    hall(p)
    for i,(z,h) in enumerate(zip(FLOORS,FLOORS[1:])):
        bands(p,z,EAVE if i==4 else h,i)
        if i<4:run(p,z,h)
        else:p.rail((LOW,-5.,z),(LOW,-2.902,z),1.121,1.08,'lab_red',True)
    # Shorter court-side frame in the same sight line. Lower bays are
    # obscured in the video and are only indicative.
    y=N-28.654
    for i,z in enumerate(FLOORS):
        u=28.34+(i%2)*2.773
        v=56.932-.83*(i%3)
        p.slab('lab_rose',u,y,v,y+5.667,z-.074,z+.237)
        p.slab('lab_pink',u-.042,y-.052,v+.064,y+5.657,z+.213,z+.321)
        if not i:continue
        lo=FLOORS[i-1]
        p.rail((u,y+.169,lo+.321),(v,y+.169,lo+.321),1.086,1.284,'lab_red',True)
        for x in (u+.371,u+7.483,v-8.167,v-.371):
            p.box('lab_rose',x,y+.32,(lo+z)/2,.629,.781,z-lo+.213)
    cover(s,p,28.34,y-.221,56.992,y+5.71)
