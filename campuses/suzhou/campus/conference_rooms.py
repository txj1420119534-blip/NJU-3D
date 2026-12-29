"""Ground level at the exchange centre. F20–24 shows the empty hall.

There is no surveyed room book for #35. Orientation, dimensions, ceiling
structure and southern conference suites are working interpretations.
The screen holds an original landscape relief, not a frame from the film.
"""
from math import cos,sin,pi
from conference import piece,FLOOR
from conference_floor import HALL,SOUTH,MID,LEFT,RIGHT,FRONT,INNER,BAY,SOFFIT,STRIPS

WEST=LEFT+4.628
EAST=RIGHT-4.394
IMAGE=150.191
TOP=10.652
CARPET=FLOOR+.012
STEP=7.238
PORT=110.104
LAST=PORT+STEP*5
WIDTH=3.024
SURFACE=IMAGE-.206
BOARD=9.277
LINE=(FRONT+INNER)*.5+.471


def panels(m):
    m.slab('carpet',WEST-.011,SOUTH-.107,EAST+.012,MID+.09,.049,CARPET)
    # Low-contrast carpet tiles. Their top faces share one walking height.
    for j in range(20):
        for k in range(11):
            if (j*j+3*j*k+k*7)%8 not in (1,3,4):continue
            u=WEST+.317+j*2.37
            v=SOUTH+.253+k*2.294
            m.slab('mist_rose',u,v,u+2.369,v+2.293,FLOOR,CARPET+.0024)
    for x in (WEST,EAST):
        if x==WEST:
            for sign in (-1,1):
                y=HALL+sign*2.78
                m.slab('paper',x-.168,HALL+sign*13.078,x+.087,y,CARPET,TOP)
                m.box('walnut',x,y,2.624,.348,.256,5.119)
                m.box('brass',x+.184,y,2.394,.062,.183,4.528)
            m.box('walnut',x,HALL,7.809,.253,5.84,5.683)
            m.box('light',x+.049,HALL,4.923,.174,5.474,.093)
        else:
            m.box('paper',x,HALL,5.403,.177,26.165,10.688)
            m.box('walnut',x-.117,HALL,1.645,.122,26.169,.157)
    for sign,y in [(-1,SOUTH),(1,MID)]:
        last=WEST
        for j in range(7):
            x=PORT+j*STEP
            a,b=(x-2.026,x+2.026) if j<6 else (EAST,EAST)
            # White wall and the recessed service hatch.
            m.slab('paper',last,y-.113,a,y+.113,FLOOR,TOP+.173)
            m.box('walnut',(last+a)*.5,y-sign*.119,1.437,a-last,.044,.083)
            m.box('walnut',(last+a)*.5,y-sign*.116,.134,a-last,.046,.127)
            m.box('mist',(last+a)*.5,y-sign*.112,5.446,.024,.032,10.362)
            if j in (1,5):
                m.box('titanium',last+.754,y-sign*.129,1.098,1.007,.099,2.064)
                m.box('paper',last+.758,y-sign*.165,1.102,.941,.114,2.027)
                m.box('iron',last+1.119,y-sign*.227,1.041,.127,.079,.043)
            if j==6:break
            wide=j in (0,5)
            for i in (-1,1):
                u=x+i*(2.026+WIDTH*.5)*.5
                m.box('walnut',u,y,5.401,2.026-WIDTH*.5,.535,10.678)
                m.box('brass',x+i*1.653,y-.269*sign,5.321,.047,.056,10.427)
            m.slab('walnut',x-WIDTH*.5,y-.186,x+WIDTH*.5,y+.186,3.941,TOP+.069)
            if not wide:
                for i in (-1,1):
                    m.box('walnut',x+i*.758,y,2.023,1.502,.137,3.876)
                    m.box('brass',x+i*.177,y-sign*.108,1.291,.04,.078,1.479)
                    m.box('darkwood',x+i*1.511,y-sign*.096,2.043,.084,.104,3.878)
                    m.box('walnut',x+i*.761,y-sign*.143,.221,1.476,.077,.13)
            else:
                for i in (-1,1):
                    u=x+1.462*i
                    m.box('darkwood',u,y+.764*sign,2.033,.155,1.542,3.93)
                    m.box('brass',u-.096*i,y+1.343*sign,1.28,.083,.052,1.416)
                m.box('post_green',x,y-.209*sign,3.824,.493,.097,.154)
                m.box('opal',x,y-.267*sign,3.826,.214,.025,.035)
            m.box('darkwood',x,y-sign*.231,4.153,3.924,.147,.297)
            m.box('light',x,y-sign*.312,4.308,3.527,.066,.039)
            m.box('darkwood',x,y-sign*.223,6.831,3.727,.096,.159)
            for i in range(9):
                m.box('iron',x+(i-4)*.397,y-sign*.269,6.831,.343,.026,.045)
            last=b


