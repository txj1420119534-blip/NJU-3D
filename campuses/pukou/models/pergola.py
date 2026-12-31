"""Spring view of the garden pergola seen from the north bend of the lane."""
from math import atan2,cos,hypot,pi,sin,sqrt,tau
from random import Random

import numpy as np
import shapely as sh

import clinic as h
import vine_walk as g


def column(c,p,x,y,az):
    with p.at(x,y,g.FLOOR,az):
        # Slightly darker concrete plinth, four straight faces and cap.
        p.box(0.,0.,.045,.234,.234,.29,"concrete")
        p.box(0.,0.,1.236,.191,.191,2.187,"retaining_mortar")
        p.box(0.,0.,2.284,.237,.228,.107,"edge")
        p.box(0.,0.,.216,.203,.203,.066,"weatherbar")
        for u in (-.066,.066):
            for v in (-.096,.096):
                p.box(u,v,1.236,.008,.004,1.958,"stone")
    c.obstacle(g.KEY,x,y,.237,.237,g.FLOOR-.17,2.744,az)


def spine(c):
    p=c.part(g.KEY,"plinth")
    base=g.footprint()
    p.prism(base,h.GRADE-.245,g.FLOOR,"edge")
    p.prism(base.buffer(-.064,join_style="mitre"),g.FLOOR,g.FLOOR+.009,"walk")
    joint=c.part(g.KEY,"joints",1)
    low=g.FLOOR+.010
    for i,(a,b) in enumerate(zip(g.OUTER,g.INNER)):
        if i in g.OMIT:continue
        joint.girder(a,b,low-.004,low,.014,"weatherbar")
    for j,edge in enumerate((g.OUTER,g.INNER)):
        sign=(-1)**j
        for i,(a,b) in enumerate(zip(edge,edge[1:])):
            a=a+.256*sign*g.INSET[i]
            b=b+.256*sign*g.INSET[i+1]
            joint.girder(a,b,low-.004,low,.021,"weatherbar")
    # Level, open connections to the clinic east lane, beneath the
    # spreading vines. Keep the two mouths slightly flared.
    q=c.part(g.KEY,"entries")
    for i,x in ((0,-569.423),(-1,-568.616)):
        a,b=g.OUTER[i],g.INNER[i]
        p0=sh.Polygon([a,b,(x,b[1]+(.24 if i==0 else -.167)),
                      (x,a[1]+(-.21 if i==0 else .182))])
        p0=p0.buffer(.144,quad_segs=4).difference(base)
        q.prism(p0,h.GRADE-.21,h.ROAD+.006,"concrete")
    p=c.part(g.KEY,"supports")
    q=c.part(g.KEY,"lintel")
    lattice=c.part(g.KEY,"purlins",1)
    beam=g.FLOOR+g.HEAD
    for side,edge in enumerate((g.OUTER,g.INNER)):
        for i,(x,y) in enumerate(edge):
            if side and i in g.OMIT:continue
            n=g.INSET[i]
            column(c,p,x,y,atan2(-n[0],n[1]))
        for i,(a,b) in enumerate(zip(edge,edge[1:])):
            u=(b-a)/np.linalg.norm(b-a)
            q.girder(a-.033*u,b+.033*u,beam,beam+.176,.189,"edge")
            q.girder(a-.042*u,b+.042*u,beam+.16,beam+.192,.202,"stone")
    for i,(a,b) in enumerate(zip(g.AXIS,g.AXIS[1:])):
        n=max(2,round(np.linalg.norm(b-a)/.548))
        for j in range(n+int(i==len(g.AXIS)-2)):
            t=j/n
            x=(1.-t)*g.OUTER[i]+t*g.OUTER[i+1]
            y=(1.-t)*g.INNER[i]+t*g.INNER[i+1]
            outward=(y-x)/np.linalg.norm(y-x)
            x-=.247*outward
            y+=.247*outward
            q.girder(x,y,beam+.188,beam+.291,.112,"concrete")
            for end,cor in ((x,outward),(y,-outward)):
                lattice.girder(end-.008*cor,end+.043*cor,beam+.209,beam+.297,.129,
                               "weatherboard")
    # Narrow pergola slats above the projecting crossbars.
    for off in (.17,.483,.811):
        edge=(1.-off)*g.OUTER+off*g.INNER
        for a,b in zip(edge,edge[1:]):
            lattice.girder(a,b,beam+.288,beam+.329,.054,"weatherbar")


