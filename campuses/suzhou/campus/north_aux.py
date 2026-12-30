"""Two unnumbered external shells in the bend north of Zhen A.
No interiors or technical installations are represented.
"""
from math import degrees
from geometry import rotate
from north_frame import site_xy
from health_frame import STATION,WORKS
from facade import glazed


def recess(m,a,b,c,d,pale):
    from facade import local
    import math
    n=max(2,round(math.dist(a,b)/2.92))
    glazed(m,a,b,c,d,1.42,('graphite','vision','bronze'),'alum',cross=0)
    for z in (c,d):
        m.wall('pearl',local(a,b,0.,.079),local(a,b,math.dist(a,b),.079),z-.081,z+.074,.311)
    for j in range(n+1):
        t=math.dist(a,b)*j/n
        m.wall('ivory' if pale else 'slate',local(a,b,t-.113,.113),
               local(a,b,t+.111,.113),c-.063,d+.091,.245)


def surround(p,a,b,c,d,h,light='cloud'):
    p.slab('base',a,b,c,d,-.17,0.)
    p.slab(light,a,b,c,d,0.,h-.657)
    p.slab('base',a-.073,b-.094,c+.081,d+.114,-.081,.367)
    p.slab('stone',a-.039,b-.077,c+.073,d+.088,h-.86,h-.722)
    p.slab('tar',a,b,c,d,h-.669,h-.591)
    p.slab('turf',a+.692,b+.675,c-.592,d-.758,h-.59,h-.492)
    for x,X in [(a,a+.277),(c-.277,c)]:
        p.slab(light,x,b,X,d,h-.83,h)
        p.slab('alum',x-.076,b-.051,X+.064,d+.071,h,h+.096)
    for y,Y in [(b,b+.261),(d-.26,d)]:
        p.slab(light,a,y,c,Y,h-.767,h)
        p.slab('alum',a-.104,y-.071,c+.099,Y+.075,h,h+.084)


def shutters(m,a,b,h,w=2.97):
    for x in a:
        m.box('shadow',x,b-.053,h/2,w,.131,h)
        m.box('steel',x,b-.096,h/2,w-.17,.151,h-.041)
        for f in (-1,1):
            m.box('pearl',x+(w/2-.035)*f,b-.133,h/2,.119,.192,h+.119)
        for j in range(1,int(h/.203)):
            m.box('iron',x,b-.193,.189*j+.142,w-.186,.047,.023)
        m.box('alum',x,b-.201,h+.034,w+.224,.581,.147)


def hall(p,w,d,h):
    surround(p,-w,0.,0.,d,h)
    # The short elbow, like the service court, is a plan-based estimate.
    surround(p,-w,-7.336,-w+13.043,.031,4.869,'ivory')
    recess(p,(-w+13.221,-.031),(-6.977,-.031),.826,3.155,True)
    recess(p,(-1.243,d+.043),(-w+4.417,d+.043),2.103,3.872,True)
    recess(p,(-w-.045,d-1.128),(-w-.045,3.817),.825,3.392,True)
    recess(p,(.045,2.396),(.045,d-2.633),1.116,3.707,True)
    shutters(p,[-4.339],-.046,3.126,3.451)
    shutters(p,[-w+2.647,-w+6.502,-w+10.421],-7.336,3.669,3.264)
    p.slab('pearl',-w+13.071,-.824,-.477,.079,3.561,3.882)
    for j in range(11):
        x=-42.19+j*3.946
        p.box('pearl',x,d+.134,(h-.8)/2,.218,.242,h-.81)
    # Small light roof upstand visible left of the river-end corner.
    p.slab('cloud',-12.747,3.521,-7.29,9.866,h-.63,h+2.743)
    p.slab('roof',-12.89,3.374,-7.131,10.09,h+2.735,h+2.899)
    p.slab('slate',-23.15,1.649,-22.785,d-.92,h-.621,h-.219)
    return [(-w,-7.336),(-w+13.043,-7.336),(-w+13.043,0.),(0.,0.),(0.,d),(-w,d)]


def shed(p,w,d,h):
    surround(p,-w,0.,0.,d,h)
    # Flat white east end with two staggered dark openings. The west
    # edge turns around the lower square extension in both map editions.
    for x,y,z,k in [(-4.03,3.956,1.457,.819),(-1.467,2.098,1.789,1.108)]:
        p.box('ink',x,-.036,y,k,.113,z)
        p.box('alum',x,-.143,y-z*.5,k+.216,.223,.094)
        p.box('steel',x,-.132,y,.083,.116,z)
    p.slab('ivory',-6.883,-.121,-6.249,.361,.036,h-.643)
    a,b,c=-w-11.235,2.323,13.959
    surround(p,a,b,-w+.047,c,h-1.631,'lightbrick')
    shutters(p,[a+2.946,a+8.089],b,3.318,4.14)
    recess(p,(.041,4.67),(.041,d-1.646),2.636,4.219,True)
    p.slab('cloud',-4.437,d-5.451,-1.262,d-2.097,h-.54,h+.671)
    p.slab('tar',-4.564,d-5.588,-1.176,d-1.962,h+.652,h+.825)
    return [(-w,0.),(0.,0.),(0.,d),(-w,d),(-w,c),(a,c),(a,b),(-w,b)]


def build(s):
    s.meta['bank_silhouettes']={}
    for name,label,shape,data in [('bank_hall','变电站',hall,STATION),('bank_shed','垃圾站',shed,WORKS)]:
        x,y,w,d,a,h=data
        p=s.site('05_housing',name,'北渠 · '+label+'外壳',*site_xy(x,y),deg=degrees(a))
        outline=shape(p,w,d,h)
        s.avoid(p,outline)
        m=[]
        for u,v in outline:
            i,j=rotate(u,v,a)
            m.append([x+i,y+j])
        s.meta['bank_silhouettes'][name]=m


