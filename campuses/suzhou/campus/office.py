"""Administration tower. The measured camera gates are in survey/officefit.py.
Front walls use the local grid, with the principal axis toward the south.
No office partitions, access controls or private functions are inferred.
"""
from math import pi, sin, cos
from civic import OFFICE
from facade import glazed, hip, red_bays
from geometry import rect, lerp


GROUND=1.140
WALL=-9.57
FACE=-11.981
PORCH=-20.714
PLINTH=.039


def part(s,key,label,level=0):
    return s.site('03_central',key,'行政楼 | '+label,*OFFICE,tags=(1,),level=level)


def frame(p,x,y,b,t,w,split=False):
    """Punched opening with a dark reveal, pivoting transom and red returns."""
    z=(b+t)/2
    p.box('shadow',x,y+.217,z,w-.012,.143,t-b)
    p.box('greyblue',x,y+.091,z,w-.093,.072,t-b-.095)
    for k in (-1,1):
        p.box('oxblood',x+k*(w-.127)/2,y-.024,z,.129,.35,t-b+.05)
        p.box('redwood',x+k*(w-.278)/2,y+.048,z,.049,.067,t-b-.063)
    for h in (b+.031,t-.036,t-.802):
        p.box('oxblood',x,y-.053,h,w+.025,.28,.134)
        p.box('rouge',x,y-.188,h+.014,w-.021,.033,.053)
    if split:
        p.box('redwood',x,y+.069,z,.068,.11,t-b-.111)
    p.box('slate',x,y-.104,b-.056,w+.198,.69,.093)


