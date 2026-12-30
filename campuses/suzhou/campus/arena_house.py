"""Interior fit-out study, #30. The court modules, balcony, cross hall
and frame can be removed without changing the two calibrated facades.
"""
from math import pi
from geometry import lerp
from facade import glazed
from gym_shell import part,TOP,N,W,E,curtain
from arena_play import C,Y,DECK,BASE

A=10.026
B=50.957
R=24.02


def across(p,x,y,z,a,b,h,side,mat):
    p.box(mat,x,y,z,a,b,h,pi*.5 if side else 0.)


def skin(m,sign,side,far=False):
    """Cladding and louvres above the occupied zone."""
    L=B-A if side else 2*R
    n=17 if side else 20
    def xy(u,d):
        if side:return C+sign*(R-d),(-1 if far else 1)*((A+B)*.5+u)
        return C+u,sign*((B-d) if far else (A+d))
    def box(tone,u,d,z,w,r,h):
        across(m,*xy(u,d),z,w,r,h,side,tone)
    # Vertical acoustic battens below an intermittent upper window strip.
    box('walnut',0.,0.,9.36,L,.156,3.76)
    box('cloud',0.,0.,7.446,L,.244,.282)
    box('pearl',0.,.153,7.312,L,.083,.146)
    for i in range(n):
        k=L/n
        u=(i+.5)*k-L*.5
        base=(i+(0 if side else 4))%10
        tone='oak' if base%7 else 'cedar'
        box(tone,u,.091,9.35,k-.059,.101,3.62)
        for j in (-3,-2,-1,0,1,2,3):
            box('cedar' if j%3 else 'teak',u+j*k/7,.161,9.38,.039,.075,3.55)
        box('alabaster',u,.011,17.62,k-.047,.229,5.15)
        box('cloud',u,.126,17.56,k-.077,.105,4.872)
        box('pearl',u-k*.5,.123,17.63,.089,.214,5.11)
    glazed(m,xy(-L/2,0),xy(L/2,0),11.19,15.217,1.356,'clerestory','pearl',cross=2)
    box('steel',0.,.01,21.47,L,.197,2.652)
    for z in (11.17,15.198,20.17):
        box('pearl',0.,.15,z,L,.531,.186)
    for i in range(n+1):
        box('alabaster',i*L/n-L*.5,.007,13.261,.142,.361,3.988)


def enclosure(s):
    m=part(s,'gym_acoustics','主场 | 吸声板与高侧窗')
    p=part(s,'gym_lower','两厅边墙和开口')
    for t in (-1,1):
        for far in (False,True):
            skin(m,t,False,far)
            skin(m,t,True,far)
            y=t*(B if far else A)
            p.box('ivory',C,y,5.144,2*R,.323,4.531)
            for i in (-1,1):
                edge=4.4
                if far:edge=0.
                x=C+i*(R+edge)*.5
                p.box('alabaster',x,y,1.48,R-edge,.336,2.927)
                if not far:
                    glazed(p,(C+i*2.17,y),(C+i*4.407,y),.028,2.932,
                           1.103,'veilglass','steel',cross=0)
                inside=-t if far else t
                p.box('court_maroon' if t>0 else 'net_edge',x,y+.209*inside,1.157,
                      R-edge,.135,2.225)
                for j in range(17):
                    u=C+i*(edge+(R-edge)*(j+.5)/17)
                    p.box('court_wine' if t>0 else 'post_dark',u,y+.292*inside,1.157,
                          (R-edge)/17-.016,.066,2.122)
                for z in (2.366,6.87):
                    p.box('pearl',x,y+.198*inside,z,R-edge,.166,.097)
                for j in range(7):
                    u=C+i*(5.343+2.725*j)
                    p.box('alabaster',u,y,4.85,.112,.503,4.658)
            if far:continue
            # Wide entries across both end lines.
            for i in (-1,1):
                p.box('steel',C+2.171*i,y,1.594,.137,.471,3.138)
                p.box('alum',C+2.177*i,y-.198*t,1.514,.056,.062,2.954)
            p.box('iron',C,y,3.143,4.536,.663,.467)
            p.box('opal',C,y-.336*t,3.133,3.439,.017,.035)
        for flank in (-1,1):
            x=C+flank*R
            # Passage behind both stands and the south doubles court.
            for a,b in [(A,11.13),(14.14,46.43),(49.64,B)]:
                p.box('limestone',x,t*(a+b)*.5,1.596,.261,b-a,3.162)
                p.box('slate',x,t*(a+b)*.5,.153,.29,b-a,.255)
                if a>12 and b<48:
                    for i in range(14):
                        u=a+(i+.5)*(b-a)/14
                        p.box('court_maroon' if t>0 else 'denim',x-.144*flank,t*u,
                              1.268,.076,(b-a)/14-.054,2.392)
            p.box('alabaster',x,t*Y,3.424,.37,B-A,.769)
            segments=[(A,13.274),(16.528,44.35),(47.75,B)] if flank<0 else [(A,B)]
            for a,b in segments:
                glazed(p,(x,t*a),(x,t*b),DECK-.011,7.369,1.356,'veilglass','steel',cross=1)
                p.box('alum',x,t*(a+b)*.5,DECK+.288,.136,b-a,.6)
            for i in (12.61,48.01):
                p.box('charcoal',x,t*i,3.024,.478,3.272,.227)
                p.box('opal',x,t*i,2.919,.29,2.218,.051)