def landscape(m):
    # Walled screen at one short end. Leave two backstage aisles free.
    x=IMAGE
    m.box('walnut',x+.35,HALL,5.339,1.033,2*BOARD,10.523)
    m.box('display',x-.174,HALL,4.471,.047,14.88,5.337)
    m.box('screen_light',SURFACE,HALL,4.47,.024,14.721,5.173)
    for j in range(-8,9):
        m.box('darkwood',x-.166,HALL+1.049*j,8.652,.04,.023,3.499)
    for i in (-1,1):
        m.box('step',x-.189,HALL+i*8.687,.474,.055,.621,.216)
        m.box('brass',x-.182,HALL+i*7.622,4.42,.034,.041,5.511)
        m.box('walnut',x+.328,HALL+i*11.175,7.15,.722,4.007,7.024)
        m.box('light',x+.295,HALL+i*11.175,3.667,.397,3.497,.059)
    a=SURFACE-.015
    m.tube('ochre',(a-.003,HALL-4.83,5.818),(a+.001,HALL-4.83,5.818),.685,None,48)
    # Six undulating coloured strata above a narrow lake.
    for r,mat in enumerate(['shell','mist','estate','distant_window','post_green','ink']):
        u=a-.012-.013*r
        for j in range(66):
            x0,x1=j/66,(j+1)/66
            def edge(t):
                q=sin(9*t+r*2.43)*.419+sin(17*t-r*.81)*.21+sin(23*t+1.34*r)*.107
                return HALL+(t-.5)*14.711,5.381-.372*r+q+.237*cos(t*4.56)
            y,z=edge(x0)
            Y,Z=edge(x1)
            m.solid(mat,[(v,w,h) for d in (False,True) for v,w,h in
                         ((u,y,z if d else 2.672),(u+.011,y,z if d else 2.672),
                          (u+.011,Y,Z if d else 2.672),(u,Y,Z if d else 2.672))])
    # The low sun, water and red gate are built wholly from primitives.
    u=a-.094
    m.box('lcd',u,HALL,2.352,.012,14.711,.93)
    for j in range(49):
        m.box('paper' if j%4 else 'alloy',u-.01,HALL+6.812*sin(j*4.2),
              2.362+.393*sin(j*3.79),.006,.124+.74*abs(sin(j*2.816)),.016)
    c=HALL+2.107
    u-=.023
    for i in (-1,1):
        m.box('oxblood',u,c+i*1.583,3.341,.012,1.691,1.131)
        for j in range(4):
            m.box('screen_light',u-.017,c+i*(.971+.341*j),3.437,.014,.213,.483)
    for i in range(-3,4):
        m.box('vermilion',u,c+i*.201,3.765,.013,.108,1.967)
    for z,w in [(4.714,1.678),(5.075,1.176),(5.28,.795)]:
        m.box('oxblood',u,c,z,.027,w,.126)
        m.box('scarlet',u,c,z-.217,.023,w*.814,.35)
    m.box('paper',u-.027,c,2.84,.018,5.372,.137)
    m.box('light',u-.014,c,5.622,.014,.037,.638)


def truss(m,x,z,fixtures):
    a,b=HALL-8.749,HALL+8.749
    for sig in (-1,1):
        X=x+sig*.178
        for h in (z,z+.311):
            m.tube('alum',(X,a,h),(X,b,h),.027,None,6)
        v=31
        for j in range(v):
            y=a+(b-a)*j/v
            Y=a+(b-a)*(j+1)/v
            m.tube('alum',(X,y,z),(X,(y+Y)*.5,z+.311),.014,None,5)
            m.tube('alum',(X,(y+Y)*.5,z+.311),(X,Y,z),.014,None,5)
            if sig==1 and j%3==0:
                m.tube('alum',(x-.178,y,z),(x+.178,y,z),.022,None,6)
        for i in (-1,1):
            y=HALL+7.544*i
            m.tube('iron',(X,y,z+.293),(X,y,TOP),.023,None,6)
    for j in range(fixtures):
        y=HALL+16.527*(j/(fixtures-1)-.5)
        m.box('iron',x,y,z-.048,.417,.172,.116)
        m.box('charcoal',x,y,z-.195,.289,.172,.277)
        m.tube('iron',(x-.104,y,z-.162),(x+.147,y,z-.511),.107,.129,10)
        m.tube('opal',(x+.147,y,z-.511),(x+.163,y,z-.534),.091,None,10)


