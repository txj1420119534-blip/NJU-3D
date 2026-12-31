"""Attic lights on the red roofs north of Yun Lake.

The sloping skin is cut at each opening. The inclined cheeks meet a
flat, slightly sloping hood. The camera does not see through the dark
glazing. The service ledge on the north side remains an approximation.
"""
from math import pi

import yun as u

TRIM="yun_pale"
TILE="yun_roof"
RENDER="yun_gable"
E=u.EAVE
F=-u.SOUTH
L=u.LENGTH


def extrude(p,a,b,section,mat):
    """A convex CCW section in Y,Z, swept eastwards."""
    n=len(section)
    if not b>a or n<3:raise ValueError(section)
    ring=list(range(n))
    points=[(x,y,z) for x in (a,b) for y,z in section]
    sides=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in ring]
    p.add(points,[ring[::-1],[i+n for i in ring],*sides],mat)


def sheet(p,a,b,y,v,z,h,thick,mat):
    extrude(p,a,b,[(y,z-thick),(v,h-thick),(v,h),(y,z)],mat)


def gable(p,a,b):
    """Warm-coloured gables, white coping and narrow vertical vents."""
    # Split a concave attic end at the change to the rear ledge.
    wall=u.BACK-.176
    stop=u.GABLE
    top=E+2.209
    extrude(p,a,b,[(u.GARDEN,E-.316),(stop,E-.316),
                    (stop,top-.073),(0.,u.RIDGE-.046),
                    (u.GARDEN,u.profile(u.GARDEN)-.077)],RENDER)
    p.block(a,b,stop,wall,E-.313,E+.565,RENDER)
    sheet(p,a-.028,b+.028,F-.04,0.,E+.014,u.RIDGE+.014,.287,TRIM)
    sheet(p,a-.028,b+.028,0.,stop+.113,u.RIDGE+.014,top-.044,.273,TRIM)
    p.block(a-.018,b+.018,wall-.08,wall+.092,E-.172,E+.662,TRIM)
    p.block(a-.036,b+.036,stop+.103,wall+.124,E+.562,E+.675,"yun_edge")
    with p.at(b+.008 if b>-.5 else a-.008,-.018,E+1.964,pi/2 if b>-.5 else -pi/2):
        p.box(.0,.0,0.,.509,.042,1.246,"yun_edge")
        p.wall(.0,-.024,0.,.403,1.138,"shadowline")
        for j in range(9):
            p.box(.0,-.027,-.493+.124*j,.416,.036,.021,"yun_louvre")


def skin(p,detail,number):
    def red(a,b,s=F,t=.0):
        if min(t-s,b-a)<.01:return
        z,h=u.profile(s),u.profile(t)
        sheet(p,a,b,s,t,z,h,.124,TILE)
        # Slim terracotta channels parallel to the fall of the roof.
        n=max(1,round((b-a)/.352))
        for j in range(n):
            x=a+(j+.5)*(b-a)/n
            detail.tube((x,s,z),(x,t,h),.019,"yun_rib",5)
    gable(p,u.WEST,u.WEST+.331)
    gable(p,u.EAST-.331,u.EAST)
    start=-L
    for x,w,d,t in u.openings(number):
        a,b=x-w/2,x+w/2
        red(start,a)
        red(a,b,F,u.slope(d))
        red(a,b,u.slope(t),.0)
        start=b
    red(start,.0)
    # Ridge cap, boxed gutter and protective drip on the long eave.
    p.tube((-L,.0,u.RIDGE),(.0,.0,u.RIDGE),.086,"yun_rib",10)
    p.block(-L,.0,F-.039,F+.316,E-.184,E-.052,"yun_edge")
    p.box(-L*.5,F-.059,E-.109,L,.097,.193,TRIM)
    for j in range(4):
        x=-.601-j*(L-1.202)/3
        for side in (-1.,1.):
            detail.cyl(x+side*.156,.0,u.RIDGE+.123,.082,.329,"weatherbar",8)
            detail.cyl(x+side*.156,.0,u.RIDGE+.329,.119,.099,TRIM,8)
    # The rear changes slope near the ridge. Keep a quiet recess below
    # the rear cap visible at the right gable in 3-13.
    sheet(p,-L,.0,.0,u.GABLE,u.RIDGE,E+2.209,.139,"yun_return")
    p.block(-L,.0,u.GABLE,u.BACK,E-.04,E+.139,"yun_shade")
    p.block(-L,.0,u.BACK-.116,u.BACK,E+.139,E+.598,RENDER)
    p.block(-L,.0,u.BACK-.171,u.BACK+.066,E+.598,E+.686,TRIM)
    p.block(-L,.0,u.GABLE-.15,u.GABLE,E+.128,E+2.132,"yun_gable")
    # Concealed north ledge. The roof seams and three inspection
    # openings are an estimate. Keep this layer separate from the shell.
    for j in range(1,38):
        x=-L*j/38
        detail.box(x,(u.GABLE+u.BACK)/2,E+.144,.036,u.BACK-u.GABLE,.017,"yun_well")
    for j in range(3):
        x=u.window(number,j)
        detail.box(x,u.GABLE+.012,E+1.005,.815,.146,1.728,"yun_edge")
        detail.box(x,u.GABLE+.069,E+.998,.687,.052,1.622,"yun_small")
        for k in range(13):
            detail.box(x,u.GABLE+.107,E+.351+k*.106,.635,.083,.056,"yun_louvre")
        detail.box(x,u.GABLE+.252,E+.221,.947,.555,.169,"yun_concrete")
    for a,b,big in u.bays(number):
        x=b-.082
        t=u.BACK-.153-(0. if big else .17)
        detail.tube((x,t+.172,E-.163),(x,u.BACK+.095,E+.411),.061,"yun_rail")
        detail.box(x,u.BACK+.045,E+.407,.294,.233,.229,"yun_edge")