def clocks(s):
    # Idle game clock and paired auxiliary displays, no team marks.
    p=part(s,'gym_clocks','主场 | 端墙计分屏')
    def digit(v,z,r,code,mat):
        parts={0:'abcdef',1:'bc',2:'abdeg'}[code]
        for k,u,h in [('a',0,.5),('b',.263,.25),('c',.263,-.25),
                      ('d',0,-.5),('e',-.263,-.25),('f',-.263,.25),('g',0.,0.)]:
            w,d=(.453,.077) if u==0. else (.077,.422)
            p.box(mat if k in parts else 'slate',C+v+r*u,B-.662,z+r*h,w*r,.018,d*r)
    p.box('charcoal',C,B-.368,6.285,10.112,.502,4.049)
    p.box('shadow',C,B-.627,6.285,9.911,.047,3.893)
    p.box('slate',C,B-.684,6.311,9.912,.032,.048)
    for sign in (-1,1):
        for off in (-.486,.486):
            digit(sign*3.37+off,6.292,1.237,0,'light')
        p.box('slate',C+sign*2.032,B-.689,6.31,.044,.032,3.963)
        p.box('light',C,B-.666,7.264+sign*.188,.097,.029,.093)
        for off in (.635,1.34):digit(sign*off,7.246,.934,int(sign<0 and off>1), 'opal')
        for j in range(5):
            p.box('court_wine' if sign>0 else 'lane_blue',C+sign*(2.426+j*.47),B-.667,
                  5.067,.317,.027,.137)
        digit(sign*.428,5.35,.902,0,'screen_light')
        for j in (-1,1):
            p.box('steel',C+sign*4.33,B-.197,6.4+1.417*j,.114,.521,.12)


def structure(s):
    p=part(s,'gym_structure','主场与训练厅 | 屋架和纵向连接')
    m=part(s,'gym_highbay','主场与训练厅 | 悬挂灯带')
    # Truss planes follow the centres of the thirteen roof pitches.
    pitch=2*N/13
    z=19.619
    t=TOP-.471
    for j in range(-6,7):
        y=pitch*j
        for h,w in [(z,.274),(t,.257)]:
            p.beam('pearl',(W+.36,y,h),(E-.36,y,h),w)
        for k in range(-10,11):
            x=C+2.396*k
            p.beam('pearl',(x,y,z),(x,y,t),.123,.126)
            if k<10:
                u,v=(z,t) if k%2==0 else (t,z)
                p.beam('pearl',(x,y,u),(x+2.396,y,v),.111,.122)
            if j<6 and k%2==0:
                p.beam('alum',(x,y,t),(x,y+pitch,t),.106,.132)
            if -10<k<10 and k%4==0:
                p.beam('pearl',(x,y,z),(x,y+pitch if j<6 else N,z),.141,.146)
        for q in range(-3,4):
            x=C+q*6.275
            m.box('iron',x,y,18.743,1.955,.866,.205)
            for side in (-1,1):
                m.box('opal',x+.469*side,y,18.633,.875,.771,.043)
                m.beam('steel',(x+.811*side,y,18.825),(x+.811*side,y,z),.038)
        for sign in (-1,1):
            x=C+sign*(E-W-.78)*.5
            if j:p.box('cloud',x,y,11.317,.551,.641,22.606)
            else:
                p.box('cloud',x,y,15.056,.551,.641,15.115)
                p.box('cloud',x,y,7.45,.617,9.45,.672)
                for v in (-4.334,4.334):p.box('cloud',x,v,3.711,.582,.596,7.39)
            p.beam('pearl',(x,y,15.33),(C+sign*23.71,y,z),.244,.271)
            p.beam('pearl',(x,y,z),(C+sign*24.,y,t),.193,.196)
            if j<6 and j%2:
                x=C+sign*14.377
                p.tube('alum',(x,y,z+.13),(x+sign*7.188,y+pitch,t),.046,n=6)
                p.tube('alum',(x,y+pitch,z+.13),(x+sign*7.188,y,t),.046,n=6)


