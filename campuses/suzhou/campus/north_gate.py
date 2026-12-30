"""North gate. V125 fixes the west. A ground image suggests the east."""
from math import hypot,pi,atan2
from geometry import rect,lerp
from facade import glazed,local
from north_frame import GATE,WINDOW,ORIGIN,quad,wing,cap,site_xy,COURSE,TRIAL,EAST
from signs import relief

X,Y,D,H,B,K,R,W,T,L,S,Z,LONG,M,N,U,O=GATE
FLOOR=.048
SILL=4.627


def blade(p):
    # The side light is set back behind the white cladding on three sides.
    # Keep actual gaps in the skin for the glazing and recessed bed joints.
    X,Y,D,H,B,K,R,W,T,L,S,Z,LONG,M,N,U,O=TRIAL
    z0,pitch,offset,width,depth=COURSE
    a,b=N+U,S+O
    c,d=b+offset,b+offset+width
    back=b+depth
    top=Z+.02182*(a-L+.231*(back-S))-M-.086
    head=z0-pitch
    # Under the hidden portion of the pier keep a transverse pedestrian
    # opening into the vestibule. The opening is a design inference.
    def wall(mat,x,y,u,v,lo,hi):
        left,right,lintel=b+3.916,b+7.831,3.558
        if y>=right or v<=left or lo>=lintel:
            p.slab(mat,x,y,u,v,lo,hi)
            return
        if y<left:p.slab(mat,x,y,u,left,lo,hi)
        if v>right:p.slab(mat,x,right,u,v,lo,hi)
        if hi>lintel:p.slab(mat,x,max(y,left),u,min(v,right),lintel,hi)
    p.slab('opal19',N,b+3.924,a,b+7.825,3.478,3.562)
    for j in (1.317,3.56):
        p.box('opal',N+j,b+5.831,3.459,.176,2.59,.065)
    wall('stone',N+.027,b+.037,a-.253,back-.066,.04,Z-M)
    wall('stone',N+.022,b+.038,a-.061,c-.017,.04,Z-M)
    wall('stone',N+.022,d+.017,a-.061,back-.07,.04,Z-M)
    wall('cloud',N,b+.016,N+.169,back,.041,Z-M)
    wall('cloud',N,back-.187,a,back,.04,top)
    # The square pier corners at plinth and shaft head are V125 controls.
    wall('cloud',N,b,a,b+.21,.04,.297)
    wall('cloud',N,b,a,b+.215,z0+pitch+.025,Z-M)
    wall('cloud',N+.008,b+.009,a-.009,back-.023,Z-M-.017,top+.027)
    wall('gunmetal',a-.194,c-.027,a-.067,d+.021,.341,head+.016)
    wall('greyblue',a-.089,c+.053,a-.052,d-.049,.399,head-.066)
    for j in (2,5):
        p.box('iron',a-.052,(c+d)/2,z0-pitch*j,.077,width,.043)
    for j in range(-1,11):
        lo=max(.307,z0-(j+1)*pitch+.014)
        hi=z0-j*pitch-.012
        if hi<=lo:continue
        wall('cloud',N,b,a,b+.156,lo,hi)
        if j<1:
            wall('cloud',a-.202,b+.135,a,back-.175,lo+.001,hi-.001)
        else:
            wall('cloud',a-.201,b+.135,a,c,lo+.001,hi-.001)
            wall('cloud',a-.201,d,a,back-.175,lo+.001,hi-.001)
    wall('cloud',a-.19,b+.143,a,back-.171,z0+pitch+.007,top)
    wall('stone',a-.227,b+.107,a,back-.11,.039,.373)
    wall('alum',a-.156,c-.023,a+.039,d+.023,.365,.417)
    wall('anodized',a-.11,c,a,d,head-.056,head)


def western(p):
    # The lower west return shares a roof edge with the main block.
    ledge=[(X,Y),(X+D,Y),(X+D-.21*B,Y+B),(X-.21*B,Y+B)]
    p.prism('ivory',ledge,H,H+K)
    p.prism('roof',ledge,H+K,H+K+.083)
    for a,b in zip(ledge,ledge[1:]+ledge[:1]):
        p.wall('alum',a,b,H+.07,H+.148,.042)
    x=X+R
    y=Y+T
    p.slab('cloud',x,y,x+W,Y+B+1.387,.04,H-.192)
    p.slab('rail19',x+.096,y-.201,x+W-.061,Y+B+1.303,H-.231,H)
    p.slab('rail19',x,y,x+W,Y+B+1.387,H-.218,H)
    # Keep a real shadow-casting reveal and a dark glazed recess in each slot.
    x1=x+W*.5
    for a,b in ((x,x1-.934),(x1+.934,x+W)):
        p.slab('cloud',a,y-.272,b,y+.063,FLOOR,H-.197)
    for a,b in zip([.04]+[h+.42 for h in WINDOW],[h-.42 for h in WINDOW]+[H-.196]):
        p.slab('cloud',x1-.935,y-.279,x1+.935,y+.023,a,b)
    for j in range(10):
        h=H-.185-.817*(j+1)
        clear=min(abs(h-z) for z in WINDOW)>.457
        for a,b in ([(x,x+W)] if clear else [(x,x1-.944),(x1+.944,x+W)]):
            p.slab('stone',a,y-.285,b,y-.266,h-.014,h+.013)
        p.slab('stone',x+W-.015,y-.28,x+W+.011,Y+B+1.37,h-.014,h+.013)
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
                        ('cloud',-.505,depth-.505),('ivory',-depth,.086)]:
            p.inclined(k,poly,[h+off for h in z],t)
        for a,b in zip(poly,poly[1:]+poly[:1]):
            for k,e,d,h in [('base',.12,.146,.211),('pearl',.23,.156,.061),
                            ('alum',-.591,.185,.068),('steel',-depth+.097,.113,.122)]:
                p.beam(k,(*a,slope(*a)+e),(*b,slope(*b)+e),d,h)
        sw,se,ne,nw=poly
        count=round(hypot(sw[0]-se[0],sw[1]-se[1])/1.051)
        for j in range(1,count):
            t=j/count
            u=lerp(sw,se,t);v=lerp(nw,ne,t)
            p.beam('steel',(*u,slope(*u)+.052),(*v,slope(*v)+.052),.036,.098)
            p.beam('steel' if j%3==0 else 'base',(*u,slope(*u)-depth-.083),
                   (*v,slope(*v)-depth-.083),.041 if j%3==0 else .022,.025)
            if j%6==3:
                for k in (.206,.643):
                    g,h=lerp(u,v,k),lerp(u,v,k+.158)
                    p.beam('opal',(*g,slope(*g)-depth-.116),(*h,slope(*h)-depth-.116),.051,.026)
        for j in range(1,8):
            a,b=lerp(sw,nw,j/8),lerp(se,ne,j/8)
            p.beam('stone',(*a,slope(*a)-depth-.084),(*b,slope(*b)-depth-.084),.023,.022)
    plate(quad(),cap,M)
    plate(wing(),lambda x,y:10.509+.008*(y-290.),1.187)