def attic(p,wide):
    w,d,t=(u.BROAD,.0,2.848) if wide else (u.SMALL,1.046,2.256)
    # The sill projects in front of the roof, the hood runs back into
    # the tiles. Heights are measured from the eave of the main roof.
    a=w/2
    s=u.slope(d)+u.RECESS
    r=u.slope(t)
    edge=.196 if wide else .119
    lip=.189 if wide else .124
    for x in (-a,a-edge):
        extrude(p,x,x+edge,[(s,d-.069),(r,t-.073),(r,t+.032),(s,t+.032)],TRIM)
    sheet(p,-a-.016,a+.016,s-.058,r+.046,t+.035,t+.054,lip,"yun_cap")
    if wide:
        for j in range(-3,4):
            x=j*w/8
            p.tube((x,s+.03,t+.035),(x,r,t+.054),.018,"yun_edge",5)
    p.block(-a,a,s-.073,s+.071,t-lip,t+.048,TRIM)
    p.block(-a,a,s-.127,s+.447,d-.123,d+.092,"yun_edge")
    p.block(-a+.047,a-.047,s+.375,s+.497,d+.013,t-.048,"shadowline")
    rows=[(-a+edge,-.568),(.568,a-edge)] if wide else [(-a+edge,a-edge)]
    for left,right in rows:
        m=(left+right)/2
        depth=s+(.244 if wide else .066)
        z0,z1=d+.094,t-lip-.014
        pane="yun_attic" if wide else "yun_small"
        p.wall(m,depth,(z0+z1)*.5,right-left,z1-z0,pane)
        n=4 if wide else 1
        for j in range(n+1):
            x=left+j*(right-left)/n
            p.box(x,depth-.025,(z0+z1)*.5,.059,.064,z1-z0,"yun_sash")
        for z in (z0,z1):p.box(m,depth-.029,z,right-left,.096,.054,"yun_sash")
        if wide:
            p.box(m,depth-.031,z1-.501,right-left,.092,.054,"yun_sash")
            p.box(m,depth-.042,z0+.783,right-left,.064,.067,"yun_sash")
            for j in range(20):
                x=left+(j+.5)*(right-left)/20
                p.box(x,s-.028,d+.551,.023,.034,.961,"yun_louvre")
            for z in (d+.23,d+.999):p.box(m,s-.043,z,right-left,.073,.065,"yun_louvre")
    if wide:
        p.block(-.568,.568,s+.041,s+.382,d+.036,t-.033,RENDER)
        p.wall(0.,s+.032,d+1.728,.963,1.771,"yun_well")
        for j in range(12):
            p.box(0.,s+.008,d+.936+.143*j,.974,.071,.056,"yun_louvre")
        p.box(.0,s-.018,d+.295,1.188,.151,.464,RENDER)


def roof(c,kit,key,number):
    x,y=u.world(number)
    p=c.part(key,"pitched_roof")
    q=c.part(key,"roof_details",1)
    with p.at(x,y,0.,u.AZ),q.at(x,y,0.,u.AZ):
        skin(p,q,number)
        for mid,w,d,t in u.openings(number):
            label="double_dormer" if w==u.BROAD else "square_light"
            kit.repeat(p,label,(mid,.0,E,.0),attic,w==u.BROAD,detail=0)