# Pavement centre lines decoded from M2 with M1 registration at the river.
MARGIN=[(226.834,317.471),(248.64,323.595),(264.267,328.218),
        (284.66,335.133),(309.861,343.025),(366.41,361.6),(387.059,368.862)]
TURN=[(308.549,342.621),(309.982,336.293),(316.974,311.857),(320.688,303.095),
      (326.56,296.883),(329.069,292.197),(328.935,286.521),(323.877,276.238),(316.79,269.271)]


def commons(s):
    import shapely as sh
    from health_frame import ORIGIN
    from geometry import GRID,mapxy
    p=s.site('08_land','bank_site','北岸支路与沿河场院',*ORIGIN)
    x0,y0=mapxy(*ORIGIN)
    def local_outline(points):
        return sh.Polygon([rotate(x-x0,y-y0,-GRID) for x,y in points])
    walls=sh.union_all([local_outline(pts) for k,pts in s.coverage
               if k in ('bank_hall','bank_shed','clinic','clinic_annex')]).buffer(.057,quad_segs=2)
    def pave(poly,h=.039,k='walk'):
        for patch in sh.get_parts(poly.difference(walls)):
            if patch.area<.3:continue
            assert not len(patch.interiors)
            edge=list(patch.exterior.coords)[:-1]
            p.prism(k,edge,-.171,h)
            s.avoid(p,edge)
    def passage(a,r,h,k):
        path=sh.LineString(a)
        pave(path.buffer(r,cap_style=2,quad_segs=3),h,k)
    passage(MARGIN,2.945,.033,'step')
    passage(TURN,2.588,.037,'walk')
    passage([(248.681,323.68),(255.083,305.172),(260.298,289.871),
             (263.697,283.767),(270.246,275.68)],2.689,.036,'walk')
    passage([(292.7,325.228),(303.681,329.104),(310.13,313.377),
             (316.881,315.376)],1.52,.041,'walk')
    passage([(308.701,294.077),(308.62,300.311),(312.665,311.467)],1.493,.044,'step')
    passage([(292.117,311.18),(300.747,313.954),(307.725,315.571),(314.981,318.148)],
            1.447,.043,'step')
    passage([(358.387,345.696),(365.381,348.484),(368.589,349.623)],2.21,.042,'step')
    passage([(364.67,361.9),(366.671,350.986),(369.983,340.22)],2.533,.04,'walk')
    # Short apron in front of the recess on the long wing.
    pave(sh.Polygon([(322.186,300.496),(356.673,312.958),(362.871,322.057),
                     (360.453,329.121),(319.892,313.095)]),.038,'base')
    pave(sh.Polygon([(368.671,343.693),(370.989,336.162),(387.635,342.466),
                     (385.782,349.214)]),.039,'base')
    p.path('stone',[(226.18,320.5),(247.72,326.826),(264.,331.46),(309.,345.984),
                    (366.03,364.623),(387.44,372.129)],.149,.221,.087)
    # Slim screen between the campus edge and the verge of the through road.
    edge=[(227.814,329.436),(247.772,334.827),(312.7,356.267),
          (376.816,377.451),(398.441,385.213)]
    from math import dist
    from facade import local
    for a,b in zip(edge,edge[1:]):
        p.wall('base',a,b,-.169,.284,.307,.098)
        p.wall('steel',a,b,1.453,1.538,.091)
        d=dist(a,b)
        for j in range(int(d/.286)):
            q=local(a,b,.286*j)
            p.box('slate',*q,.861,.056,.059,1.244)
        for j in range(int(d/4.76)+1):
            q=local(a,b,4.76*j)
            p.box('stone',*q,.718,.312,.34,1.789)
    p.path('fern',[(228.,327.888),(245.946,332.917),(308.07,353.448),
                   (384.72,378.953)],1.751,1.137,1.014)


def verge(s,t,park):
    import shapely as sh
    from math import dist
    from facade import local
    from north_bend import xy
    p=next(p for p in s.parts if p.key=='bank_site')
    exclusion=sh.union_all([t.all_water]+[sh.Polygon(g) for k,g in s.coverage
               if k in ('bank_hall','bank_shed','bank_site','clinic','clinic_yard',
                        'clinic_annex','link_clinic')]).buffer(.846)
    def place(x,y,j,scale):
        if sh.contains_xy(exclusion,*xy([x,y])):return
        park.local(p,'tree',x,y,-.111,.741*j,k=scale,conf=[0,1,4,3][j%4],
                   mode='sapling' if j%5 else 'spec')
    a,b=(231.38,326.225),(390.171,377.169)
    for j in range(21):
        # Leave an opening in the hedge at the turn by the glazed lobe.
        if j in (9,10):continue
        place(*local(a,b,dist(a,b)*j/21,.911+1.273*(j%3)),j,.767+.154*(j%4))
    for j,(x,y) in enumerate([(265.791,308.323),(258.049,317.638),(271.774,297.897),
            (256.895,283.026),(277.772,312.25),(294.318,323.624),(306.956,333.972),
            (306.768,321.177),(301.226,306.971),(316.016,303.647),
            (327.06,282.898),(331.972,286.167),(335.419,291.067),(334.019,299.162),
            (339.124,302.659),(344.181,308.831),(350.719,314.474),(361.59,336.478),
            (365.281,334.753),(356.224,351.517),(391.924,365.119),(396.121,352.444),
            (246.882,316.759),(243.316,305.354)]):
        place(x,y,j,.743+.116*(j%5))
