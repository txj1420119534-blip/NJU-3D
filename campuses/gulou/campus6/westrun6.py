"""West: keep the original vestibule, develop the two wings past both stairs.
First-floor positions use the old plan. All upper walls and furniture are
fitted, unnumbered hypotheses. Coordinates are before the 51/56.96 correction.
"""
from math import pi,cos,sin,tau
from random import Random
import numpy as np
from kit import COLOURS,Edge,Batch,letters
from halls6 import WEST,WorkingGrid,through
from west6 import L1,L2,L3,COL,RIG,A,B,IN,OUT,S
import seminar6 as sem
import joinery6 as j

COLOURS.update(west_slate='726f64',west_moss='6e7a65',west_cream='ded3bc',
               west_nut='754631',west_base='63322a',west_veneer='975f41',
               west_file='6d8576',west_dust='efe2cb',west_night='475b6c',
               west_lab='456860',west_tan='b59068',west_led='f0e9d4',
               west_screen='415659',west_kick='4d3632',west_rub='907454',
               west_plaster='e0d7c7',west_ferric='5e5244',west_grid='ccc2af',
               west_bright='f0e6d6',west_cornice='f1ebdf',west_wire='756559')

EAST=(9.46,12.125,20.02)
REAR=(5.84,12.805,20.42)


def midthreshold(g,x,y,front,s,w):
    """An open leaf with three inset panels, a fixed fanlight and visible jamb."""
    z=L2
    d=1 if front else -1
    sign=-s if front else s
    jamb=y+sign*(w/2-.081)
    g.box('west_lime',x,y,z+3.727,.326,w+.063,.826)
    for j0 in (-1,1):
        v=y+j0*w*.5
        g.box('west_nut',x,v,z+1.672,.447,.122,3.361)
        g.box('west_base',x-d*.25,v,z+1.695,.082,.147,3.415)
        g.box('west_veneer',x-d*.291,v,z+1.71,.032,.062,3.39)
        g.box('west_kick',x-d*.241,v,z+.123,.143,.191,.239)
    g.box('west_veneer',x,y,z+3.306,.487,w+.246,.127)
    g.box('west_nut',x-d*.035,y,z+2.61,.467,w+.169,.109)
    g.box('west_base',x-d*.235,y,z+3.415,.163,w+.366,.07)
    for a in (-.24,0,.24):
        g.box('west_nut',x,y+a*w,z+2.96,.074,.046,.584)
    g.box('clear_glass',x+.067*d,y,z+2.96,.019,w-.104,.586)
    tip=x+d*(w+.081)
    cx=x+d*(w*.5+.18)
    g.box('west_base',cx,jamb,z+1.299,w-.115,.078,2.53)
    for h,height in ((.541,.797),(1.392,.694),(2.126,.508)):
        g.box('west_veneer',cx,jamb,z+h,w-.302,.097,height)
        g.box('west_nut',cx,jamb,z+h,w-.382,.105,height-.102)
    for k in (-1,1):
        g.box('brass',tip-.105*d,jamb+k*.056,z+1.043,.068,.019,.21)
        g.rod('west_copper',(tip-.106*d,jamb+.099*k,z+1.081),
              (tip-.25*d,jamb+.099*k,z+1.081),.016,1.,9)
    g.box('west_stone',x,y,z+.004,.427,w-.1,.017)
    # A plain plate above the door, without a conjectural room number.
    g.box('brass',x-.205*d,y,z+2.619,.021,.423,.103)


def midwall(g,x,s,slots,spans,front):
    d=1 if front else -1
    for lo,hi in spans:
        y=s*.5*(lo+hi)
        g.box('west_lime',x,y,L2+2.063,.322,hi-lo,4.126)
        for colour,dep,z,h in (('west_moss',.177,.628,1.244),('west_nut',.196,.092,.184),
                                 ('west_tan',.203,1.271,.048),('west_base',.193,1.219,.044),
                                 ('west_cream',.182,3.779,.196),('west_base',.197,3.877,.042)):
            g.box(colour,x-d*dep,y,L2+z,.048,hi-lo,h)
        n=max(1,int((hi-lo)/.91))
        for i in range(n):
            v=s*(lo+(hi-lo)*(i+.5)/n)
            g.box('west_lab',x-d*.201,v,L2+.691,.017,.018,.983)
    for y in slots:midthreshold(g,x,s*y,front,s,1.18)


