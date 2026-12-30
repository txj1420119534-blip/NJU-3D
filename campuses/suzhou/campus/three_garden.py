"""Shared approaches to 14, the lakeside footway and its southern cove."""
from math import pi
import shapely as sh
from three_frame import point,part,PARAM,BASE,AX,RECESS,J,N,R,D,L,K,P
from three import cover,FLOOR,PASS,FIRST,LAST

# Huiwen Road runs between the two completed sets of buildings.
NORTH=117.08
PAVING={
    'south':[(-188.09,105.33),(-142.911,105.531),(-114.24,106.725),
             (-69.684,115.32),(-45.64,NORTH),(62.41,NORTH),(119.887,NORTH)],
    'dining_e':[(61.642,188.194),(61.661,152.655),(61.88,126.956),(62.41,NORTH)],
    'lize_w':[(119.887,NORTH),(129.257,116.866),(131.838,114.638),(132.548,110.112),(133.015,105.23)]}


def bank(poly):
    from terrain import chaikin
    line=[(110.,-22.),(182.997,-21.5),(182.929,53.28),(183.58,78.667),
          (183.22,95.286),(178.27,99.863),(158.438,101.621),
          (143.91,101.735),(138.626,105.51),(136.717,119.841),
          (123.821,130.133),(110.15,128.291)]
    return poly.difference(sh.Polygon(chaikin([point(x,y,0.)[:2] for x,y in line],2,True)))


def streets(net,key,path,width,shoulder,p):
    from terrain import chaikin
    from transport import station_points
    a=[point(x,y,0.)[:2] for x,y in PAVING[key]]
    if key=='dining_e':a[0]=path.coords[0]
    if key=='south':
        if 'quad_four' in net.s.meta:
            from four_garden import west
            a=west()+a[2:]
        else:a[0]=path.coords[0]
    path,d,A,V=station_points(chaikin(a,2),1.612)
    net.s.avoid(p,list(path.buffer(width*.5+shoulder+.154,quad_segs=4).exterior.coords))
    return path,d,A,V


def build(s):
    p=part(s,'research_3_yard','井院、步道和东街')
    def pad(x,y,u,v,h=.043,k='walk'):
        p.slab(k,x,y,u,v,-.173,h)
        cover(s,p,x,y,u,v)
    pad(-15.75,-5.252,120.817,.074,.04)
    pad(20.744,-10.316,62.414,-.082,.049,'step')
    pad(22.68,-8.332,61.22,-5.101,.052,'walk')
    pad(75.864,-12.07,86.468,.289,.048,'step')
    pad(76.185,25.446,86.262,85.111,.05,'step')
    pad(76.08,N-.302,86.424,N+3.118,.048,'step')
    pad(4.851,N,75.972,N+2.88)
    pad(9.371,FIRST-.376,76.22,FIRST+5.624)
    pad(7.878,LAST-6.826,76.22,LAST+.12)
    pad(8.02,33.31,14.667,LAST-1.4,.051,'step')
    pad(14.581,52.142,76.632,56.192,.046)
    pad(26.361,32.681,30.294,LAST-5.5,.047)
    pad(56.784,32.721,60.617,LAST-4.26,.045)
    pad(-19.924,-5.601,-12.983,N+2.593,.036)
    pad(-19.919,-9.25,86.247,-5.145,.039)
    pad(76.127,-10.123,135.287,-5.092,.037)
    pad(95.096,-5.472,131.459,RECESS+.083,.047,'step')
    # Between the last arcade pier and the existing curved sidewalk.
    pad(125.531,N-.104,129.734,115.921,.047,'stone')
    pad(131.387,-8.674,141.631,101.184,.045,'stone')
    pad(131.387,100.654,136.027,106.91,.037,'step')
    pad(128.883,50.804,144.192,62.426,.048)
    pad(131.293,6.868,181.357,15.732,.05)
    pad(141.45,15.439,181.811,91.178,.044,'step')
    pad(141.45,91.15,178.734,96.582,.047,'step')
    pad(178.714,91.15,181.288,93.991,.043)
    pad(178.619,23.514,181.921,88.142,.049)
    p.slab('base',146.993,13.996,162.155,22.573,-.121,.26)
    p.slab('lawn',147.437,14.425,161.715,22.133,.24,.308)
    p.slab('stone',146.813,13.853,162.298,14.491,.224,.418)
    for j in range(11):
        p.box('base',142.008+3.221*j,12.589,.053,.027,3.132,.009)
    for a,b in [(16.,25.61),(31.64,55.87),(61.59,74.939)]:
        for y,v in [(35.34,50.827),(58.646,76.689)]:
            p.slab('stone',a,y,b,v,-.191,.272)
            p.slab('lawn',a+.277,y+.233,b-.277,v-.233,.247,.325)
            for x in (a+.533,b-.533):
                p.slab('fern',x-.277,y+.379,x+.277,v-.379,.29,.764)
    for i in range(12):
        x=14.756+5.424*i
        p.box('base',x,30.498,.047,.028,4.674,.007)
    for j in range(7):
        for x in (37.43,62.41,PASS):
            p.box('line',x,114.716+.78*j,.051,3.828,.281,.009)


def trees(s,park):
    p=next(v for v in s.parts if v.key=='research_3_yard')
    for j,x in enumerate((148.511,160.836)):
        park.local(p,'tree',x,18.364,.276,.893*j,k=.691,mode='sapling',conf=3+j)
        park.local(p,'bench',x,23.337,.052,pi)
    for j,y in enumerate((34.488,67.281,90.626)):
        park.local(p,'human',127.931,y,.057,pi*j,conf=(j+5)%8)
    for j,(x,y) in enumerate([(19.46,38.51),(21.52,70.224),(36.125,45.11),(48.673,39.146),
                              (65.103,69.313),(69.671,41.711),(35.781,72.72),(51.02,63.51)]):
        park.local(p,'tree',x,y,.292,1.241*j,k=.78+.123*(j%5),mode='sapling',conf=j%5)
        for i in range(3):
            park.local(p,'shrub',x-1.507+i*1.218,y+2.091,.312,.827*i,
                       k=.743+.086*i,conf=i,mode='spec')
    for x,y,a in [(18.,34.177,0.),(26.871,51.61,0.),(40.19,57.528,pi),
                  (66.793,57.763,pi),(16.372,78.324,pi)]:
        park.local(p,'bench',x,y,.04,a)
    for j,(x,y) in enumerate([(20.,31.84),(54.1,55.),(79.271,42.313),(85.34,-8.3),
                              (132.781,65.),(136.24,44.885),(36.48,-7.06),(32.5,2.26)]):
        park.local(p,'human',x,y,.046,1.31*j,conf=(3*j)%8)
