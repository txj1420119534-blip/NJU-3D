"""West teaching lawn and approaches. 2-07 in notes/atrium.md.
Walkways and trees in the shadows are provisional, especially the west edge.
"""
from math import atan2,cos,sin,pi,tau,hypot
from random import Random
import shapely as sh
import plaza as s
import octagon as o
from foresteps import local,obstacle
from forms import Part
from arbor import spray
from octagon_shell import edges,seam


U0,U1,E,W,R=40.56627,62.78484,5.41013,39.74301,3.22325


def lawn():
    return sh.box(U0+R,E+R,U1-R,W-R).buffer(R,quad_segs=8)


def grade(v):
    return s.GROUND+(s.LANE-s.GROUND)*max(0.,min(1.,(s.RAMP_END-v)/(s.RAMP_END-3.011)))


def drape(p,shape,base,top,mat):
    # Split the solids at the grade break. The same affine height
    # function then holds at every point on a triangle.
    for y0,y1 in ((.0,s.RAMP_END),(s.RAMP_END,91.)):
        for a in sh.get_parts(shape.intersection(sh.box(29.,y0,88.,y1))):
            if a.geom_type!="Polygon" or a.area<1.e-8:continue
            m=Part("temp","piece",0)
            m.prism(a,base,top,mat)
            p.add([(x,y,z+grade(y)) for x,y,z in m.vertices],m.faces,mat)


def green(c,p,f):
    g=lawn()
    drape(p,g,-.168,.058,"turf2")
    # Kerb, branches, top growth and the clipped hedge body are separate.
    rim=g.buffer(.289).difference(g.buffer(-.287))
    hedge=g.buffer(.254).difference(g.buffer(-.253))
    drape(p,rim,-.124,.131,"stone")
    drape(p,hedge,.129,.534,"hedge")
    rng=Random(12498)
    for a,b in edges(list(g.exterior.coords)[:-1]):
        u=(a[0]+b[0])/2
        v=(a[1]+b[1])/2
        d=hypot(b[0]-a[0],b[1]-a[1])
        yaw=atan2(b[1]-a[1],b[0]-a[0])
        low,high=sorted((grade(a[1]),grade(b[1])))
        obstacle(c,u,v,d,.545,low,high-low+1.443,yaw)
        n=max(2,round(d/.281))
        for j in range(n):
            t=(.5+j)/n
            x=a[0]+(b[0]-a[0])*t
            y=a[1]+(b[1]-a[1])*t
            z=grade(y)+rng.uniform(.49,.534)
            with f.at(x,y,z,yaw):
                f.oval(0.,0.,.0,.221,.264,.107,f"leaf1_{rng.choice((1,2,2,3))}",8,4,rng,.145)
                for k in (-1,1):
                    spray(f,rng,(0.,.188*k,.005),k*1.428,2,1,.096)
    # The arcing cluster is clear on 2-07. Keep the narrow outline
    # without committing to a species or to exact trunk counts.
    for i,(u,v,h) in enumerate(((59.27,31.21,.95),(57.27,34.21,1.081),(54.27,34.9,1.072),
                               (51.77,35.72,1.023),(48.72,34.41,.921),(46.49,31.84,1.083))):
        for j in range(3):
            x=u+(.627 if j==2 else -.677 if j else .09)
            y=v+(-.694 if j==2 else .083 if j else .717)
            idx=(i+j)%3
            a=c.part("teaching",f"west_spire{idx}",1)
            if not a.faces:spire(a,529+idx)
            scale=h*(1. if not j else .713+.224*rng.random())
            c.instance(a,*s.world(x,y,s.GROUND+.062),rng.random()*tau,scale)
            obstacle(c,x,y,.275,.275,s.GROUND,2.978*scale)