def front_wall(s):
    p=part(s,'office_wall','青砖主楼 · 低窗与连续高窗')
    for side in (-1,1):
        # Main opaque wings stop at the open central hall.
        p.box('inside',side*18.134,.065,7.932,23.974,18.58,13.679)
        p.box('dovebrick',side*18.534,9.72,8.05,24.48,.56,13.81)
        x0,x1=6.09,26.91
        for j,(lo,hi,b,t,windows) in enumerate([
                (GROUND,5.745,1.779,4.811,[17.02,20.16,23.32]),
                (5.89,11.42,6.841,9.433,[9.541,12.669,16.956,20.021,23.21])]):
            # Different jambs on each side of the door-height ground glass.
            intervals=([(x0+.193,14.12,True)] if j==0 else [])+[(x-.91,x+.91,False) for x in windows]
            cur=x0
            for a,B,entry in intervals:
                p.box('dovebrick',side*(cur+a)/2,WALL+.229,(lo+hi)*.5,a-cur,.458,hi-lo)
                x=side*(a+B)/2
                if entry:
                    glazed(p,(side*a,WALL+.04),(side*B,WALL+.04),GROUND,5.073,
                           1.42,'graphite','oxblood',splits=6,cross=0,mull=.097)
                    p.box('dovebrick',x,WALL+.217,5.401,B-a,.434,.694)
                    p.box('gunmetal',x,WALL-.26,4.976,B-a+.31,.923,.113)
                    p.box('oxblood',x,WALL-.056,4.093,B-a,.152,.083)
                else:
                    for L,U in [(lo,b),(t,hi)]:
                        p.box('dovebrick',x,WALL+.235,(L+U)/2,B-a,.47,U-L)
                    frame(p,x,WALL,b,t,B-a)
                cur=B
            p.box('dovebrick',side*(cur+x1)*.5,WALL+.231,(hi+lo)/2,x1-cur,.462,hi-lo)
        for h in (5.80,11.476):
            p.box('coalbrick',side*16.574,WALL+.061,h,21.11,1.035,.311)
            p.box('gunmetal',side*16.574,WALL-.306,h+.173,21.41,.354,.063)
        p.box('bluebrick',side*20.652,WALL+.113,1.391,12.731,.374,.497)
        # Deep red-brown mullions, with alternating casements across the top.
        for j in range(13):
            pitch=(x1-x0)/13
            x=x0+(j+.5)*pitch
            p.box('greyblue' if j%3 else 'vision',x*side,WALL+.096,12.956,pitch,.077,2.744)
            for t in (-pitch*.5,pitch*.5):
                p.box('oxblood',side*(x+t),WALL-.036,12.995,.074,.23,2.86)
            if j%2==0:
                p.box('redwood',x*side,WALL-.081,13.573,pitch,.099,.083)
                p.box('oxblood',x*side,WALL-.124,11.742,pitch,.137,.086)
        p.box('gunmetal',side*16.546,WALL+.142,14.658,21.18,.873,.762)
        p.box('dovebrick',side*16.544,WALL+.27,14.778,20.977,.51,.679)
        # The end returns are continuous glass with plates at the storeys.
        for i in (-1,1):
            y=WALL if i<0 else 9.729
            glazed(p,(26.91*side,y),(30.74*side,y),GROUND,14.92,1.4,
                   ('graphite','greyblue','vision'),'oxblood',cross=3,mull=.124,splits=3)
            for x in (27.03,28.33,29.58,30.68):
                p.box('oxblood',side*x,y+i*.119,8.07,.139,.43,13.83)
            for h in (5.73,11.47):
                p.box('redwood',side*28.816,y-.025,h,3.74,.088,.193)
        x=side*30.757
        glazed(p,(x,-9.52),(x,9.71),GROUND,14.92,1.91,'graphite','oxblood',cross=4)
        for j in range(5):
            p.box('dovebrick',side*30.921,-7.81+3.94*j,6.386,1.156,1.18,10.515)
        for h in (5.861,11.624):
            p.box('bluebrick',side*31.149,-.064,h,1.19,19.17,.256)
        p.box('stone',side*18.647,.037,15.286,25.187,18.68,.565)
    # The integrated rear block projects beyond the roof on both maps.
    p=part(s,'office_return','北侧附楼与后入口')
    p.box('inside',0,14.91,7.472,50.37,9.634,12.441)
    p.box('slate',0,15.12,13.942,52.47,10.25,.319)
    p.path('stone',rect(0.,15.12,52.32,10.19),.179,.57,14.452,True)
    red_bays(p,(25.7,19.964),(-25.7,19.964),GROUND,3,3.77,4.07,.58,
             'dovebrick',style='tower',cap=False)
    for j in (-1,1):
        red_bays(p,(j*25.67,14.993-j*5.01),(j*25.67,14.993+j*5.01),
                 GROUND,3,3.14,4.07,.64,'dovebrick',style='tower',cap=False)
        glazed(p,(j*5.42,20.),(j*5.42,26.7),GROUND,13.71,1.41,'graphite','iron',cross=4)
    p.box('slate',0.,23.529,13.732,11.49,7.62,.619)
    glazed(p,(-5.451,26.801),(5.451,26.801),GROUND,13.586,1.52,'vision','oxblood',cross=4)
    p.box('bluebrick',0,27.022,5.291,12.422,4.607,.391)
    for j in (-1,1):
        p.box('iron',j*5.29,28.53,3.106,.271,.251,3.932)
    p.stair('stone',0,32.435,.037,2.62,14.56,GROUND-.037,8,-pi/2,'step')