STAIR=-33.714
RUN=3.113
LAND=9.421
START=2.029
RISE=(DECK-BASE)/22
EDGE=-40.763
HALL=7.566


def balcony(s):
    p=part(s,'gym_balcony','两厅西侧 | 回廊、分向楼梯与训练厅观摩台')
    p.slab('terrazzo',-44.,-14.62,EDGE,14.62,3.53,DECK)
    p.rail((-51.906,-14.434,DECK),(-51.906,14.434,DECK),1.16,1.64,'pearl',True)
    p.rail((EDGE,-LAND,DECK),(EDGE,LAND,DECK),1.16,1.65,'pearl',True)
    # Stepped return at the two ends of the entrance balcony.
    for sign in (-1,1):
        p.slab('terrazzo',EDGE,sign*LAND,C-R,sign*B,3.515,DECK)
        p.rail((-51.906,sign*14.534,DECK),(EDGE,sign*14.534,DECK),1.164,1.42,'pearl',True)
        p.rail((EDGE,sign*14.528,DECK),(EDGE,sign*(B-.05),DECK),1.164,1.42,'pearl',True)
        p.rail((EDGE,sign*(B-.05),DECK),(C-R,sign*(B-.05),DECK),1.164,1.42,'pearl',True)
        for u,v in [(EDGE,STAIR-1.474),(STAIR+1.474,C-R)]:
            p.rail((u,sign*LAND,DECK),(v,sign*LAND,DECK),1.168,1.253,'pearl',True)
        p.rail((C-R,sign*LAND,DECK),(C-R,sign*A,DECK),1.173,.69,'pearl',True)
        # Two flights per stair with a coplanar rest between them.
        run=RUN
        for j,a in enumerate((START,LAND-run)):
            z=BASE+j*11*RISE
            f=sign*a
            end=sign*(a+run)
            p.stair('cloud',STAIR,f,z,run,2.94,11*RISE,11,sign*pi*.5,
                    ledge='slate',thick=.253)
            p.beam('alabaster',(STAIR,f,z-.129),(STAIR,end,z+RISE*11-.224),2.916,.283)
            for side in (-1,1):
                x=STAIR+side*1.417
                p.rail((x,f,z+RISE),(x,end,z+RISE*11),1.031,1.14,'steel',True)
                p.beam('teak',(x,f,z+RISE+1.069),(x,end,z+RISE*11+1.069),.086,.053)
        a,b=sign*(START+run),sign*(LAND-run)
        h=BASE+11*RISE
        p.slab('cloud',STAIR-1.47,a,STAIR+1.47,b,h-.274,h)
        for side in (-1,1):
            x=STAIR+side*1.417
            p.rail((x,a,h),(x,b,h),1.117,1.14,'steel',True)
        # No full-height walk under the lower flight.
        p.slab('limestone',STAIR-1.46,sign*START,STAIR+1.46,b,-.04,.205)
        for j in range(13):
            v=sign*(START+.277+.319*j)
            z=min(h-.245,BASE+.566*(abs(v)-START))
            if z>.22:p.box('oak',STAIR,v,z*.5,2.912,.164,z)
        for j in range(5):
            y=sign*(13.609+8.932*j)
            p.cylinder('cloud',EDGE+.49,y,.011,3.519,.249,16)
            p.box('light',EDGE+.23,y+sign*1.742,3.478,.109,3.267,.087)
    p.slab('cloud',C-R,-B,C-20.715,-A,3.507,DECK)
    p.rail((C-20.731,-B,DECK),(C-20.731,-A,DECK),1.22,1.41,'pearl',True)
    p.box('net_edge',C-20.706,-Y,3.65,.047,B-A,.324)
    for y in (-47.,-38.,-29.,-20.,-12.):
        p.cylinder('alum',C-21.503,y,.021,3.53,.156,12)


