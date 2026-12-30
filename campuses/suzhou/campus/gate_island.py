"""Twin gatehouses and traffic island at 44. Local X points out to the bridge.

The two kerbs, road hatch, masonry return, fully glazed end and barrier
are geometry. Lamp heads, housings and turnstiles are schematic.
"""
from math import cos,sin,pi,atan2
from gate_frame import (AXIS_Y as Y, END,FLAT,ROAD,LIGHT,BRICK,OFFSET,TOP,
                        GLASS,RETURN,EAVE,ARM_X,ARM_Y,ARM_Z,TIP)
from geometry import rect,lerp,rotate,wing
from plants import STEM
from facade import glazed
import signs


def rounded(a,b,y,d,r):
    """Counterclockwise outline with four circular shoulders."""
    pts=[]
    for j,(x,u) in enumerate([(b-r,y+d-r),(a+r,y+d-r),(a+r,y-d+r),(b-r,y-d+r)]):
        for i in range(10):
            t=pi/2*(j+i/9)
            pts.append((x+r*cos(t),u+r*sin(t)))
    return pts


TREES=((35.813,12.344),(49.402,12.126),(53.387,13.292))


def planter(side,inner):
    # M1 shows the green strip narrowing along the bridge. F42 shows
    # the south island continuing beyond the lamp, out of the camera.
    if side>0:
        if inner:return rounded(34.319,54.937,Y+11.91,2.536,1.137)
        return rounded(34.156,55.102,Y+11.91,2.693,1.287)
    left=rounded(34.156,55.102,Y-11.91,2.693,1.287)[10:30]
    outline=left+[(52.11,42.397),(54.94,42.566),(57.46,43.451),
                  (60.18,44.674),(63.081,46.113),(65.891,47.518),
                  (66.06,47.641),(66.061,47.803),(65.947,47.968),
                  (65.63,48.018),(62.47,47.786),(60.18,47.713),
                  (52.03,47.783)]
    if not inner:return outline
    import shapely as sh
    return list(sh.Polygon(outline).buffer(-.154,quad_segs=4).exterior.coords)[:-1]


def raised_islands():
    """World footprints of the two planted surfaces above the bridge deck."""
    import shapely as sh
    return sh.union_all([sh.Polygon([wing(x,y) for x,y in planter(k,True)]) for k in (-1,1)])


def inventory(s,park):
    """Keep the six braced trees and ten shrubs in the detached gate.

    Capture real source indices after the passes which prune roadside plants.
    No mesh duplication or relocation in the master.
    """
    import numpy as np
    import shapely as sh
    islands=raised_islands()
    ranges={}
    counts=[0,0]
    for key,p in park.kind.items():
        if not key.startswith(('leaf_','shrub_')) or not p.transforms:continue
        xy=np.asarray(p.transforms)[:,:2]
        ids=np.flatnonzero(sh.contains_xy(islands,*xy.T))
        if not len(ids):continue
        if not np.all(np.diff(ids)==1):raise ValueError(('split gate range',key,ids))
        ranges[key]=[int(ids[0]),int(ids[-1])+1]
        counts[int(key.startswith('shrub_'))]+=len(ids)
    if counts!=[6,10]:raise ValueError(('gate garden inventory',counts))
    s.meta['gate_planting']=ranges


