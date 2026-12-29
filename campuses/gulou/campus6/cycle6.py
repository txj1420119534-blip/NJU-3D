"""Original street furniture. Units are metres, bicycle +X points forward.
Profiles based on silhouettes in VR25R and VR35R. No logos or advertisements.
Wheel contact centres on each bike are (-.535,0,0), (.535,0,0).
"""
from math import sqrt,cos,sin,tau,pi,radians
from random import Random
import numpy as np
from mathutils import Vector
from kit import Batch,COLOURS

COLOURS.update(rubber='242629',tyre_side='403e3c',alloy='a1a2a2',rim_bright='d2d4cb',
   bicycle_teal='208b88',bicycle_lake='3468a7',bicycle_gourd='e2b12e',bicycle_soot='30343b',
   bicycle_ochre='be6938',bicycle_pearl='c5c3ba',bicycle_carmine='9b3932',bicycle_fern='465f57',
   saddle='2b2b2f',saddle_wear='4b4442',saddle_tan='704636',clamp='555558',
   tail='bc3920',amber_reflector='da8738',gasket='26272a',basket='363b3d',
   ash_bin='6d7874',footplate='444749',seal='b8b8ad',board='495d5d',post='b7b9b6',
   pad_main='a4a29e',pad_rib='818589',pad_side='aaa9a5',seat_spar='4d534f',
   wood_lath='936348',wood_used='87573e',wood_sill='ad7952')

STYLES=('teal','lake','gourd','soot','ochre','pearl','carmine','fern')
AXIS=(0,1,0)
R=.331
H=.535


def poly(g,mat,ps,r,n=6):
    for p,q in zip(ps,ps[1:]):g.rod(mat,p,q,r,1.,n)


def wheel(g,x,mat,back,rng,index,moving=None):
    frame=g
    if moving is not None:
        g=moving['rear' if back else 'front']=Batch()
    c=(x,0,R)
    g.ring('rubber',c,R-.021,.021,60,AXIS,12)
    g.ring('alloy',c,R-.049,.012,48,AXIS,8)
    for s in [-1,1]:
        g.ring('tyre_side',(x,.0105*s,R),R-.036,.0034,48,AXIS,5)
        g.ring('rim_bright',(x,.011*s,R),R-.046,.0021,48,AXIS,5)
        g.rod('clamp',(x,.04*s,R),(x,.065*s,R),.012,.88,8)
    heavy=back and index in (0,3,5)
    g.rod(mat if heavy else 'alloy',(x,-.036,R),(x,.036,R),.082 if heavy else .021,1.,20)
    spokes=32
    angle=rng.uniform(.0,pi)
    for j in range(spokes):
        a=angle+j*tau/spokes
        s=1-2*(j%2)
        delta=.6 if j%4<2 else -.6
        r=.072 if heavy else .026
        def radial(k,y):return (x+k*cos(a),y,R+k*sin(a))
        p=x+r*cos(a+delta),.028*s,R+r*sin(a+delta)
        g.rod('alloy',p,radial(.279,.002*s),.00137,1.,4)
        if j in (5,21):
            p,q=radial(.161,0),radial(.221,0)
            g.rod('amber_reflector',p,q,.0083,1.,6)
    g=frame
    # Rolled edge to each curved mudguard, two steel stays.
    if index==7 and not back:return
    edge=pi*.868 if not back else pi*.989
    start=pi*.258 if not back else pi*.117
    positions=[(x+.36*cos(a),R+.36*sin(a)) for a in np.linspace(start,edge,27)]
    strips=[]
    for u,h in positions:
        strips.extend([(u,-.029,h),(u,.029,h)])
    g.add(mat if index%3 else 'alloy',strips,[(j,j+1,j+3,j+2) for j in range(0,len(strips)-2,2)])
    for s in [-1,1]:
        poly(g,'clamp',[(u,s*.029,h) for u,h in positions],.0034,4)
        u,h=positions[-2]
        g.rod('steel',(x,.034*s,R),(u,s*.028,h),.003,1.,5)
    g.rod('gasket',(x,-.071,R),(x,.071,R),.007,.96,8)


