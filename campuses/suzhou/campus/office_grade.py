"""Terrace, two street levels and the lower storey below the side arms.

V124 shows the curved island, stair and retaining edge. The accessible
switchback, road profile and lower side openings are editable estimates.
"""
from math import pi, sin, cos
import shapely as sh
from civic import OFFICE, PODIUM
from geometry import rect, SCALE, uv
from facade import glazed, red_bays
from signs import relief
from contour import extrude

LOW=.037-PODIUM
HIGH=.039
AXIS=-87.016
UPPER=-92.416



def arm(p,k,x,ya,yb):
    y=(ya+yb)/2
    # Three levels to the court. A fourth register appears below the
    # terrace on the road side and on both end walls of the wing.
    p.slab('inside',x-9.52,ya+.379,x+9.52,yb-.412,LOW,1.014)
    p.slab('step',x-10.263,ya-.59,x+10.263,yb+.44,LOW-.39,LOW)
    p.slab('walk',k*38.82,ya+.17,k*42.64,yb-.55,LOW-.32,1.131)
    p.slab('base',k*38.93,yb-.68,k*43.9,-2.112,LOW-.245,1.124)
    red_bays(p,(x+9.798*k,y-26.16*k),(x+9.798*k,y+26.16*k),LOW,1,4.035,
             4.588,.518,'lightbrick',openings=13,style='tower',cap=False)
    p.box('coalbrick',x+9.819*k,y,.962,.718,59.984,.299)
    for side in (-1,1):
        a=x+9.928*side
        p.box('gunmetal',a,y,5.107,1.321,11.61,10.28)
        for z in ((-3.271,1.03,5.777) if side==k else (1.152,5.777)):
            glazed(p,(a+side*.714,y-5.42),(a+side*.714,y+5.42),z,z+3.857,
                   1.13,'greyblue','oxblood',cross=2)
            p.box('slate',a+side*.696,y,z+3.901,.917,11.55,.721)
        p.box('gunmetal',a+side*.967,y,1.089,2.15,12.34,.322)
    for side,Y in [(1,yb),(-1,ya)]:
        for sign in (-1,1):
            p.box('dovebrick',x+sign*7.452,Y,4.73,3.46,.855,17.262)
            p.box('limestone',x+sign*7.452,Y+side*.42,5.134,3.236,.202,17.265)
            p.box('gunmetal',x+sign*7.453,Y+side*.16,13.883,3.72,1.321,.224)
            p.box('slate',x+sign*9.374,Y-side*.941,5.58,1.04,2.227,18.687)
            p.box('oxblood',x+sign*9.349,Y-side*.335,4.967,.321,1.83,17.215)
        for i,(lo,hi) in enumerate(((LOW,.97),(1.28,5.436),(5.92,9.86),(10.33,14.613))):
            glazed(p,(x-5.943,Y+side*.149),(x+5.943,Y+side*.149),lo,hi,
                   1.13,'greyblue','oxblood',cross=2)
            if i:
                p.box('slate',x,Y+side*.457,lo-.08,11.779,1.019,1.424)
                for j in range(6):
                    p.box('steel',x,Y+side*.981,lo-.702+.251*j,11.676,.057,.042)
        p.box('gunmetal',x,Y+side*.336,14.661,18.611,1.529,.27)
        p.box('gunmetal',x,Y+side*1.399,-.715,4.481,2.883,.231)
        for j in (-1,1):
            p.box('iron',x+j*1.04,Y+side*.311,-2.37,.087,.133,3.04)
            p.box('brass',x+j*.142,Y+side*.367,-2.26,.031,.07,.784)
        p.box('walk',x,Y+side*2.954,LOW-.105,4.53,5.411,.216)


def cap(p,x,y,u,v,top=HIGH,h=1.15):
    p.beam('base',(x,y,top+.155),(u,v,top+.155),.304,.441)
    p.rail((x,y,top),(u,v,top),h,1.381,'gunmetal')


def signage(p):
    # Offset a pair of straight lines to build the rounded median.
    centre=sh.LineString([(-18.164,AXIS),(18.164,AXIS)])
    island=centre.buffer(2.937,quad_segs=18)
    ring=centre.buffer(7.826,quad_segs=18)
    extrude(p,'asphalt',ring.difference(island),-.073,.026)
    extrude(p,'stone',island,-.084,.166)
    extrude(p,'moss',island.buffer(-.213),.151,.191)
    relief(p,'oxblood','stone',0.,AXIS+1.37,.337,.159,4.07,2.14,horizontal=True)
    relief(p,'redwood','english',0.,AXIS-1.347,.332,.148,.926,2.438,
           source='civic-signs.json',horizontal=True)
    for k in (-1,1):
        x=k*16.53
        p.cylinder('earth',x,AXIS,.169,.236,1.185,24)
        p.circlewall('limestone',x,AXIS,1.214,1.214,.133,.177,.294,n=23)
    return ring


