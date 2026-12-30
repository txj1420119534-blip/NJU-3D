"""Access to Zhen and the health centre. Local axes of the western video."""
from math import pi,hypot
import numpy as np
from geometry import SCALE,mapxy
from north_frame import ORIGIN,site_xy

# End at the western ring. The two recent campus maps differ by up to
# about ten metres at this curve. Straight over the water to avoid a kink.
CLINIC=[(194.208,275.571),(264.984,275.571),(275.216,275.571),
        (281.836,272.84),(284.35,267.911),(288.127,263.781),
        (303.891,263.781),(310.877,267.857),(314.021,269.774),
        (321.619,266.622),(358.718,251.284),(367.883,247.541)]
LIGHTS=[(212.94,270.83),(246.13,281.76),(272.188,270.48),
        (302.781,258.843),(320.413,271.864),(356.49,247.063)]


def lamps(x,y):
    from geometry import uv
    h=(452.-uv(x,y)[1])*SCALE
    if h>189.:
        x,y=mapxy(*site_xy(184.143 if h<210. else 202.513,h))
    return x,y


def lift(d,grade):
    from terrain import GRADE
    rise=np.clip((d+8.)/9.72,0.,1.)
    return grade*(1.-rise)+(.043-GRADE)*rise


def shoulder(xyz,standard):
    w=np.minimum(np.clip((xyz-178.51)/13.94,0.,1.),
                 np.clip((241.21-xyz)/13.31,0.,1.))
    return (standard+w*(4.636-standard))[:,None]


def edge(s,p,q):
    def pad(x,y,u,v,z=.046,k='walk'):
        p.slab(k,x,y,u,v,-.171,z)
        s.avoid(p,[(x,y),(u,y),(u,v),(x,v)])
    # Curbs taper to the riverside walk on the north bank.
    pad(199.916,228.259,279.523,233.859,.041)
    pad(278.972,228.207,302.831,232.822,.042)
    pad(298.778,228.017,303.512,241.846,.045)
    pad(278.099,230.094,282.951,268.852,.042)
    pad(279.13,263.607,285.844,267.314,.048)
    pad(198.425,230.885,202.33,277.323)
    pad(182.171,274.394,190.15,282.58)
    pad(198.221,275.217,210.631,282.61)
    pad(206.884,231.277,211.41,271.415,.039)
    pad(206.935,265.519,211.269,275.267,.046)
    pad(235.191,276.637,249.683,283.671)
    pad(235.631,280.849,238.009,299.662,.037)
    pad(196.434,218.613,201.017,230.451,.044)
    pad(185.636,219.147,191.363,230.669,.045)
    pad(185.45,184.753,190.483,196.478,.046)
    pad(196.38,184.675,201.235,196.481,.046)
    for x in (187.928,198.976):
        pad(x-1.897,181.809,x+1.899,194.713,.058,'step')
        for i in range(9):
            p.box('line',x,183.768+.862*i,.058,3.071,.36,.013)
    for j in range(15):
        y=194.72+j*1.827
        for x in (187.983,198.714):
            p.box('joint',x,y,.054,4.236,.022,.007)
    # Thin secondary coping and independent caps on the two abutments.
    for x in (185.781,200.871):
        for y in (195.589,219.241):
            p.box('stone',x,y,.562,.479,.487,1.129)
            p.box('slate',x,y,1.165,.546,.542,.118)
            p.box('opal',x,y,1.269,.407,.415,.115)
            p.box('steel',x,y,1.343,.532,.51,.044)
        p.box('stone',x,207.501,-.299,.461,24.563,.562)
        for j in range(1,6):
            y=195.589+j*3.945
            p.box('stone',x,y,.568,.287,.274,1.129)
        p.box('oak',x,207.431,1.183,.155,23.63,.087)
    for u in (204.61,217.03,229.45,242.16,254.66,267.37,280.11):
        y=224.9+.028*(u-193.)
        q.local(p,'tree',u,y,-.096,.571*u,k=.977,conf=int(u)%4,mode='sapling')
        q.local(p,'bench',u+1.21,y+1.553,-.091,pi)
        for j in (-1,1):
            q.local(p,'shrub',u+1.117*j,y+.377,-.083,.49*u,k=.934,conf=int(u)%4,mode='spec')
    for j in range(5):
        q.local(p,'human',205.36+13.04*j,230.114+1.114*(j%2),.056,1.87*j,conf=j+3)
    for j in range(8):
        q.local(p,'bike',208.14,248.691+j*.847,.053,.14,conf=j%4)


def install(s,park):
    p=s.site('09_roads','link_north_apron','北桥引道与真园步道',*ORIGIN)
    edge(s,p,park)
    crossing(s,p,park)
    s.meta['north_bank']={'approach':CLINIC,'main_axis':171*SCALE}


def crossing(s,p,park):
    # Continue east over the ring to the planted path. Fall 10.2 cm in
    # the verge, not in one jump onto a roadway kerb.
    x,y=CLINIC[-1]
    X,Y=381.257,242.051
    L=hypot(X-x,Y-y)
    c,h=(X-x)/L,(Y-y)/L
    def pt(a,b):
        return x+a*c-b*h,y+a*h+b*c
    def quad(a,b,u,v):
        return [pt(a,b),pt(u,b),pt(u,v),pt(a,v)]
    def panel(k,a,b,u,v,z):
        p.prism(k,quad(a,b,u,v),-.181,z)
    panel('step',-5.521,-2.73,5.563,2.73,.062)
    for j in range(-4,5):
        u=.961*j
        panel('line',u-.189,-2.19,u+.189,2.19,.068)
    for v in (-1,1):
        poly=quad(-5.432,2.73*v,5.432,4.98*v)
        p.inclined('slate',poly,[.062,.062,-.043,-.043],.105)
        # Tactile warning areas and a low planting strip to keep the
        # downstream approach clear of the bridge sightline.
        u=v*4.576
        panel('ochre',u-.246,-1.899,u+.246,1.899,.065)
        for j in range(32):
            for i in range(-1,2):
                p.cylinder('ochre',*pt(u+i*.143,-1.813+j*.117),.064,.069,.032,8)
        panel('stone',5.57,min(2.218*v,4.36*v),L-2.866,max(2.218*v,4.36*v),.14)
        panel('fern',5.683,min(2.33*v,4.24*v),L-2.978,max(2.33*v,4.24*v),.212)
        for j in range(5):
            park.local(p,'shrub',*pt(6.263+j*1.146,3.27*v),.185,.49*j,
                       k=.873,conf=j%4,mode='spec')
    p.inclined('walk',quad(5.56,-2.126,L-1.891,2.126),[.061,-.056,-.056,.061],.127)
    s.avoid(p,quad(-5.49,-4.92,L-1.979,4.92))