def driving(g,rng,mat,moving=None):
    base=(-.094,0,.294)
    g.rod('clamp',(-.094,-.084,.294),(-.094,.084,.294),.022,1,12)
    g.ring('alloy',(-.094,-.063,.294),.087,.008,36,AXIS,6)
    g.ring('clamp',(-H,-.063,R),.041,.006,24,AXIS,6)
    for s in (-1,1):
        g.rod('gasket',(-H,-.063,R+s*.039),(-.094,-.063,.294+s*.089),.004,1.,5)
    a=rng.uniform(-.73,1.18)
    crank=g
    if moving is not None:
        moving['phase']=a
        crank=moving['crank']=Batch()
    for j in range(5):
        v=a+j*tau/5
        crank.rod('alloy',(-.094,-.063,.294),(-.094+.084*cos(v),-.063,.294+.084*sin(v)),.012,.53,6)
    for s in (-1,1):
        k=a+(0 if s==1 else pi)
        u,v=-.094+.163*cos(k),.294+.163*sin(k)
        crank.rod('alloy',(-.094,s*.081,.294),(u,s*.083,v),.017,.533,7)
        crank.rod('steel',(u,.078*s,v),(u,.192*s,v),.008,1.,5)
        pedal=g
        if moving is not None:pedal=moving['pedal_l' if s>0 else 'pedal_r']=Batch()
        pedal.box('rubber',u,.145*s,v,.063,.088,.021)
        for z in (-1,1):pedal.box('amber_reflector',u+.031*z,.146*s,v,.004,.064,.011)
        g.rod(mat,(-H,.05*s,R),(-.094,.019*s,.294),.0081,1.42,7)
    # Triangulated side stand is independent of wheel and pedal rotation.
    if moving is None:
        g.rod('clamp',(-.25,-.035,.307),(-.312,-.177,.011),.0075,.84,8)
        g.box('gasket',-.312,-.177,.011,.043,.025,.019)
    return base


def crate(g):
    x=.641
    for z,w,d in [(.713,.119,.14),(.767,.137,.159),(.921,.166,.182),(.942,.167,.183)]:
        loop=[(x+i*w,j*d,z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))]
        poly(g,'basket',loop,.0045 if z>.937 else .0026)
    for s in (-1,1):
        for i in range(11):
            t=-1.+i*.2
            g.rod('basket',(x+s*.119,.14*t,.711),(x+s*.167,.183*t,.942),.00215,1.,4)
            g.rod('basket',(x+.119*t,.14*s,.711),(x+.167*t,.183*s,.942),.00215,1.,4)
        g.rod('basket',(.524,.049*s,.716),(.427,.022*s,.78),.009,1.,6)
        g.rod('basket',(.64,.12*s,.713),(.539,.046*s,R+.026),.006,1.,6)
    g.box('basket',x,0,.713,.244,.282,.009)


