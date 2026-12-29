"""Entrance studies. VR04/05/07/08 and JJC4 field cards 28b through 37a."""
from math import sin,cos,pi
from kit import Batch, Edge, letters
from masonry import door,stairs,fanlight,ridge
from towers import bay


def posts(e,x,y,z,top,span,n=2,finish='limestone',rad=.227):
    for j in range(n):
        u=x+(j/(n-1)-.5)*span
        e.box('granite',u,y,z+.238,rad*2.73,rad*2.73,.49)
        e.rod(finish,(u,y,z+.415),(u,y,top-.118),rad,.888,14)
        for h,r,d in [(z+.519,rad*1.19,.114),(top-.235,rad*1.203,.132),(top-.08,rad*1.33,.156)]:
            e.rod('lightstone',(u,y,h-d*.5),(u,y,h+d*.5),r,n=12)
        e.box('limestone',u,y,top-.047,rad*2.887,rad*2.887,.116)


def balcony(e,x,y,z,w,depth,solid=False):
    e.box('granite',x,y*.5,z-.218,w,y+.138,.302)
    e.box('lightstone',x,y*.5,z-.062,w+.206,y+.374,.124)
    count=round(w/.218)
    if solid:
        for j in range(8):
            u=x+(j-3.5)*w*.116
            e.arch('lightstone',u,y,z+.534,.233,.071,.148,18,angle=2*pi)
            for side in (-1,1):
                for v in (.155,.91):
                    e.rod('limestone',(u+.204*side,y,v+z),(u,y,z+.534),.061,n=7)
    else:
        for j in range(count+1):
            u=x+(j/count-.5)*w
            e.rod('porcelain',(u,y,z),(u,y,z+.976),.051,n=7)
            e.rod('limestone',(u,y,z+.237),(u,y,z+.579),.084,.56,8)
    for side in (-1,1):
        u=x+side*(w*.5-.071)
        e.box('limestone',u,y*.5,z+.49,.203,y,.954)
        e.box('plaster',u,y,z+.507,.249,.247,1.131)
    for h in (.095,.983):
        e.box('white',x,y,z+h,w+.175,.299,.151)