def east_approach(q):
    # Meet the preserved OSM point on the west campus perimeter. The top
    # and toe landings flatten before they reach the junctions.
    from transport import observed
    u,v=uv(*observed(1596831415)[24])
    end=(u-OFFICE[0])*SCALE
    end_y=(OFFICE[1]-v)*SCALE
    toe=-PODIUM-.04173
    start=31.22
    w=3.523
    pts=[]
    for j in range(21):
        t=j/20.
        x=start+t*(end-start)
        y=UPPER+(end_y-UPPER)*t
        f=(t*t/.2 if t<.1 else .9-(1-t)**2/.2 if t>.9 else t-.05)/.9
        pts.append((x,y,.027+(toe-.027)*f))
    assert abs(pts[-1][2]-toe)<1e-6 and all(
        0<((p[2]-r[2])/(r[0]-p[0]))<.087 for p,r in zip(pts,pts[1:]))
    for i,((a,b,c),(u,v,h)) in enumerate(zip(pts,pts[1:])):
        for k in (-1,1):
            # Both strips retain the same centre vertex as the perimeter.
            poly=[(a,b),(u,v),(u,v+k*w),(a,b+k*w)]
            q.inclined('asphalt',poly,[c,h,h,c],4.379)
            q.beam('stone',(a,b+k*w,c+.039),(u,v+k*w,h+.039),.24,.14)
            if i<=16:
                q.rail((a,b+k*w,c),(u,v+k*w,h),1.142,1.65,'iron')
                q.beam('base',(a,b+k*w,c-.456),(u,v+k*w,h-.456),.279,1.021)
        if i%2==0:q.beam('line',(a,b,c+.014),(u,v,h+.014),.071,.007)


def ramp(p):
    # Two returns below the court with four intermediate rest landings.
    for j,(direction,y) in enumerate(((1,-103.74),(-1,-99.84))):
        X=[-34.78,-21.982,-20.29,-7.496,-5.804,7.]
        H=[0.,1.,1.,2.,2.,3.]
        for i,(x,u) in enumerate(zip(X,X[1:])):
            c=LOW+(HIGH-LOW)*(.5*j+(H[i] if direction>0 else 3.-H[i])/6)
            h=LOW+(HIGH-LOW)*(.5*j+(H[i+1] if direction>0 else 3.-H[i+1])/6)
            p.inclined('walk',[(x,y-1.716),(u,y-1.716),(u,y+1.716),(x,y+1.716)],
                       (c,h,h,c),4.39)
            for side in (-1,1):
                a,b=(x,y+1.704*side,c),(u,y+1.704*side,h)
                p.beam('step',a,b,.193,.336)
                p.rail(a,b,.984,1.79,'gunmetal')
    mid=(HIGH+LOW)/2.
    p.slab('stone',7.,-105.456,10.651,-98.124,LOW-.32,mid)
    for x,y,u,v in [(7.,-105.44,10.651,-105.44),(10.651,-105.44,10.651,-98.14),
                    (10.651,-98.14,7.,-98.14)]:cap(p,x,y,u,v,mid)
    p.slab('walk',-39.43,-101.64,-34.78,-96.117,LOW-.41,HIGH)
    cap(p,-39.29,-101.51,-34.84,-101.51)
    cap(p,-39.29,-101.51,-39.29,-92.23)
    cap(p,-34.89,-98.21,-34.89,-96.01)
    p.slab('walk',-48.2,-105.61,-34.78,-102.04,LOW-.41,LOW)
    for x in (-36.1,-24.7,-13.1,-1.5,10.98):
        p.box('iron',x,-105.514,LOW+1.812,.136,.122,3.635)
        p.box('opal',x,-105.514,LOW+3.714,.215,.218,.352)