def spire(p,seed):
    r=Random(seed)
    p.frustum(0.,0.,-.22,.104,.047,4.851,"bark",9)
    p.frustum(0.,0.,.74,.747,.138,4.633,"leaf0_0",8)
    for k in range(47):
        z=.819+4.61*(k+.36)/47.
        t=k*2.3999
        s=r.uniform(.69,1.2)*(1.38-z*.191)
        pt=(s*cos(t),s*sin(t),z+.449)
        p.tube((0.,0.,z),pt,.036,"bark",5,end=.018)
        q=min(4,max(0,round(z*.604+r.uniform(-1.431,.559))))
        p.oval(*pt,.253+s*.089,.226+s*.127,.43,f"leaf1_{q}",7,4,r,.271)
        for j in range(9):
            u=t+j*2.3999
            spray(p,r,(pt[0]+.27*cos(u),pt[1]+.25*sin(u),pt[2]+r.uniform(-.27,.337)),u,q,1,.157)

def paths(p,f):
    # Retain the open passages into the two wings. At the east edge
    # these paths finish exactly on the previously modelled approach.
    from shapely import box,union_all
    start=s.RAMP_END
    foot=o.V-o.M
    network=union_all([
        box(36.987,start,40.097,58.713),
        box(63.224,start,66.517,42.619),
        box(38.245,40.092,72.726,42.693),
        box(70.131,40.562,74.161,63.271),
        box(37.104,56.345,42.871,foot),
        sh.Polygon([(39.591,o.V+o.STEPS[0].right),(42.033,o.V+o.STEPS[0].right),
                    (42.033,64.484),(40.176,66.404),(40.176,81.439),
                    (37.517,81.439),(37.517,65.844),(39.591,64.011)]),
        box(37.56,79.944,77.815,82.384),
        box(69.683,66.557,72.814,81.838)])
    # Both banks meet the actual ends of the sloped southern approach.
    if len(sh.get_parts(network))!=2:
        raise ValueError("Two paths must meet the sides of the link")
    for a in sh.get_parts(network):
        if a.area<.001:continue
        p.prism(a,s.GROUND-.171,s.GROUND,"concrete")
        seam(f,a.buffer(-.021,join_style=2),s.GROUND,2.368,0.,"seam",.013)


def rows(c,p,f,trees):
    # Canopy centres are approximated from shadows and the oblique view.
    # Keep the signed frontages, stone treads and window openings free.
    points=[
        (36.29,12.61,.612),(36.451,17.58,.581),(36.394,22.79,.619),
        (36.471,27.774,.61),(36.449,33.51,.628),(36.313,38.886,.588),
        (36.381,44.156,.591),(36.432,49.471,.576),(36.346,54.347,.629),
        (41.148,46.574,.749),(41.44,51.543,.708),(44.545,44.371,.76),
        (49.896,45.684,.777),(55.221,45.884,.822),(61.708,43.959,.752),
        (64.987,47.317,.784),(68.548,50.961,.634),(69.425,46.722,.816),
        (68.341,43.867,.766),(68.512,38.061,.711),(67.039,32.931,.476),
        (67.071,25.956,.462),(67.043,14.011,.464),
        (76.273,44.169,.752),(76.297,49.793,.803),(76.124,55.881,.835),
        (76.612,60.281,.689),(76.096,70.019,.769),(75.31,74.262,.853),
        (68.301,74.109,.583),(68.755,69.22,.488),
        (36.51,68.296,.612),(36.371,73.197,.587),(36.398,77.304,.618),
        (55.173,78.653,.693),(61.361,79.391,.406),(71.869,78.211,.677)]
    for i,(x,y,k) in enumerate(points):
        trees.plant(x,-y,i%2,k,i*1.727,s.GROUND-.079)
    for x,y in ((36.829,33.39),(40.522,40.172),(62.914,39.803),
                (67.753,49.269),(42.915,56.418),(42.871,69.27)):
        f.cyl(x,y,s.GROUND-.21,.135,.373,"concrete",10)
        f.frustum(x,y,s.GROUND+.087,.077,.041,3.126,"rail",9)
        f.cyl(x,y,s.GROUND+3.203,.126,.076,"rail",10)
        f.frustum(x,y,s.GROUND+3.274,.112,.187,.299,"clerestory",8)
        f.frustum(x,y,s.GROUND+3.556,.233,.084,.094,"teal",9)
        obstacle(c,x,y,.232,.234,s.GROUND,3.71)