def approach(p):
    p.slab('step',28.,34.,61.2,80.,-.191,.008)
    # Carry the yellow grid only to the median nose. Keep the north
    # pedestrian crossing separate. End pavement and grass at the kerb.
    join=END+.33
    p.slab('asphalt',join,Y-ROAD,60.21,Y+ROAD,-.097,.045)
    p.slab('step',33.04,Y-ROAD,join,Y+ROAD,-.113,.053)
    p.prism('stone',rounded(39.28,END,Y,FLAT+.654,.654),.051,.128)
    p.prism('lawn',rounded(39.42,END-.139,Y,FLAT+.515,.515),.099,.137)
    p.prism('alabaster',rounded(39.09,END+.19,Y,FLAT+.844,.844),.05,.063)
    for i in range(12):
        x=39.61+i*1.016
        for k in (-1,1):
            p.box('stone',x,Y+k*6.98,.0545,.014,4.17,.003)
    for k in (-1,1):
        for h in (5.32,6.34,7.36,8.38):
            p.box('alabaster',42.36,Y+k*h,.0542,18.954,.019,.0024)
    # The hatch on the dark approach is independent of the pale paver joints.
    left,right=join+.157,60.077
    w=4.429
    p.path('ochre',rect((left+right)/2,Y,right-left,2*w),.105,.006,.05,True)
    for k in (-1,1):
        for i in range(-4,5):
            b=i*2.188
            # y=k*(x-xmid)+b, clipped to the painted rectangle.
            mid=(left+right)/2
            lo=max(left,mid-w-b)
            hi=min(right,mid+w-b)
            if hi>lo+.113:
                p.wall('ochre',(lo,Y+k*(lo-mid+b)),(hi,Y+k*(hi-mid+b)),
                       .044,.048 if k<0 else .049,.122)
    for k in (-1,1):
        p.slab('stone',join-.048,Y+k*9.24,join+.36,Y+k*8.86,.033,.057)
        for i in range(6):
            p.box('iron',join-.01+i*.064,Y+k*9.062,.057,.022,.291,.005)


def booth(p,side):
    """Stepped volumes, narrow mortar bands, recessed ceiling and corner glazing."""
    def y(h):return Y+side*h
    back=37.39
    face=46.659
    far=14.52
    p.slab('stone',back-.14,y(9.891),face+.116,y(far+.18),.022,.193)
    p.slab('roof',back-.047,y(OFFSET),GLASS+.138,y(far+.064),3.736,TOP)
    p.slab('alabaster',back-.116,y(OFFSET-.059),GLASS+.217,y(far+.136),TOP,TOP+.072)
    p.slab('slate',back+.047,y(OFFSET+.2),GLASS+.081,y(far-.085),TOP+.072,TOP+.095)
    p.slab('iron',GLASS-.12,y(RETURN),face+.121,y(far+.027),EAVE-.189,EAVE)
    p.slab('slate',GLASS-.119,y(RETURN+.088),face+.077,y(far-.034),EAVE,EAVE+.037)
    p.slab('graphite',back,y(OFFSET+.513),GLASS+.07,y(OFFSET+.605),.19,3.75)
    p.slab('graphite',back,y(far-.31),GLASS+.07,y(far-.226),.19,3.75)
    p.slab('inside',GLASS-.091,y(OFFSET+.432),GLASS+.016,y(far-.268),.17,3.75)
    for j in range(5):
        u=BRICK+(j-2)*1.336
        # Alternate stretcher courses in front of a narrow recessed core.
        p.box('lightbrick',u,y(OFFSET+.296),2.051,.511,.562,3.849)
        for i in range(28):
            x=u+(.035 if i%2 else -.035)
            p.box('bluebrick' if (i+2*j)%11==0 else 'lightbrick',
                  x,y(OFFSET+.224),.264+.133*i,.506,.461,.118)
        p.box('limestone',u,y(OFFSET+.267),.217,.574,.604,.181)
        p.box('lightbrick',u,y(far-.146),2.055,.522,.424,3.77)
    for lo,hi in [((GLASS,y(RETURN)),(face,y(RETURN))),
                  ((face,y(RETURN)),(face,y(far))),
                  ((face,y(far)),(GLASS,y(far)))]:
        glazed(p,lo,hi,.192,EAVE-.11,1.342,'green17','iron',cross=0,mull=.061)
        p.wall('anodized',lo,hi,.865,.928,.082)
        p.wall('iron',lo,hi,2.87,2.94,.084)
    p.box('pearl',face+.061,y(RETURN+1.441),1.22,.041,.048,.354)
    p.slab('anodized',back,y(OFFSET+.32),back+.161,y(far-.13),.146,3.801)
    for i in range(6):
        p.box('alum',back-.015,y(10.642+i*.665),1.967,.069,.057,3.649)
    p.slab('stone',back-.244,y(9.955),GLASS+.133,y(far+.063),.051,.166)


