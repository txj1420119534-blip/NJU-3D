"""#05. Public-facing elevation and massing from V272.70 and V125.
The lighting recesses, roof volumes, rear and forecourt are estimates.
"""
from geometry import rect,ring,GRID
from civic import xyz
from service_frame import BASE,W,N,LEVELS,F,S,T,Z,RIB,UPPER


def part(s,key,title,level=0):
    return s.site('05_housing',key,'运营服务楼 | '+title,*BASE,level=level,tags=(5,))


def envelope(s,park):
    p=part(s,'services','主体和退进门廊')
    s.avoid(p,rect(0.,N*.5,W*2+9.28,N+7.48))
    p.slab('walk',-W-4.216,-2.245,W+4.346,N+3.28,-.152,-.026)
    p.slab('stone',-W,.087,W,N-.085,-.066,-.012)
    p.slab('inside',-W+.638,5.027,W-.627,N-.731,-.021,T+.135)
    for x1,x2 in ((-W+.626,-4.319),(4.319,W-.621)):
        p.slab('inside',x1,.817,x2,5.533,-.017,F+.318)
    p.slab('inside',-W+.616,.813,W-.624,5.139,F-.211,T)
    p.slab('steel',-W+.053,.086,W-.053,N-.108,T-.214,T+.176)
    # Cap and band edges are kept as distinct vertices for the survey.
    for z in LEVELS[1:5]:
        p.slab('alum',-W,.0,W,.393,z-.141,z)
        p.slab('alloy',-W,N-.641,W,N,z-.138,z)
        for k in (-1,1):
            p.box('alum',k*(W-.134),N*.5,z-.088,.271,N-.044,.081)
    for x in (-W,W):
        for y in (0.,N):
            p.box('pearl',x,y,F*.5,.107,.101,F)
            p.box('steel',x,y,(T+F)*.5,.115,.114,T-F)
    p.slab('pearl',-4.351,.043,4.337,5.138,F-.242,F-.189)
    for k in (-1,1):
        p.slab('stone',4.307*k,.131,4.448*k,5.114,-.019,F-.226)
        for i in range(8):
            y=.412+i*.581
            p.box('joint',k*4.298,y,2.56,.033,.026,5.174)
        for y in (1.18,3.064):
            p.box('light',k*1.929,y,F-.258,2.451,.122,.038)
    # Recessed public entrance, closed glass at the far end of the porch.
    for i in range(8):
        x=(i-3.5)*1.066
        p.box('vision' if i in (3,4) else 'ink',x,4.871,2.64,1.051,.109,5.359)
        p.box('pearl',x-.522,4.768,2.66,.053,.085,5.381)
        p.box('alum',x,4.794,3.336,1.086,.081,.17)
        p.box('alum',x,4.79,.102,1.063,.114,.207)
        if i in (3,4):
            p.box('alloy',x*.42,4.705,1.281,.049,.051,.754)
    for sign in (-1.,1.):
        for j in range(4):
            x=sign*(5.826+j*3.714)
            p.prism('earth',ring(x,-.969,1.314,.601,14),-.036,.031)
            park.local(p,'shrub',x,-.939,-.012,x,k=.521,conf=j%3)
    for i,(x,y,k) in enumerate(((-7.329,-9.389,1.206),(-2.993,-8.325,1.107),
                                (1.231,-8.823,1.378))):
        park.local(p,'tree',x,y,-.082,i*2.117,k=k,conf=(3,0,1)[i],mode='sapling')


def short_faces(s):
    m=part(s,'service_short','双层端面和柱带')
    k=part(s,'service_ribs','竖板、节点与层间遮蔽')
    for sign in (-1,1):
        # Work towards the outside, with positive d towards the street.
        def y(d):
            return sign*d+(N if sign>0 else 0.)
        pitch=2.*W/25
        for i in range(25):
            x=-W+(i+.5)*pitch
            for j,(a,b) in enumerate(zip(LEVELS,LEVELS[1:])):
                if j==0 and sign<0 and abs(x)<4.26:continue
                if j<4:
                    mat='service_ink' if (i+3*j)%7<5 else 'service_dim'
                else:mat='service_tint' if j==5 else 'service_ink'
                m.box(mat,x,y(-.277),(b+a)*.5,pitch-.019,.106,b-a-.012)
                k.box('lab_rib',x-.5*pitch,y(-.19),(b+a)*.5,.049,.185,b-a)
                if j>3:continue
                # Reflection bands in the high edge of the recessed bays.
                m.box('graphite',x,y(-.175),b-.416,pitch-.041,.107,.658)
                if (i+j+sign)%9 not in (1,4):
                    m.box('service_light',x,y(-.169),b-1.337,pitch-.271,.077,.291 if j else .712)
                k.box('anodized',x,y(-.162),b-1.964,pitch-.014,.086,.052)
                if j==0:k.box('steel',x,y(-.111),.088,pitch-.022,.149,.198)
        for i,x in enumerate(RIB):
            u=(.552,.817,.594,.626,.526,.823,.511,.627,.518,.811,.583,.547)[i]
            for j,(a,b) in enumerate(zip(LEVELS[:4],LEVELS[1:5])):
                if j==0 and abs(x)<3.93 and sign<0:continue
                k.box('lab_rib',x,y(.078),(a+b)*.5,u,.192,b-a)
                # Interrupted white strips alternate with full-height ones.
                z=a+1.18
                rate=.968 if i%4 in (0,2) else .614
                for c,d in ((a,z),(z+rate,b)):
                    k.box('service_fin',x,y(.135),(c+d)*.5,u,.239,d-c-.021)
                    k.box('alloy',x+u*.37,y(.261),(c+d)*.5,.024,.035,d-c-.027)
                if i in (1,5,9) and j in (1,2):
                    k.box('service_fin',x,y(.151),z+.5*rate,u,.213,rate-.011)
            # Upper screen is wider and follows a different rhythm.
            xx=UPPER[i]
            wide=(1.629,1.716,.816,1.611,2.074,1.643,1.832,1.477,2.154,1.691,1.859,1.478)[i]
            k.box('service_fin',xx,y(.03),.5*(T+S),wide,.207,T-S-.035)
            for h,z in ((T,Z-4.672),(Z-4.672,Z-2.226),(Z-2.226,Z-.256)):
                k.box('alum',xx,y(.033),(h+z)*.5,wide,.18,z-h-.022)
                k.box('service_metal',xx,y(.137),(h+z)*.5,wide-.092,.041,z-h-.092)
            k.box('pearl',xx,y(.145),(Z+S)*.5,.108,.089,Z-S)

