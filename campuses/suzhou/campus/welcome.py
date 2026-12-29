"""A29 east riverfront ground floor. The three room numbers are from E1.

Control points are estimates. Circulation strip, furniture, exhibition content,
facade folds and decorative courses are editable, conjectural geometry.
"""
from math import cos,sin,pi
from facade import glazed
from link_frame import point
from lab_equipment import place

FOYER=112.553
START=130.238
DIV=134.897
END=139.194
FOLD=136.543
PIER=58.187
WEST=49.208
DOORS=(131.582,136.179,140.592)
SILL=(FOLD,END,142.156,145.148,148.)
WIDTH=(59.249,59.283,59.253,58.641)


def curtain(m):
    # Recess the entrance under the slab and return to the four pleated
    # panes shown east of the ground-floor rooms in the 1F drawing.
    def window(p,q,div=1.448,vertical=2):
        glazed(m,p,q,.004,4.897,div,'clear','iron',mull=.063,cross=vertical)
    window((59.7,-FOYER),(59.7,-94.))
    m.slab('coalbrick',PIER-.081,-FOYER-.128,59.746,-FOYER+.132,.0,4.921)
    for a,b in ((112.55,119.652),(122.938,FOLD)):
        window((PIER,-b),(PIER,-a))
    m.slab('iron',PIER-.082,-123.073,PIER+.094,-119.536,2.962,3.125)
    glazed(m,(PIER,-122.981),(PIER,-119.612),3.124,4.897,1.118,'clear','iron',cross=0)
    for d in (119.665,122.933):
        m.box('steel',PIER,-d,1.494,.179,.148,2.988)
    m.slab('anodized',PIER-.156,-122.969,PIER+.157,-119.642,.009,.019)
    # Sliding leaves shown open. Exterior shading fins remain outside the glazing.
    for d in (118.881,123.736):
        glazed(m,(PIER+.154,-d-.808),(PIER+.154,-d+.808),.024,2.947,1.708,'clear','iron')
        m.box('alum',PIER+.225,-d+(.718 if d>121 else -.718),1.442,.056,.036,.671)
    for i,(a,b,X) in enumerate(zip(SILL,SILL[1:],WIDTH)):
        p,q=(X,-b),(PIER,-a)
        window(p,q,1.691,1)
        m.wall('pearl',p,q,.417,.478,.167)
        m.wall('steel',p,q,3.655,3.842,.177)
        if i!=3:
            m.slab('coalbrick',PIER-.048,-b-.106,X+.076,-b+.106,.006,4.945)
            m.slab('scarlet',X+.054,-b-.12,X+.102,-b+.128,.006,4.945)
            for j in range(18):
                m.slab('grey_tile',X+.01,-b-.114,X+.078,-b+.109,.08+.253*j,.094+.253*j)
        else:
            window((X,-148.),(59.698,-148.))
    # Visible edges of the canopy. Keep the upper window line at x=59.7.
    m.slab('coalbrick',59.684,-136.579,60.982,-112.684,4.786,5.249)
    m.slab('steel',60.981,-136.599,61.086,-112.661,4.72,5.274)
    m.slab('stone',61.005,-136.597,61.104,-112.658,5.241,5.311)
    m.slab('opal',60.764,-136.406,60.878,-112.784,4.752,4.809)
    for i in range(18):
        d=113.147+1.342*i
        m.box('alum',59.472,-d,4.63,2.566,.077,.293)
        m.box('charcoal',59.323,-d,4.471,2.193,.138,.081)
        if i%2==0:m.box('light',59.541,-d,4.423,1.286,.081,.029)
    for d in (112.891,117.619,125.227,130.254,136.278):
        m.box('grey_tile',60.246,-d,2.456,.305,.419,4.717)
        m.box('steel',60.246,-d,.179,.364,.461,.327)
    for d in (117.711,124.908):
        for i in range(-2,3):
            m.box('steel',58.553,-d+.388*i,2.263,.524,.057,4.386,.376)
            m.box('brass',58.789,-d+.388*i+.091,2.264,.027,.061,4.374,.376)