def upper_roof(s):
    m=part(s,'office_roof','主屋脊 · 双道挑檐与直立锁边')
    corners=[(x,y,15.925) for x,y in rect(0,-.295,68.915,19.818)]
    a,b,c,d=corners
    left,right=(-26.674,.13,20.126),(26.674,.13,20.126)
    m.poly('roof',[a,b,right,left])
    m.poly('roof',[b,c,right])
    m.poly('roof',[c,d,left,right])
    m.poly('roof',[d,a,left])
    for p,q in [(a,left),(b,right),(c,right),(d,left),(left,right)]:
        m.beam('gunmetal',p,q,.188,.162)
    m.box('slate',0,-.295,15.754,68.874,19.799,.342)
    m.box('gunmetal',0,-.301,15.583,69.072,20.017,.086)
    for j in range(90):
        x=-33.74+j*.758
        for sign in (-1,1):
            m.box('teak',x,-.295+sign*9.375,15.333,.087,1.206,.498)
    for sign in (-1,1):
        y=-.295+sign*9.944
        m.box('steel',0,y,15.78,68.973,.083,.127)
        m.box('gunmetal',0,y+sign*.421,15.306,64.054,1.243,.126)
    for x1,x2,y1,y2 in [(a,b,left,right),(c,d,right,left)]:
        for j in range(1,147):
            t=j/147
            m.beam('steel',lerp(x1,x2,t),lerp(y1,y2,t),.036,.048)
    for x1,x2,r in [(b,c,right),(d,a,left)]:
        for j in range(1,41):
            m.beam('steel',lerp(x1,x2,j/41),r,.036,.047)


def white_rail(p,a,b,z):
    # Hipped stone capping over square uprights and a recessed lattice.
    n=4
    for j in range(n+1):
        x,y=lerp(a,b,j/n)
        p.box('cloud',x,y,z+.554,.212,.221,1.138)
        p.box('white',x,y,z+1.142,.247,.25,.073)
        p.box('ivory',x,y,z+.198,.265,.259,.391)
    for h,width,height in ((.112,.291,.222),(.437,.168,.318),(.817,.152,.124),(.966,.184,.083)):
        p.wall('white' if h>.63 else 'cloud',a,b,z+h-height/2,z+h+height/2,width)
    for j in range(9):
        x,y=lerp(a,b,(j+.41)/9)
        p.box('cloud',x,y,z+.617,.137,.143,.447)


def star(p):
    y=FACE-.718+2.017
    # Raised triangular gable at the front of the small metal pavilion.
    edge=[(-3.7,y,29.266),(3.7,y,29.266),(0.,y,32.358)]
    back=[(x,y+6.51,z) for x,y,z in edge]
    p.poly('steel',edge)
    p.poly('gunmetal',back[::-1])
    for a,b,c,d in zip(edge[1:],back[1:],back[2:]+back[:1],edge[2:]+edge[:1]):
        p.poly('roof',[a,b,c,d])
    for a,b in [(edge[0],edge[2]),(edge[2],edge[1])]:
        p.beam('slate',a,b,.19,.183)
        p.beam('alum',(a[0],a[1]-.09,a[2]+.04),(b[0],b[1]-.09,b[2]+.04),.058,.089)
    p.box('roof',0.,-6.44,30.175,7.48,5.24,1.76)
    def q(j,dy):
        a=pi/2+j*pi/5
        r=1.25 if not j%2 else .527
        return r*cos(a),y+dy,31.024+r*sin(a)
    # Ten separate triangular facets catch the light on the folded star.
    for i in range(10):
        a,b=q(i,-.143),q(i+1,-.143)
        p.poly('scarlet' if i%2 else 'vermilion',[(0,y-.479,31.024),a,b])
        p.poly('rouge',[a,q(i,.02),q(i+1,.02),b])
        p.poly('redwood',[(0.,y+.02,31.024),q(i+1,.02),q(i,.02)])