def partition(w,g):
    # The last two smaller corner rooms had a solid wall on all four sides.
    # Shorten only the separate, original partition and span a new opening.
    a=WorkingGrid(w.scene.objects['gulou_bld_west_corridor'],WEST)
    for s in (-1,1):
        lo,hi=sorted((s*21.278,s*21.522))
        idx=a.zone((-9.771,lo,L1-.01),(-2.881,hi,5.794),8,True)
        a.p[idx[a.p[idx,0]>-3],0]=-6.121
        def part(u,v,b):
            g.box('west_lime',(u+v)*.5,21.4*s,(5.789+b)*.5,v-u,.232,5.789-b)
        part(-4.726,-2.89,L1)
        part(-6.121,-4.726,L1+2.623)
        for x in (-4.761,-6.086):
            g.box('west_base',x,21.4*s,L1+1.312,.109,.347,2.625)
        g.box('west_nut',-5.425,21.4*s,L1+2.644,1.493,.377,.144)
        # Existing west brick return occupies 2.54..2.99 and remains visible.
        midwall(g,.937,s,EAST,[(2.509,8.87),(10.05,11.535),(12.715,19.43),(20.61,27.947)],True)
        midwall(g,-2.812,s,REAR,[(0.,5.25),(6.43,8.599),(11.469,12.215),
                                  (13.395,19.83),(21.01,27.947)],False)
        for edge in (10.65,18.25):
            g.box('west_paint',5.377,s*edge,L2+2.061,8.574,.222,4.122)
        g.box('west_paint',-6.36,s*19.006,L2+2.061,6.825,.203,4.122)
    a.finish()
    for i in range(17):
        y=(i-8)*3.207
        g.box('west_lime',-.944,y,L2+3.961,3.552,.218,.334)
        g.box('west_cornice',-.944,y,L2+3.782,3.562,.242,.083)
        if i%2:
            for x in (-2.621,.736):
                g.box('west_cream',x,y,L2+3.563,.191,.219,.41)
    # Visible stone seams change tone slightly with distance under raking light.
    for base in (L1,L2):
        for x in (-2.337,.447):
            g.box('west_slate',x,0,base+.004,.061,55.712,.008)
            g.box('west_cream',x+.066,0,base+.005,.029,55.712,.009)
        for i in range(-28,29):
            g.box('west_grid',-.932,i*.963,base+.003,2.726,.006,.008)


def luminaire(w,g,label,p,size,watts,point=None):
    x,y,z=p
    sem.corridor_lamp(g,x,y,z)
    w.light('west',label,RIG,WEST,(x,y,z-.183),
            point or (x+.127,y+.283,z-2.918),watts,size,(1.,.923,.812))


def wells(w,g):
    for s in (-1,1):
        for i,z in enumerate((-.063,L1,L2)):
            if i==0:
                w.light('west','lower'+str(s),RIG,WEST,(-8.917,9.467*s,.987),
                        (-5.612,10.046*s,-.18),27,1.044)
                continue
            # The lower flight turns under the upper one with no projecting
            # pendant at head height. A shallow opal sconce lights the landing.
            mount=z+4.589
            for side in (8.676,11.396):
                x=-8.281
                d=1 if side<9 else -1
                y=s*side
                g.box('west_base',x,y,mount,.31,.132,.476)
                g.ball('west_diffuser',x,y+s*.115*d,mount,.113,.143,.166,14,8)
                for k in (-1,1):
                    g.box('brass',x,y+s*.082*d,mount+k*.186,.232,.178,.042)
            w.light('west',f'return{s}_{i}',RIG,WEST,(-8.202,s*10.021,mount+.409),
                    (-7.321,s*10.018,z+2.301),88,1.341)
            if i==2:
                # Pendant rods anchored to the transverse tie.
                g.box('beam_west',-4.426,10.032*s,L3+2.109,.231,3.174,.182)
            h=L3+1.969 if i==2 else L2+1.948
            if i==1:
                # At x=-4.25 the inclined flight above is just 0.51 higher
                # than L2. Light both flights from their sidewalls instead.
                h=L2+.172
            x=-4.184
            w.light('west',f'down{s}_{i}',RIG,WEST,(x,10.027*s,h),
                    (-4.336,9.46*s,z+.309),71,1.217)
        # Corridor light also enters the first tread and return flight.
        for k,base in enumerate((L1,L2)):
            x=-1.979
            h=(5.478,9.713)[k]
            w.light('west',f'throat{s}_{k}',RIG,WEST,(x,10.038*s,h),
                    (-5.246,10.108*s,base+1.48),86,1.412)
    for i in range(-6,7):
        x=-.933
        y=4.221*i
        if i%2==0:
            w.light('west',f'base{i}',RIG,WEST,(x,y,5.108),(x-.425,y+.612,L1+.475),
                    62,1.713)
        luminaire(w,g,f'main{i}',(x,4.143*i,9.699),1.582,83)
    # Existing ceiling lamps in 05 stay in place.
    for s in (-1,1):
        for i,y in enumerate((3.945,16.785,24.757)):
            px=.337
            for side in (-.737,.737):
                g.box('west_nut',px-.014,s*y+side,L2+.47,.398,.094,.941)
                g.box('west_base',px+.175,s*y+side,L2+.801,.077,.093,.863)
            for k in range(4):
                g.box('west_veneer',px+.066*k-.156,s*y,L2+.56,.058,1.634,.066)
            for k in range(3):
                g.box('west_veneer',px+.173,s*y,L2+.754+k*.164,.074,1.635,.126)
        g.append(j.aspidistra(674+s,.977),-2.036,s*25.761,L2+.007)
        g.append(j.aspidistra(1095+s,.805),-.161,s*21.862,L1+.007)


def layers(w):
    g=Batch()
    partition(w,g)
    wells(w,g)
    w.add('west','landing',g,COL,WEST)
    return dict(interpretation='10651 first level only, internal arrangements unmeasured',
                new_upper_doors=12,lower_end_openings=2)


def review(sc,report):
    for s in (-1,1):
        report[f'upper_corridor{s}']=through(sc,WEST,[(-.804,0),(-.804,26.735*s)],L2,.304)
        report[f'end_office{s}']=through(sc,WEST,[(-5.428,s*20.42),(-5.428,s*23.947)],L1,.304)
        for side,slots,stop in (('east',EAST,2.814),('rear',REAR,-4.988)):
            for i,v in enumerate(slots):
                report[f'upper_{s}_{side}_{i}']=through(sc,WEST,[(-.804,v*s),(stop,v*s)],L2,.304)