def court(c,trees):
    with local(c,"west_court") as p,local(c,"west_foliage",1) as f:
        green(c,p,f)
        paths(p,f)
        rows(c,p,f,trees)


def north_roof(p,f,l,r,a,b,z):
    """Darker square paving, clipped corner room and utility runs on 2-07_d."""
    apron=sh.box(l+.20,a+.168,r-.20,b-.168)
    p.prism(apron,z-.34,z,"cap_slab")
    # The pitch, pattern of repairs, concealed elevations and contents
    # are unknown. Use the module seen on the neighbouring roof.
    hut=sh.Polygon([(96.613,77.579),(96.613,74.196),(92.924,70.507),
                    (89.243,70.507),(89.243,74.109),(92.713,77.579)])
    area=apron.buffer(-.183).difference(hut.buffer(.065))
    seam(f,area,z,.551,mat="smoke",width=.017)
    rand=Random(19112)
    seen=set()
    for i in range(1366):
        u=.551*round(rand.uniform(l,r)/.551)
        v=.551*round(rand.uniform(a,b)/.551)
        if (u,v) not in seen and area.contains(sh.box(u,v,u+.551,v+.551)):
            f.top(u+.2755,v+.2755,z+.003,.532,.532,"cap_slab"+str(rand.randrange(1,5)))
            seen.add((u,v))
    p.prism(hut,z-.047,17.571,"white_tile")
    p.prism(hut.buffer(-.078,join_style=2),17.569,17.607,"tar")
    lip=hut.difference(hut.buffer(-.152,join_style=2))
    p.prism(lip,17.569,17.944,"white_tile")
    p.prism(lip.buffer(.025,join_style=2),17.934,17.987,"porcelain")
    # Door and hopper windows. Opaque backing, like the rest of this wing.
    with f.at(89.243,72.289,z,-pi/2):
        f.box(-.811,-.047,1.11,1.074,.132,2.263,"clad")
        f.box(-.811,-.116,1.092,.98,.024,2.178,"charcoal")
        f.box(-.811,-.137,1.081,.876,.036,2.113,"rail")
        f.box(-.434,-.163,1.08,.158,.046,.038,"metal")
        f.box(-.803,-.174,.078,1.193,.441,.16,"stone")
        for u in (.409,.84):
            f.box(u,-.053,1.716,.426,.105,.928,"ivory")
            f.box(u,-.112,1.716,.351,.017,.837,"pane2")
            f.box(u,-.131,1.893,.399,.025,.045,"metal")
    pad=91.018,68.582
    f.box(*pad,z+.224,1.057,1.17,.453,"stone")
    f.box(*pad,z+.572,.734,.871,.338,"smoke")
    f.box(*pad,z+.737,.857,.958,.086,"metal")
    for x,y,m,n in ((*pad,91.018,39.622),(91.018,39.622,83.94,39.622)):
        u,v=n-y,x-m
        length=hypot(u,v)
        f.tube((x,y,z+.172),(m,n,z+.172),.067,"ivory",8)
        for i in range(round(length/1.73)):
            t=(i+.5)/round(length/1.73)
            f.box(x-v*t,y+u*t,z+.075,.289,.292,.158,"stone")
    runs=[((81.522,33.816),(80.532,52.921)),((80.532,52.921),(94.496,71.924))]
    for (x,y),(m,n) in runs:
        f.tube((x,y,z+.057),(m,n,z+.057),.023,"tar",6)