def partition(m,k,d,D,door,z,h):
    for a,b in ((d,door-.839),(door+.839,D)):
        if b-a<.069:continue
        m.box('ivory',WEST,-(a+b)/2,z+.419,.151,b-a,.838)
        m.box('grey_tile',WEST,-(a+b)/2,z+.057,.174,b-a,.114)
        if b-a>1.339:
            glazed(m,(WEST,-b),(WEST,-a),z+.822,z+2.594,1.394,'clear','iron',mull=.048,cross=0)
            k.box('teak',WEST,-(a+b)/2,z+.827,.181,b-a,.062)
        else:m.slab('ivory',WEST-.076,-b,WEST+.076,-a,z+.816,z+2.598)
    m.slab('ivory',WEST-.094,-D,WEST+.094,-d,z+2.582,h)
    for a in (door-.814,door+.814):
        m.box('iron',WEST,-a,z+1.27,.203,.072,2.54)
    k.box('cedar',WEST,-door,z+2.55,.219,1.775,.12)
    k.box('alum',WEST,-door,z+.01,.244,1.657,.018)
    k.box('denim',WEST-.133,-door,z+2.855,.081,.803,.249)
    k.box('paper',WEST-.18,-door,z+2.861,.027,.399,.041)
    k.box('ochre',WEST-.181,-door+.296,z+2.849,.032,.11,.152)
    for i in (0,1):
        x=WEST+.118+.054*i
        m.box('oak',x,-door-1.258,z+1.252,.048,.842,2.489)
        k.box('teak',x+.019,-door-1.258,z+.576,.044,.799,1.038)
    k.box('steel',WEST+.247,-door-.999,z+1.319,.039,.046,.588)


def envelope(s):
    m=s.east('welcome_rooms','南翼 | 接待、休息室和场边研讨室')
    k=s.east('welcome_light','南翼 | 木饰面、玄关与接待照明',level=1)
    # Vertical edges, fixed wall facing the shared approach and a short bench.
    for d in (START,DIV,END,FOYER):
        m.box('ivory',(WEST+PIER)/2,-d,2.462,PIER-WEST+.066,.158,4.923)
        k.box('slate',(WEST+PIER)/2,-d,.074,PIER-WEST+.082,.196,.148)
    m.slab('ivory',WEST-.107,-FOYER,WEST+.107,-103.773,.0,4.922)
    m.slab('ivory',WEST,-103.862,59.62,-103.679,.0,4.924)
    for d,D,g in zip((START,DIV,END),(DIV,END,147.971),DOORS):
        partition(m,k,d,D,g,0.,4.953)
    for a,b in ((FOYER,START),(START,DIV),(DIV,END),(END,147.719)):
        d=(a+b)*.5
        y=-d
        m.box('cloud',53.65,y,3.922,8.959,b-a,.146)
        m.box('terrazzo',53.669,y,.002,8.836,b-a,.019)
        for j in range(7):
            x=49.754+1.262*j
            k.box('joint',x,y,3.84,.017,b-a-.051,.017)
        for j in range(4):
            x=50.38+j*2.189
            k.box('charcoal',x,y,3.761,.179,b-a-.652,.144)
            k.box('opal',x,y,3.677,.121,b-a-.743,.027)
        for t in (a+.331,b-.331):
            for x in (51.306,55.854):
                k.box('charcoal',x,-t,3.814,1.248,.278,.062)
                for offset in (-.097,-.035,.035,.097):
                    k.box('pearl',x,-t+offset,3.781,1.188,.034,.014)
    m.slab('white',41.982,-147.72,WEST,-94.424,3.981,4.134)
    for i in range(18):
        d=96.148+i*2.93
        k.box('iron',45.579,-d,3.952,5.414,.121,.07)
        k.box('light',45.579,-d,3.909,5.323,.087,.022)
    for d in (START+.131,DIV+.136):
        k.box('cedar',53.854,-d,1.926,6.99,.084,3.835)
        for i in range(33):
            k.box('oak',50.541+i*.205,-d-.078,1.948,.072,.073,3.702)
    k.box('alum',53.434,-130.517,2.102,2.716,.11,1.545)
    k.box('ivory',53.434,-130.578,2.102,2.621,.024,1.453)
    k.box('jade',53.437,-130.603,2.079,2.472,.036,1.307)
    # A schematic pair of overlapping hills. Deliberately no institutional logo.
    for i in range(54):
        x=52.217+i*.046
        for j,mat in enumerate(('greyblue','oak')):
            h=.431+.118*sin(.14*i+.621*j)+.132*cos(.212*i+1.47*j)-.158*j
            k.box(mat,x,-130.628-.015*j,1.435+h*.5,.046,.016,h)
    return m,k

def round_box(m,mat,x,d,w,b,r,z,h):
    ring=[]
    for j,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for n in range(4):
            a=(j+n/3)*pi/2
            ring.append((x+u*(w*.5-r)+r*cos(a),-d+v*(b*.5-r)+r*sin(a)))
    m.prism(mat,ring,z,h)