def outer(p):
    # The east side is oriented with the angled outer edge of the portico.
    # Retain the fitted local axes for the joints, reveal and recessed bay.
    from math import radians
    from geometry import rotate
    X,Y,D,H,B,K,R,W,T,L,S,Z,LONG,M,N,U,O=TRIAL
    x0,y0,a,k=EAST
    x,y,z,theta,_=p.transforms[0]
    u,v=rotate((N+U)*k,(S+O)*k,radians(180.+a))
    dx,dy=rotate(x0-u,y0-v,theta)
    p.transforms[0]=(x+dx,y+dy,z,theta+radians(180.+a),k)
    blade(p)
    ledge=[(X,Y),(X+D,Y),(X+D-.21*B,Y+B),(X-.21*B,Y+B)]
    p.prism('cloud',ledge,H,H+K)
    p.prism('roof',ledge,H+K,H+K+.059)
    for a,b in zip(ledge,ledge[1:]+ledge[:1]):
        p.wall('alum',a,b,H+.304,H+.373,.067)
    x,y=X+R,Y+T
    mid=x+W/2
    lo=SILL/k-.094
    p.slab('iron',x+.046,y-.215,x+W-.065,Y+B,H-.234,H)
    p.slab('stone',x+.021,y+.024,x+W-.021,Y+B,lo,H-.19)
    p.slab('cloud',x+W-.185,y-.245,x+W,Y+B,lo,H-.197)
    for a,b in [(x,mid-.933),(mid+.933,x+W)]:
        p.slab('cloud',a,y-.273,b,y+.106,lo,H-.197)
    for h,u in [(lo,6.05),(6.87,H-.197)]:
        p.slab('cloud',mid-.933,y-.276,mid+.933,y+.087,h,u)
    p.slab('ink',mid-.939,y-.139,mid+.939,y-.061,6.038,6.881)
    for h in (6.067,6.823):
        p.box('iron',mid,y-.17,h,1.884,.119,.075)
    for j in range(1,6):
        h=H-.197-.782*j
        if h<6.05 or h>6.87:
            p.slab('stone',x,y-.28,x+W,y-.269,h-.013,h+.013)
        p.slab('stone',x+W-.007,y-.272,x+W+.008,Y+B,h-.013,h+.013)
    p.slab('rail19',x+W,y+2.618,N+.034,y+2.857,lo,H-.117)
    for j in range(4):
        p.box('alum',x+W+.14+j*.959,y+2.573,(lo+H)/2.,.077,.095,H-lo-.121)


def east(p,park):
    a,b,c,d=211.698,233.456,292.822,304.97
    plan=[(a,c),(b,c),(b-2.846,d+7.78),(a,d)]
    p.prism('terrazzo',plan,-.118,FLOOR+.013)
    p.prism('stone',plan,SILL-.272,SILL)
    upper=[(220.544,c),(b,c),(b-2.846,d+7.78),(220.544,308.513)]
    p.prism('inside',upper,SILL+.524,8.494)
    p.prism('cloud',upper,8.46,9.465)
    for u,v in zip(upper,upper[1:]+upper[:1]):
        glazed(p,u,v,SILL+.17,8.66,1.342,('graphite','jade','ink'),'iron',cross=1)
        p.wall('ivory',u,v,8.39,8.92,.401)
        count=round(hypot(v[0]-u[0],v[1]-u[1])/1.78)
        for j in range(count+1):
            e=j*hypot(v[0]-u[0],v[1]-u[1])/count
            p.wall('cloud',local(u,v,e-.144,.186),local(u,v,e+.144,.186),SILL+.11,8.594,.28)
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
        for j in range(11):
            e=j*length/10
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
    outer(site('_outer','东端折角石墙与条窗'))
    area=east(site('_hall','东侧门厅'),park)
    court(s,site('_court','内外前庭'),park)
    s.meta['north_entry']={'origin':ORIGIN,'anchor':[194.211,296.746,0.],
                           'east':area,'roof':quad(),'return':wing()}
