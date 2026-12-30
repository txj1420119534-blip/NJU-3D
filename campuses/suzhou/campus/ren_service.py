"""Public thresholds of numbers 07, 42, 43. Dimensions inferred, no private rooms."""
from math import pi,radians
from geometry import rect,rotate
from ren_frame import site
from ren import part,YONG
from facade import glazed


def cameras(s):
    def xyz(x,y,z):return *site(x,y),z
    for key,name,a,b,f in [
            ('RenStripMap','诒徵路与仁园 · 步行联系',(-82.57,9.64,108.81),(-56.21,84.4,0.),27.14),
            ('RenClinicFront','勇园丙 · 门诊外廊',(-20.21,117.59,1.663),(-20.21,127.73,2.19),22.4),
            ('RenClinicDesk','勇园丙 · 服务台前',(-20.31,125.4,1.71),(-20.04,129.51,1.623),19.2),
            ('RenClinicOut','勇园丙 · 门内回望',(-20.64,129.71,1.717),(-19.71,124.91,1.659),18.706),
            ('RenPostFront','勇园甲 · 服务点入口',(-108.18,84.56,1.67),(-114.83,91.79,2.281),21.3),
            ('RenPostDesk','勇园甲 · 取件台',(-112.99,89.54,1.71),(-115.09,92.71,1.35),18.28),
            ('RenPostBoxes','勇园甲 · 自取柜一侧',(-113.58,88.99,1.704),(-109.31,94.67,1.3),19.31),
            ('RenStripSouth','仁园南 · 南端商廊',(-9.69,16.18,1.637),(-17.64,16.33,1.91),20.4),
            ('RenStripCounter','仁园南 · 柜前',(-15.41,16.07,1.689),(-18.14,16.52,1.564),18.54),
            ('RenStripNorth','仁园北 · 北端商廊',(-32.12,64.31,1.633),(-42.18,66.72,2.04),22.1),
            ('RenStripEast','仁园北 · 庭园面',(-18.59,61.47,1.699),(-28.14,70.17,2.318),23.17),
            ('RenStripPath','仁园 · 连通两排',(-12.1,14.11,1.64),(-14.81,36.38,2.942),21.56),
            ('RenYongB','勇园乙 · 诒徵路',(-64.82,109.28,1.65),(-82.49,117.02,3.536),21.7),
            ('RenYongPath','勇园 · 沿诒徵路',(-96.85,92.184,1.646),(-65.19,111.81,7.735),22.46)]:
        s.camera(key,name,xyz(*a),xyz(*b),f)

# Offset from the long axis of Yong A and C. The ground floor of B and
# all private floors are kept closed. Cabinet layouts are illustrative.
COUNTERS={0:(8.72,43,'快递网点'),2:(9.41,7,'校区门诊部')}
LEFT,RIGHT=-6.91,6.91
FRONT=-.191
BACK=5.764


def setback(p,w,d,idx):
    """Split the solid plinth at a separate, shallow public room."""
    offset,_,_=COUNTERS[idx]
    a,b=offset+LEFT,offset+RIGHT
    y=-d*.5-.272
    x=w*.5-2.
    for u,v in ((-x,a),(b,x)):
        p.slab('jade',u,-d*.5+2.47,v,d*.5-2.01,.046,4.208)
    p.slab('jade',a,y+BACK,b,d*.5-2.01,.046,4.208)
    for u,v in ((-x,a),(b,x)):
        p.slab('inside',u+.53,-d*.5+3.34,v-.43,d*.5-2.74,.083,4.166)
    p.slab('inside',a-.45,y+BACK+.084,b+.55,d*.5-2.74,.084,4.136)
    for u,v in ((-x-.36,a),(b,x+.36)):
        glazed(p,(u,y+2.542),(v,y+2.542),.038,4.294,1.54,'jade','anodized')


def veneer(m,x,y,z,w,d,h,step=.123):
    m.box('walnut',x,y,z,w,d,h)
    n=max(1,round(w/step))
    for j in range(n):
        m.box('oak',x+((j+.5)/n-.5)*w,y-d*.5,z,w/n*.803,.034,h-.025)


