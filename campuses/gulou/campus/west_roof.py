"""West Building roof. East and west elevations in NJU Archives article 10651.

Survey hypothesis: the long east pitch goes past x=0 to the rear lecture
hall peak. The high gables have round windows, like the eaves photograph.
The end bays have red painted boarding above their half hips.
"""
from math import sin, cos, tau

import bpy
from mathutils import Vector

from chapel import Plane
from chapel_roof import Mesh, UP, material, span

EAVE = 11.54
END = 29.79
HIP = 24.14
HIGH = 8.75
BACK = 3.84


def east(x,y):
    r = EAVE-x
    lip = .98*max(0,(abs(y)-HIP)/(END-HIP))**2
    # Compare both archive rooflines at a common gable width. Lower the long
    # ridges by 0.604 m, restoring 0.203 m of rise above the central bay.
    u=min(1.,max(0.,(r-6.5)/(EAVE-6.5)))
    v=min(1.,max(0.,(r-EAVE)/BACK))
    return 10.715+.419*r+.02465*r*r+lip-.604*u*u*(3-2*u)+.203*v*v*(3-2*v)


def west(x,y):
    r = x+13.99
    return 14.777+.444*r+(.03510-.401/10.15**2)*r*r+.35*(abs(y)/HIGH)**4*(1.-r/10.15)**2