def sides(s):
    p=part(s,'service_flanks','长边退廊与金属肋')
    k=part(s,'service_posts','背光分格',1)
    d=N/25
    for sign in (-1,1):
        # Long elevations vary in tone with a mostly closed central strip.
        for i in range(25):
            y=(i+.5)*d
            closed=i in (4,5,11,12,13,19,20)
            x=(W-.316)*sign
            for j,(a,b) in enumerate(zip(LEVELS,LEVELS[1:])):
                mat='service_metal' if closed else 'service_tint' if j>4 else 'service_ink'
                p.box(mat,x,y,(a+b)*.5,.146,d-.027,b-a-.019)
                if not closed:
                    k.box('iron',x+.123*sign,y,(a+b)*.5,.134,.061,b-a-.014)
                    k.box('lab_rib',x+.076*sign,y,b-.435,.118,d-.026,.592)
            x=(W-.028)*sign
            w=.586 if closed else .457
            z=.02 if i%6 in (0,1) else F-.279
            p.box('base',x,y,(z+Z)*.5,.242,w,Z-z-.029)
            p.box('cloud',x+.137*sign,y,(z+Z)*.5,.146,w-.081,Z-z-.144)
            k.box('iron',x,y-d*.5,Z*.5,.16,.046,Z)
            if i not in (0,24):
                p.box('service_metal',x,y,(T+S)*.5,.192,1.674,T-S-.043)
        x=(W+.365)*sign
        p.box('alum',x,N*.5,F-.435,1.132,N-10.14,.201)
        p.box('iron',x+.483*sign,N*.5,F-.577,.123,N-10.215,.094)


def roof(s):
    m=part(s,'service_roof','屋顶围屏与水平格架')
    m.slab('tar',-W+.57,.389,W-.57,N-.404,T+.105,T+.4)
    for y in (.0,N-.44):
        m.slab('pearl',-W,y,W,y+.44,Z-.25,Z)
    for sign in (-1,1):
        x=sign*(W-.221)
        m.box('pearl',x,N*.5,Z-.125,.442,N-.88,.25)
        for i in range(2):
            u=sign*(2.606+i*12.329)
            m.box('alloy',u,N*.5,Z-.386,.309,N-.896,.425)
            for j in range(12):
                y=(j+.5)*N/12.
                m.box('alloy',u,y,(T+Z-.518)*.5,.286,.254,Z-T-.526)
        for j in range(12):
            y=(j+.5)*N/12.
            m.box('cloud',sign*(W-2.04),y,Z-.561,3.653,.244,.292)
            m.box('cloud',sign*1.317,y,Z-.571,2.62,.236,.292)
    for y in (2.96,10.575,21.384,42.862,63.54,N-3.58):
        m.box('alum',0.,y,Z-.638,37.347,.283,.341)
    unit=part(s,'service_boxes','上部体量 | 依航拍取轮廓')
    for x in (-11.14,-7.28,4.186,8.067):
        for j,(y,d) in enumerate(((7.573,9.196),(22.783,11.703),
                                  (37.781,14.139),(53.383,14.838),(67.271,7.46))):
            z=Z-1.221+(j%3)*.169
            unit.box('service_plant',x,y,(z+T+.272)*.5,3.77,d,z-T-.272)
            unit.box('alum',x,y,z,3.826,d+.046,.109)
            for i in range(3):unit.box('steel',x,y+(i-1)*d*.251,z+.057,3.824,.039,.018)
    p=s.part('05_housing','service_deck','运营服务楼 | 深色屋面板',tags=(5,),proto=True)
    for i in range(18):p.add(*xyz(BASE,(i-8.5)*1.621,1.32,Z-.256),GRID)
    for j in range(8):p.add(*xyz(BASE,-16.733,2.32+j*1.594,Z-.19),GRID)
    p.box('anodized',0.,0.,-.074,1.588,1.545,.143)
    for i in (-1.,1.):
        for j in (-1.,1.):
            p.box('service_pv',.386*i,.373*j,.001,.742,.732,.034)


def build(s,park):
    envelope(s,park)
    short_faces(s)
    sides(s)
    roof(s)
    s.meta['service_mass']=dict(grid=BASE,width_m=2*W,depth_m=N,
                                public_elevation_m=LEVELS,outer_ribs_m=RIB,screen_m=UPPER)