def console(m,x,y,z):
    """A small display and mount on the counter."""
    m.box('iron',x,y,z+.014,.29,.198,.028)
    m.box('iron',x,y,z+.16,.059,.051,.301)
    m.box('iron',x,y-.04,z+.34,.489,.068,.326)
    m.box('display',x,y-.076,z+.347,.454,.009,.277)
    for k in range(3):
        w=(.216,.363,.273)[k]
        m.box('screen_light',x-.183+w*.5,y-.084,z+.411-k*.042,w,.005,.014)


def frame(m):
    """Two fixed side panes, with the sliding leaves parked behind them."""
    for side in (-1,1):
        glazed(m,(side*1.123,FRONT),(side*7.21,FRONT),.079,3.765,
               1.35,'clear','iron',cross=0,sill=True)
        m.box('clear',side*1.682,FRONT+.095,1.36,1.118,.036,2.561)
        for q in (1.116,2.243):
            m.box('steel',side*q,FRONT+.092,1.356,.044,.061,2.58)
        m.box('alum',side*1.235,FRONT-.011,1.254,.044,.062,.673)
        m.box('alum',side*1.684,FRONT+.091,2.616,1.173,.069,.074)
        m.box('cloud',side*4.218,FRONT-.033,1.097,6.026,.015,.057)
        m.box('steel',side*4.193,FRONT-.044,2.683,6.168,.099,.067)
        m.box('iron',side*7.12,FRONT,1.948,.185,.289,3.742)
    m.box('iron',0.,FRONT,2.788,2.36,.266,.257)
    m.box('light',0.,FRONT-.061,2.652,1.849,.054,.019)
    glazed(m,(-1.109,FRONT),(1.109,FRONT),2.914,3.761,1.35,'jade','iron',cross=0)
    # Side closures meet the returning plinth. The two original structural
    # columns by the opening remain part of the tower and are not duplicated.
    for side in (-1,1):
        m.box('limestone',side*6.925,2.792,1.94,.265,6.,3.838)
    m.box('cloud',0.,5.688,1.965,13.82,.184,3.852)
    m.slab('terrazzo',-6.916,.996,6.916,5.794,-.058,.084)
    # Fill the slender break between the projecting hood and tower soffit.
    m.slab('alabaster',-7.236,.683,7.236,5.828,3.738,4.131)
    for j in range(6):
        x=(j-2.5)*2.243
        m.box('slate',x,2.798,3.706,.186,5.738,.087)
        m.box('opal',x,2.798,3.657,.108,5.616,.032)
        m.box('light',x,-1.71,3.688,.099,1.822,.041)
    m.box('carpet',0.,.842,.084,2.033,1.597,.014)
    for j in range(12):
        m.box('service_ink',0.,.143+.124*j,.091,1.986,.018,.004)


def parcel(m,x,y,z,w,d,h,j):
    m.box(('sand','oak','haze_wood','limestone')[j%4],x,y,z+h/2,w,d,h)
    m.box('paper',x+.041,y-d*.5,z+h*.524,w*.31,.013,h*.39)
    m.box('teak',x-w*.239,y-.002,z+h/2,.046,d+.006,h+.004)


