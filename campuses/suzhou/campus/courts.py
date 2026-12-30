"""East courtyards and elevated gardens. Speculative planting, evidence-led volumes."""
from math import pi, sin, cos
from geometry import rect, wing, AXIS, lerp, arc
from nanyong import COURTS
import mountain
import court_plants
from ridge import SEATS,height,west as roof_edge,trail


def garden(s,park):
    p=s.east("court_paths","南雍楼 | 三园两庭及学院座凳")
    mountain.planting(p,park)
    from east_mid import garden as middle
    middle(s,park)
    # The central light well is part of ridge.py. Keep the wings' five
    # smaller planted courts independent of the long central approach.
    for i,(key,x,y,z) in enumerate(COURTS[:5]):
        west=i<3
        x0,x1=(-49.25,-31.25) if west else (18.2,42.)
        y0,y1=y-8.9,y+8.9
        p.slab("walk",x0,y0,x1,y1,-.18,-.009)
        s.avoid(p,rect((x0+x1)/2,y,x1-x0,18))
        if i==1:
            import bamboo
            bamboo.garden(s,park)
            continue
        p.slab("stone",x0,y-.97,x1,y+.97,-.03,.012 if i==2 else .017)
        if i==0:
            court_plants.brook(p,park,y)
        elif i==3:
            court_plants.planted(p,park,i,x0,x1,y)
        elif i==2:
            # The low west wing ends 30 mm above this court. Bridge
            # both the height change and the narrow construction joint.
            p.inclined('step',[(-49.56,-97.316),(-48.56,-97.316),
                               (-48.56,-94.686),(-49.56,-94.686)],
                       [.024,-.008,-.008,.024],.126)
            court_plants.leisure(p,park,x0,x1,y)
        elif i==4:
            court_plants.study(p,park,x0,x1,y)
        park.local(p,"human",(x0+x1)/2+3.44,y+.694,.019,i*.88)
    east=s.east("ridge_furniture","南雍楼 | 空中步道花池与树池护栏",level=1)
    park.local(east,"tree",8.73,-79.72,-4.766,1.18,k=.88,conf=3,mode='spec')
    for j in range(12):
        x=7.41+(j%2)*2.1+.39*sin(.91*j);y=-72.63-1.863*(j//2)
        park.local(east,"shrub",x,y,-4.76,j*.51,k=.85,conf=(j%3)*2,mode='spec')
        park.local(east,"reed",x+.74,y-.49,-4.763,j*.43,k=.7)
    park.local(east,'seated',11.98,-81.63,-4.907,0,conf=4)
    park.local(east,'seated',4.87,-104.227,1.4015,pi/2,k=.932,conf=2)
    for i,(x,y,z) in enumerate(s.meta.get('atrium_trees',[])):
        if i in (0,1,3):
            park.local(east,'seated',x+2.27,y+.14,.002,-.12,conf=i*2%5)
            if i==0:park.local(east,'seated',x+2.27,y-1.09,.002,.198,conf=1)
        if i in (2,4):park.local(east,'seated',x-2.31,y+1.13,0,pi,conf=i)

        park.local(east,"tree",x,y,z,i*.71,k=.405 if i<5 else .35,conf=i%3,mode='spec')
        for j in range(8):
            a=j*pi/4
            park.local(east,"shrub",x+1.053*cos(a),y+1.926*sin(a),z,.8+j,
                       k=.705,conf=(i+j)%4,mode='spec')
    import moon
    moon.populate(east,park,s.meta)
    # Inhabit the lobby and gallery with small groups at the side of paths.
    # Face inwards from the inner edge of the curved seat. The high plinth
    # is recessed behind the feet. Keep the centre table clear.
    for a,c in [(2.37,2),(3.101,1),(3.805,3)]:
        park.local(east,'seated',-6.74+1.814*cos(a),-17.05+1.955*sin(a),0,a-pi,conf=c)
    for x,y,z,t,c in [(-4.12,-12.18,.001,-1.01,7),(-3.43,-13.32,.001,2.14,1),
                      (-5.87,-49.25,5.26,.02,5),(9.31,-27.765,5.25*13/32,0,4)]:
        park.local(east,'human',x,y,z,t,conf=c)
    for i,(x,y,z,id) in enumerate(s.meta.get('roof_trees',[])):
        for j in range(6):
            a=j*pi/3
            park.local(east,"shrub",x+.98*cos(a),y+1.19*sin(a),z,i*.66+j,k=.57,mode='spec')
        scale=.68 if x>10 else .65
        if y==-46:scale=.47
        park.local(east,"tree",x,y,z-.06,i*.46,k=scale,conf=i%4,mode='spec')
    for i,d in enumerate((19,27,44,56,75,92,112,119)):
        x=2.81 if i%2 else roof_edge(d)+1.24
        if abs(x-trail(d))<1.58:x=.15
        if any(abs(x-X)<2.1 and abs(d+Y)<3.08 for X,Y,Z,K in s.meta['roof_trees']):continue
        z=height(d)
        if d in SEATS:
            # Put the long sides on a contour. A horizontal seat cannot
            # bear on a single peg 830 mm from both support brackets.
            x=SEATS[d]
            def grass(v):
                n=int(v//2)*2
                return height(n)+(height(n+2)-height(n))*(v-n)*.5
            ends=[grass(d+u) for u in (-.421,0,.421)]
            top=max(ends)+.032
            east.slab('limestone',x-1.142,-d-.421,x+1.142,-d+.421,min(ends)-.047,top)
            park.local(east,"bench",x,-d,top,0)
        else:
            park.local(east,"light",x,-d,z,0,k=.78)
            east.cylinder("slate",x,-d,z-.38,z+.052,.25,9)
    for u,v,z,t in [(2.48,-26,0,1.8),(-3.51,-19.7,0,2.4),(.6,-51,0,-1.2),
                    (-.07,-53,0,2.3),(1.5,-93,0,1.8),(-7.,-38.6,0,1.7),
                    (33,-83.71,.019,2.4),(-4.21,-119,height(119),-.518),
                    (-3.42,-62.279,height(62.279)+.055,-.391)]:
        park.local(east,'human',u,v,z,t)
