"""Plan-based campus clinic. Levels, doors and finishes remain estimates.
Only the public lobby is furnished. No room plan was published.
"""
from math import sin,pi,dist
from facade import glazed,local
from health_frame import ORIGIN
from signs import relief

A=(287.88,274.419)
B=(310.23,274.419)
C=(306.294,282.381)
D=(297.202,310.453)
E=(284.172,306.18)
F=(277.511,325.745)
G=(270.138,322.966)
END=(318.97,287.434)
MASS=[A,B,C,D,E,F,G]
FLOOR=.062
DOOR=295.64
LEVELS=[4.52,8.537,12.554,16.571]


def edge(p,q,y):
    return (p[0]+(y-p[1])*(q[0]-p[0])/(q[1]-p[1]),y)


def cubic(a,b,c,d,n):
    def at(t):
        s=1.-t
        return tuple(s**3*x+3*s*s*t*y+3*s*t*t*z+t**3*w for x,y,z,w in zip(a,b,c,d))
    return [at(i/n) for i in range(1,n+1)]


def end_wing():
    p=[B]
    L=dist(B,END)
    for j in range(3):
        u=L/3.
        for i in range(1,11):
            t=pi*i/10
            p.append(local(B,END,j*u+(i/10)*u,-1.17*sin(t)))
    p[-1]=END
    p+=[(316.189,293.573)]
    p+=cubic(p[-1],(315.5,295.19),(313.939,295.115),(313.194,293.698),7)
    return p+[C]


def north():
    a=(284.84,306.4)
    p=[a,D,(293.887,320.144)]
    # The lobe behind the rectangular roof and its smaller green inset.
    p+=cubic(p[-1],(295.499,325.514),(286.374,331.097),(281.481,328.467),14)
    p+=cubic(p[-1],(276.712,327.527),(278.68,325.123),(279.218,323.201),7)
    return p


def terrace(p,face,z,green=False):
    import shapely as sh
    p.prism('roof',face,z-.083,z+.04)
    p.path('cloud',face,.23,.638,z+.553,True)
    p.path('alum',face,.316,.081,z+.582,True)
    inside=sh.Polygon(face).buffer(-.593,quad_segs=3)
    assert inside.geom_type=='Polygon'
    p.prism('roof_plant' if green else 'alloy',list(inside.exterior.coords)[:-1],z+.019,z+.132)


def cornice(p,poly,z):
    p.prism('ivory',poly,z-.512,z+.096)
    for a,b in zip(poly,poly[1:]+poly[:1]):
        p.wall('ivory',a,b,z-.513,z+.092,.311,.028)
        p.wall('alum',a,b,z-.514,z-.431,.344,.043)
        p.wall('stone',a,b,z-.628,z-.523,.182,.022)


def windows(m,a,b,z,h,cross=False):
    # Niches, interrupted ribbon glazing, undercut sills and return caps.
    d=dist(a,b)
    n=max(1,round(d/3.814))
    for j in range(n):
        t=j*d/n
        l=.424 if not j else .351
        r=.44 if j==n-1 else .35
        def at(s,k):return local(a,b,t+s,k)
        left,right=at(l,0.),at(d/n-r,0.)
        glazed(m,left,right,z+.839,h-.618,1.27,('vision','jade','bronze') if j%4 else
               ('jade','graphite','vision'),'steel',cross=int(cross))
        m.wall('cloud',at(.0,.035),at(d/n,.035),z-.06,z+.868,.316)
        m.wall('stone',at(l-.05,.058),at(d/n-r+.052,.058),z+.817,z+.906,.467)
        for x,y in [(0.,l),(d/n-r,d/n)]:
            m.wall('cloud',at(x,.052),at(y,.052),z+.833,h-.58,.436,.021)
        m.wall('base',at(0.,-.037),at(d/n,-.037),h-.683,h-.355,.235)
        if (j+1)%3==0:
            u=at(d/n-.134,.209)
            m.wall('limestone',u,at(d/n+.135,.209),z+.013,h+.107,.356)


def wing(p,poly,top,z=FLOOR):
    p.prism('base',poly,-.191,.785)
    for a,b in zip(poly,poly[1:]+poly[:1]):
        for i,height in enumerate(top):
            lo=top[i-1] if i else z
            p.wall('cloud',a,b,lo-.043,lo+.732,.213,.016)
            if dist(a,b)>3.5:windows(p,a,b,lo,height)
            else:glazed(p,a,b,lo+.683,height-.58,1.62,'jade','alum',cross=0,mull=.057)
    for height in top:cornice(p,poly,height)
    terrace(p,poly,top[-1]+.102,True)