def lobby(m,tag):
    frame(m)
    clinic=tag==7
    finish='jade' if clinic else 'amber'
    lower='post_dark' if clinic else 'teak'
    # Lower left return in front of the desk. The centre aisle stops
    # on the visitor side. No medical or storage rooms are modelled.
    veneer(m,.47,3.742,.597,3.89,.76,.912)
    m.box('steel',.47,3.747,.134,3.791,.7,.114)
    m.box('cloud',.47,3.69,1.079,4.0,.917,.081)
    m.box('light',.47,3.34,.983,3.787,.034,.029)
    m.box(lower,-2.136,3.746,.444,1.304,.741,.721)
    m.box('cloud',-2.134,3.736,.843,1.399,.862,.084)
    console(m,.74,3.702,1.122)
    console(m,-.896,3.702,1.122)
    if clinic:
        m.box('service_tint',-.072,5.548,1.85,5.89,.119,3.62)
        for x in (-2.97,2.97):
            veneer(m,x,5.44,1.86,.767,.324,3.536)
        # A geometric wall disc with an i for information. This is not
        # a real hospital insignia or publicity artwork.
        m.tube('post_dark',(0.,5.444,2.435),(0.,5.32,2.435),.586,n=48)
        m.box('cloud',0.,5.27,2.307,.123,.111,.438)
        m.tube('cloud',(0.,5.325,2.697),(0.,5.228,2.697),.083,n=16)
        for side in (-1.,1.):
            x=side*4.951
            for i in range(4):
                u=x+(i-1.5)*.728
                m.box('service_metal',u,4.932,.296,.154,.354,.433)
                m.box('jade' if i%3 else 'sage',u,4.891,.543,.667,.577,.14)
                m.box('post_dark',u,5.158,.836,.667,.117,.659)
                m.box('iron',u,4.925,.224,.386,.528,.057)
            for u in (x-1.482,x,x+1.482):
                m.box('alum',u,4.965,.57,.041,.416,.434)
                m.box('post_dark',u,4.891,.786,.08,.509,.05)
            for i in range(3):
                u=x+(i-1)*.731
                m.box('alum',u,5.55,2.24,.691,.073,1.151)
                m.box(('notice','parchment','sage')[i],u,5.506,2.24,.632,.019,1.094)
    else:
        # Indoor shelves and parcel sizes indicate possible use only.
        for j in range(10):
            x=(j-4.5)*1.264
            for r in range(5):
                z=.24+.508*r
                m.box('iron',x,5.225,z,1.229,.721,.063)
                for k in range(2):
                    i=j*2+k+4*r
                    if (i+r)%5!=2:
                        parcel(m,x+.272*(2*k-1),5.117,z+.033,.431+.053*(i%2),
                               .43,.214+.055*((i+j)%4),i)
            for u in (x-.587,x+.587):
                m.box('alum',u,4.943,1.427,.048,.054,2.694)
        parcel(m,1.865,3.62,1.12,.522,.411,.349,2)
        # Front-access lockers with shadow gaps, display and inset pulls.
        m.box('slate',3.98,-.451,1.266,4.264,.521,2.361)
        for i in range(6):
            for j in range(5):
                x=2.253+.692*i
                z=.363+.454*j
                if i==2 and j in (2,3):continue
                m.box('amber' if (i+2*j)%5==1 else 'shell',x,-.745,z,.677,.101,.434)
                m.box('steel',x+.238,-.807,z+.061,.067,.051,.057)
        m.box('gunmetal',3.637,-.752,1.497,.675,.108,.888)
        m.box('display',3.637,-.813,1.556,.501,.018,.512)
        for j in range(3):
            m.box('screen_light',3.583,-.826,1.691-.113*j,.268,.012,.033)
    for side in (-1,1):
        m.box(finish,side*4.937,FRONT-.034,1.246,3.725,.019,.041)

# An open bay in each gallery. Each side retains a fixed panel beside
# the door. The lookup also defines the positions used by the walk tests.
SHOPS=[('south',-19.89,9.4,36.49,1),('north',-45.68,51.39,77.61,3)]


def shop_at(row):
    name,x,a,b,j=row
    return x+3.5,a+.17+(j+.5)*(b-a-.34)/6.


def shelves(m,x,j):
    """Freestanding shelving. No branded packaging or signs."""
    palette=('teak','bluecoat','parchment','sage','renochre','merlot')
    for y in (1.289,3.114,4.94):
        m.box('iron',x,y,1.146,.059,1.793,2.038)
        for k in range(5):
            z=.263+.374*k
            m.box('limestone',x-.184*j,y,z,.441,1.791,.041)
            for r in range(7):
                h=.137+.052*((int(y)+k+3*r)%4)
                tone=palette[(int(y*3)+2*k+r)%len(palette)]
                u=x-.194*j
                v=y+(r-3)*.235
                m.box(tone,u,v,z+.024+h/2,.232,.202,h)
                m.box('paper',u-.125*j,v,z+.012+h*.708,.017,.067,.055)


