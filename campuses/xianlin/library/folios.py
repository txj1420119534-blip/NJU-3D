"""Detailed timber cases and working lights. Position within A is provisional."""
from math import cos, sin, pi, tau
from random import Random

from model import Batch, place
from detailing import tube
from lending import area
from surface import finish
from visitor_control import RARE, BAY, PIER, CORNICE, room

ZONE='Du Xia | 4F special collections'
SPACING=.913
EDGE=2.322


def station(g,name):
    g.v=[room(x,y,z) for x,y,z in g.v]
    g.finish(name,ZONE)


def repeat(key,x,y,z=0,angle=0):
    place(ZONE,key,*room(x,y,z),angle-pi/2)


def sconce():
    g=Batch()
    for w,d,z,t in ((.054,.227,2.49,.397),(.071,.069,2.41,.171),(.095,.071,2.644,.048)):
        g.box('bronze',0,.0,z,w,d,t)
    arc=[(.117*(1.-cos(pi*i/13)),0,2.677+.081*sin(pi*i/13)) for i in range(14)]
    for p,q in zip(arc,arc[1:]):
        tube(g,'bronze',p,q,.011,10)
    for r,h,t in ((.014,2.63,.079),(.074,2.597,.033),(.093,2.562,.031),(.062,2.321,.042),(.022,2.281,.048)):
        g.post('bronze',.234,0,h,r,t,8)
    g.post('opal',.234,0,2.356,.053,.221,8,.079)
    for i in range(8):
        a=tau*i/8
        tube(g,'bronze',(.234+.054*cos(a),.054*sin(a),2.343),
             (.234+.086*cos(a),.086*sin(a),2.573),.008,6)
    g.finish('beaded_lantern')


def pier():
    g=Batch()
    for z,w,t in ((0,.548,.073),(.073,.536,.019),(.092,PIER,.934),(1.026,.553,.048),
                  (1.074,.533,.033),(1.107,PIER,1.674),(2.781,.523,.043),(2.824,.519,.181),
                  (3.005,.583,CORNICE-3.005)):
        g.box('mahogany',PIER/2,.442,z+t/2,w,.885+w-PIER,t)
    for j in range(19):
        for z in (1.08,3.023):
            g.box('ebony',.014+j*.026,-.015,z,.014,.015,.023)
            g.box('ebony',.541,.033+j*.045,z,.015,.027,.024)
    for y in (.225,.681):
        for z,h in ((.338,.41),(.796,.367),(1.93,1.546)):
            for s in (-1,1):
                g.box('ebony',PIER+.008,y+s*.181,z,.023,.021,h)
                g.box('ebony',PIER+.008,y,z+s*(h-.019)/2,.031,.373,.031)
    g.box('mineral',PIER+.014,.448,1.38,.023,.142,.088)
    g.finish('case_pier')


def binding():
    for colour,tag in enumerate(('rose','madder','pine','pine2','plain')):
        g=Batch()
        rng=Random(887+colour)
        v=0.
        while v<SPACING-.055:
            w=rng.uniform(.022,.042) if colour<4 else rng.uniform(.031,.061)
            h=rng.uniform(.279,.292) if colour<4 else rng.uniform(.198,.295)
            x=rng.uniform(-.052,-.031)
            y=v+w/2
            mat=tag if colour!=4 else rng.choice(('mineral','card','sill','cover','paper','rose','red'))
            g.box(mat,x-.092,y,h/2,.196,w-.0017,h)
            g.box(mat,x+.007,y,h*.5,.007,w-.004,h-.004)
            g.box('paper',x-.091,y,h,.181,w-.009,.002)
            if colour!=4:
                g.box('bronze',x+.011,y,.028,.002,w-.006,.019)
                for k in range(3):
                    g.box('bronze',x+.011,y,h-.03-.019*k,.002,.008,.013)
            if rng.random()<.188:
                g.box('slip',x+.012,y,.061,.003,w-.005,.017)
            v+=w
        g.finish('bound_'+str(colour))