def seats(s):
    m=s.east('welcome_soft','南翼 | 布艺单椅与木座',level=1,proto=True)
    for x in (-.346,.346):
        for y in (-.24,.24):
            m.tube('oak',(x,y,0.),(.74*x,.74*y,.346),.023,.04,n=8)
    round_box(m,'teak',0.,.03,.788,.651,.072,.254,.37)
    round_box(m,'denim',0.,0.,.774,.68,.089,.34,.496)
    m.beam('denim',(0.,-.293,.337),(0.,-.402,.862),.733,.152)
    m.beam('greyblue',(0.,-.226,.477),(0.,-.305,.811),.671,.089)
    for side in (-1,1):
        round_box(m,'denim',.385*side,.048,.127,.672,.051,.321,.666)
        round_box(m,'teak',.385*side,.048,.134,.683,.041,.662,.691)
    return m


def coffee(m,x,d):
    m.cylinder('iron',x,-d,.018,.062,.316)
    m.cylinder('brass',x,-d,.052,.439,.051,12)
    m.cylinder('teak',x,-d,.413,.484,.47,24)
    m.cylinder('ivory',x,-d,.481,.491,.459,24)
    m.cylinder('jade',x+.171,-d+.149,.496,.624,.046,10)
    m.box('paper',x-.076,-d-.056,.51,.321,.247,.038,.068)
    m.box('oxblood',x-.076,-d-.056,.534,.329,.246,.014,.068)


def service(s,chairs):
    m=s.east('welcome_desk','南翼 | 接待柜台、等候和洽谈',level=1)
    # Low counter and standing return. Circulation bypasses the desk on both sides.
    x,d=53.513,132.05
    round_box(m,'charcoal',x,d,3.81,.676,.107,.008,.138)
    round_box(m,'oak',x,d,3.925,.733,.128,.138,.741)
    round_box(m,'white',x,d,3.982,.881,.149,.736,.788)
    round_box(m,'grey_tile',x+.579,d+.307,2.815,.283,.071,.767,1.051)
    round_box(m,'ivory',x+.578,d+.298,2.917,.384,.082,1.044,1.089)
    m.box('light',x+.561,-d-.455,1.018,2.652,.034,.023)
    m.box('brass',x-.746,-d-.37,.437,.028,.027,.586)
    for i in range(24):m.box('teak',x-.627+i*.101,-d-.367,.436,.043,.03,.58)
    for a in (53.552,54.733):
        m.box('charcoal',a,-d+.208,.81,.334,.216,.033)
        m.box('steel',a,-d+.143,.962,.073,.062,.349)
        m.box('charcoal',a,-d+.111,1.139,.501,.053,.313)
        m.box('lcd',a,-d+.146,1.139,.476,.018,.29)
        place(chairs,a,d-.595,.013,pi/2)
    lounge=seats(s)
    for x,depth,angle in [(51.447,134.276,0.),(52.522,134.276,0.),
                          (57.371,131.343,1.43),(57.381,133.478,1.091)]:
        place(lounge,x,depth,.012,angle)
    coffee(m,56.596,132.567)
    for x in (51.864,55.94):
        for k in (-.541,.541):
            place(lounge,x+k,138.457,.012,0.)
        place(lounge,x+.853,135.897,.012,pi-.248)
        coffee(m,x,137.224)
    # East corner seminar. Tables and chairs are instanced separately.
    round_box(m,'teak',54.038,143.579,4.664,1.922,.398,.66,.754)
    round_box(m,'oak',54.038,143.579,4.613,1.898,.379,.753,.781)
    for a in (52.381,55.61):
        m.box('iron',a,-143.58,.335,.234,1.28,.66)
        m.box('brass',a,-143.58,.044,.615,1.456,.062)
        m.box('charcoal',a,-143.58,.786,.761,.142,.019)
    for side in (-1,1):
        for i in range(5):
            x=52.214+i*.921
            place(chairs,x,143.578+side*1.344,.012,-side*pi/2)
            if (i+side)%3==0:
                m.box('paper',x,-143.578-side*.659,.802,.268,.297,.04,.076*i)
                m.box('teak',x+.22,-143.578-side*.639,.792,.021,.222,.021,.058*i)
        place(chairs,54.038+side*2.752,143.575,.012,pi if side<0 else 0.)
    m.box('teak',54.189,-139.49,1.806,4.951,.37,3.587)
    m.box('charcoal',54.178,-139.735,1.842,3.092,.152,1.814)
    m.box('display',54.178,-139.822,1.842,3.012,.027,1.721)
    m.box('light',54.178,-139.893,3.491,4.566,.114,.031)
    for x in (50.411,55.842):
        m.box('ivory',x,-147.404,.425,2.054,.523,.814)
        m.box('oak',x,-147.411,.854,2.116,.552,.056)