def west_house(e,a,b,u):
    rabe=b['id']==156229064
    yellow=b['id']==101178673
    jian=b['id']==156050898
    w=min(6.02 if jian else 4.767,e.length*.782)
    if rabe:w=4.933
    d=2.792 if jian else 2.211
    n=8 if jian else 6
    rise=.154
    if yellow:d=1.579
    floor=stairs(e,u,w-.286,n,rise,.29 if yellow else .32,.1,d+(.119 if yellow else .446),not yellow)
    colour='ochre' if yellow else 'graybrick'
    if rabe:
        for sign in (-1,1):
            v=u+1.692*sign
            e.box(colour,v,.176,2.182,1.513,.501,4.371)
            e.box('lightstone',v,.397,floor+.145,1.42,.469,.296)
            bay(e,u+1.339*sign,2.379,.722,2.771,3,'pane','white',.487,True)
            a.box('white',u+.93*sign,.571,2.233,.109,.236,2.666)
            a.box('white',u+.791*sign,-.306,floor+1.204,.132,1.582,2.469)
            a.box('glass',u+.779*sign,-.306,floor+1.424,.153,1.352,1.628)
    else:
        e.box(colour,u,.147,2.111,w,.508,4.278)
        e.box('lightstone',u,.389,floor+.145,w,.469,.296)
        door(a,u,.402,floor,min(2.301,w*.559),2.417,'shutter')
    if yellow:
        fanlight(a,u,.442,floor+2.421,1.024,'lightstone','pane',True)
        for s in (-1,1):
            e.box('ochre',u+s*w*.394,d-.228,2.647,.435,.494,4.062)
    else:
        bay(e,u,3.831,3.499 if rabe else 2.414,.862 if rabe else .461,5,'glass','porcelain',.488)
    if not rabe:
        posts(a,u,d-.167,floor,4.391,w-.84,4 if jian else 2,'ochre' if yellow else 'porcelain',.189)
    balcony(a,u,d+.189,4.662,w+.147,d,solid=rabe)
    bay(e,u,6.275,min(w*.62,3.29),2.239,4,'glass','porcelain' if rabe else 'shutter',.206,True)
    if jian:
        a.box('basalt',u,d+.203,4.313,w+.691,.319,.515)
        letters(a,'健忠楼',u,4.321,d+.389,.329,.817,'gold')
    if yellow:
        a.box('ochre',u,.229,7.56,w+.312,.583,.847)
        for s in (-1,1):
            a.rod('lightstone',(u+s*w*.544,.871,7.811),(u,.873,9.282),.117,n=6)
        a.g.face('ochre',[a.pos(u-w*.536,.564,7.746),a.pos(u+w*.536,.564,7.746),a.pos(u,.564,9.303)])
        a.rod('cobalt',(u,.564,8.358),(u,.722,8.358),.34,n=20)
        a.arch('limestone',u,.724,8.358,.323,.083,.09,22,angle=2*pi)
    if rabe:
        a.box('signal',u,1.637,floor+.022,2.862,2.334,.026)
        for j in range(n-1):
            a.box('signal',u,d+.584+(.5+j)*.32,floor-.132-.154*j,2.817,.341,.027)
            a.box('signal',u,d+.592+j*.32,floor-.065-.154*j,2.817,.037,.171)
        a.box('signal',u,d+.592+(n-1)*.32,.087,2.817,.042,.171)
        a.box('signal',u,d+.546+(n-1)*.32+.882,.023,3.48,1.794,.032)
        for side in (-1,1):
            u0=u+side*1.165
            a.box('bronze',u0,d+.114,floor+.872,.071,.071,1.754)
            a.box('lampglass',u0,d+.114,floor+1.884,.191,.194,.379)
            a.box('rail',u0,d+.114,floor+2.112,.251,.251,.089)
    if b['id'] in (156229064,101178673):
        for s in (-1,1):
            u1=u+s*(w/2-.411)
            a.rod('granite',(u1,d+.283,floor+.383),(u1,d+n*.313+.374,.633),.081,n=8)


def vestibule(g,b,p,finish,roof):
    """A short walk-in lobby in a footprint wall. The upper floors stay solid."""
    k=b['id']
    if k not in (99978657,156229061,156229064):return False
    q=b['fit06']['front']
    i=q['edge']
    e=Edge(g,p[i],p[i+1])
    x=e.length*q['frac']
    w,d,h,z={99978657:(3.367,4.457,2.856,.078),
            156229061:(2.745,3.537,3.246,.485),
            156229064:(1.879,3.421,3.353,.923)}[k]
    k0=i if k==99978657 else i+1
    sides=[e.pos(x+u,y,0)[:2] for u,y in ((-w/2,0),(-w/2,-d),(w/2,-d),(w/2,0))]
    cut=p[:k0]+sides+p[i+1:]
    base=3.911 if k==99978657 else .919
    g.wall('gray_blue' if k==99978657 else 'basalt',cut,-1.282,min(z+h,base))
    if base<z+h:g.wall(finish,cut,base,z+h)
    if k==99978657:
        g.wall('gray_blue',p,z+h,base)
        g.wall(finish,p,3.911,roof)
    else:g.wall(finish,p,z+h,roof)
    g.wall('concrete',p,roof,roof+.168)
    e.box('granite',x,-d/2+.048,z-.083,w+.069,d+.262,.173)
    e.box('cream',x,-d+.019,z+h/2,w,.08,h)
    for s in (-1,1):
        v=x+s*(w/2-.026)
        e.box('plaster',v,-d/2,z+h/2,.073,d-.008,h)
        e.box('graybrick',v-s*.025,-d/2,z+.257,.086,d,.525)
        e.box('brass',v-s*.058,-d/2,z+.562,.044,d,.052)
    for j in (-1,1):
        e.box('lampglass',x,-d*(.5+.213*j),z+h-.053,.349,.818,.085)
    if k==99978657:
        e.box('bronze',x,-d+.118,z+1.694,2.592,.072,1.304)
        e.box('birch',x,-d+.16,z+1.694,2.477,.039,1.194)
        for j in range(5):
            e.box('paper',x+(j-2)*.452,-d+.2,z+1.72,.374,.051,.645)
            e.box('redwood',x+(j-2)*.452,-d+.233,z+1.943,.291,.034,.074)
        e.box('oak',x-.723,-d+.817,z+.482,1.626,.652,.963)
        e.box('mahogany',x-.723,-d+.817,z+.999,1.765,.753,.092)
    else:
        door(e,x,-d+.086,z,w*.8,h*.876,'walnut')
    return True


