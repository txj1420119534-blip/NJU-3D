"""Study rooms spanning both sides of the B-wing cross aisle.

South-west groups are based on the 2F–4F diagrams. Door, glass and chair
details follow the shot of B404/B405; their repetition elsewhere is inferred.
"""
from math import pi
from model import Batch, place
from lending import area
from detailing import rounded, tube
from visitor_control import JAMB, FRONT, TOP, RAIL, MULLIONS

SECTION='Du Xia | B study rooms'
DEPTH=3.171
WIDTH=MULLIONS[-1]-MULLIONS[0]
AISLE=3.244


def furniture():
    g=Batch()
    for x in (-.19,.19):
        tube(g,'iron',(x,-.218,.026),(x,.236,.026),.015)
        tube(g,'iron',(x,-.062,.029),(x,-.072,.421),.014)
        tube(g,'iron',(x,.213,.027),(x,.275,.727),.014)
        g.box('iron',x,.005,.422,.03,.449,.034)
        for y in (-.204,.227):
            g.box('latex',x,y,.013,.049,.057,.024)
    rounded(g,'journal',0,0,.426,.484,.464,.041,.045,6)
    # A bent back on the low tubular sled, with a bullnose leading edge.
    for j in range(8):
        x,h=(j-3.5)*.064,.034*abs(j-3.5)**2/12.25
        g.box('journal',x,.262-h,.719,.0645,.048,.342-.12*h,-.04*(j-3.5))
    g.finish('seminar_chair')
    g=Batch()
    rounded(g,'mineral',0,0,.741,2.964,1.031,.037,.024,5)
    for side in (-1,1):
        g.box('iron',1.13*side,0,.365,.064,.072,.681)
        g.box('iron',1.13*side,0,.056,.073,1.009,.057)
        g.box('iron',1.13*side,0,.712,.092,.912,.058)
        for sign in (-1,1):
            g.box('red',1.13*side,sign*.473,.031,.084,.076,.06)
        g.box('iron',0,.343*side,.701,2.71,.052,.072)
    g.box('anode',0,0,.778,.388,.106,.009)
    for sign in (-1,1):
        g.box('latex',.091*sign,0,.783,.143,.069,.005)
    g.finish('seminar_table')


def screen(g):
    # Five lines in the high band and three in the lower. Break in the
    # narrower joints leaves a sliver of clear vision across the screen.
    for a,b in zip(MULLIONS,MULLIONS[1:]):
        mid,w=(a+b)/2,b-a
        door=b in (MULLIONS[4],MULLIONS[-1])
        g.box('iron',a,0,TOP/2,.061,.095,TOP)
        g.box('iron',mid,0,RAIL,w,.078,.053)
        g.box('iron',mid,0,TOP-.026,w,.093,.052)
        g.box('pinesmoke',mid,.018,(TOP+RAIL)/2,w-.056,.014,TOP-RAIL-.055)
        if not door:
            g.box('iron',mid,0,.038,w,.097,.076)
        g.box('pinesmoke',mid,.009,RAIL/2+.007,w-.058,.018,RAIL-.049)
        for lo,h,n in ((.676,.289,3),(1.30,.264,5)):
            for j in range(n):
                g.box('acid',mid,-.002,lo+(j+.5)*h/n,w-.063,.0025,h/n-.006)
        if door:
            g.box('iron',mid,.018,RAIL-.078,.597,.091,.088)
            g.box('led',mid,-.028,RAIL-.077,.342,.01,.049)
            for level in (.294,1.988):
                g.box('anode',b-.03,-.014,level,.086,.079,.116)
            for sign in (-1,1):
                y=.016+sign*.077
                tube(g,'mirrorstrip',(a+.092,y,1.05),(a+.244,y,1.05),.014,14)
                tube(g,'mirrorstrip',(a+.092,y,1.05),(a+.092,.01,1.05),.013)
            g.box('brushed',a+.084,.007,1.036,.097,.068,.169)
            tube(g,'flax',(a+.083,-.023,1.005),(a+.083,-.039,1.005),.011)
            # The card reader on the jamb is separate from the lever.
            g.box('iron',b,-.049,1.34,.103,.057,.196)
            g.box('monitor',b,-.08,1.356,.08,.009,.154)
            g.box('led',b,-.085,1.313,.026,.005,.007)
    g.box('iron',MULLIONS[-1],0,TOP/2,.086,.095,TOP)