def shop(s,p,row):
    name,x,a,b,j=row
    east,y0=shop_at(row)
    half=(b-a-.34)/12
    place='南' if name=='south' else '北'
    m=part(s,'ren_goods_'+name,'仁园 | '+place+'段商廊入口',east,y0,pi/2,(23,42))
    is_south=name=='south'
    tone='bluecoat' if is_south else 'claret'
    # Slot in the ground-level gallery and the actual change of grade
    # between the shop plinth and the paving of the courtyard.
    for start,end in ((a,y0-1.039),(y0+1.039,b)):
        glazed(p,(east,start),(east,end),.059,4.3,1.37,'clear','iron',cross=2)
    m.inclined('step',rect(0.,-3.464,2.677,1.837),(.009,.009,.064,.064),.142)
    glazed(m,(-1.039,0.),(1.039,0.),2.762,4.271,1.113,'vision','iron',cross=0)
    m.box('iron',0.,0.,2.664,2.173,.151,.193)
    m.box('light',0.,-.068,2.556,1.827,.073,.039)
    # A simple unbranded shopping-bag symbol on the existing colour band.
    for q,r in [((-.132,3.303),(.132,3.303)),((-.117,3.487),(.117,3.487))]:
        m.beam('cloud',(q[0],-.502,q[1]),(r[0],-.502,r[1]),.026,.026)
    for k in (-1,1):
        m.beam('cloud',(.132*k,-.502,3.303),(.117*k,-.502,3.487),.026,.024)
        m.beam('cloud',(.065*k,-.502,3.487),(.042*k,-.502,3.552),.023,.024)
    m.box('cloud',0.,-.502,3.552,.099,.026,.024)
    for k in range(3):
        for sign in (-1,1):
            m.box('cloud',.519*sign,-.502,3.401+(k-1)*.067,
                  .317+.103*(k==1),.029,.019)
    for side in (-1,1):
        m.box('clear',1.554*side,.091,1.302,1.016,.041,2.492)
        m.box('steel',1.043*side,.089,1.302,.083,.067,2.5)
        m.box('iron',1.543*side,.097,.097,1.059,.085,.08)
        m.box('alum',1.16*side,.037,1.142,.041,.119,.63)
        m.box(tone,1.556*side,.064,.978,1.039,.044,.09)
        m.box('cloud',side*half,3.223,2.018,.152,6.52,3.987)
        m.box('steel',side*1.452,3.36,3.813,.242,6.12,.095)
        m.box('light',side*1.452,3.36,3.759,.146,6.034,.021)
        m.box('light',side*.736,3.017,3.798,.072,5.496,.031)
        shelves(m,side*(half-.127),side)
    m.box('carpet',0.,.578,.067,1.856,1.09,.021)
    m.box('alabaster',0.,3.019,3.942,2*half,6.894,.189)
    # Counter, low return and card display. Leave a turning area before it.
    veneer(m,-.373,3.466,.544,1.851,.742,.958)
    m.box('cloud',-.374,3.448,1.044,1.983,.901,.052)
    m.box(tone,.947,3.47,.412,.812,.732,.714)
    m.box('cloud',.953,3.443,.81,.883,.824,.085)
    m.box('light',-.377,3.067,.973,1.875,.031,.023)
    console(m,-.416,3.378,1.074)
    for i in range(3):
        m.box('oak',.179,3.34,1.112+.079*i,.347,.286,.066)
    # Back board and three shallow frames.
    veneer(m,0.,6.071,1.992,half*1.977,.372,3.862)
    for k in range(-1,2):
        m.box('iron',1.017*k,5.734,2.147,.933,.087,1.354)
        m.box(('parchment',tone,'sage')[k+1],1.017*k,5.681,2.147,.863,.029,1.283)
    for k in range(5):
        m.box('screen_light',0.,5.659,2.434-k*.153,.569 if k<3 else .296,.031,.039)
    # Opaque interior partitions behind the closed window displays. The
    # upper facade is unchanged.
    for left,right in ((a,y0-half),(y0+half,b)):
        p.slab('alabaster',east-8.02,left,east-1.781,right,.078,4.253)
    for k in range(6):
        if k==j:continue
        v=a+.17+(k+.5)*(b-a-.34)/6.
        p.box('stone',east-1.052,v,.434,1.19,3.387,.746)
        for h in range(3):
            p.box('oak',east-.986,v,.862+h*.604,.933,3.32,.071)
            for l in range(5):
                p.box(('parchment','ink',tone,'renochre','limestone')[(h+l+k)%5],
                      east-.984,v-.987+l*.493,1.032+h*.604,.345,.336,.251)
        p.box('light',east-.781,v,2.904,.117,3.231,.046)