def red_doors(a,x,z,w,h,offset):
    for side in (-1,1):
        u=x+side*w*.392
        a.box('red_sash',u,offset,z+h*.5,w*.236,.173,h)
        a.box('pane',u,offset+.104,z+h*.648,w*.196,.038,h*.509)
        a.box('redwood',u,offset+.102,z+h*.189,w*.196,.041,h*.293)
        for i in range(3):
            a.box('redwood',u,offset+.139,z+h*(.513+i*.129),w*.223,.052,.037)
        a.box('brass',u-side*w*.079,offset+.152,z+1.052,.027,.102,.452)


def dorm8(e,a,x):
    # VR05. A nearly flush approach and a pair of red sliding doors under
    # a second-floor window, then the tiled hood with a stepped tablet.
    e.box('concrete',x,1.192,-.125,7.978,2.498,.397)
    for j in (-1,1):
        u=x+3.143*j
        e.box('gray_blue',u,.419,3.106,1.204,1.316,6.241)
        e.box('limestone',u,.614,6.245,1.433,1.496,.414)
        e.box('gray_blue',u,.666,.679,1.481,1.511,1.238)
        e.box('weather',u,1.748,.527,1.317,1.477,1.045)
        e.box('concrete',u,1.802,1.063,1.453,1.552,.134)
        a.box('limestone',u,1.073,3.633,.64,.131,3.662)
        for k in range(8):
            a.box('cobalt',u,1.148,2.365+.364*k,.216,.038,.231)
        u=x+2.137*j
        e.box('gray_blue',u,.346,1.813,.881,.931,3.567)
    red_doors(a,x,.081,4.27,2.822,.502)
    for z,th,w in [(3.077,.317,4.978),(3.418,.212,5.48),
                   (5.817,.32,5.396),(6.286,.354,7.858),(6.63,.411,8.044)]:
        e.box('gray_blue',x,.579,z,w,1.518,th)
        e.box('plaster',x,.846,z+th*.5,w+.114,1.241,.092)
    e.box('gray_blue',x,.262,4.532,5.979,.802,2.227)
    for j in (-1,0,1):
        bay(e,x+j*1.401,4.697,1.134 if j==0 else .665,1.791,1,'pane','steel',.719,True)
    for j in range(-14,15):
        a.rod('ridge',(x+j*.284,.086,7.326),(x+j*.284,1.739,6.883),.111,n=8)
        a.rod('zinc',(x+j*.284,1.739,6.883),(x+j*.284,1.852,6.883),.129,n=8)
    for j in (-1,1):
        u=x+3.267*j
        a.rod('ridge',(u,1.176,7.101),(u+.539*j,1.218,7.626),.153,n=9)
        a.arch('ridge',u+.433*j,1.392,7.444,.207,.112,.289,17,angle=2*pi)
        a.box('gold',x+j*1.016,1.445,6.169,.481,.174,.849)
        for i in range(4):
            a.box('bronze',x+j*1.016,1.537,5.909+.166*i,.409,.054,.117)
    a.box('gold',x,1.435,6.169,1.655,.181,.956)
    a.box('redwood',x,1.554,6.169,1.554,.082,.878)
    letters(a,'8',x,6.169,1.619,.693,.61,'porcelain')


