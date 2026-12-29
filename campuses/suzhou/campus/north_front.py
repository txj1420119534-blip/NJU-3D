"""The taller north porch and northeast return of Nanyong.

See survey/riverfit.py. Local +y points out of the hall, +x along the
new colonnade. The bays are counted from the outer corner towards the ridge.
"""
from facade import glazed

FIRST=57.88
WIDTH=1.978
RIM=24.382
HEADS=(13.523,18.073,22.752)
WINDOWS=(9.804,14.28,18.721)
EAVE=(28.045,4.663,9.955)
PITCH=4.476
BLADE=27.761


def elevation(m,red,trim,glass,east,west=False):
    """Turn each course once, with the header and glass cut independently."""
    width=((34.94 if east else 36.) if west else (54. if east else 38.87))
    x,y=(-13.25,-4.2) if west else (59.7,-22.)
    outside=-.403 if west else -.26
    def panel(p,mat,a,b,z,Z,d,D):
        if east:p.slab(mat,x+d,y-a,x+D,y-b,z,Z)
        else:p.slab(mat,x-a,y+d,x-b,y+D,z,Z)
    def clad(a,b,z,Z,seed):
        if b-a<.08:return
        n=max(1,round((Z-z)/.266))
        for t in range(n):
            h=z+(Z-z)*t/n
            panel(trim,'slate',a+.011,b-.012,h,h+.011,.327,.34)
            if (t+seed*3)%7 in (1,3):
                panel(trim,'lightbrick',a+.016,min(b-.013,a+1.054),
                      h+.011,h+(Z-z)/n-.009,.329,.338)
        panel(trim,'slate',a-.009,a+.012,z,Z,.331,.341)
    def screen(a,b,z,Z,vent):
        if vent:
            def xyz(u,d,h):
                return (x+d,y-u,h) if east else (x-u,y+d,h)
            t=z+(Z-z)*.675
            for u in (a+.066,b-.066):
                trim.beam('iron',xyz(u,-.146,t),xyz(u,.343,t-.795),.045)
            glass.poly('clear',[xyz(a+.049,-.146,t),xyz(b-.049,-.146,t),
                                xyz(b-.049,.343,t-.795),xyz(a+.049,.343,t-.795)])
            panel(trim,'steel',a+.03,b-.03,t-.825,t-.768,.309,.375)
        panel(glass,'clear',a,b,z,Z,-.238,-.19)
        for u in (a+.028,b-.029):
            panel(trim,'anodized',u-.028,u+.028,z,Z,-.245,-.116)
        for k in (.327,.675):
            h=z+(Z-z)*k
            panel(trim,'iron',a,b,h,h+.061,-.223,-.118)
    panel(m,'charcoal',outside,width,8.963,9.397,-.522,.402)
    panel(trim,'light',.062,width-.052,8.941,8.984,.196,.286)
    panel(m,'bluebrick',-.26,width,9.299,WINDOWS[0],-.31,.33)
    for j,(z,Z) in enumerate(zip(WINDOWS,HEADS)):
        shift=(2. if j==1 else 0.)
        count=(17 if east else 12)-int(j==1)
        corner_size=(2.686 if j==1 else .664)
        first=59.7-FIRST+shift
        if west:
            Z+=(.044,.064,.101)[j]
            first=1.532+shift
            count=11-int(j==1)
            if east:
                first=4.355-(1. if j==1 else 0.)
                count=10
                corner_size=first-1.022
                z=max(z,10.276)
        last=-.26
        h=Z-(.428,.597,.852)[j]
        for i in range(-1,count):
            corner=i==-1
            a=outside if corner else first+3.*i
            b=corner_size if corner else a+WIDTH
            if not corner:
                panel(m,'bluebrick',last,a,z,Z,-.304,.33)
                clad(last,a,z,Z,3*j+i)
            # Red L-shaped reveal. G08 shows a narrow corner pane at
            # top and bottom, a fully glazed, wider corner in between.
            panel(red,('rouge','vermilion','scarlet')[j],a,b,h,Z,-.267,.403)
            panel(trim,'redwood',a,b,h-.053,h,-.27,.311)
            if not corner:
                size=(.218,.268,.516)[j]
                panel(trim,'scarlet',a,a+size,z,h,-.32,.374)
            else:
                size=.457
                panel(trim,'steel',a+size-.065,a+size+.032,z,h,-.263,-.104)
            screen(a+size,b,z,h,(j in (1,2) and i in (2,10)) or (j==0 and i in (6,11)))
            panel(trim,'alum',a,b,z,z+.04,-.257,.394)
            last=b
        panel(m,'bluebrick',last,width,z,Z,-.314,.33)
        clad(last,width,z,Z,j+5)
        top=WINDOWS[j+1] if j<2 else RIM-.133
        panel(m,'bluebrick',-.26,width,Z,top,-.31,.33)
        for r in range(round(width)):
            a=r*width/round(width)
            b=(r+1)*width/round(width)
            clad(a,b,Z,top,r+5*j)
    panel(m,'steel',outside,width,RIM-.133,RIM,-.32,.424)
    panel(trim,'charcoal',-.27,width,RIM-.057,RIM+.016,.418,.464)
    panel(trim,'light',-.18,width-.267,RIM-.172,RIM-.139,.352,.404)
    if west:
        if east:
            panel(m,'bluebrick',outside,width,9.732,10.276,-.31,.33)
            # Close the 44 cm step back to the gallery parapet.
            panel(m,'bluebrick',width-.236,width,23.902,RIM,-.36,.411)
        else:
            glazed(glass,(x-.215,y-.173),(x-width,y-.173),5.25,9.005,
                   1.521,'clear','iron',cross=1)
        return
    # Recessed ribbon and dressed lintel above first-floor windows.
    if east:
        glazed(glass,(59.472,-76.),(59.472,-22.21),5.25,8.974,1.535,'clear','iron')
    else:
        glazed(glass,(59.474,-22.21),(20.838,-22.21),5.25,8.974,1.54,'clear','iron')
    extent=14.347 if east else width
    panel(m,'bluebrick',-.254,extent,4.774,6.654,-.304,.376)
    panel(trim,'lightbrick',-.265,extent,4.853,5.216,.361,.407)
    panel(m,'steel',-.297,extent,6.654,6.767,-.317,.438)
    for i in range(round(extent)):
        clad_a=i*extent/round(extent)
        for r in range(5):
            z=5.222+r*.283
            glass_mat=('lightbrick' if (i*13+r)%7 in (2,4) else 'bluebrick')
            panel(trim,glass_mat,clad_a+.012,(i+1)*extent/round(extent)-.005,
                  z,z+.271,.372,.398)
        panel(trim,'light',clad_a+.02,(i+1)*extent/round(extent)-.12,4.74,4.78,.23,.34)


