"""Zheng Gang Building. Fit section JJC4 58a, including the two exterior datums.

The wider room distribution is taken from the published ground floor. Furniture,
the internal flight and detail within the northern light well are approximations.
"""
from math import pi, cos, sin
import numpy as np
from kit import Edge, edges, rectangle, letters
from masonry import door

F=.082
T=F+2.4
LEVELS=[-2.33,-1.50,0.,4.05,7.65,11.25,14.85,19.05,20.85]


def set_section(*batches):
    for g in batches:
        xyz=np.array(g.v)
        xyz[:,2]=np.interp(xyz[:,2],[-.611,0,1.623,5.812,9.856,13.934,17.85,22.17,24.2845],LEVELS)+F
        g.v=xyz.tolist()


def entrance(g,t):
    # South steps approach the teaching building from the Hankou Road axis.
    e=Edge(g,(-6.22,-4.432),(6.22,-4.432))
    s=Edge(t,(-6.22,-4.432),(6.22,-4.432))
    x=e.length/2
    for j in range(4):
        u=x+(j-1.5)*3.573
        e.box('limestone',u,2.996,F+1.865,.881,.921,3.737)
        e.box('lightstone',u,2.996,F+3.597,1.347,1.258,.485)
        e.box('granite',u,2.996,F+.276,1.094,1.061,.551)
        if j in (1,2):
            s.box('bronze',u,3.477,F+2.069,.297,.162,.729)
            s.box('lampglass',u,3.564,F+2.077,.228,.069,.519)
    e.box('granite',x,1.924,F+3.868,12.412,4.263,.398)
    e.box('lightstone',x,2.012,F+4.099,12.617,4.419,.144)
    for j in (-1,1):
        door(s,x+j*3.573,.233,F,2.344,3.227,'steel')
        for u in (j*1.498,j*2.29):
            s.box('steel',x+u,.088,F+1.636,.162,.491,3.266)
        s.box('pane',x+j*1.894,.136,F+1.626,.776,.143,3.249)
    e.box('steel',x,.176,F+2.917,3.037,.269,.732)
    e.box('glass',x,.341,F+2.91,2.921,.126,.556)
    for j in range(7):
        s.box('silvery',x+(j-3)*.469,.431,F+2.91,.068,.083,.632)
    # Split centre entry. Leaves are open, full clear height > 2.5 m.
    for side in (-1,1):
        u=x+side*1.466
        s.box('rail',u,-.592,F+1.261,.102,1.465,2.536)
        s.box('glass',u,-.657,F+1.502,.135,1.329,1.661)
        s.box('silvery',u-side*.067,-1.203,F+1.23,.111,.059,.566)
    e.box('weather',x,2.86,F-1.322,11.945,5.723,2.529)
    e.box('lightstone',x,2.86,F-.037,11.968,5.717,.074)
    for j in range(1,11):
        z=F-.15*j
        q=5.716+.341*(j-.5)
        e.box('granite',x,q,z-.709,11.961,.343,1.312)
        e.box('limestone',x,q+.015,z-.033,11.981,.377,.066)
        s.box('granite',x,q+.172,z-.002,11.884,.014,.007)
        for side in (-1,1):
            e.box('weather',x+side*6.17,q,z-.367,.369,.342,1.605)
    for j in (-1,1):
        u=x+j*6.17
        e.box('weather',u,2.852,F-.623,.369,5.715,2.219)
        s.box('granite',u,2.862,F+.506,.418,5.717,.139)
        s.rod('granite',(u,5.648,F+.517),(u,9.173,F-1.033),.194,n=8)
    # North landing at +2.40. A low wall lines the raised approach and light well.
    e=Edge(g,(6.223,11.443),(-6.223,11.443))
    x=e.length/2
    for i in (-1,1):
        e.box('granite',x+i*2.475,1.467,T+1.184,.342,.411,2.37)
        e.box('steel',x+i*1.598,.235,T+1.121,.149,.477,2.29)
        e.box('brick',x+i*2.148,-.177,T+.992,.979,.393,2.31)
        e.box('glass',x+i*1.516,-.53,T+1.049,.13,1.566,2.087)
    e.box('plaster',x,1.073,T+2.403,6.179,3.113,.177)
    e.box('granite',x,4.839,T-1.787,5.967,9.666,3.473)
    e.box('concrete',x,4.848,T-.038,5.986,9.681,.077)
    for i in (-1,1):
        e.box('graybrick',x+i*2.824,5.747,T+.304,.297,7.375,.689)
        e.box('limestone',x+i*2.824,5.77,T+.673,.387,7.486,.118)
    g.box('concrete',0,27.461,T-1.685,17.493,12.884,3.179)
    g.box('weather',0,27.461,T-.058,17.588,12.944,.116)
    for j in range(19):
        t.box('granite',-8.342+j*.924,27.461,T+.003,.013,12.91,.009)
    for j in range(14):
        t.box('granite',0,21.473+.923*j,T+.004,17.587,.014,.01)
    # W69 shows an inset skylight in the middle of this upper paved square.
    for edge in edges(g,rectangle(7.971,7.972,0,27.814)):
        edge.box('graybrick',edge.length*.5,.018,T+.316,8.063,.282,.651)
        edge.box('limestone',edge.length*.5,.018,T+.674,8.208,.361,.115)
    t.frustum('sky_glass',0,27.814,T+.136,7.811,7.81,T+.596,4.023,4.024)
    for i in range(-2,3):
        t.box('zinc',i*.991,27.814,T+.599,.036,4.013,.033)
        t.box('zinc',0,27.814+i*.991,T+.601,4.012,.034,.035)
    for u in (-1,1):
        for v in (-1,1):
            t.rod('steel',(3.86*u,27.814+3.86*v,T+.156),(1.939*u,27.814+1.939*v,T+.633),.031)
    # VR21: the parapet faces the stone memorial. Descend at the two ends.
    g.box('graybrick',0,33.783,T+.342,8.329,.279,.749)
    t.box('granite',0,33.783,T+.738,8.373,.314,.082)
    for side in (-1,1):
        count=8 if side<0 else 9
        rise=.165
        mid=5.918*side
        for j in range(1,count+1):
            z=T-j*rise
            v=33.935+.371*(j-.5)
            g.box('concrete',mid,v,z-.866,3.47,.373,1.625)
            t.box('granite',mid,v+.017,z-.036,3.483,.395,.072)
            t.box('limestone',mid,v+.183,z-.003,3.457,.016,.019)
        for s in (-1,1):
            edge_x=mid+s*1.868
            y0=33.87
            y1=33.935+.371*count+.112
            h0=T+.717
            h1=h0-(count+.67)*rise
            for a,b,k in [(-2.987,0.,'graybrick'),(-.007,.066,'granite')]:
                g.add(k,[(edge_x+d,y,z+h) for h in (a,b) for y,z in ((y0,h0),(y1,h1)) for d in (-.144,.144)],
                      [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
        u=8.316*side
        g.box('graybrick',u,27.424,T+.329,.323,12.872,.779)
        g.box('granite',u,27.424,T+.749,.371,12.927,.064)
        g.box('graybrick',8.031*side,33.762,T+.348,.784,.308,.749)
        t.box('granite',8.041*side,33.723,T+.742,.846,.343,.081)
        g.box('graybrick',5.437*side,21.168,T+.306,5.65,.314,.741)
        t.box('granite',5.437*side,21.168,T+.716,5.696,.335,.079)
    # High sidelight and four wheeled bins visible behind the skylight.
    for side in (-1,1):
        door(e,x+side*2.219,.217,T,1.348,2.223,'steel')
    for j in range(4):
        x0=-2.374+.482*j
        g.frustum('jade',x0,14.34,T+.068,.392,.464,T+.893,.472,.542)
        t.box('jade',x0,14.34,T+.913,.482,.564,.084)
        t.box('porcelain',x0,14.613,T+.598,.298,.012,.182)
        for s in (-1,1):
            t.rod('rubber',(x0+s*.175,14.159,T+.078),(x0+s*.213,14.159,T+.078),.078,n=9)


def teaching(g,t):
    # A concrete slab, a central vestibule and a classroom to the west.
    g.box('granite',-4.703,3.496,F-.659,20.732,15.857,1.203)
    g.box('limestone',-4.703,3.496,F-.032,20.714,15.869,.064)
    g.box('granite',-4.769,-4.082,F-1.322,20.768,.236,2.641)
    g.box('graybrick',-10.395,-4.133,F+2.029,9.614,.159,4.061)
    g.box('graybrick',-10.395,11.1,F+2.029,9.614,.144,4.061)
    g.box('cream',-4.718,.721,F+3.973,20.713,10.266,.134)
    for x,y,w,d in [(5.442,3.392,.191,15.672),(-15.059,3.329,.217,15.787),(-10.332,-3.891,9.54,.336),
                    (-10.279,10.929,9.529,.368),(-10.354,3.899,9.476,.164),(-10.362,.711,9.449,.155),
                    (-5.629,-1.757,.235,4.539),(-5.629,2.717,.235,2.823),(-5.629,8.477,.235,5.168)]:
        g.box('cream',x,y,F+1.947,w,d,3.924)
        t.box('walnut',x,y,F+.114,w+.042,d+.052,.22)
    for v in (.756,5.019):
        t.box('wood',-5.637,v,F+3.136,.239,1.746,1.577)
        for j in (-1,1):
            t.box('walnut',-5.635,v+j*.821,F+1.177,.307,.094,2.352)
    # Ground-floor corridor behind the two southern sidelights.
    for x in (-4.774,4.774):
        g.box('limestone',x,2.023,F+1.884,.657,.667,3.884)
        g.box('granite',x,2.023,F+.283,.721,.745,.641)
        g.box('plaster',x,2.023,F+3.716,.894,.901,.445)
    for j in range(11):
        t.box('weather',-4.856+.946*j,1.186,F+.005,.017,10.791,.011)
    for j in range(10):
        t.box('granite',0,-3.473+.946*j,F+.006,10.901,.017,.013)
    # Three-sided stair enclosure above the central aisle.
    for side in (-1,1):
        g.box('plaster',side*2.232,7.971,F+2.146,.218,6.907,4.294)
        g.box('cream',side*3.781,5.243,F+1.901,3.204,.241,3.858)
    for j in range(15):
        z=F+.16*(j+1)
        v=4.914+.359*j
        g.box('granite',0,v,(z+F)/2-.041,4.273,.361,z-F-.049)
        t.box('lightstone',0,v+.009,z-.034,4.275,.376,.068)
        t.box('joint',0,v-.16,z+.004,4.096,.019,.011)
        if j%3==0 or j==14:
            for s in (-1,1):
                t.rod('rail',(s*1.911,v,z),(s*1.911,v,z+.903),.035,n=9)
    for s in (-1,1):
        t.rod('walnut',(s*1.911,4.827,F+1.028),(s*1.911,10.156,T+.923),.057,n=11)
    g.box('lightstone',0,10.755,F+1.195,4.292,1.436,2.41)
    g.box('cream',0,8.713,F+5.325,4.776,5.284,.256)
    for j in range(4):
        t.box('lampglass',0,-3.601+j*2.56,F+3.861,2.014,.251,.084)
    # The chalkboard faces west. JJC4-57b, classroom, timber paired desks.
    g.box('wood',-5.814,8.356,F+1.678,.148,4.352,1.645)
    g.box('jade',-5.912,8.356,F+1.695,.074,4.187,1.494)
    t.box('brass',-6.024,8.356,F+.917,.209,4.351,.044)
    t.box('walnut',-6.659,7.931,F+.481,.629,1.456,.965)
    t.box('satin',-6.668,7.931,F+1.006,.737,1.534,.085)
    t.box('wood',-6.844,7.931,F+.084,2.298,5.627,.172)
    for i in range(6):
        for j in range(3):
            x,y=-8.189-i*1.106,5.198+j*2.169
            for a in (-1,1):
                t.box('steel',x,y+.587*a,F+.379,.066,.069,.761)
                t.box('steel',x-.229,y+.587*a,F+.038,.668,.081,.064)
                t.box('rail',x-.491,y+.587*a,F+.218,.071,.064,.456)
                t.box('rail',x-.698,y+.573*a,F+.641,.059,.065,.457)
            t.box('oak',x,y,F+.62,.311,1.296,.165)
            t.box('birch',x,y,F+.751,.463,1.353,.065)
            t.box('fabric',x-.526,y,F+.438,.341,1.249,.067)
            t.box('walnut',x-.712,y,F+.79,.059,1.271,.231)
            if (i+2*j)%4==1:
                t.box('book',x+.008,y+.252,F+.809,.241,.325,.053,.167)
                t.box('paper',x+.016,y+.249,F+.841,.217,.301,.013,.167)
    for y in (5.31,7.437,9.663):
        for x in (-8.064,-11.81):
            t.box('plaster',x,y,F+3.752,1.919,.251,.144)
            t.box('lampglass',x,y,F+3.671,1.855,.199,.038)
    for x in (-13.377,-10.613,-7.783):
        t.box('sky_glass',x,10.711,F+2.027,2.381,.113,2.241)
        for j in range(4):
            t.box('porcelain',x+(j-1.5)*.757,10.604,F+2.014,.051,.108,2.299)
        for z in (.888,2.52,3.147):
            t.box('porcelain',x,10.593,F+z,2.422,.129,.065)
        t.box('concrete',x,10.498,F+.844,2.617,.376,.131)
    # Clock, blind housings and three pulled-back curtains.
    t.rod('white',(-5.796,8.322,F+3.128),(-5.906,8.322,F+3.128),.287,n=36)
    t.ring('rail',(-5.916,8.322,F+3.128),.283,.021,36,(-1,0,0))
    for j in range(12):
        u=pi*j/6
        t.rod('coal',(-5.931,8.322+.191*cos(u),F+3.128+.191*sin(u)),
              (-5.931,8.322+.241*cos(u),F+3.128+.241*sin(u)),.011,n=4)
    for d,h in [(.141,.029),(-.126,.166)]:
        t.rod('coal',(-5.934,8.322,F+3.128),(-5.934,8.322+d,F+3.128+h),.015,n=6)
    for x in (-13.377,-10.613,-7.783):
        t.box('zinc',x,10.442,F+3.42,2.761,.281,.17)
        for side in (-1,1):
            for j in range(4):
                t.rod('canvas' if j%2 else 'linen',(x+side*(.988+.096*j),10.42,F+3.345),
                      (x+side*(1.059+.076*j),10.431,F+.479),.067,n=6)