def taoyuan(e,a,x):
    stairs(e,x,4.988,3,.161,.312,.112,1.079)
    red_doors(a,x,.488,3.286,3.223,.362)
    for j in (-1,1):
        e.box('graybrick',x+1.918*j,.354,2.266,1.031,.873,4.582)
        e.box('lightstone',x+1.739*j,.541,2.236,.357,.853,3.789)
        a.box('cobalt',x+2.242*j,.821,2.228,.283,.116,1.947)
        for i in range(5):
            a.box('paper',x+2.242*j,.886,1.615+i*.314,.182,.071,.192)
    e.box('limestone',x,.372,4.067,4.978,1.324,.697)
    e.box('weather',x,.482,4.517,5.128,1.637,.286)
    for j in range(-10,11):
        a.rod('ridge',(x+j*.248,.094,4.978),(x+j*.248,1.46,4.64),.091,n=7)
    letters(a,'陶园南楼',x,4.015,1.093,.318,.706,'bronze')


def bespoke(g,t,e,a,b,x,w):
    key=b['id']
    if key in (156229064,101178673,156050898):
        west_house(e,a,b,x)
    elif key==99978657:
        dorm8(e,a,x)
    elif key==156229061:
        taoyuan(e,a,x)
    elif key in (88779165,88778541,156087240):
        # VR28 painted concrete frame, VR55 vertical piers, VR10 recessed foyer.
        n=6 if key==88779165 else 1
        width=min(13.961,e.length*.673)
        z=stairs(e,x,width,n,.157,.354,.016,3.121,True)
        e.box('glass' if key!=88778541 else 'granite',x,.28,2.276,width,.938,4.531)
        if key!=88778541:
            for j in range(17):
                a.box('steel',x+(j-8)*width/16,.758,2.304,.065,.069,4.532)
            a.box('zinc',x,.76,3.963,width,.084,.081)
        for j in (-1,0,1):
            door(a,x+j*width*.255,.739,z,width*.224,3.251,'silvery')
        for j in range(4):
            e.box('plaster',x+(j-1.5)*width*.304,2.513,2.701,.381,.522,4.573)
        e.box('concrete',x,1.572,4.839,width+.549,3.823,.634)
        if key==88779165:
            for j in (-1,0,1):
                bay(e,x+width*.313*j,6.861,width*.283,2.036,4,'sky_glass','zinc',.544,True)
            e.box('taupe',x,2.911,5.131,width+.45,1.321,1.829)
            letters(a,'知行楼',x+.38,5.173,3.617,.78,2.108)
            for j in range(4):
                e.box('taupe',x+(j-1.5)*width*.322,2.493,6.861,.357,1.74,3.76)
            e.box('taupe',x,1.726,8.671,width+.461,3.478,.382)
            e.box('basalt',x,2.251,8.486,width-.423,1.341,.128)
        elif key==156087240:
            curtain=width*.481
            bay(e,x,6.364,curtain,3.569,6,'sky_glass','silvery',1.991,True)
            e.box('concrete',x,2.316,8.244,width+.823,4.991,.381)
            e.box('granite',x-width*.319,2.998,1.441,width*.528,.384,2.934)
            letters(a,'综合服务大厅',x-width*.319,1.898,3.233,.454,.809,'bronze')
            for side in (-1,1):
                e.box('white',x+side*width*.487,3.764,4.136,.271,.317,8.238)
        else:
            a.box('steel',x,2.953,4.793,width,.731,.431)
            for j in range(14):
                a.box('rail',x+(j-6.5)*width*.074,1.697,4.581,.056,3.86,.074)
    else:return False
    return True
