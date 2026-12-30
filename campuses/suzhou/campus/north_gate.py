"""North gate at Zhen A. West end estimated from V125, rest provisional."""
from math import hypot,pi,atan2
from geometry import rect,lerp
from facade import glazed,local
from north_frame import GATE,WINDOW,ORIGIN,quad,wing,cap,site_xy
from signs import relief

X,Y,D,H,B,K,R,W,T,L,S,Z,LONG,M,N,U,O=GATE
FLOOR=.048
SILL=4.627


def western(p):
    # The lower west return shares a roof edge with the main block.
    ledge=[(X,Y),(X+D,Y),(X+D-.21*B,Y+B),(X-.21*B,Y+B)]
    p.prism('ivory',ledge,H,H+K)
    p.prism('roof',ledge,H+K,H+K+.083)
    for a,b in zip(ledge,ledge[1:]+ledge[:1]):
        p.wall('alum',a,b,H+.07,H+.148,.042)
    x=X+R
    y=Y+T
    p.slab('cloud',x,y,x+W,Y+B+1.387,.04,H)
    # Keep a real shadow-casting reveal and a dark glazed recess in each slot.
    x1=x+W*.5
    for a,b in ((x,x1-.934),(x1+.934,x+W)):
        p.slab('ivory',a,y-.272,b,y+.063,FLOOR,H)
    for a,b in zip([.04]+[h+.42 for h in WINDOW],[h-.42 for h in WINDOW]+[H]):
        p.slab('ivory',x1-.935,y-.279,x1+.935,y+.023,a,b)
    for h in WINDOW:
        p.box('ink',x1,y-.076,h,1.865,.072,.806)
        for j in (-1,1):
            p.box('iron',x1,y-.11,h+j*.396,1.866,.114,.067)
        p.box('charcoal',x1,y-.142,h,.081,.079,.813)
        p.box('stone',x1,y-.175,h-.41,2.043,.41,.083)
    p.slab('base',x-.1,y-.32,x+W+.1,Y+B,.019,.343)
    # High load-bearing blade next to the smaller return.
    a,b=N,S+O
    p.slab('cloud',a,b,a+U,b+9.774,.04,Z-M)
    p.slab('ivory',a-.092,b+9.738,a+U+.071,b+10.034,.013,Z-M+.141)
    for i in range(1,6):
        p.box('stone',a+U/2,b-.013,1.372+i*1.343,U,.032,.03)
    p.slab('ink',x+W+.033,b-.061,a+.129,b+.117,.12,H-.073)
    for j in range(4):
        p.box('alum',x+W+.18+j*.859,b-.082,H/2,.064,.136,H-.159)
    for z in (2.768,5.119,8.43):
        p.box('steel',(x+W+a)/2,b-.079,z,a-x-W,.133,.113)
    p.slab('stone',x+W-.04,b-.165,a+.033,b+.231,.07,.329)


def shell(p):
    def plate(poly,slope,depth):
        z=[slope(x,y) for x,y in poly]
        for k,off,t in [('roof',0.,.091),('alum',-.072,.135),('cloud',-.194,.33),
                        ('slate',-.505,depth-.505),('teak',-depth,.086)]:
            p.inclined(k,poly,[h+off for h in z],t)
        for a,b in zip(poly,poly[1:]+poly[:1]):
            for k,e,d,h in [('base',.12,.146,.211),('pearl',.23,.156,.061),
                            ('alum',-.591,.185,.068),('steel',-depth+.097,.113,.122)]:
                p.beam(k,(*a,slope(*a)+e),(*b,slope(*b)+e),d,h)
        sw,se,ne,nw=poly
        for j in range(1,int(hypot(sw[0]-se[0],sw[1]-se[1])/.748)):
            t=j/int(hypot(sw[0]-se[0],sw[1]-se[1])/.748)
            u=lerp(sw,se,t);v=lerp(nw,ne,t)
            p.beam('steel',(*u,slope(*u)+.052),(*v,slope(*v)+.052),.036,.098)
            p.beam('cedar',(*u,slope(*u)-depth-.129),(*v,slope(*v)-depth-.129),.11,.129)
            if j%4==3:
                u,v=lerp(u,v,.146),lerp(u,v,.871)
                p.beam('opal',(*u,slope(*u)-depth-.214),(*v,slope(*v)-depth-.214),.115,.042)
    plate(quad(),cap,M)
    plate(wing(),lambda x,y:10.509+.008*(y-290.),1.187)
    # East and west ends of the solar screen are occluded in the source.
    def headroom(x,y):return cap(x,y)-M+.025
    for x in (178.6,208.471):
        for y in ([S+10.876] if x<190 else [S+2.634,S+16.274]):
            p.slab('ivory',x-1.011,y-2.13,x+1.011,y+2.136,FLOOR,headroom(x,y))
            for i in (-1,1):
                p.box('base',x+i*.773,y-2.146,4.966,.17,.091,9.611)
            p.box('stone',x,y,.231,2.186,4.41,.411)
    for i in (-1,1):
        y=293.183+i*3.154
        p.beam('alum',(N,y,headroom(N,y)-.121),(209.42,y,headroom(209.42,y)-.121),.741,.477)