def cycle(i,moving=None):
    mat='bicycle_'+STYLES[i]
    rng=Random(887710+i)
    g=Batch()
    wheel(g,-H,mat,True,rng,i,moving)
    wheel(g,H,mat,False,rng,i,moving)
    base=driving(g,rng,mat,moving)
    seat=(-.232,0,.737)
    low=(.446,0,.701)
    upper=(.395,0,.872)
    g.rod(mat,base,seat,.023,.88,12)
    g.rod(mat,low,upper,.026,.949,12)
    for s in [-1,1]:
        g.rod(mat,(-H,s*.044,R),seat,.009,.829,8)
        g.rod(mat,(H,s*.051,R),(.481,s*.043,.609),.013,.942,8)
        g.rod(mat,(.481,s*.043,.609),low,.013,1.17,8)
    step=i in (0,1,2,4,6)
    if step:
        poly(g,mat,[base,(.145,0,.329),(.221,0,.375),(.424,0,.774)],.034,10)
        poly(g,mat,[(-.144,0,.478),(.132,0,.421),(.226,0,.463),(.409,0,.79)],.016,8)
        g.box('clamp',.082,0,.267,.346,.102,.059)
    else:
        g.rod(mat,base,low,.028,.843,12)
        g.rod(mat,seat,(.41,0,.82),.018,.927,10)
    stem=(-.267,0,rng.uniform(.837,.942))
    if moving is not None:moving['saddle']=stem[2]+.082
    g.rod('alloy',seat,stem,.0137,1,10)
    g.ring('clamp',(-.232,0,.737),.023,.004,15)
    for s in [-1,1]:
        g.rod('steel',stem,(-.31,s*.047,stem[2]+.031),.007,1.,7)
    leather='saddle_tan' if i in (0,5,7) else 'saddle'
    g.ball(leather,-.288,0,stem[2]+.048,.102,.079,.037,18,8)
    g.ball(leather,-.194,0,stem[2]+.039,.081,.038,.027,14,8)
    # Chain lock and rack with stays. Small red reflector, not a lit lamp.
    if i!=7:
        for s in (-1,1):
            poly(g,'alloy',[(-H,s*.053,R),(-.691,s*.066,.738),(-.429,s*.066,.738),(-.231,s*.018,.708)],.006,6)
            g.rod('alloy',(-H,s*.053,R),(-.453,s*.065,.738),.005,1.,5)
        for j in range(6):g.rod('alloy',(-.697+.049*j,-.066,.735),(-.697+.049*j,.066,.735),.005,1.,6)
    g.box('tail',-.802,0,.592,.023,.072,.033)
    g.rod('clamp',(-.79,0,.596),(-.68,0,.735) if i!=7 else (-.727,0,.635),.006,.9,6)
    h=1.008+(.06 if step else -.029)+rng.uniform(-.03,.032)
    if moving is not None:moving['bar']=h
    g.rod('alloy',upper,(.366,0,h-.052),.015,1,9)
    for s in (-1,1):
        poly(g,'alloy',[(.366,0,h-.052),(.365,s*.093,h-.043),(.311,s*.18,h-.006),(.245,s*.278,h)],.011,9)
        g.rod('rubber',(.316,s*.176,h),(.239,s*.285,h),.017,1,9)
        g.rod('steel',(.326,s*.17,h),(.316,s*.271,h-.024),.0062,.66,6)
        poly(g,'gasket',[(.326,s*.17,h),(.367,s*.156,h-.029),(.449,s*.145,h-.05),(.495,s*.113,h-.164),
                          (.443,s*.043,h-.283),(.48,s*.038,.585)],.0027,5)
    g.ball('rim_bright',.34,.143,h+.018,.026,.024,.016,12)
    g.rod('steel',(.34,.141,h-.023),(.34,.143,h+.018),.008,1.,5)
    if i in (0,1,2,5,6):crate(g)
    else:
        g.rod('clamp',(.448,0,.77),(.53,0,.797),.031,.786,12)
        g.rod('porcelain',(.527,0,.796),(.539,0,.799),.026,1.,12)
    return g


def seat():
    g=Batch()
    for s in (-1,1):
        x=s*.644
        for j in (-1,1):
            poly(g,'seat_spar',[(x,j*.247,-.097),(x,j*.182,.33),(x,j*.189,.422)],.029,9)
            g.box('footplate',x,j*.236,.014,.119,.118,.027)
        poly(g,'seat_spar',[(x,-.239,.401),(x,.194,.392),(x,.278,.821)],.029,10)
        poly(g,'seat_spar',[(x,-.151,.409),(x,-.143,.604),(x,.24,.61)],.018,8)
    for j in range(8):
        y,z=(j*.092-.191,.443) if j<5 else (.217+.018*(j-5),.582+.098*(j-5))
        g.box(['wood_lath','wood_used','wood_sill'][j%3],0,y,z,1.724,.083 if j<5 else .049,.038 if j<5 else .086)
        for s in (-1,1):
            g.rod('clamp',(.644*s,y-.03,z),(.644*s,y-(0 if j<5 else .028),z+(.022 if j<5 else 0)),.005,1.,6)
    return g


def bin_unit():
    g=Batch()
    g.box('footplate',0,0,.063,.439,.427,.178)
    g.box('ash_bin',0,0,.423,.421,.398,.646)
    g.box('seal',0,0,.762,.46,.441,.047)
    g.box('gasket',0,0,.798,.378,.359,.027)
    for s in (-1,1):
        g.box('steel',s*.209,0,.871,.038,.437,.262)
        g.box('board',0,s*.2,.525,.227,.013,.16)
        g.ring('seal',(0,.21*s,.517),.051,.005,16,(0,1,0),5)
        for j in range(5):g.box('footplate',0,s*.201,.243+j*.028,.23,.008,.012)
    g.box('ash_bin',0,0,1.004,.478,.457,.057)
    g.box('footplate',0,0,1.038,.252,.242,.017)
    return g