def tower(s):
    p=part(s,'office_tower','塔楼 · 方柱、窗扇、白石栏与山花')
    for sign in (-1,1):
        x=sign*4.641
        for y in (FACE+1.517,-1.483):
            p.box('dovebrick',x,y,13.519,2.944,3.034,25.024)
            p.box('gunmetal',x,y,26.166,3.121,3.177,.207)
            p.box('stone',x,y,26.019,3.014,3.112,.135)
            p.box('stone',x,y,3.004,3.003,3.091,3.723)
            for side in (-1,1):
                p.box('limestone',x+1.357*side,y,13.372,.165,3.142,11.127)
        # Recessed vertical field and narrow reveals in the inset panel.
        for z,h in [(11.972,13.163),(22.41,4.62)]:
            p.box('lightbrick',x,FACE-.035,z,1.448,.056,h)
            for j in (-1,1):
                p.box('base',x+.768*j,FACE-.083,z,.117,.179,h+.217)
            for j in (-1,1):
                p.box('stone',x,FACE-.092,z+j*h/2,1.69,.214,.113)
        for j in range(7):
            p.box('bluebrick',x,FACE-.116,8.12+j*1.63,.755,.066,.043)
        p.box('dovebrick',sign*5.84,-5.973,10.276,.516,6.43,10.594)
        glazed(p,(sign*5.952,-9.06),(sign*5.952,-2.954),16.2,28.764,
               1.43,'greyblue','gunmetal',cross=4)
        white_rail(p,(sign*6.091,-9.034),(sign*6.091,-2.961),19.706)
        for y in (-10.411,-1.41):
            p.box('dovebrick',sign*4.553,y,27.508,2.473,2.689,2.701)
    # Stacked clear bays and the deep vertical pivot screens in the lower one.
    p.box('inside',0.,-5.974,16.889,10.46,10.473,22.015)
    glazed(p,(-3.162,FACE+.298),(3.162,FACE+.298),6.013,19.165,1.32,
           ('vision','greyblue','vision'),'gunmetal',splits=5,cross=2,mull=.112)
    for x in (-3.12,-2.651,-1.061,1.061,2.651,3.12):
        p.box('gunmetal',x,FACE-.118,12.6,.183,.635,13.12)
    for h in (6.351,15.075,18.958):
        p.box('gunmetal',0,FACE-.107,h,6.326,.684,.247)
    for side in (-1,1):
        for j in range(65):
            z=6.612+.185*j
            p.box('slate',side*1.977,FACE-.109,z,1.024,.292,.086)
            p.box('steel',side*1.977,FACE-.27,z+.044,1.054,.067,.033)
    p.box('dovebrick',0,FACE-.13,19.405,7.17,.732,.744)
    p.box('stone',0,FACE-.106,19.712,7.236,.89,.086)
    white_rail(p,(-3.166,FACE-.359),(3.166,FACE-.359),19.762)
    for y in (FACE+.313,-.153):
        glazed(p,(-3.115,y),(3.115,y),19.77,28.82,1.28,
               ('greyblue','vision','greyblue'),'anodized',cross=3,mull=.09,splits=5)
    p.box('gunmetal',0.,-6.013,28.968,13.661,13.393,.428)
    p.box('steel',0.,-6.013,29.216,13.695,13.42,.159)
    p.box('slate',0.,-6.013,28.789,13.509,13.153,.12)
    for j in range(25):
        p.box('teak',-6.011+.501*j,FACE+.413,28.676,.073,1.811,.133)
    star(p)