def foyer(p):
    y=A[1]
    top=LEVELS[0]
    west=edge(G,A,289.613)
    east=edge(C,D,289.613)
    p.wall('cloud',east,west,.051,top,.331)
    p.wall('oak',(292.28,289.361),(300.79,289.361),.082,3.767,.089)
    for j in range(40):
        p.box('cedar',292.317+j*.216,289.27,1.849,.046,.129,3.536)
    relief(p,'vermilion','branch',296.524,289.172,2.232,.121,1.16,1.35,
           south=True,source='residence-signs.json')
    p.slab('teak',292.647,286.926,299.952,287.959,.062,.87)
    p.slab('terrazzo',292.559,286.818,300.103,288.057,.846,.957)
    p.slab('teak',295.494,286.863,299.882,287.078,.935,1.184)
    p.slab('terrazzo',295.392,286.646,300.094,287.317,1.172,1.249)
    for x in (294.265,296.715,298.862):
        z=.959 if x<295.4 else 1.249
        p.box('steel',x,287.722,z+.119,.118,.112,.267)
        p.box('charcoal',x,287.681,z+.337,.574,.105,.378)
    p.slab('ivory',291.706,285.65,300.901,289.478,3.538,3.984)
    for x in (292.37,295.615,298.772,301.93):
        p.box('white',x,280.814,3.943,.157,8.192,.052)
        p.box('alum',x+.015,280.814,3.999,.236,8.366,.067)
    for x in [289.27,302.179]:
        p.box('pearl',x,280.77,2.092,.536,.496,4.08)
        p.box('base',x,280.77,.18,.593,.553,.247)
    for x in (289.74,290.515,291.29,299.804,300.579,301.354):
        for j in range(2):
            b=278.521+j*4.914
            p.box('jade',x,b,.532,.668,.633,.128)
            p.box('jade',x,b-.294,.807,.664,.103,.549)
            for dx in (-.256,.256):
                p.box('steel',x+dx,b,.277,.039,.459,.437)
    def open_frame(a,b,lo,hi):
        L=dist(a,b)
        def t(d,e=0):return local(a,b,d,e)
        for u,v in [(0.,lo),(hi,L)]:
            glazed(p,t(u),t(v),FLOOR,3.89,1.355,'veilglass','steel',cross=0)
            p.wall('pearl',t(u),t(v),.046,.233,.19)
            p.wall('ivory',t(u),t(v),1.238,1.286,.081)
        for x in [lo,hi]:
            p.wall('alum',t(x-.047),t(x+.047),.06,3.877,.22)
            p.wall('clear',t(x),t(x,-1.086),.087,2.847,.079)
            p.wall('steel',t(x,-1.068),t(x,-1.129),.082,2.851,.084)
            p.wall('brass',t(x-.082,-.853),t(x+.082,-.853),.837,1.526,.042)
        p.wall('steel',t(lo),t(hi),2.864,2.992,.248)
        glazed(p,t(lo),t(hi),2.978,3.947,1.32,'jade','steel',cross=0)
        p.wall('pearl',a,b,3.849,4.217,.38)
    open_frame(A,B,DOOR-A[0]-2.06,DOOR-A[0]+2.06)
    open_frame(west,A,4.218,7.422)
    glazed(p,C,east,FLOOR,3.92,1.53,'clerestory','steel')
    p.wall('ivory',B,C,.06,4.162,.235)
    p.slab('pearl',289.156,y-4.227,302.412,y+.643,3.283,3.875)
    p.slab('slate',289.12,y-4.293,302.457,y+.828,3.856,3.944)
    p.slab('ivory',289.21,y-4.255,302.332,y-4.093,3.639,4.313)
    relief(p,'scarlet','branch',DOOR,y-4.351,3.947,.114,1.914,1.188,
           south=True,source='residence-signs.json')
    for x in (290.065,301.619):
        p.box('ivory',x,y-3.435,1.692,.393,.489,3.38)
        p.box('base',x,y-3.435,.188,.462,.538,.314)
    for j in range(14):
        p.box('cedar',DOOR,y-.256-j*.268,3.261,12.12,.096,.074)
    p.slab('joint',293.315,274.861,297.984,276.665,FLOOR,FLOOR+.007)
    # Entry mat joints, backlit glass screens, a low guide and a side bench.
    for i in range(8):
        p.box('slate',295.639,274.997+i*.213,.071,4.477,.039,.009)
    p.slab('teak',303.267,276.556,303.712,284.909,.062,.644)
    p.slab('clerestory',303.358,276.645,303.542,284.811,.606,2.164)
    for j in range(17):
        p.box('oak',303.376,276.562+j*.513,1.285,.26,.068,2.414)
    for j in (0,1):
        p.slab('slate',291.763,277.332+j*6.812,292.081,277.977+j*6.812,.069,1.273)
        p.box('alum',291.93,277.634+j*6.812,1.291,.538,.792,.144)
    p.slab('oak',286.321,287.471,290.722,287.986,.063,.558)
    p.slab('jade',286.236,287.812,290.831,287.991,.534,1.083)
    for j in range(10):
        p.box('limestone',285.568+j*2.413,282.619,.063,.029,12.295,.005)
    for j in range(6):
        p.box('limestone',295.956,276.332+j*2.323,.063,15.806,.029,.005)
    return west,east