def seats(c):
    p=c.part(g.KEY,"seating")
    for side,i,x,y,length,a in g.seats():
        with p.at(x,y,g.FLOOR,a):
            p.box(0.,0.,.413,length,.39,.084,"retaining_mortar")
            p.box(0.,0.,.456,length-.007,.387,.012,"wall")
            p.box(0.,0.,.353,length-.072,.187,.041,"weatherbar")
            count=3 if length>3.5 else 2
            for dx in np.linspace(-.34*length,.34*length,count):
                p.box(dx,0.,.198,.096,.246,.354,"concrete")
                p.box(dx,0.,.048,.183,.296,.077,"weatherbar")
                p.box(dx,0.,.327,.183,.328,.072,"edge")
        c.obstacle(g.KEY,x,y,length,.395,g.FLOOR-.059,.524,a)

FIBRES=("bark","trunk_ash","trunk_brown","trunk_grey","trunk_olive")
TWIGS=("trunk_brown","trunk_chalk","trunk_ash","trunk_olive","trunk_chalk")


def braid(p,r):
    """A woody rope with long shoots curling around a masonry post."""
    phase=r.uniform(-.3,.3)
    length=r.uniform(2.21,2.913)
    def axis(z):
        a=phase+z*length+.36*sin(3.32*z+.83)
        rad=.158+.062*max(0.,1.-z)**2+.047*sin(6.4*z)**2
        return rad*cos(a),rad*sin(a),z
    for i in range(4):
        pitch=r.uniform(3.1,6.733)
        tone=r.choice(FIBRES)
        def at(t):
            a=i*1.572+pitch*t+.417*cos(2.721*t)
            x,y,z=axis(t)
            return x+.046*cos(a),y+.043*sin(a),z
        last=at(-.21)
        for k in range(37):
            z=(k+1)*.079-.21
            end=at(z)
            rad=(.043 if i<2 else .026)*(1.-.506*(k/36.)**.586)
            p.tube(last,end,rad,tone,7,end=rad*.993)
            last=end
            if k not in (16,23,28) or r.random()<.425:continue
            # A cut stem changes direction at old knots.
            x,y,t=last
            a=atan2(y,x)
            cap=(x+.088*cos(a),y+.088*sin(a),t+.094)
            p.tube(last,cap,rad*.52,"trunk_ash",6,end=rad*.384)
    for i in range(4):
        z=r.uniform(1.27,1.97)
        x,y,_=axis(z)
        a=atan2(y,x)
        last=(x,y,z)
        tilt=r.uniform(-1.4,1.4)
        for j in range(8):
            t=(j+1)/8
            b=a+t*tilt
            reach=.17+.37*t*t
            end=(reach*cos(b),reach*sin(b),z+(2.773-z)*t)
            p.tube(last,end,.029-.0018*j,"trunk_brown",6,end=.027-.0018*j)
            last=end


def runner(p,r):
    """Winter growth over the beams. Twig clusters and tendrils are meshes."""
    for n in range(5):
        angle=r.uniform(-pi,pi)
        spread=r.uniform(.81,1.832)
        arch=r.uniform(.166,.739)
        drop=r.uniform(-.067,.214)
        lift=r.uniform(-.113,.184)
        origin=(r.uniform(-.163,.245),r.uniform(-.287,.302),.034)
        tint=r.choice(TWIGS)
        def point(t):
            alpha=angle+.227*sin(4.729*t+n)
            return (origin[0]+spread*t*cos(alpha),origin[1]+spread*t*sin(alpha),
                    .034+4*arch*t*(1.-t)+lift*t-drop*t**4+.083*sin(12.17*t))
        root=point(0.)
        for j in range(10):
            t=(j+1)/10.
            tip=point(t)
            p.tube(root,tip,.0216-.00171*j,tint,5,end=.01989-.00171*j)
            root=tip
            if j<1:continue
            az=angle+(-1 if j%2 else 1)*r.uniform(.669,1.422)
            width=r.uniform(.283,.609)
            dz=r.uniform(-.124,.263)
            u,v,w=tip
            last=tip
            for k in range(4):
                s=(k+1)*.25
                a=az+.234*sin(3.141*s)
                end=(u+width*s*cos(a),v+width*s*sin(a),
                     max(-.35,w+dz*s+.79*s*(1.-s)))
                mat=r.choice(TWIGS[1:])
                p.tube(last,end,.00943-.00164*k,mat,4,end=.00778-.00164*k)
                last=end
                b=a+r.choice((-1.488,-1.013,.877,1.53))
                x,y,z=end
                t=r.uniform(.141,.397)
                leaf=(x+t*cos(b),y+t*sin(b),max(-.35,z+r.uniform(-.16,.273)))
                p.tube(end,leaf,.0051,mat,3,end=.00193)
                if r.random()<.135:
                    p.oval(*leaf,.011,.016,.028,r.choice(("bud_deep","lemon","bud_warm")),4,2)
            if r.random()<.526:continue
            x,y,z=last
            # Each arced tip ends above headroom even at the edge.
            for j in range(9):
                a=az+j*.876
                u,v=.055*(1.-.048*j)*cos(a),.055*(1.-.048*j)*sin(a)
                end=(x+u,y+v,max(-.346,z-.032*j)+.028*sin(j*.416))
                p.tube(last,end,.0034,"trunk_ash",3,end=.0028)
                last=end