def tall_cases():
    g=Batch()
    for j in range(4):
        start=BAY*j+1.196
        repeat('case_pier',0,BAY*(j+1))
        repeat('beaded_lantern',PIER+.029,BAY*(j+1)+.442)
        for k in range(8):
            y=start+SPACING*k
            g.box('ebony',-.298,y+.5*SPACING,CORNICE/2,.071,SPACING,CORNICE)
            g.box('mahogany',-.17,y,1.442,.337,.022,2.865)
            for i in range(8):
                z=.068+i*.394
                g.box('mahogany',-.146,y+.457,z,.299,SPACING-.017,.021)
                if i==7 or (i==0 and (j or k%5)) or (i==1 and j and k%3):
                    continue
                index=4 if j and i<5 else (0 if (i+k)%4 else 1) if k<5 else 2+(i+k)%2
                repeat('bound_'+str(index),0,y+.012,z+.012)
        g.box('mahogany',-.135,BAY*(j+1)-3.651,.035,.352,7.31,.068)
        g.box('mahogany',-.135,BAY*(j+1)-3.651,2.923,.348,7.318,.196)
        g.box('ebony',-.109,BAY*(j+1)-3.651,3.029,.459,7.327,.054)
    # A recessed return protects the west end, an indexed row closes the east.
    g.box('mahogany',-.163,.578,1.534,.326,1.188,3.064)
    g.box('mahogany',6.263,35.208,1.541,13.127,.362,3.083)
    for i in range(13):
        x=2.457+SPACING*i
        for j in range(6):
            z=.147+j*.438
            g.box('mahogany',x,34.784,z,SPACING,.499,.034)
            repeat('bound_4',x-.443,34.517,z+.018,-pi/2)
        g.box('mahogany',x+SPACING/2,34.783,1.364,.026,.489,2.729)
    g.box('ebony',8.113,34.752,2.77,11.926,.557,.11)
    station(g,'bound_wall')


def short_cases():
    g=Batch()
    for i in range(14):
        y=1.905+i*2.561
        g.box('mahogany',6.286,y+.326,1.132,7.922,.654,.106)
        g.box('ebony',6.286,y+.324,1.081,7.972,.689,.042)
        g.box('mahogany',6.286,y+.326,.581,7.882,.038,.959)
        for j in range(7):
            x=EDGE+1.112*j
            g.box('mahogany',x+.035,y+.318,.538,.07,.633,1.061)
            for k in range(4):
                z=.085+.295*k
                g.box('mahogany',x+.551,y+.314,z,1.066,.619,.032)
                if k!=3:
                    for sign in (-1,1):
                        # Compact books in the high-density runs share
                        # a single cover band and a repeated row of tabs.
                        g.box('paper',x+.548,y+.326+sign*.146,z+.128,1.047,.236,.226)
                        for n in range(9):
                            g.box(('rose','cover','pine2','sill','slip','red')[(n+i+k)%6],
                                  x+.131+n*.108,y+.326+sign*.265,z+.117,.105,.014,.211)
    station(g,'low_stacks')


def build():
    finish('opal','ead9ad',.36,.061,.16,76.,lamp=.41)
    finish('bronze','ab8658',.27,.672,.23,50.)
    finish('mahogany','693e30',.34,.095,.32,12.)
    finish('ebony','3b221d',.264,.133,.216,19.)
    finish('rose','b25460',.55,0.,.16,52.)
    finish('madder','913f50',.56,0.,.13,47.)
    finish('pine','2c5051',.41,.032,.11,66.)
    finish('pine2','365559',.44,0.,.14,56.)
    g=Batch()
    g.box('linoleum',6.,16.9,-.006,14.938,37.,.012)
    for j in range(31):
        y=-1+j*1.168
        g.box('mineral',6.,y,3.132,14.811,1.044,.088)
        g.box('anode',6.,y+.571,3.156,14.801,.169,.046)
        for k in range(7):
            g.box('strip',k*1.993+(j%2)*.877-.271,y+.57,3.096,1.368,.164,.023)
        if j%5==1:
            g.box('sill',3.38,y,3.076,.776,.738,.034)
            for i in range(6):
                g.box('iron',3.38,y-.277+i*.104,3.047,.611,.033,.027)
    for j in range(4):
        area('special',room(1.706,4.45+j*BAY,2.961),308,(6.32,4.24),(.989,.892,.891))
        area('special',room(6.28,4.45+j*BAY,2.943),441,(7.21,5.1),(.992,.899,.914))
    station(g,'rare_ceiling')
    sconce()
    pier()
    binding()
    tall_cases()
    short_cases()