def entrance(s,park):
    p=part(s,'office_porch','门廊 · 玻璃侧门与主入口')
    # The two columns are cylindrical. A low triangular break caps the roof.
    depth=FACE-PORCH+.244
    y=PORCH+depth/2
    p.box('gunmetal',0,y,5.602,12.412,depth,.749)
    p.box('iron',0,y,6.035,12.62,depth+.067,.143)
    p.box('steel',0,PORCH-.011,5.94,12.497,.096,.089)
    p.box('cedar',0,y,5.199,12.219,depth-.044,.069)
    for j in (-1,1):
        p.inclined('slate',[(0.,PORCH+.127),(j*3.47,PORCH+.127),
                            (j*3.47,FACE),(0,FACE)],[6.563,6.114,6.114,6.563],.116)
        p.cylinder('gunmetal',j*5.395,-19.919,GROUND,5.479,.398,18)
        p.cylinder('iron',j*5.395,-19.919,GROUND,1.391,.432,18)
        for ry in (-18.561,-16.23,-13.85):
            p.cylinder('anodized',j*3.739,ry,5.078,5.179,.162,10)
            p.cylinder('light',j*3.739,ry,5.069,5.081,.119,10)
        glazed(p,(j*1.361,FACE+.051),(j*3.278,FACE+.051),GROUND+.013,4.12,
               1.228,'clear','oxblood',cross=0)
        # Fixed leaves and hand rails on either side of a real clear opening.
        p.box('iron',j*1.391,FACE-.043,2.753,.132,.217,3.24)
        p.box('clear',j*1.433,FACE+.642,2.69,.045,1.327,3.023)
        p.box('oxblood',j*1.441,FACE+1.272,2.639,.083,.083,3.026)
        p.box('steel',j*1.321,FACE+1.189,2.407,.052,.06,.813)
    glazed(p,(-3.216,FACE+.047),(3.216,FACE+.047),4.139,5.854,1.54,
           'greyblue','oxblood',cross=0,splits=4)
    p.box('redwood',0,FACE,4.136,6.429,.267,.174)
    p.box('bronze',0.,-11.943,GROUND+.008,2.616,.294,.018)
    lobby(s,park)


def lobby(s,park):
    m=part(s,'office_lobby','首层接待厅 · 可替换陈设')
    # The central bay remains open through to the public counter.
    m.slab('terrazzo',-5.823,-11.92,5.823,9.78,GROUND-.253,GROUND+.011)
    m.box('alabaster',0.,-1.07,5.526,12.56,22.283,.263)
    m.box('ivory',0.,-.749,5.339,10.77,17.031,.137)
    for x in (-4.89,-2.631,0.,2.631,4.89):
        for y in (-7.424,-3.31,.85,5.27):
            m.cylinder('gunmetal',x,y,5.198,5.286,.141,10)
            m.cylinder('light',x,y,5.178,5.207,.102,10)
    for sign in (-1,1):
        m.box('limestone',sign*5.886,.011,3.288,.425,19.418,4.576)
        m.box('gunmetal',sign*5.621,.011,1.271,.093,19.421,.236)
        for j in range(7):
            y=-8.28+2.74*j
            if j in (2,5):
                m.box('graphite',sign*5.564,y,2.532,.149,2.12,2.927)
                m.box('oak',sign*5.426,y,3.998,.352,2.528,.22)
                for k in (-.991,0,.991):
                    m.box('teak',sign*5.411,y+k,2.516,.147,.089,2.72)
            else:
                m.box('stone',sign*5.658,y,3.265,.057,2.718,4.077)
        for j in range(35):
            m.box('teak',sign*5.547,-9.388+.527*j,4.699,.232,.076,1.118)
        m.box('light',sign*5.589,.06,4.169,.048,18.81,.034)
        m.box('graphite',sign*4.21,9.43,3.154,3.712,.192,4.11)
        # Two pairs of chairs flank a clear path down the centre.
        for y in (-6.827,-5.631,-.879,.317):
            x=sign*4.372
            m.box('teak',x,y,1.403,.915,.999,.392)
            m.box('stone',x,y,1.653,.989,1.01,.232)
            m.box('lintel',x+sign*.479,y,1.883,.172,1.022,.925)
            for j in (-1,1):
                m.box('cedar',x,y+.483*j,1.78,.88,.082,.383)
        for y in (-3.17,2.917):
            m.cylinder('alum',sign*4.094,y,GROUND+.027,1.801,.153,12)
            m.cylinder('oak',sign*4.094,y,1.797,1.88,.523,17)
        m.box('teak',sign*4.003,8.518,3.207,3.517,1.714,4.121)
        for off in (-.84,0.,.84):
            m.box('paper',sign*(4.013+off),7.641,3.155,.633,.064,1.908)
            for j in range(7):
                m.box('limestone',sign*(4.014+off),7.602,3.61-.121*j,
                      .536 if j!=5 else .29,.024,.033)
    m.box('dovebrick',0.,8.45,3.297,4.51,1.223,4.35)
    # Incised outline of the tower and wings on a plain backing panel.
    for x,w,h in [(0,1.04,1.629),(-1.174,1.284,.89),(1.174,1.284,.89)]:
        m.path('brass',[(x-w*.5,7.792),(x+w*.5,7.792)],.126,.076,2.688+h)
        for edge in (-1,1):
            m.box('brass',x+edge*w*.5,7.754,2.687+h/2,.057,.103,h)
    m.box('charcoal',0.,5.681,1.771,4.992,1.384,1.043)
    m.box('oak',0.,5.192,1.829,4.947,.469,.799)
    m.box('pearl',0.,5.59,2.323,5.36,1.681,.104)
    m.box('light',0.,4.936,2.155,4.87,.07,.05)
    for i in range(39):
        m.box('cedar',-2.406+i*.127,4.914,1.724,.047,.101,.654)
    for x in (-1.,1.):
        m.box('iron',x,5.71,2.601,.672,.082,.426)
        m.box('steel',x,5.72,2.387,.393,.211,.089)
    park.local(m,'human',1.71,3.731,GROUND+.009,.257,conf=5)
    park.local(m,'human',-.51,6.99,GROUND+.012,2.944,conf=3)