def frontage(s,park,part):
    p=part(s,'office_access','校名岛、上层环路与西侧大台阶')
    ring=signage(p)
    # Leave the fall under the front steps and keep the ramp threshold clear.
    piazza=sh.box(-39.43,-96.117,31.22,-74.76)
    piazza=sh.union(piazza,sh.box(29.871,-88.89,38.96,-74.76))
    piazza=sh.union(piazza,sh.box(-38.968,-75.62,38.968,-70.607))
    extrude(p,'walk',piazza.difference(ring),LOW-.287,.018,edge='base')
    apron=sh.Polygon([(18.164,AXIS-2.94),(23.32,AXIS-.918),(31.22,UPPER+3.523),
                       (31.22,UPPER-3.523),(18.164,AXIS-7.81)])
    extrude(p,'asphalt',apron.difference(ring),-.107,.027)
    for k in (-1,1):
        park.local(p,'tree',k*16.53,AXIS,.252,k*.324,k=.536,conf=0,mode='sapling')
        for j in range(4):
            p.cylinder('gunmetal',k*(20.143+1.751*j),-79.267,.023,.679,.081,10)
    # Broad western steps. The centre rest is on the actual collision mesh.
    mid=(HIGH+LOW)/2.
    p.stair('step',-49.779,-86.931,LOW,4.26,9.725,mid-LOW,12,0.,'stone')
    p.slab('walk',-45.519,-91.7935,-43.69,-82.0685,LOW-.17,mid)
    p.slab('base',-43.69,-91.79,-39.43,-82.072,LOW-.17,mid)
    p.stair('step',-43.69,-86.931,mid,4.26,9.725,HIGH-mid,12,0.,'stone')
    for y in (-91.678,-86.931,-82.184):
        for (a,c),(b,d) in zip([(-49.779,LOW),(-45.519,mid),(-43.69,mid)],
                              [(-45.519,mid),(-43.69,mid),(-39.43,HIGH)]):
            p.rail((a,y,c),(b,y,d),1.122,1.65,'gunmetal')
    cap(p,-39.29,-92.23,-39.29,-91.894)
    cap(p,-34.89,-96.01,31.05,-96.01)
    cap(p,-39.29,-81.96,-39.29,-76.08)
    cap(p,38.82,-88.84,38.82,-75.45)
    cap(p,31.29,-88.84,38.82,-88.84)
    cap(p,-39.27,-76.08,-41.448,-74.921)
    for i in range(4):
        x=-39.599
        y=-93.954
        p.box('dovebrick',x,y,LOW+.658+i*.842,.404,3.993,.821)
        p.box('stone',x-.073,y,LOW+1.081+i*.842,.341,4.047,.057)
    p.box('dovebrick',-40.264,-96.58,LOW+.362,1.19,8.934,.744)
    p.box('stone',-40.264,-96.58,LOW+.737,1.313,9.163,.179)
    p.box('earth',-40.264,-96.58,LOW+.779,.986,8.913,.122)
    for j in range(9):
        park.local(p,'shrub',-40.261,-92.609-j*.986,LOW+.827,.482*j,k=.617,conf=j%4)
    park.local(p,'bench',-41.7,-96.63,LOW,-pi/2)
    for i in range(8):
        x=-38.49+3.061*(i%2)
        y=-93.34-i//2*.631
        park.local(p,'shrub',x,y,.028,i*.54,k=.67,conf=i%4)
    ramp(p)
    for x,y,z,a in [(-37.6,-80.72,.018,2.1),(-34.12,-84.62,.018,.931),
                    (-14.86,-92.54,.027,4.22),(6.24,-99.96,mid,1.2)]:
        park.local(p,'human',x,y,z,a)
    s.avoid(p,rect(0,-88.476,78.91,25.114))
    s.avoid(p,rect(-15.,-102.3,59.35,10.88))
    access=part(s,'office_rise','东环路接校内高台')
    east_approach(access)
    s.avoid(access,rect(57.7,-92.16,54.89,8.41))
    base=part(s,'office_apron','两翼低区首层与下层广场')
    extrude(base,'walk',sh.Polygon([(-66.34,-76.02),(-39.68,-76.02),(-39.68,-81.81),
        (-49.81,-81.81),(-49.81,-92.087),(-39.68,-92.087),(-39.68,-105.86),
        (-55.13,-105.86),(-66.34,-96.15)]),LOW-.511,LOW-.008)
    # Bridge the 30 mm construction joint at the foot of the broad stair.
    base.slab('step',-53.36,-92.081,-49.779,-81.84,LOW-.29,LOW)
    base.slab('step',-48.118,-105.481,-34.782,-102.13,LOW-.23,LOW+.005)
    base.slab('walk',44.11,-85.66,69.87,-75.48,LOW-.43,LOW-.01)
    for k in (-1,1):
        for i in range(6):
            a=k*(41.54+i*4.63)
            if 47.<abs(a)<57.:continue
            park.local(base,'tree',a,-78.956,LOW-.011,i*.917,k=.673,conf=i%4)
        for y in (-18.79,-36.4,-60.77):
            park.local(base,'tree',k*64.52,y,LOW-.123,.717*y,k=.658,conf=1,mode='sapling')
        park.local(base,'human',k*51.78,-81.3,LOW-.006,k*.537,conf=4)
        s.avoid(base,rect(k*52.53,-81.33,26.25,10.64))
    s.avoid(base,rect(-54.21,-95.31,25.45,17.62))