def roofs(palette):
    pan,tile,crest,wood,red = [Mesh() for _ in range(5)]

    def rib(path,r):
        crest.beam([p+UP*(.5*r) for p in path],r*.87,r)
        tile.beam([p+UP*r for p in path],r*.65,r*.215)
        crest.beam([p+UP*(1.117*r) for p in path],.278*r,sides=8)

    def curl(p,s):
        # Curling ridge terminations, traced in silhouette, not sculpture scans.
        central=abs(p.y)<10
        p=p+Vector((0,-s*(.27 if central else .13),0))
        extra=.44 if central else .08
        for ratio in (1.,.70):
            off = Vector((0,-s*(1-ratio)*1.52,.35))
            arc = [p+off+Vector((0,s*.415*ratio*cos(a),(.48+.5*extra)*ratio*(1+sin(a))))
                   for a in span(-tau*.25,tau*.538,17)]
            crest.beam(arc,.155*ratio,sides=10)
        crest.beam([p+UP*.26,p+UP*(1.04+extra)],.244,.355)
        tile.beam([p+Vector((0,s*w,1.04+extra)) for w in (-.25,.22)],.136,sides=9)

    def pitch(sections,project,start,width=.227,steps=20,thick=.32):
        # Rings wind along the eave. The sloping surface is shared between
        # pans and the individual tile rolls, clipped to each hip.
        def path(u):
            return [project(u,v) for v in span(start(u),1.,steps)]

        samples = [sections[0]]
        for a,b in zip(sections,sections[1:]):
            samples.extend(span(a,b,max(1,round((b-a)/width)))[1:])
        rings = []
        for u in samples:
            line = path(u)
            ring = line+[p-UP*thick for p in reversed(line)]
            if (line[-1]-line[0]).cross(-UP).dot(project(u+.001,1.)-line[-1])<0:
                ring.reverse()
            rings.append(ring)
        pan.loft(rings)
        for i,(a,b) in enumerate(zip(samples,samples[1:])):
            line = path((a+b)/2)
            tile.beam(line,.076,sides=8)
            for p,q in zip(line,line[1:]):
                if (q-p).length>.31:
                    tile.beam([p.lerp(q,.81),p.lerp(q,.914)],.084,sides=8)
            tip = line[-1]
            axis = (tip-line[-2]).normalized()
            tile.beam([tip-axis*.058,tip+axis*.123],.089,sides=10)
            crest.beam([tip+axis*.115,tip+axis*.134],.068,sides=10)
            tile.beam([tip+axis*.134,tip+axis*.151],.034,sides=8)
            if i%2==0 and thick>.20:
                wood.beam([tip-UP*(thick+.005)-axis*1.93,
                           tip-UP*(thick+.005)-axis*.059],.118,.148)
        wood.beam([project(u,1.)-UP*(thick-.025) for u in samples],.134,.152)

    # East-facing uninterrupted slope, rear cross wing and matching hips.
    for s in (-1,1):
        for side in (-1,1):
            def point(y,t):
                x = side*EAVE*t
                return Vector((x,y,east(abs(x),y)))
            def start(y):
                if abs(y)<=HIP:
                    return 0.
                return (EAVE-END+abs(y))/EAVE
            # The cheek above the hip is separately closed with boarding.
            edge = END-.035
            rng = [HIGH,HIP,HIP+.002,edge] if s>0 else [-edge,-HIP-.002,-HIP,-HIGH]
            pitch(rng,point,start)
            rib([Vector((side*v,s*(END-EAVE+v),east(v,END-EAVE+v)))
                 for v in span(EAVE-END+HIP,EAVE,14)],.30)
            rib([Vector((side*v,s*HIP,east(v,HIP))) for v in span(0,EAVE-END+HIP,14)],.3)
        rib([Vector((0,s*y,east(0,y))) for y in (HIGH-.14,HIP+.1)],.52)
        curl(Vector((0,s*HIP,east(0,HIP))),s)

        def cheek(x,t):
            y = HIP+t*(END-HIP)
            return Vector((x,s*y,east(y-END+EAVE,y)))
        pitch([-EAVE+.059,-EAVE+END-HIP,EAVE-END+HIP,EAVE-.059],cheek,
              lambda x:max(0.,(abs(x)-EAVE+END-HIP)/(END-HIP)),steps=11)
        z = east(EAVE-END+HIP,HIP)-.269
        for x in span(-EAVE+END-HIP+.09,EAVE-END+HIP-.09,86):
            top = east(abs(x),HIP)-.181
            red.beam([Vector((x,s*y,(z+top)/2)) for y in (HIP-.32,HIP-.158)],.14,top-z)
        for side in (-1,1):
            red.beam([Vector((side*x,s*(HIP-.032),east(x,HIP)-.375))
                      for x in span(0,EAVE-END+HIP,14)],.245,.24)

    def front_peak(y,t):
        x = -BACK+(EAVE+BACK)*t
        return Vector((x,y,east(x,y)))
    def back_peak(y,t):
        x = -BACK-(13.99-BACK)*t
        return Vector((x,y,west(x,y)))
    pitch([-HIGH,HIGH],front_peak,lambda u:0.,steps=28)
    pitch([-HIGH,HIGH],back_peak,lambda u:0.,steps=21)
    apex = east(-BACK,0)
    rib([Vector((-BACK,y,apex)) for y in (-HIGH-.1,HIGH+.1)],.55)
    for s in (-1,1):
        curl(Vector((-BACK,s*HIGH,apex)),s)
        rib([front_peak(s*HIGH,u) for u in span(0,.255,13)],.32)
        rib([back_peak(s*HIGH,u) for u in span(0,1,19)],.34)
        # Exposed cheek of the upper lecture hall, including its oculus.
        f = Plane(0,(HIGH-.198)*s,0,s)
        for p in (front_peak,back_peak):
            for i in range(18):
                a,b = p(s*HIGH,i/18),p(s*HIGH,(i+1)/18)
                left,right = sorted((-s*a.x,-s*b.x))
                if p==front_peak and i>=5:
                    continue
                f.rect('brick3',left,right,9.10,max(a.z,b.z)-.231,-.36,0)
            for j in range(3):
                line = [p(s*HIGH,t) for t in span(0,1 if p==back_peak else .256,24)]
                for a,b in zip(line,line[1:]):
                    f.strip('stone',(-s*a.x,a.z-.39-j*.18),(-s*b.x,b.z-.39-j*.18),
                            .084,.002,.119)
        u,z = s*7.4,16.45
        def disc(t):
            return [(u+t*cos(a),z+t*sin(a)) for a in span(0,tau,49)[:-1]]
        f.prism('carve',disc(1.18),.001,.14)
        f.prism('rail',disc(1.07),.137,.21)
        f.prism('reflection',disc(.95),.209,.225)
        for i in range(-2,3):
            reach = (.95**2-(.33*i)**2)**.5
            f.rect('red',u+i*.33-.022,u+i*.33+.022,z-reach,z+reach,.223,.255)
            f.rect('red',u-reach,u+reach,z+i*.33-.022,z+i*.33+.022,.223,.255)
        f.finish('lecture_gable_'+str(s),palette)

    # Close rising corners and the backs of the three returning eaves.
    for s in (-1,1):
        for side in (-1,1):
            for y0,y1 in zip(span(HIP,28.49,12),span(HIP,28.49,12)[1:]):
                top = east(10.14,y1)-.252
                a,b = (Vector((side*10.09,s*y,(10.95+top)/2)) for y in (y0,y1))
                wood.beam([a,b],.18,top-10.95)
        top = east(EAVE+28.48-END,28.48)-.245
        wood.beam([Vector((x,s*28.45,(top+10.95)/2)) for x in (-10.15,10.15)],.15,top-10.95)
    wood.beam([Vector((-12.71,y,15.343)) for y in (-8.59,8.59)],.235,.362)

    # The small tiled hood is carried by the entrance stone surround.
    def canopy(y,t):
        x = 10.85+.857*t
        return Vector((x,y,6.222-.89*t+.268*t*t+.111*(abs(y)/2.91)**3))
    def rear(y,t):
        x = 10.85-.793*t
        return Vector((x,y,6.222-.89*t+.268*t*t+.111*(abs(y)/2.91)**3))
    for p in (canopy,rear):
        pitch([-2.916,2.916],p,lambda u:0,steps=4,thick=.147)
        for s in (-1,1):
            rib([p(s*2.91,t) for t in span(0,1,8)],.16)
    rib([canopy(y,0) for y in (-2.93,2.93)],.237)
    for s in (-1,1):
        crest.beam([canopy(s*y,0)+UP*h for y,h in [(2.58,.196),(2.9,.25),(2.93,.45),(2.74,.494)]],
                   .096,sides=9)
    for part,name,rgb,roughness in (
        (pan,'pan',(.04,.042,.047),.57),(tile,'roll',(.046,.054,.064),.42),
        (crest,'ridge',(.068,.076,.083),.54),(red,'board',(.25,.047,.028),.69),
        (wood,'rafter',(.118,.044,.023),.61)):
        part.emit(name,material(name,rgb,roughness))