def wings(s,park):
    for sign in (-1,1):
        partname='west' if sign<0 else 'east'
        m=part(s,'office_'+partname,('西' if sign<0 else '东')+'配楼与院侧廊道')
        x=sign*52.104
        ya,yb=-73.04,-14.284
        y=(ya+yb)*.5
        # Long side wings with through-height screens at both corners.
        m.box('step',x,y,GROUND-.661,26.54,62.25,1.311)
        m.box('inside',x,y,7.72,18.88,57.183,13.14)
        for side in (-1,1):
            X=x+9.803*side
            fr,ba=(ya+3.216,yb-3.216) if side>0 else (yb-3.216,ya+3.216)
            red_bays(m,(X,fr),(X,ba),GROUND,2,3.89,4.602,.52,
                     'dovebrick',openings=13,style='tower',cap=False)
            glazed(m,(X,fr),(X,ba),10.31,13.576,1.74,'greyblue','oxblood',cross=1)
            for h in (5.72,10.314,13.724):
                m.box('coalbrick',X,y,h,.818,yb-ya-6.13,.326)
            for Y in (ya+1.772,yb-1.772):
                glazed(m,(X,Y-1.784),(X,Y+1.784),GROUND,13.89,1.09,
                       'graphite','oxblood',cross=5,splits=3)
        for Y in (ya,yb):
            glazed(m,(x-9.871,Y),(x+9.871,Y),GROUND,13.87,1.273,'graphite','redwood',cross=4)
            m.box('dovebrick',x,Y,13.89,20.073,1.31,.724)
            m.box('gunmetal',x,Y-.15,10.338,19.71,1.657,.328)
            for j in range(3):
                m.box('stone',x+6.56*(j-1),Y-.245,GROUND+4.599,.551,.807,9.22)
        hip(m,x,y,19.922,58.993,14.391,3.214,1.668,detail=True)
        for side in (-1,1):
            m.box('gunmetal',x+side*10.024,y,13.916,2.492,59.16,.28)
        s.avoid(m,rect(x,y,26.54,62.25))
        # Raised, covered connections to the main office block.
        path=[(sign*30.437,-5.85),(x,-5.85),(x,-14.293)]
        for i,(a,b) in enumerate(zip(path,path[1:])):
            # Offset the two paving ribbons vertically. Exactly coincident
            # tops over the podium previously rendered black in Cycles.
            m.wall('walk',a,b,-.17,GROUND+.006+.006*i,7.76,1.71)
            m.wall('gunmetal',a,b,5.375-.031*i,5.761+.032*i,7.465,1.497)
            m.wall('stone',a,b,5.76+.032*i,5.979+.035*i,7.47,1.498)
            m.wall('teak',a,b,5.303-.062*i,5.417,6.946)
        for j in range(54):
            m.box('oak',sign*(30.831+.398*j),-5.876,5.279,.069,6.65,.079)
        for j in range(7):
            m.box('opal',sign*(31.626+3.184*j),-5.876,5.212,.111,1.728,.062)
        for u in (32.47,37.861,43.252,48.643,54.034):
            for v in (-9.11,-2.59):
                m.box('gunmetal',sign*u,v,3.301,.236,.261,4.353)
                m.box('base',sign*u,v,1.46,.326,.357,.63)
        glazed(m,(sign*30.756,-2.328),(sign*55.381,-2.328),GROUND,5.418,1.578,
               'graphite','iron',cross=2)
        s.avoid(m,rect(sign*43.491,-7.655,25.24,13.978))
        for v in (-26.,-46.71,-58.42):
            park.local(m,'human',sign*41.065,v,GROUND+.01,sign*.718,conf=2)