def model_table(s):
    """Illustrative study model. The drawing fixes a long block, not its use."""
    m=s.east('welcome_model','东廊 | 教学楼体块推演展台',level=1)
    x,d=49.867,121.323
    m.box('slate',x,-d,.074,1.193,8.607,.157)
    round_box(m,'oak',x,d,1.393,8.831,.141,.145,.758)
    round_box(m,'ivory',x,d,1.444,8.876,.167,.756,.817)
    for u in (-1,1):
        m.box('light',x+u*.708,-d,.721,.027,8.466,.024)
    # 1:115 massing diagram with independent objects and a sloped roof.
    k=1/115
    for i,j in enumerate((-2.773,0.,2.773)):
        y=d+j
        def box(mat,X,D,A,B,z,Z):
            m.slab(mat,x+X*k,-y+(77.-D)*k,x+A*k,-y+(77.-B)*k,.822+z*k,.822+Z*k)
        box('sand',-71.,-10.,70.,170.,-.618,1.)
        box('ivory',-49.,-5.,27.,2.,1.,10.)
        for n in range(4):
            b=4.2+36*n
            box('white',-49.,b,-31.,b+18.,1.,23.42)
            b=22.+36*n
            box('white',18.2,b,59.7,b+18.,1.,23.42)
            if i:
                for a,X,offset in ((-49.,-13.,-18.),(18.,59.7,0.)):
                    for z in (11.,15.,19.):
                        box('teak',a,b+offset-.234,X,b+offset+.427,z,z+2.76)
        box('white',-31.,4.2,-13.,130.2,1.,23.42)
        for a in (40.,112.):
            box('white',42.,a,59.7,a+18.,1.,23.42)
            if i:
                box('moss',18.2,a,42.,a+18.,1.,1.681)
                box('moss',-49.,a-18.,-31.,a,1.,1.681)
        if i:
            from ridge import height
            for n in range(37):
                a=4.*n
                box('ochre' if i==1 else 'fern',-13.,a,18.,a+4.,1.,height(a)+1.73)
            box('teak',-33.,159.,33.,165.,9.,10.17)
            for a in range(-28,29,8):
                box('slate',a,161.,a+1.,162.5,1.,9.5)
        if i==2:
            for a in (40.94,112.1):
                box('scarlet',-13.,a-1.91,18.15,a+1.91,15.,19.847)
        for u in (-1,1):
            m.box('iron',x+u*.561,-y,3.403,.089,2.242,.072)
            m.box('opal',x+u*.561,-y,3.367,.061,2.192,.025)
            for t in (-1,1):
                m.cylinder('steel',x+u*.561,-y+.914*t,3.404,3.894,.012,6)
    return m


def build(s,chairs):
    m,k=envelope(s)
    # A shallow transition to the sidewalk. The outer treads on each
    # side stop at its two reveals, with a landing across the sliders.
    m.slab('step',58.13,-136.497,59.621,-112.573,-.107,.017)
    m.slab('step',59.62,-136.5,60.134,-123.231,-.122,.017)
    m.slab('step',59.62,-119.364,60.134,-112.573,-.122,.017)
    m.slab('step',59.62,-123.236,59.681,-119.361,-.116,.017)
    m.inclined('step',[(59.681,-123.241),(64.158,-123.241),
                      (64.158,-119.357),(59.681,-119.357)],[.017,.039,.039,.017],.152)
    m.slab('step',64.158,-123.241,65.232,-119.357,-.107,.039)
    service(s,chairs)
    model_table(s)
    for key,label,p,q,lens in [
        ('WelcomeStreet','河岸一侧 · 南翼雨篷',(64.818,-126.771,1.617),(58.261,-121.739,1.804),18.697),
        ('WelcomeEntry','南翼 · 由院落走向雨篷',(46.9,-115.312,1.616),(50.016,-120.887,1.471),18.151),
        ('Miniature','东廊 · 教学楼推演模型',(48.753,-124.972,1.552),(49.874,-124.176,.943),25.304),
        ('TrackCorner','场边研讨室 · 正对折窗',(51.376,-146.323,1.621),(57.639,-143.659,1.624),18.942),
        ('TrackScreen','场边研讨室 · 面向讲台',(56.594,-146.831,1.641),(54.11,-140.963,1.612),18.168)]:
        s.camera(key,label,point(*p),point(*q),lens)