def fixtures(m):
    u=WEST
    for j,q in enumerate(STRIPS):
        m.slab('paper',u,SOUTH,q-.53,MID,TOP,SOFFIT-.138)
        m.box('sand',q-.476,HALL,TOP-.069,.108,25.926,.232)
        m.box('paper',q+.639,HALL,TOP-.126,.121,25.926,.332)
        for k in range(27):
            m.box('alum',q+.077,SOUTH+(MID-SOUTH)*k/26,TOP+.157,1.131,.074,.179)
        u=q+.678
        x=q-1.062
        m.box('shell',x,HALL,TOP-.077,.737,25.952,.19)
        for side in (-1,1):
            m.box('pearl',x+side*.383,HALL,TOP-.074,.036,25.893,.158)
        for k in range(10):
            y=HALL+(k-4.5)*2.515
            m.box('iron',x,y,TOP-.172,.209,.558,.073)
            for side in (-1,1):
                m.box('light',x,y+side*.136,TOP-.219,.159,.181,.03)
    m.slab('paper',u,SOUTH,EAST,MID,TOP,SOFFIT-.138)
    for j in range(4):
        truss(m,134.348+4.037*j,9.821-.074*j,17)
    for side in (-1,1):
        y=HALL+9.864*side
        for v in (-1,1):
            m.tube('steel',(147.347,y+.294*v,8.864),(147.347,y+.294*v,TOP),.019,None,6)
        for j in range(7):
            x=147.39-.01*j*j
            h=8.822-j*.416
            m.box('charcoal',x,y,h,.731,.941,.397)
            m.box('display',x-.361,y,h,.047,.887,.342)
            m.box('iron',x-.389,y,h,.038,.229,.081)


def chair(m,x,y,side):
    m.box('walnut',x,y,.487,.569,.522,.121)
    m.box('carpet',x,y,.548,.518,.48,.065)
    for dx in (-.233,.233):
        for dy in (-.186,.186):
            m.box('iron',x+dx,y+dy,.273,.046,.046,.424)
        m.beam('walnut',(x+dx,y+.188*side,.475),(x+dx,y+.284*side,1.111),.055)
    m.box('walnut',x,y+.245*side,.881,.491,.055,.42)
    m.box('carpet',x,y+.212*side,.891,.439,.031,.348)


def suites(m):
    # Low tables by each line of glazing, with an open central lane.
    for j in range(7):
        x=LEFT+(j*2+.938)*BAY
        for side in (-1,1):
            y=LINE+2.327*side
            m.box('teak',x,y,.812,4.571,1.094,.143)
            m.box('oak',x,y,.881,4.553,1.082,.051)
            for t in (-1,1):
                m.box('walnut',x+t*1.663,y,.431,.171,.826,.74)
                for k in range(4):
                    u=x+(k-1.5)*1.097
                    chair(m,u,y+.952*t,t)
                    m.box('white',u,y+.311*t,.917,.368,.259,.022,.119*t)
            for q in (-1,1):
                m.box('iron',x+q*.937,y,4.139,.029,.03,2.177)
            m.box('steel',x,y,5.339,3.224,.293,.256)
            m.box('brass',x,y,3.053,2.644,.276,.18)
            m.box('light',x,y,2.952,2.477,.241,.028)
        if j>0:
            u=x-BAY
            for sign in (-1,1):
                m.box('walnut',u,LINE+sign*2.756,2.161,.211,3.554,4.236)
                for k in range(13):
                    m.box('teak',u-.034,LINE+sign*(1.11+.255*k),2.223,.319,.109,4.118)
    m.slab('paper',LEFT+.012,FRONT+2.415,RIGHT-.057,INNER-.07,5.461,5.63)


def build(s,park):
    m=piece(s,'partitions','多功能厅侧墙、出入口与地毯')
    panels(m)
    wall=piece(s,'stage','多功能厅屏幕和原创山水图案')
    landscape(wall)
    q=piece(s,'lighting','会议厅顶面、灯架及阵列音箱')
    fixtures(q)
    r=piece(s,'suites','南翼会谈区')
    suites(r)
    for x,y,d in ((101.43,HALL-4.358,.22),(139.532,MID+4.961,.87),
                  (141.359,MID+4.566,2.68),(132.243,SOUTH-4.381,1.661)):
        park.local(m,'human',x,y,FLOOR,d,k=.972,conf=2)
    s.meta['forum_stage']=dict(west=WEST,east=EAST,sides=(SOUTH,MID),
                               floor=CARPET,panels=6,trusses=4,table_count=14,
                               open_sides=(PORT,LAST),screen=(IMAGE,HALL,4.47))