def soffit(s):
    p=part(s,'gym_cover','弧面下层环廊与贯通厅吊顶')
    # Join the arc to the back wall of the west gallery along true
    # intersections with the sloping glass, leaving the upper band clear.
    h=HALL
    nodes=[curtain(i-40.5,h,.527)[:2] for i in range(82)]
    for i,(a,b) in enumerate(zip(nodes,nodes[1:])):
        x=C-R
        q,r=(x,b[1]),(x,a[1])
        p.inclined('ivory',[a,b,q,r],[h]*4,.293)
        p.wall('pearl',a,b,h-.409,h+.084,.157)
        if i%2==0:
            p.wall('steel',a,r,h-.387,h-.251,.105)
            p.wall('opal',lerp(a,r,.224),lerp(a,r,.635),h-.426,h-.374,.108)
    p.slab('ivory',C-R,-A,E-.127,A,h-.339,h)
    p.slab('shell',C+R,-B,E-.127,-A,h-.339,h)
    p.slab('shell',C+R,A,E-.127,B,h-.339,h)
    for sign in (-1,1):
        p.slab('ivory',C-R,sign*B,E-.127,sign*(N-.591),h-.331,h)
        p.wall('alum',(C-R,sign*A),(C+R,sign*A),h-.519,h-.209,.36)
        for i in range(15):
            y=(N-.927)*i/15*sign+1.135*sign
            p.slab('light',18.91,y-.053,23.01,y+.053,h-.404,h-.305)
        p.slab('opal',C-R,sign*6.6,C+R,sign*6.68,h-.407,h-.328)
        for i in range(13):
            x=C-21.6+i*3.6
            p.slab('alabaster',x-.073,sign*2.81,x+.094,sign*9.929,h-.401,h-.159)
            p.slab('light',x-.043,sign*3.12,x+.046,sign*8.74,h-.434,h-.392)
    for i in range(22):
        y=(i-10.5)*.253
        p.box('oak' if i%4 else 'cedar',C,y,h-.438,47.881,.172,.281)
        if i%3==1:
            p.box('opal',C,y,h-.586,47.174,.078,.042)
    for i in range(88):
        x=EDGE+.302+(i%22)*.456
        y=(18.981+20.26*((i//22)%2))*(1 if i<44 else -1)
        p.box('cedar' if i%4 else 'oak',x,y,3.439,.097,19.59,.163)
        if i%5==2:
            p.box('opal',x,y,3.353,.066,17.74,.033)
    for i in range(8):
        y=(i-3.5)*3.744
        p.slab('light',-43.899,y-.066,EDGE-.12,y+.066,3.479,3.563)


def threshold(s,park):
    p=part(s,'gym_lounge','门厅 | 石材、导向和休息区')
    p.slab('terrazzo',-42.098,-A+.13,E-.203,A-.13,.018,.033)
    p.slab('terrazzo',-39.417,-54.07,C-R-.113,-A+.13,.018,.033)
    p.slab('terrazzo',-39.417,A-.13,C-R-.113,54.07,.018,.033)
    for sign in (-1,1):
        for x in (-30.97,-39.13):
            p.slab('brass',x-.044,sign*A,x+.044,sign*53.782,.032,.036)
        for y in (1.54,8.05):
            p.slab('brass',-29.141,sign*y,19.881,sign*(y+.051),.032,.036)
        p.slab('sand',-29.163,sign*7.43,19.901,sign*7.99,.032,.035)
        for j in range(15):
            x=-28.92+j*3.464
            p.slab('limestone',x,0.,x+.038,sign*7.387,.033,.034)
        # Backlit chevrons facing the west lobby and two recessed desks.
        for j in range(4):
            x=-21.43+j*1.167
            y=(A-.289)*sign
            for k in (-1,1):
                p.beam('court_wine' if sign>0 else 'net_edge',(x,y,5.872+.614*k),
                       (x+.492,y,5.872),.088,.143)
        for x in (-23.841,9.904):
            y=sign*9.162
            p.box('walnut',x,y,.238,5.601,.587,.436)
            p.box('oak',x,y,.47,5.749,.707,.097)
            p.box('cedar',x,y+.32*sign,.708,5.749,.084,.47)
            for j in (-1,0,1):
                p.box('steel',x+1.642*j,y+.067*sign,.527,.062,.603,.028)
        x=-13.396
        y=sign*8.128
        p.box('walnut',x,y,.474,5.271,1.071,.91)
        p.box('terrazzo',x,y,.988,5.42,1.206,.115)
        p.box('light',x,y-.548*sign,.411,5.168,.111,.042)
        for i in range(38):
            p.box('oak',x+(i-18.5)*.138,y-.544*sign,.777,.091,.106,.326)
        for j in (-1,1):
            p.box('shadow',x+j*1.39,y,1.231,.086,.072,.379)
            p.box('display',x+j*1.39,y,1.424,.668,.049,.393)
        park.local(p,'human',x+.443,y+sign*.982,.036,.47*sign,k=.97,conf=3 if sign>0 else 4)
        park.local(p,'human',-19.831,sign*6.57,.036,sign*.817,k=1.025,conf=1)


def build(s,park):
    enclosure(s)
    structure(s)
    clocks(s)
    balcony(s)
    soffit(s)
    threshold(s,park)