def room_pair():
    g=Batch()
    a,b=MULLIONS[0],MULLIONS[-1]
    x=(a+b)/2
    g.box('linoleum',x,DEPTH/2,.006,WIDTH,DEPTH,.012)
    g.box('mineral',x,DEPTH,TOP/2,WIDTH,.119,TOP)
    g.box('charcoal',x,DEPTH-.065,.072,WIDTH,.016,.132)
    for i in range(5):
        g.box('sill',x,DEPTH-.061,.543+i*.541,WIDTH,.004,.006)
    for i in range(6):
        g.box('sill',a+(i+1)*WIDTH/7,DEPTH-.061,TOP/2,.006,.004,TOP)
    for t in (a,0,b):
        g.box('mineral',t,DEPTH/2,.53,.11,DEPTH,1.054)
        g.box('mineral',t,DEPTH/2,TOP-.416,.11,DEPTH,.832)
        g.box('acid',t,DEPTH/2,(1.057+TOP-.832)/2,.024,DEPTH,TOP-1.889)
        g.box('iron',t,DEPTH/2,.071,.12,DEPTH,.119)
        for z in (1.066,TOP-.825):
            g.box('iron',t,DEPTH/2,z,.052,DEPTH,.046)
        for y in (1.07,2.142):
            g.box('iron',t,y,(1.057+TOP-.832)/2,.05,.049,TOP-1.873)
    for t in (a/2,b/2):
        g.box('mineral',t,DEPTH/2,TOP+.04,abs(t)*2,DEPTH,.08)
        g.box('anode',t,DEPTH/2,TOP-.011,.686,.769,.024)
        g.box('silver',t,DEPTH/2,TOP-.027,.483,.586,.014)
        for k in range(5):
            g.box('charcoal',t,DEPTH/2-.256+k*.128,TOP-.038,.472,.012,.013)
        for j in (-1,1):
            g.box('iron',t+j*.907,DEPTH/2,TOP-.011,.317,2.815,.022)
            for i in (-1,1):
                g.box('strip',t+j*.907,DEPTH/2+i*.687,TOP-.024,.298,1.326,.013)
        g.box('mineral',t,DEPTH-.072,1.233,.223,.03,.107)
        for j in range(3):
            g.box('iron',t+(j-1)*.067,DEPTH-.09,1.233,.024,.01,.024)
        for i in range(3):
            g.box('anode',t+(.23+i*.113),.093,TOP-.227,.058,.043,.045)
    screen(g)
    g.finish('seminar_cells')


def plaque(family,number,x):
    from visitors import caption
    g=Batch()
    z=15.64
    g.box('mineral',x,FRONT-.009,z,.302,.008,.098)
    g.box('journal',x-.103,FRONT-.014,z,.095,.003,.096)
    caption(family,'研B','roomB'+number,(x-.102,FRONT-.018,z),.073,.043,
            'white',section=SECTION)
    caption(family,number,'room'+number,(x+.045,FRONT-.015,z),.162,.061,section=SECTION)
    g.finish('seminar_id_'+number,SECTION)


def suites(family):
    furniture()
    room_pair()
    a,b=MULLIONS[0],MULLIONS[-1]
    for z in (4.8,9.3,13.8):
        for side in (-1,1):
            x0=JAMB+(a+b if side<0 else 0)
            y0=FRONT-(AISLE if side<0 else 0)
            place(SECTION,'seminar_cells',x0,y0,z,pi if side<0 else 0)
            for u in (a/2,b/2):
                x=x0+side*(u-.203)
                y=y0+side*1.71
                place(SECTION,'seminar_table',x,y,z+.012)
                for j in (-1,1):
                    for i in (-1,0,1):
                        place(SECTION,'seminar_chair',x+i*.944+.076*j,y+j*.808,z+.012,0 if j>0 else pi)
                area('seminar',(x,y,z+TOP-.16),83,(2.65,1.58),(.83,.944,1.))
        g=Batch()
        # End wall, service chase and a flush finish from the east corridor.
        centre=JAMB+(a+b)/2
        g.box('linoleum',centre,FRONT-AISLE/2,z+.006,WIDTH,AISLE-.004,.012)
        g.box('mineral',centre,FRONT-AISLE/2,z+TOP+.048,WIDTH,AISLE,.092)
        g.box('mineral',JAMB+a,FRONT-AISLE/2,z+TOP/2,.094,AISLE,TOP)
        g.box('iron',JAMB+a+.053,FRONT-AISLE/2,z+.083,.012,AISLE,.142)
        for j in (-1,0,1):
            g.box('strip',centre+j*2.46,FRONT-AISLE/2,z+TOP-.013,1.76,.249,.027)
        area('seminar_aisle',(centre,FRONT-AISLE/2,z+TOP-.094),103,(6.43,1.32),(.838,.939,1.))
        g.finish('seminar_aisle',SECTION)
    plaque(family,'404',JAMB-.538)
    plaque(family,'405',JAMB+3.915)