def east(p,park):
    a,b,c,d=211.698,233.456,292.822,304.97
    plan=[(a,c),(b,c),(b-2.846,d+7.78),(a,d)]
    p.prism('terrazzo',plan,-.118,FLOOR+.013)
    p.prism('stone',plan,SILL-.272,SILL)
    p.prism('inside',plan,SILL+.524,8.494)
    p.prism('cloud',plan,8.46,9.465)
    for i,(u,v) in enumerate(zip(plan,plan[1:]+plan[:1])):
        length=hypot(v[0]-u[0],v[1]-u[1])
        door={0:6.715,2:length-6.733,3:d-298.067}.get(i)
        spans=[(0.,length)]
        if door is not None:
            spans=[(0.,door-1.706),(door+1.706,length)]
            for j in (-1,1):
                x=door+1.672*j
                p.wall('steel',local(u,v,x-.086),local(u,v,x+.086),FLOOR,3.4,.282)
                p.wall('clear',local(u,v,x),local(u,v,x,-1.338),.097,3.181,.083)
                p.wall('brass',local(u,v,x-j*.077,-.962),local(u,v,x-j*.077,-1.026),.881,1.617,.076)
            p.wall('ink',local(u,v,door-1.697),local(u,v,door+1.697),3.198,3.794,.198)
        for f,g in spans:
            A=local(u,v,f);E=local(u,v,g)
            glazed(p,A,E,FLOOR,3.883,1.257,'clear','iron',cross=0)
            p.wall('stone',A,E,FLOOR,.23,.174)
            p.wall('steel',A,E,2.834,2.916,.129)
        p.wall('slate',u,v,3.768,SILL+.226,.421)
        p.wall('alum',u,v,3.879,4.136,.542)
        glazed(p,u,v,SILL+.17,8.66,1.342,('graphite','jade','ink'),'iron',cross=1)
        p.wall('ivory',u,v,8.39,8.92,.401)
        for j in range(11):
            e=j*length/10
            p.wall('cloud',local(u,v,e-.144,.186),local(u,v,e+.144,.186),SILL+.11,8.594,.28)
            if j%3==0 and (door is None or abs(door-e)>2.11):
                p.wall('ivory',local(u,v,e-.21,.092),local(u,v,e+.21,.092),FLOOR,3.84,.411)
    for j in range(5):
        x=213.393+j*3.828
        p.box('oak',x,298.789,4.248,.223,11.74,.251)
        p.box('opal',x,298.71,4.089,.095,9.46,.102)
    # Optional public counter in the obscured return.
    p.slab('oak',223.784,295.41,225.246,303.114,.056,1.034)
    p.slab('pearl',223.673,295.34,225.336,303.226,1.037,1.161)
    p.slab('pearl',223.751,301.932,225.27,304.81,.058,.825)
    for j in range(3):
        y=296.478+j*2.41
        p.box('ink',224.86,y,1.564,.124,.78,.529)
        p.box('iron',224.86,y,1.235,.11,.221,.19)
        park.local(p,'bench',229.34,y,.072,pi/2)
    park.local(p,'human',226.04,298.62,.073,pi,conf=4)
    park.local(p,'human',222.53,296.76,.075,-.47,conf=6)
    return plan