def vines(c):
    r=Random(67261)
    towers=[]
    shoots=[]
    for i in range(6):
        if i<3:
            twig=c.part(g.GREEN,"rope"+str(i))
            braid(twig,Random(67349+i))
            towers.append(twig)
        p=c.part(g.GREEN,"twigs"+str(i))
        runner(p,Random(67589+i))
        shoots.append(p)
    for j,edge in enumerate((g.OUTER,g.INNER)):
        for i,(x,y) in enumerate(edge):
            if j and i in g.OMIT:continue
            if i%3==(1+j)%3 and r.random()>.387:continue
            c.instance(r.choice(towers),x,y,g.FLOOR,r.uniform(0,tau),1.)
            # Rope and post share a centre. The enlarged obstacle covers both.
            c.obstacle(g.KEY,x,y,.561,.561,g.FLOOR-.05,2.733)
    for i,(a,b) in enumerate(zip(g.AXIS,g.AXIS[1:])):
        length=np.linalg.norm(b-a)
        n=max(2,round(length/.668))
        for j in range(n):
            t=(j+r.uniform(.12,.888))/n
            at=(1.-t)*a+t*b
            unit=(1.-t)*g.INSET[i]+t*g.INSET[i+1]
            for side in (-1,0,1):
                pos=at+unit*(side*.927+r.uniform(-.189,.256))
                c.instance(r.choice(shoots),*pos,g.FLOOR+g.HEAD+.291,r.uniform(0,tau),
                           r.uniform(.755,1.207))

def bed(c,s):
    from arbor import topiary
    from ball_grove import bare
    from hill_edge import lantern
    # Only a single lamp on the west edge can be located.
    p=c.part(g.GREEN,"gardenLamp")
    x,y=-566.74,75.
    z=s.z(x,y)
    with p.at(x,y,z):
        lantern(p,3.551,False)
    c.obstacle(g.GREEN,x,y,.216,.216,z-.36,3.91)
    # Red object between the inner connecting path and the wall.
    # The visible outline is consistent with a cover. Contents unknown.
    from hill_edge import covered
    u,v=-575.776,93.216
    where=s.z(u,v)
    with p.at(u,v,where):
        covered(p)
    c.obstacle(g.GREEN,u,v,.492,.484,where-.145,1.334)
    # Smaller whitewashed trees outside the long bench.
    p=c.part(g.GREEN,"gardenTree")
    bare(p,67818,True)
    r=Random(67819)
    for i,(x,y) in enumerate(g.FOREGROUND):
        z=s.z(x,y)
        c.instance(p,x,y,z,r.uniform(0,tau),r.uniform(.531,.768))
        c.obstacle(g.GREEN,x,y,.218,.218,z-.234,2.981)
    x,y=g.FLOWER
    t=np.linspace(0,tau,50,endpoint=False)
    def oval(a,b):
        return sh.Polygon(np.column_stack([x+a*np.cos(t),y+b*np.sin(t)]))
    p=c.part(g.GREEN,"planter")
    p.prism(oval(2.654,2.25),h.GRADE-.18,h.GRADE+.095,"soil")
    p.prism(oval(2.681,2.278).difference(oval(2.589,2.172)),
            h.GRADE-.121,h.GRADE+.118,"retaining_brown")
    for i in range(10):
        u=t[i*5]
        c.obstacle(g.GREEN,x+2.3*cos(u),y+1.897*sin(u),.808,1.60,h.GRADE-.133,.76,u)
    c.obstacle(g.GREEN,x,y,4.172,3.284,h.GRADE-.131,1.042)
    for i,(shade,name) in enumerate(((4,"rim"),(7,"heart"))):
        shrub=c.part(g.GREEN,name)
        topiary(shrub,Random(67821+i),shade)
        if not i:
            for angle in np.linspace(0.,tau,36,endpoint=False):
                c.instance(shrub,x+2.259*cos(angle),y+1.893*sin(angle),h.GRADE+.066,
                           r.uniform(0.,tau),r.uniform(.307,.364))
        else:
            shrub.vertices[:]=[(u,v,.737*w) for u,v,w in shrub.vertices]
            for j in range(19):
                angle=j*2.399
                reach=sqrt(j/19.)
                c.instance(shrub,x+reach*1.468*cos(angle),y+reach*1.18*sin(angle),
                           h.GRADE+.088,angle,r.uniform(.613,.822))