def court(s,park):
    import shapely as sh
    from contour import extrude
    from signs import relief
    p=part(s,'administration','抬高基座、两翼前院与主轴台地')
    deck=sh.union_all([sh.box(-38.96,-70.83,38.96,13.9),
                       sh.box(-26.611,11.16,26.611,22.81),
                       sh.box(-9.314,16.47,9.314,29.969)])
    for side in (-1,1):
        slot=sh.Polygon(rect(side*16.271,-64.753,3.529,20.0))
        deck=deck.difference(slot)
        s.avoid(p,rect(side*18.7,-42.,43.92,61.3))
    extrude(p,'walk',deck,-.231,GROUND,edge='base')
    s.avoid(p,rect(0,-1.3,75.24,34.53))
    s.avoid(p,rect(0,19.51,53.72,10.72))
    s.avoid(p,rect(0,26.404,20.45,13.57))
    s.avoid(p,rect(0,-80.437,76.9,14.12))
    for side in (-1,1):
        # Four detached grass quadrants, the two southern ones with returns.
        p.box('lawn',side*22.48,-26.013,GROUND+.017,27.45,18.12,.057)
        p.box('lawn',side*23.693,-45.392,GROUND+.028,25.1,13.482,.063)
        p.box('lawn',side*28.86,-61.448,GROUND+.039,16.61,14.85,.047)
        for y,a,b in [(-16.754,9.06,36.31),(-35.261,8.66,36.31),
                        (-38.415,11.16,36.41),(-69.1,20.64,37.51)]:
            p.wall('stone',(side*a,y),(side*b,y),GROUND,GROUND+.136,.176)
        # Protect the G01 view of the entrance. The nearest tree is in the
        # westward planting pocket, not in the middle of the eastern lawn.
        for i,(x,y) in enumerate([(14.73,-30.04),(33.73,-26.33),(13.57,-49.61),
                                 (29.68,-63.21),(29.48,-45.14)]):
            if side>0 and i==4:continue
            p.cylinder('earth',side*x,y,GROUND+.032,GROUND+.116,.901,17)
            p.circlewall('base',side*x,y,.967,.967,.092,GROUND+.011,GROUND+.154,n=20)
            park.local(p,'tree',side*x,y,GROUND+.091,i*.914,k=.603,mode='sapling',conf=i%5)
            for j in range(3):
                a=j*2*pi/3+.74
                p.tube('oak',(side*x+.956*cos(a),y+.956*sin(a),GROUND+.071),
                       (side*x+.083*cos(a),y+.083*sin(a),GROUND+1.782),.052,.034,6)
        for j in range(19):
            if j in (14,15):continue
            park.local(p,'shrub',side*(10.+1.306*j),-16.302,GROUND+.044,j*.43,k=.527,conf=j%3)
        for j in range(11):
            park.local(p,'shrub',side*35.482,-22.711-j*1.14,GROUND+.046,.311*j,k=.74,conf=3)
        for j in range(4):
            park.local(p,'human',side*(7.81+j*.848),-38.+.533*j,GROUND+.01,j*.987,conf=j+2)
        park.local(p,'bench',side*21.83,-37.747,GROUND,pi)
        # Slightly recessed seating courts with a granite edge.
        p.box('bluebrick',side*11.97,-60.124,GROUND+.23,3.24,5.689,.46)
        p.box('stone',side*11.97,-60.124,GROUND+.498,3.334,5.762,.127)
        p.box('box',side*11.97,-60.124,GROUND+.666,2.913,5.499,.295)
    p.box('stone',0.,-42.141,GROUND+.002,13.866,53.974,.016)
    for side in (-1,1):
        for j in range(3):
            p.box('base',side*(3.457+.131*j),-42.174,GROUND+.013,.046,54.831,.012)
        for j in range(8):
            p.box('step',side*6.269,-20.113-6.626*j,GROUND+.012,.313,6.501,.012)
    p=part(s,'office_court','南阶、坡道与校名草坪')
    foot=-77.064
    p.box('step',0,-78.545,-.073,75.13,3.268,.224)
    p.stair('step',0,foot,PLINTH,6.241,18.858,GROUND-PLINTH,8,pi/2,'stone')
    for sign in (-1,1):
        for a,b in [(9.711,14.506),(18.036,38.967)]:
            p.box('stone',sign*(a+b)*.5,-72.84,.519,b-a,4.022,1.242)
        # Match the slot in the podium, not a ramp laid over solid ground.
        # Ramp sides formed as inclined wall plates, with two runs, a
        # level landing and continuous handrails.
        x=sign*16.271
        for a,b,lo,hi in [(-78.131,-67.386,PLINTH,.586),
                          (-67.386,-65.519,.586,.586),
                          (-65.519,-54.753,.586,GROUND)]:
            p.inclined('walk',[(x-1.761,a),(x+1.761,a),(x+1.761,b),(x-1.761,b)],
                       [lo,lo,hi,hi],1.403)
            for side in (-1,1):
                u=x+side*1.771
                p.beam('base',(u,a,lo+.014),(u,b,hi+.014),.154,.287)
                p.rail((u,a,lo),(u,b,hi),1.023,1.63,'gunmetal')
        for u in (11.884,28.439):
            w=4.983 if u<15 else 20.006
            p.box('dovebrick',sign*u,-74.942,.547,w,.281,1.178)
            p.box('stone',sign*u,-74.911,1.181,w+.084,.432,.109)
        x=9.602*sign
        p.beam('bluebrick',(x,foot,.078),(x,-70.823,1.178),.356,.369)
        p.beam('stone',(x,foot,.272),(x,-70.823,1.381),.387,.131)
        p.rail((x,-70.61,GROUND),(x,-63.34,GROUND),.773,1.41,'gunmetal')
        for y,z in [(-77.369,.039),(-70.222,GROUND),(-57.702,GROUND)]:
            p.box('gunmetal',sign*10.58,y,z+1.287,.126,.14,2.561)
            p.box('opal',sign*10.58,y,z+2.253,.17,.233,.401)
            p.box('alum',sign*10.58,y,z+2.528,.24,.257,.165)
    p.box('moss',0.,-83.201,-.079,29.59,5.791,.245)
    p.path('step',rect(0,-83.201,29.66,5.91),.123,.171,.063,True)
    for side in (-1,1):
        p.box('walk',side*22.22,-83.485,-.072,14.481,6.872,.207)
    relief(p,'oxblood','stone',0.,-81.673,.182,.152,4.07,2.14,horizontal=True)
    relief(p,'redwood','english',0.,-84.633,.176,.148,.926,2.438,
           source='civic-signs.json',horizontal=True)


def build(s,park):
    court(s,park)
    front_wall(s)
    upper_roof(s)
    tower(s)
    entrance(s,park)
    wings(s,park)