def barrier(p,k):
    def y(h):return Y+k*h
    x=ARM_X
    # Rigid support at the end of the painted arm.
    p.box('charcoal',x,y(ARM_Y),.587,.486,.439,1.049)
    p.box('iron',x,y(ARM_Y),1.105,.546,.452,.086)
    p.cylinder('alum',x+.161,y(ARM_Y),.432,.508,.097,12)
    p.slab('line',x-.047,y(TIP),x+.046,y(ARM_Y+.074),ARM_Z-.048,ARM_Z+.048)
    for j in range(6):
        p.box('scarlet',x,y(TIP+.214+j*.707),ARM_Z,.101,.264,.1)
    for u in (x-1.068,x+.939):
        p.cylinder('iron',u,y(9.394),.052,.181,.127,10)
        p.cylinder('charcoal',u,y(9.394),.143,1.209,.034,9)
        p.box('line',u,y(9.394),1.192,.142,.452,.117)
        p.box('slate',u+.072,y(9.394),1.185,.026,.429,.061)
    # Simplified light-coloured exterior fixtures. No functional hardware.
    xx=x+1.783
    p.cylinder('stone',xx,y(9.67),.078,.222,.193,12)
    p.cylinder('alum',xx,y(9.67),.204,1.326,.107,12)
    p.cylinder('pearl',xx,y(9.67),1.315,2.168,.067,10)
    p.box('pearl',xx,y(9.67),2.084,.114,.549,.086)
    for j in (-1,1):
        p.tube('pearl',(xx-.12,y(9.67+j*.193),2.206),
               (xx+.223,y(9.67+j*.265),2.156),.112,n=12)
        p.box('slate',xx+.222,y(9.67+j*.265),2.156,.067,.145,.141)


def access(p,k,park):
    def y(h):return Y+k*h
    p.prism('stone',planter(k,False),-.07,.108)
    p.prism('lawn',planter(k,True),.079,.12)
    for x,h in ((LIGHT,5.036),(35.44,4.936)):
        a=ROAD+.427
        p.cylinder('stone',x,y(a),.089,.192,.206,12)
        p.box('gunmetal',x,y(a),(h+.141)*.5,.184,.142,h-.141)
        p.box('gunmetal',x-.549,y(a),h,1.264,.152,.104)
        p.box('opal',x-.844,y(a),h-.065,.616,.109,.035)
    for i in range(5):
        park.local(p,'shrub',36.554,y(10.038+i*.91),.12,2*i,k=.58,conf=i)
    for x,h in TREES:
        turn=k+x
        scale=.805
        park.local(p,'tree',x,y(h),.12,turn,k=scale,mode='spec')
        # The upper fixing follows the curved stem at a world height of 1.948 m.
        u,v=STEM[1:3]
        a,b,_=lerp(u,v,((1.948-.12)/scale-u[2])/(v[2]-u[2]))
        dx,dy=rotate(a*scale,b*scale,turn)
        X,V=x+dx,y(h)+dy
        p.cylinder('gunmetal',X,V,1.906,1.989,.111,14)
        for j in range(3):
            a=atan2(dy,dx)+j*2*pi/3
            p.beam('oak',(x+1.007*cos(a),y(h)+1.007*sin(a),.117),
                   (X+.106*cos(a),V+.106*sin(a),1.948),.048)
    # Take the pedestrian gates at 1.603 m centres along each outer pavement.
    for j in range(4):
        d=15.327+1.603*j
        p.box('alabaster',41.086,y(d),.479,2.617,.263,.953)
        p.box('anodized',41.086,y(d),.968,2.724,.281,.093)
        p.box('green17',41.811,y(d),1.026,.364,.223,.047)
        for x in (39.762,42.414):
            p.box('iron',x,y(d),.543,.033,.205,.661)
    for j in range(3):
        p.cylinder('steel',43.316,y(16.905+j*1.603),.008,.815,.079,10)
        p.cylinder('alum',43.316,y(16.905+j*1.603),.707,.771,.087,10)


def build(s,park):
    p=s.east('east_gate','东门 | 门岗与分车岛',tags=(44,))
    approach(p)
    for side in (-1,1):
        booth(p,side)
        access(p,side,park)
        barrier(p,side)
    signs.boulder(s,Y)
    s.avoid(p,rect(48.,Y,39.2,45.))