def frontage(s,p,park):
    """Infill the gaps between the transverse paths in the M2 paved belt.

    Keep two ornamental borders on the side with the pavilions and keep
    the road ribbon a few mm higher to suppress coincident fragments.
    """
    import shapely as sh
    from contour import extrude
    chain=[(-121.86,72.36),(-103.027,89.314),(-96.13,95.74),(-82.5,102.99),
           (-73.7,107.19),(-48.82,115.77),(-38.04,117.31),(-14.2,117.47),
           (-13.9,125.6),(-44.71,126.07),(-55.88,122.19),(-81.47,110.04),
           (-96.09,102.46),(-101.25,93.75),(-111.57,87.62),(-121.06,79.44),(-127.81,72.36)]
    gardens=[(-21.24,112.04,8.747,3.226,0.),(-33.42,112.11,12.36,3.47,0.),
             (-57.07,105.43,12.893,3.504,18.046),(-73.7,98.05,9.55,3.712,26.83),
             (-83.144,91.104,7.41,3.922,34.67),(-100.4,82.68,6.71,3.186,42.15),
             (-35.76,120.584,6.128,2.497,0.)]
    island=sh.Polygon(chain)
    assert island.is_valid
    for x,y,w,d,deg in gardens:
        island=island.difference(sh.Polygon(rect(x,y,w,d,radians(deg))))
    stone=island.buffer(.241,quad_segs=5).buffer(-.24,quad_segs=5)
    extrude(p,'step',sh.set_precision(stone,.001),-.169,.009,edge='stone')
    # Explicit placements do not advance the independent coarse sampler.
    s.meta['ren_street']={'border':chain,'beds':gardens}
    for k,(x,y,w,d,deg) in enumerate(gardens):
        t=radians(deg)
        p.box('limestone',x,y,.094,w,d,.278,t)
        p.box('lawn',x,y,.211,w-.351,d-.384,.171,t)
        def xy(u,v):
            a,b=rotate(u,v,t)
            return x+a,y+b
        n=2 if w>8.9 else 1
        for i in range(n):
            u=(i+.5-n/2)*w*.477
            park.local(p,'tree',*xy(u,0.),.291,.872*k+.315*i,
                       k=.764+.078*(k%3),mode='sapling',conf=(k+2*i)%5)
        for j in range(int(w)):
            u=j+.53-w*.5
            v=(1-2*(j%2))*d*.201
            park.local(p,'shrub',*xy(u,v),.28,k+.137*j,k=.597,mode='spec',conf=(j+k)%5)
        for side in (-1,1):
            u=side*(w*.5-.718)
            if side==1:
                park.local(p,'light',*xy(u,.245*d),.29,t+pi)
            else:
                a,b=xy(u,-.129*d)
                p.box('limestone',a,b,.311,.951,d*.53,.177,t)
    for x,y,t in [(-89.86,101.476,.612),(-45.,118.39,.986),
                  (-32.23,124.035,.51),(-105.79,86.546,-.47)]:
        park.local(p,'human',x,y,.023,t,conf=int(abs(x))%8)