def court(s,p,park):
    def pave(x,y,u,v,h=FLOOR):
        p.slab('step',x,y,u,v,-.163,h)
    pave(163.613,281.569,190.616,309.072)
    pave(197.825,281.569,236.873,316.77)
    for j in range(8):
        y=283.19+j*3.426
        for x,u in ((182.17,190.6),(197.865,206.376)):
            p.slab('joint',x,y-.018,u,y+.018,.046,.052)
    for x,u in [(189.319,190.555),(197.886,199.168)]:
        pave(x,230.457,u,293.79,.045)
    for j in range(8):
        y=281.169+j*4.326
        for x in (189.949,198.592):
            p.box('line',x,y,.054,.092,3.937,.004)
    for i,side in enumerate((-1,1)):
        x=194.211+side*5.1
        p.slab('base',x-.684,292.497,x+.653,298.263,FLOOR,.261)
        p.box('slate',x,294.41,.968,.589,.813,1.41)
        p.box('pearl',x,294.41,1.238,.612,.827,.441)
        p.box('scarlet',x,294.41,1.242,.623,.849,.271)
        p.beam('pearl',(x,294.41,1.448),(x-side*.94,294.41,4.973),.175,.138)
        for j in range(6):
            p.beam('scarlet',lerp((x,294.41,1.448),(x-side*.94,294.41,4.973),.12+j*.15),
                   lerp((x,294.41,1.448),(x-side*.94,294.41,4.973),.184+j*.15),.181,.15)
        # Keep two wide gaps between the rows of short pedestrian posts.
        for k in range(4):
            u=x+side*(1.581+1.612*k)
            p.box('steel',u,296.746,.613,.162,1.907,1.109)
            p.box('alum',u,296.746,1.193,.212,2.013,.098)
            p.box('opal',u,296.746-side*.812,1.259,.146,.277,.036)
            if k<3:
                p.box('clear',u+side*.132,296.375,.596,.077,1.743,.913)
        for n in range(5):
            u=x+side*(1.54+n*1.491)
            for y in (283.26,306.228):
                p.cylinder('base',u,y,FLOOR,.707,.107,14)
                p.cylinder('line',u,y,.622,.684,.111,14)
        park.local(p,'human',x+side*3.04,300.42,.058,side*pi*.197)
    for y in (284.11,311.44):
        for j in range(5):
            u=215.44+j*3.814
            v=y if y<290. else y+j*1.27
            if y<290. and j<2:continue
            p.box('base',u,v,.322,3.455,1.833,.542)
            p.box('fern',u,v,.69,3.363,1.644,.321)
            for i in (-1,1):
                park.local(p,'shrub',u+i*.824,v,.737,1.112*j,k=.748,conf=j%4,mode='spec')
    for u,v in [(166.877,306.371),(154.149,313.91),(211.325,313.16),(221.948,320.98),
                (229.181,323.99),(155.71,275.23),(157.65,284.77),(225.306,280.03)]:
        p.box('stone',u,v,.046,2.18,2.167,.292)
        p.box('grass_dark',u,v,.23,1.959,1.997,.097)
        park.local(p,'tree',u,v,.251,.129*u,k=1.208,conf=int(u)%5,mode='sapling')
    # Replacement type, independent of the building finish.
    q=s.site('10_places','gate_48_letter','北门 | 可替换校名',*site_xy(175.461,303.94),
             deg=180,tags=(48,))
    q.box('bluebrick',0.,0.,1.325,12.11,1.035,2.594)
    q.box('slate',0.,0.,2.591,12.32,1.19,.193)
    q.box('stone',0.,-.521,1.377,10.554,.146,1.861)
    relief(q,'scarlet','stone',0.,-.664,1.385,.09,1.79,1.419,south=True)
    s.avoid(p,rect(201.32,299.19,81.38,42.073))


def build(s,park):
    def site(key,title):
        return s.site('10_places','gate_48'+key,'北门 | '+title,*ORIGIN,tags=(48,))
    shell(site('_fold','斜檐与挑梁'))
    western(site('','西端窄窗'))
    area=east(site('_hall','东侧门厅'),park)
    court(s,site('_court','内外前庭'),park)
    s.meta['north_entry']={'origin':ORIGIN,'anchor':[194.211,296.746,0.],
                           'east':area,'roof':quad(),'return':wing()}