def plinth(m,trim,glass):
    """Perforated bond at the corner, glazed reveal over an open 2.16 m door."""
    L,R=48.014,50.231
    for a,b in ((18.2,L),(R,59.735)):
        glazed(glass,(b,-22.02),(a,-22.02),.03,4.867,1.494,'clear','iron',cross=1)
        m.slab('limestone',a,-22.163,b,-21.669,.0,.464)
        trim.box('alum',(a+b)/2,-21.675,.494,b-a,.082,.069)
    # The alternating voids remain open even in the exported mesh.
    m.slab('coalbrick',R,-22.12,59.872,-21.71,4.402,4.815)
    for row in range(35):
        z=.525+row*.112
        stagger=row%2
        for j in range(24):
            u=R+.054+.398*j+.199*stagger
            x=min(u+(.378 if stagger else .218),59.877)
            if x-u<.025:continue
            place=.046 if (j*7+row)%5==3 else 0.
            mat=('coalbrick','bluebrick','slate','grey_tile')[(j*7+row//3)%4]
            trim.slab(mat,u,-21.951,x,-21.677+place,z,z+.108)
        if stagger:
            trim.slab('coalbrick',R,-21.929,R+.242,-21.675,z,z+.108)
    for x in (R,59.78):
        m.box('coalbrick',x,-21.795,2.616,.157,.377,4.391)
    for x in (L,R):
        trim.box('alum',x,-21.794,1.433,.098,.427,2.876)
        m.box('anodized',x,-21.66,1.434,.126,.118,2.86)
        # Narrow leaves held open against the entrance returns.
        sign=1 if x==L else -1
        for y in (-22.835,-21.969):
            trim.box('iron',x+sign*.081,y,1.384,.066,.066,2.778)
        glass.box('clear',x+sign*.081,-22.406,1.394,.034,.848,2.681)
        trim.box('steel',x+sign*.168,-22.677,1.127,.048,.04,.644)
    m.slab('anodized',L-.073,-22.137,R+.076,-21.629,2.827,2.981)
    glazed(glass,(R,-21.971),(L,-21.971),2.981,4.827,1.11,'bronze','iron',cross=0)
    m.slab('step',L-.329,-22.072,R+.334,-14.214,-.173,.007)
    m.slab('gravel',20.28,-21.733,L-.329,-20.736,-.152,.011)
    m.slab('gravel',R+.334,-21.733,59.975,-20.736,-.152,.011)
    m.slab('terrazzo',42.034,-33.04,59.664,-22.009,-.091,.013)
    for x in (44.204,48.816,53.413,57.781):
        m.box('ivory',x,-27.487,4.823,4.593,10.82,.113)
        trim.box('light',x,-27.461,4.748,.097,9.33,.054)
    # The room division and service counters behind the screen are provisional.
    for x in (44.711,55.63):
        m.box('grey_tile',x,-26.03,.429,3.741,.578,.844)
        m.box('oak',x,-26.03,.895,3.96,.778,.091)
        m.box('teak',x,-26.365,.44,3.67,.07,.772)
        for j in range(4):
            trim.box('white',x-1.412+j*.933,-25.72,.615,.773,.033,.279)
    for y in (-24.183,-27.788,-31.313):
        for x in (42.26,59.323):
            m.box('lightbrick',x,y,2.43,.566,.601,4.868)
            m.box('limestone',x,y,.193,.587,.624,.369)
    m.slab('walk',42.163,-48.95,59.62,-33.04,-.09,.009)


def porch(s,m,k,g):
    """Eleven brick blades, soffit strips, raised border and glazed return."""
    from random import Random
    rng=Random(4311)
    X,Y,Z=EAVE
    x=-17.856
    m.slab('walk',x,-.034,X,.085,-.217,-.002)
    m.slab('step',x,.012,X+.131,6.01,-.194,-.004)
    m.slab('walk',x,5.968,-13.,11.116,-.132,-.002)
    m.slab('roof',x,-.01,X,Y,9.381,9.821)
    m.slab('tar',x,.161,X-.116,Y-.148,9.812,9.859)
    m.slab('steel',x,.02,X,Y,9.803,Z)
    m.slab('pearl',x,Y-.081,X,Y+.019,9.482,9.87)
    m.slab('pearl',X-.087,-14.052,X+.023,Y,9.481,9.864)
    m.slab('roof',26.447,-14.05,X,.002,9.368,9.878)
    m.slab('tar',26.409,-14.096,X,.004,9.846,Z)
    # Fold around the Tianshu corner. Keep the two galleries open below.
    m.slab('tar',-22.165,.186,x+.041,15.053,9.49,9.94)
    m.slab('anodized',-22.011,.194,x+.016,15.041,9.329,9.548)
    m.slab('steel',x-.063,Y,x+.116,15.04,9.468,Z)
    for i in (1,2):
        y=3.817+i*4.49
        m.box('bluebrick',-17.652,y,4.719,1.478,.457,9.461)
        m.box('limestone',-17.652,y,.213,1.55,.518,.455)
        k.box('light',-17.618,y-2.193,9.307,.947,.078,.062)
    # The planted roof has a low stone parapet edging its north return.
    m.slab('tile',-16.234,.024,25.293,.275,9.84,10.829)
    m.slab('alum',-16.248,-.012,25.324,.318,10.819,10.927)
    m.slab('tile',25.194,-14.081,25.315,.28,9.787,10.839)
    m.slab('alum',25.151,-14.112,25.342,.313,10.811,10.918)
    for i in range(11):
        a=BLADE-PITCH*i
        m.slab('bluebrick',a-.454,Y-1.644,a,Y-.126,.274,9.359)
        m.slab('limestone',a-.479,Y-1.663,a+.024,Y-.103,-.039,.428)
        k.slab('steel',a-.466,Y-1.652,a+.01,Y-.118,.414,.476)
        k.slab('light',a-.395,Y-.128,a-.065,Y-.083,.458,.492)
        k.box('scarlet',a-.321,Y-.099,8.911,.087,.056,.887)
        k.box('vermilion',a-.117,Y-.097,8.911,.064,.051,.886)
        for j in range(72):
            h=.494+j*.122
            mat=rng.choice(('coalbrick','slate','grey_tile','bluebrick','lightbrick'))
            k.slab(mat,a-.45,Y-.134,a-.006,Y-.117,h,h+.111)
            u=Y-1.635+.17*(j%2)
            for n in range(4):
                r=u+.387*n
                mat=rng.choice(('coalbrick','slate','grey_tile','bluebrick','lightbrick'))
                k.slab(mat,a-.076,r,a+.011,min(r+.381,Y-.137),h,h+.114)
        if not i:continue
        for r in (1.178,3.31):
            k.box('light',a+r,2.28,9.319,.062,3.681,.071)
        for j in range(13):
            k.box('charcoal',a+.183+j*.342,2.318,9.343,.332,4.616,.068)
    k.box('light',4.944,Y-.117,9.385,45.202,.072,.079)
    k.box('light',27.854,-5.56,9.354,.043,17.172,.044)
    # G15 shows the east window plane behind tall, closely spaced mullions.
    m.slab('steel',26.119,-14.109,26.651,.014,8.759,9.452)
    m.slab('limestone',26.11,-14.079,26.54,-.052,-.053,.273)
    m.slab('bronze',26.17,-14.081,26.354,.012,4.782,5.409)
    for i in range(12):
        y=-.107-1.263*i
        k.slab('anodized',26.293,y-.044,26.573,y+.044,.064,9.351)
        k.box('brass',26.578,y,4.712,.017,.033,9.235)
        k.box('light',26.608,y,.278,.067,.128,.144)
    glazed(g,(26.269,-14.01),(26.269,-.066),.212,4.887,1.261,'clear','iron',cross=0)
    glazed(g,(26.314,-14.01),(26.314,-.066),5.359,8.769,1.262,'clear','iron',cross=0)
    m.slab('stone',26.29,-14.17,28.072,.04,-.161,.012)
    # Former continuous panes below room 13 concealed a ground-level passage.
    for l,r in ((18.065,20.486),(23.47,26.24)):
        glazed(g,(r,-.107),(l,-.107),.021,4.917,1.308,'clear','iron',cross=1)
    glazed(g,(23.47,-.112),(20.486,-.112),3.144,4.91,1.41,'clear','iron',cross=0)
    for a in (20.438,23.518):
        m.box('anodized',a,-.113,1.551,.134,.321,3.174)
        k.box('light',a,-.104,3.117,.033,.317,.041)
    m.box('anodized',21.976,-.107,3.156,3.22,.329,.131)
    for y in (-4.11,-8.49,-12.87):
        k.box('light',22.094,y,4.827,6.711,.085,.053)
        m.box('oak',22.094,y-.176,4.889,6.762,.14,.081)
    m.slab('stone',17.994,-16.1,28.023,-14.027,-.18,.008)
    s.meta['north_colonnade']=dict(piers=11,pitch=PITCH,door=[20.486,23.47],
                                   north_tip=EAVE,openings=[13,12,13])


def vestibule(s):
    """A29 inset at the main threshold and a partition below classroom 13."""
    m=s.east('court_entry','南雍楼 | 双道门风斗和概念教室下候座')
    k=s.east('court_entry_trim','南雍楼 | 进门地垫、把手和格栅',level=1)
    for side in (-1,1):
        x=side*3.361
        glazed(m,(x,-.124),(x,-3.274),.012,3.497,1.541,'clear','steel',cross=0)
        for y in (-.121,-3.275):
            glazed(m,(side*1.679,y),(x,y),.031,3.249,1.076,'clear','iron',cross=0)
            m.box('alum',side*1.658,y,1.604,.081,.147,3.186)
            m.box('steel',side*2.498,y,3.379,1.81,.164,.247)
            m.box('iron',side*2.482,y-.094,1.117,.044,.024,.715)
            k.box('pearl',side*2.497,y,1.372,1.552,.063,.057)
        for u in (1.218,2.127):
            k.box('light',side*u,-1.533,3.253,.058,2.187,.042)
    for y in (-.118,-3.274):
        m.box('anodized',0.,y,3.359,3.36,.174,.267)
        m.box('opal',0.,y-.061,3.24,.667,.075,.05)
    m.slab('pearl',-3.41,-3.384,3.41,-.071,3.274,3.497)
    m.slab('grey_tile',-2.728,-3.423,2.728,-.123,-.076,.015)
    for i in range(35):
        k.box('slate',0.,-.179-i*.093,.018,5.314,.039,.009)
    m.slab('terrazzo',18.134,-14.092,26.226,-.044,-.091,.011)
    # A short line on the drawing constrains the return. Its function,
    # the open leaves and the loose furniture are interpretations.
    m.slab('oak',23.048,-13.13,23.266,-6.754,.011,3.164)
    m.slab('stone',23.034,-13.19,23.291,-6.737,.011,.241)
    m.slab('steel',23.036,-13.19,23.291,-6.737,3.154,3.229)
    for y in (-12.989,-6.896):
        m.box('ivory',23.187,y,2.398,.416,.39,4.791)
        m.box('steel',23.178,y,.148,.454,.421,.287)
    for i in range(36):
        y=-12.708+i*.157
        k.box('cedar',23.034,y,1.708,.058,.058,2.906)
        k.box('paper',23.283,y,2.123,.043,.067,.813)
    for y in (-11.393,-8.365):
        m.box('iron',23.523,y,.203,.388,2.43,.391)
        m.box('teak',23.547,y,.442,.548,2.715,.117)
        m.box('amber',23.422,y,.814,.165,2.716,.673)
        for i in range(8):
            k.box('oak',23.548,y-1.173+i*.334,.505,.531,.318,.029)
    for x in (18.871,25.64):
        for y in (-.616,-13.553):
            k.cylinder('steel',x,y,.012,.151,.377,18)
    for x in (18.74,25.684):
        k.box('brass',x,-7.06,.012,.027,13.442,.008)
    for side in (-1,1):
        x=21.978+side*1.717
        m.box('steel',x,-.116,1.669,.078,.16,3.33)
        k.box('iron',x,-.258,1.227,.041,.042,.736)
        for y in (-.17,-.064):
            k.box('pearl',x+side*.539,y,1.297,.971,.025,.061)


def build(s):
    m=s.east('court_shell','南雍楼 | 北山墙转角、双层门廊与门洞')
    red=s.east('court_headers','南雍楼 | 北山墙、东侧三层错位上楣')
    k=s.east('court_dress','南雍楼 | 透砖墙、柱脚洗墙灯与分格',level=1)
    g=s.east('court_corner','南雍楼 | 落地玻璃、转角窗及开启扇')
    other=s.east('court_west','南雍楼 | 北面西翼及山脊转角窗上楣')
    for east in (False,True):
        elevation(m,red,k,g,east)
        elevation(m,other,k,g,east,west=True)
    plinth(m,k,g)
    porch(s,m,k,g)
    vestibule(s)