def build(s,park):
    def part(k,t):
        return s.site('05_housing',k,'校医院苏州校区分院 · '+t,*ORIGIN,tags=(6,))
    p=part('clinic','主楼与门厅')
    p.prism('terrazzo',MASS,-.162,FLOOR)
    west,east=foyer(p)
    back=[east,D,E,F,G,west]
    p.prism('inside',back,.05,3.959)
    for a,b in zip(back,back[1:]):
        windows(p,a,b,FLOOR,LEVELS[0],True)
    for j,z in enumerate(LEVELS):
        cornice(p,MASS,z)
        if not j:continue
        lo=LEVELS[j-1]
        for a,b in zip(MASS,MASS[1:]+MASS[:1]):
            windows(p,a,b,lo,z,j==1)
    terrace(p,MASS,LEVELS[-1]+.102)
    p.box('cloud',289.171,298.639,17.853,7.83,9.451,2.363,.321)
    p.box('roof',289.171,298.639,19.069,8.012,9.635,.166,.321)
    for j in range(3):
        p.box('alum',290.263+j*3.913,279.616,17.257,1.366,4.513,.97,.052)
    s.avoid(p,MASS)
    q=part('clinic_annex','北弧窗与东南连廊')
    north_wing=north()
    south_wing=end_wing()
    wing(q,north_wing,LEVELS[:2])
    wing(q,south_wing,LEVELS[:1])
    for v in (north_wing,south_wing):s.avoid(q,v)
    # The map shows a continuous dividing line between the two roof finishes.
    arc=[(287.514,318.47)]+cubic((287.514,318.47),(289.91,322.63),
                                 (283.374,327.75),(280.231,327.08),14)
    q.path('ivory',arc,.216,.27,8.994)
    q.wall('ivory',(280.991,316.47),(293.887,320.144),8.639,9.133,.237)
    s.meta['health']={'origin':ORIGIN,'anchor':(DOOR,A[1],FLOOR),
                      'levels':LEVELS,'outline':[MASS,north_wing,south_wing]}
    yard(s,park)


def yard(s,park):
    p=s.site('05_housing','clinic_yard','校医院 · 门前广场',*ORIGIN,tags=(6,))
    def pad(coords,z,mat='walk'):
        p.prism(mat,coords,-.13,z)
        s.avoid(p,coords)
    pad([(279.815,277.051),(288.723,266.185),(301.532,266.234),(309.621,270.423),
         (310.491,274.438),(287.927,274.521),(282.531,289.797),(278.213,288.046)],.052)
    pad([(288.925,270.049),(302.549,270.049),(302.549,274.427),(288.925,274.427)],.058,'terrazzo')
    pad([(273.821,276.515),(280.668,276.6),(285.06,283.152),
         (283.193,288.379),(276.192,285.324)],.048)
    pad([(276.019,282.019),(279.311,285.527),(264.616,325.477),
         (260.063,323.757)],.049)
    for i in range(8):
        p.box('line',295.643,267.362+.387*i,.052,3.882,.17,.009)


def furniture(s,park):
    # After culling random pedestrians in this forecourt.
    p=next(p for p in s.parts if p.key=='clinic_yard')
    for x,y in [(277.429,294.327),(273.863,305.177),(270.317,314.264),
                (286.616,271.701),(306.314,272.518)]:
        park.local(p,'tree',x,y,-.14,.13*x,k=.71,conf=1,mode='sapling')
    # Park across the row, fully within the south-west apron.
    for i in range(5):
        park.local(p,'bike',275.72+i*.81,280.691,.048,pi*.5-.11)
    for x,y,a,k in [(292.587,273.327,1.181,2),(299.91,285.411,-.276,0),
                     (303.19,273.29,1.15,4),(277.413,284.516,-.944,5),
                     (298.744,288.644,-1.314,1),(288.546,286.167,-.748,3)]:
        park.local(p,'human',x,y,.06,a,conf=k)