def shelters(c):
    # Open service bays. The number of frames follows the four visible
    # intervals of the longer run. No enclosed rooms are assumed.
    p=c.part(g.SHED,"apron")
    p.prism(sh.box(-568.537,97.71,-551.688,110.749),h.GRADE-.19,h.ROAD-.008,"concrete")
    p=c.part(g.SHED,"roof")
    q=c.part(g.SHED,"legs")
    f=c.part(g.SHED,"folds",1)
    for i,(x,y,w,l,az,n) in enumerate(g.SHELTERS):
        # The second roof falls toward the same open court as the first.
        floor=h.ROAD-.008
        def ht(v):return 2.397+v*.071
        a,b=w*.5,l*.5
        side="canopy_tin" if i==0 else "canopy_weathered"
        with p.at(x,y,floor,az):
            p.add([(-a,-b,ht(-b)),(a,-b,ht(-b)),(a,b,ht(b)),(-a,b,ht(b)),
                   (-a,-b,ht(-b)-.061),(a,-b,ht(-b)-.061),
                   (a,b,ht(b)-.061),(-a,b,ht(b)-.061)],
                  [(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],side)
            p.box(0.,-b,ht(-b)-.076,w+.072,.149,.141,"canopy_slip")
            p.box(0.,b,ht(b)-.067,w+.051,.103,.125,"steel_sheet")
        with f.at(x,y,floor,az):
            for u in np.linspace(-a+.08,a-.08,round(w/.187)):
                f.tube((u,-b,ht(-b)+.004),(u,b,ht(b)+.004),.022,"canopy_rib",5)
        with q.at(x,y,floor,az):
            for u in np.linspace(-a+.21,a-.21,n+1):
                for v in (-b+.211,b-.211):
                    z=ht(v)-.091
                    q.box(u,v,z*.5-.051,.104,.131,z+.179,"canopy_slip")
                    q.box(u,v,.092,.24,.245,.187,"edge")
                    q.box(u,v,1.121,.112,.137,.267,"weatherboard")
                    q.tube((u,v,z-.389),(u,.649*v,z-.056),.049,"canopy_oxide",6)
                    c.obstacle(g.SHED,u*cos(az)-v*sin(az)+x,u*sin(az)+v*cos(az)+y,
                               .247,.247,floor-.124,z+.172,az)
                q.tube((u,-b,ht(-b)-.124),(u,b,ht(b)-.124),.071,"canopy_slip",8)
            for v in (-b+.197,.0,b-.197):
                q.box(0.,v,ht(v)-.117,w,.084,.124,"steel_sheet")


def hillside(c,s):
    import hill_thicket
    key=c.group(g.SLOPE,"校医院东园 · 东侧竹坡","veg","2-17 b / 3-13 f",
                (-544.,68.),"inferred crown edge and density")
    tags={}
    for kind,x,y,h,az in g.belt():
        if kind not in tags:tags[kind]=hill_thicket.botanical(c,key,kind)
        tree,height=tags[kind]
        z=s.z(x,y)
        c.instance(tree,x,y,z,az,h/height)
        c.obstacle(key,x,y,1.286,1.286,z-.31,3.763,az)


def build(c,s):
    ref="NJU 2-17 b / 3-10 l"
    c.group(g.KEY,"校医院东园 · 廊架与坐凳","bld",ref,(-555.,77.),
            "estimated posts and span, inferred rear bays")
    c.group(g.GREEN,"校医院东园 · 盘藤、花池与树列","veg",ref,(-562.5,76.645),
            "inferred planting")
    c.group(g.SHED,"校医院东园 · 北侧两段棚架","bld","NJU 2-17 b",(-558.,109.),
            "approximate outlines, inferred framing")
    spine(c)
    seats(c)
    vines(c)
    bed(c,s)
    shelters(c)
    hillside(c,s)
    g.cameras(c)
