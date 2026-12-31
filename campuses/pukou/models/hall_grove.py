"""The slope beside Zhou Yiqing Building, wall, pole and verge.

Parts retain the road bedding, gate leaves, cap pieces, utility covers
and planted templates separately. Only the campus side is walkable here.
"""
from math import atan2,cos,sin,tau,hypot,ceil
from random import Random

from shapely import LineString,Point,Polygon
from shapely.geometry import box

from ribbons import cover
import northeast as a


def ring(p,centre,r,t,mat,n=32):
    x,y,z=centre
    def at(i):
        return x+r*cos(tau*i/n),y+r*sin(tau*i/n),z
    for i in range(n):p.tube(at(i),at(i+1),t,mat,6)


def mast(c,s):
    """One tapered stem with three collars and two open circular frames."""
    p=c.part(a.KEY,"mast")
    q=c.part(a.KEY,"mast_fittings",1)
    x,y,t=a.POLE
    z=s.z(x,y)
    c.obstacle(a.KEY,x,y,2.09,2.09,z-.15,t-z+.15)
    with p.at(x,y),q.at(x,y):
        # The plinth lies in the grass outside the turn.
        p.box(0,0,z-.133,2*a.BASE,2*a.BASE,.887,"plaza2")
        p.box(0,0,z+.328,2.11,2.11,.084,"edge")
        p.frustum(0,0,z+.372,.932,.804,.206,"ash2",24)
        p.cyl(0,0,z+.579,.747,.076,"rail",32)
        for i in range(20):
            u,v=.645*cos(tau*i/20),.645*sin(tau*i/20)
            p.cyl(u,v,z+.642,.043,.088,"chrome_edge",6)
            q.cyl(u,v,z+.721,.026,.043,"duct",8)
            if i%2:continue
            with p.at(0,0,0,tau*i/20):
                p.add([(.372,w,h) if j==0 else (r,w,h)
                       for w in (-.011,.011)
                       for j,(h,r) in enumerate(((z+.648,0),(z+.648,.639),(z+1.263,.372)))],
                      [(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],"metal")
        # Radii refer to silhouettes. Panel brackets below the second
        # frame and the foundation are inferred from oblique views.
        nodes=[(z+.651,.472),(7.862,.427),(18.525,.368),(28.821,.298),
               (34.141,.24),(a.RING+.161,.148)]
        for (b,v),(e,w) in zip(nodes,nodes[1:]):
            p.frustum(0,0,b,v,w,e-b,"chrome",20)
            q.cyl(0,0,b,v+.027,.106,"rail",20)
            for j in range(max(1,round((e-b)/.436))):
                h=b+.217+.436*j
                if h>e-.115:continue
                r=v+(h-b)/(e-b)*(w-v)
                q.tube((.18,-r+.034,h),(.18,-r-.126,h),.012,"rail",5)
                q.tube((-.18,-r+.034,h),(-.18,-r-.126,h),.012,"rail",5)
                q.tube((-.18,-r-.126,h),(.18,-r-.126,h),.013,"iron",5)
        p.frustum(0,0,a.RING+.154,.096,.029,t-.154-a.RING,"metal",10)
        p.cyl(0,0,t-.24,.034,.24,"chrome",10)
        for z0,r in ((34.236,1.472),(a.RING,a.MAST_RADIUS)):
            ring(p,(0,0,z0),r,.039,"chrome_edge")
            ring(q,(0,0,z0+.162),r-.035,.015,"chrome")
            for j in range(12):
                u,v=cos(j*tau/12),sin(j*tau/12)
                p.tube((.113*u,.113*v,z0),(r*u,r*v,z0),.028,"chrome",6)
                q.tube((r*u,r*v,z0),((r-.035)*u,(r-.035)*v,z0+.162),.016,"rail",5)
                if j%3==0:p.tube((.149*u,.149*v,z0-.596),(r*u,r*v,z0),.023,"metal",5)
        for b,count,r,ht in ((21.309,3,1.01,1.274),(27.203,3,.841,1.836),
                               (30.635,6,1.186,1.947),(37.977,6,1.053,1.553)):
            p.cyl(0,0,b-.146,.358,.292,"rail",16)
            for i in range(count):
                with p.at(0,0,b,tau*i/count+b*.178),q.at(0,0,b,tau*i/count+b*.178):
                    p.tube((0,0,0),(r,0,0),.051,"rail",6)
                    p.tube((.207,0,-.63),(r,0,0),.028,"metal",6)
                    q.box(r,0,0,.078,.126,ht+.29,"duct")
                    p.box(r+.127,0,.034,.172,.34,ht,"ash1")
                    q.box(r+.224,0,.034,.026,.305,ht-.079,"porcelain")
                    for d in (-1,1):
                        p.box(r-.04,0,.521*d,.178,.206,.056,"rail")
                    q.tube((r,0,-ht*.5),(.286,0,-.97),.014,"iron",5)

def gate(c,s):
    x,y,theta=a.gate_frame()
    z=a.GATE_BASE
    w=a.GATE_W/2.
    p=c.part(a.KEY,"threshold")
    q=c.part(a.KEY,"leaves")
    with p.at(x,y,z,theta),q.at(x,y,z,theta):
        p.box(0,0,-.079,a.GATE_W+.38,.924,.241,"ash3")
        for d in (-1,1):
            # Keep broad white surfaces with a dark upper edge. The seam
            # and pedestrian-scale hinges signal the inferred opening.
            with p.at(d*(w+.247),0):
                p.box(0,0,.774,.495,.531,2.663,"pale")
                p.box(0,0,.132,.528,.571,.342,"stone")
                p.box(0,0,2.135,.614,.632,.078,"iron")
                p.box(0,0,2.182,.625,.626,.025,"rail")
                for y0 in (-.319,.319):
                    p.box(0,y0,1.784,.171,.049,.146,"metal")
            with q.at(d*w*.5,0):
                q.box(0,0,a.GATE_T*.5+.059,w-.015,.134,a.GATE_T,"chrome_edge")
                for v in (-1,1):
                    q.box(0,v*.072,1.058,w-.128,.031,a.GATE_T-.209,"ash1")
                    for k in range(6):
                        u=(-.5+(k+.5)/6)*(w-.193)
                        q.box(u,v*.093,1.06,(w-.191)/6-.013,.027,a.GATE_T-.272,"pearl")
                    u=d*(w*.5-.057)
                    for h in (.377,1.049,1.787):
                        q.box(u,v*.115,h,.198,.073,.088,"rail")
                        q.cyl(u+d*.057,v*.14,h-.089,.034,.174,"chrome",8)
                    u=-d*(w*.5-.194)
                    for h in (.863,1.283):
                        q.tube((u,v*.106,h),(u,v*.192,h),.017,"rail")
                    q.tube((u,v*.192,.847),(u,v*.192,1.299),.021,"chrome_edge")
        q.box(0,-.124,1.119,.213,.042,.058,"metal")
    c.obstacle(a.KEY,x,y,a.GATE_W+1.037,.533,z-.23,2.527,theta)


def wall(c,s):
    p=c.part(a.KEY,"white_wall")
    q=c.part(a.KEY,"coping",1)
    cx,cy,angle=a.gate_frame()
    stop=(a.GATE_W*.5+.463)*cos(angle)
    for (x,y),(u,v) in zip(a.CUT,a.CUT[1:]):
        dx,dy=u-x,v-y
        L=hypot(dx,dy)
        w=atan2(dy,dx)
        def at(t,h=0.,e=0.):
            tx=x+dx*t
            ty=y+dy*t
            return tx-e*dy/L,ty+e*dx/L,s.z(tx,ty)+h
        def layer(part,l,r,base,top,width,mat):
            pts=[at(k,h,e) for h in (base,top)
                   for k,e in ((l,-width),(r,-width),(r,width),(l,width))]
            part.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),
                          (1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)

        spans=[(0.,1.)]
        if x<cx<u:
            spans=[(0.,(cx-stop-x)/dx),((cx+stop-x)/dx,1.)]
        for start,end in spans:
            n=ceil((end-start)*L/4.045)
            for i in range(n):
                l=start+(end-start)*i/n
                r=start+(end-start)*(i+1)/n
                layer(p,l,r,-.486,1.966,.141,"pearl")
                layer(p,l,r,-.426,.312,.164,"ash3")
                layer(p,l,r,1.967,2.087,.207,"iron")
                layer(q,l,r,2.089,2.108,.182,"rail")
                layer(q,l,r,1.869,1.941,.153,"ash1")
                if i:
                    px,py,z=at(l)
                    q.box(px,py,z+.912,.288,.382,2.106,"ash2",w)
                    q.box(px,py,z+2.042,.326,.434,.162,"charcoal",w)
                ex,ey,ez=at((l+r)*.5)
                c.obstacle(a.KEY,ex,ey,(r-l)*L+.052,.369,ez-.8,3.26,w)
    gate(c,s)


def lane_shapes():
    """Paving around the hall. The lower path comes from hall_deck."""
    rear=LineString(a.HALL_BAND)
    return_path=LineString(a.NORTH)
    # Joint the narrow strip and concrete north turning area.
    landing=Polygon(a.apron())
    band=rear.buffer(.5*a.REAR_W,quad_segs=8)
    strip=return_path.buffer(a.NORTH_W*.5,quad_segs=12,cap_style="flat")
    north=band.union(strip).union(landing)
    seat=LineString(a.BRANCH)
    surface=seat.buffer(.5*a.WIDTH,quad_segs=10,cap_style="flat")
    return north,landing,surface


def paths(c,s):
    n,sill,track=lane_shapes()
    q=c.part(a.KEY,"back_path")
    p=c.part(a.KEY,"outer_walk")
    kerb=c.part(a.KEY,"outer_edge",1)
    cover(s,q,n.difference(sill),"concrete",a.TRACK)
    cover(s,q,sill,"plaza2",a.TRACK)
    # The photo shows a pale, worn pavement and redder material
    # just beyond the bend. Keep the two edge strips at the same level.
    west=box(-29.,-40.,38.,-31.)
    east=box(64.85,59.623,147.,92.51)
    cover(s,p,track.difference(east).difference(west),"walk",a.ASPHALT)
    cover(s,p,track.intersection(west),"concrete",a.ASPHALT)
    cover(s,p,track.intersection(east),"plaza2",a.ASPHALT)
    # No raised continuation across the lateral path or the hall apron.
    curb=track.difference(track.buffer(-.148))
    curb=curb.intersection(box(39.,-9.218,130.,90.))
    cover(s,kerb,curb,"edge",a.ASPHALT+.027)
    inner=track.buffer(-.19)
    t=LineString(a.BRANCH)
    for i in range(16):
        u=t.interpolate(71.4+i*6.718)
        v=t.interpolate(71.5+i*6.718)
        dx,dy=v.x-u.x,v.y-u.y
        x,y=u.x,u.y
        span=32.
        line=LineString([(x+span*dy,y-span*dx),(x-span*dy,y+span*dx)])
        cover(s,kerb,line.buffer(.009).intersection(inner),"weatherbar",a.ASPHALT+.002,False)
    u=LineString(a.BRANCH[-5:])
    stripe=u.buffer(.5).intersection(track).intersection(box(68.14,60.,145.,92.))
    cover(s,kerb,stripe,"cinder",a.ASPHALT+.003,False)
    # Flush strip set into turf along the north wall of the turn.
    slot=LineString(a.DRAIN)
    cover(s,kerb,slot.buffer(.31,cap_style="flat"),"slate",.018)
    cover(s,kerb,slot.buffer(.212,cap_style="flat"),"iron",.021,False)
    for j in range(int(slot.length/.147)):
        f=.091+j*.147
        u=slot.interpolate(f)
        v=slot.interpolate(f-.03)
        kerb.box(u.x,u.y,s.z(u.x,u.y)+.053,.051,.561,.047,"duct",
                 atan2(u.y-v.y,u.x-v.x))

def access(c,s):
    """Small horizontal platforms for round covers, including the slope."""
    p=c.part(a.KEY,"verge_caps",1)
    for i,(x,y) in enumerate(a.CIRCLES):
        angle=1.236*i
        radius=.425 if i in (0,2,3,5,8) else .358
        crest=max(a.grass(s,x+.444*cos(t),y+.444*sin(t)) for t in (j*tau/24 for j in range(24)))
        with p.at(x,y,crest+.012,angle):
            p.frustum(0,0,-.273,radius+.074,radius,.273,"plaza2",28)
            p.cyl(0,0,.001,radius-.046,.021,"metal",28)
            p.cyl(0,0,.022,radius-.067,.009,"chrome_edge",28)
            ring(p,(0.,0.,.026),radius-.051,.009,"rail",24)
            ring(p,(0.,0.,.031),radius-.097,.005,"rail",24)
            for v in (-1,1):
                p.box(v*(radius-.162),0,.033,.031,.072,.009,"iron")
                for k in range(-4,5):
                    p.box(.017*k,v*.106,.034,.009,.057,.004,"slate")
    # Small raised box visible beyond the north landing, purpose unknown.
    x,y=(29.914,99.012)
    with p.at(x,y,s.z(x,y),-.194):
        p.box(0,0,.273,1.084,.732,.75,"stone")
        p.box(0,0,.677,1.133,.781,.076,"ash3")
        p.box(0,0,.745,.635,.443,.063,"metal")
    c.obstacle(a.KEY,x,y,1.089,.745,s.z(x,y),.786,-.194)


def young(p,seed):
    from arbor import spray
    rng=Random(seed)
    u,v=rng.uniform(-.266,.298),rng.uniform(-.216,.264)
    p.tube((0.,0.,-.275),(u,v,4.63),.071,"trunk_ash",8,end=.025)
    p.tube((u,v,4.589),(u+.063,v-.086,6.142),.034,"bark",6,end=.009)
    for j in range(39):
        az=j*2.399+.089
        t=(j+.19)/40.
        ray=rng.uniform(.663,1.182)*(1.-.625*t)
        z=2.344+t*3.369
        k=min(1.,z/4.63)
        b=(u*k,v*k,z)
        h=(b[0]+ray*cos(az),b[1]+ray*sin(az),z+.287+t*.391)
        p.tube(b,h,.021,"bark",5,end=.006)
        for i in range(8):
            m=az+2.399*i
            base=(h[0]+.249*cos(m),h[1]+.221*sin(m),h[2]+rng.uniform(-.297,.194))
            spray(p,rng,base,m,min(4,int(2*t)+2),1,.271)


def plant(c,s):
    from avenue_plants import cedar,broadleaf
    from landscape import hedge
    from arbor import topiary
    from woodland import bark
    key=c.group(a.TREES,"会堂东坡 · 针叶树与校界灌丛","veg",
                "VR 1-07, 3-05 · crowns estimated, species unverified",(52.,54.))
    source={}
    def template(family,k):
        if (family,k) in source:return source[family,k]
        p=c.part(key,family+str(k))
        seed=70954+17*k
        if family=="cedar":
            cedar(p,seed,1.438 if k==1 else .11)
            bark(p)
            # Keep lower limbs back from the edge of the pavement.
            # Local +X points towards the path on the trimmed template.
            if k==1:
                def prune(x,y,z):
                    t=max(0.,min(1.,(z-5.36)/1.421))
                    if x>.413:x=.413+(x-.413)*(.124+.876*t)
                    return x,y,z
                p.vertices[:]=[prune(*node) for node in p.vertices]
            else:
                p.vertices[:]=[(x*.851,y*.859,z) for x,y,z in p.vertices]
        elif family=="pair":
            for j in (-1,1):
                with p.at(-.037,.18*j,0.,j*1.683):young(p,seed+4*j)
            p.vertices[:]=[(x*.617-max(0.,z-.9)*.154,
                            y*(.816+.065*z),z*(.91 if y<0 else 1.))
                           for x,y,z in p.vertices]
        elif family=="bough":
            broadleaf(p,seed,2 if not k else 0)
            bark(p)
        elif family=="sapling":
            young(p,seed)
        elif family=="round":topiary(p,Random(seed),k)
        elif family=="low":hedge(p,Random(seed),"hedge" if k==0 else "hedge2")
        else:raise KeyError(family)
        # The measured range refers to the top of the sprays, not the bole.
        p.vertices[:]=[(x,y,z-.377 if z<-.1 else z) for x,y,z in p.vertices]
        source[family,k]=(p,max(z for _,_,z in p.vertices))
        return source[family,k]

    placed=[]
    def use(family,k,x,y,h,angle,diameter=0.,level=None):
        p,size=template(family,k)
        base=a.grass(s,x,y) if level is None else level
        c.instance(p,x,y,base,angle,h/size)
        if diameter:
            c.obstacle(a.KEY,x,y,diameter,diameter,base-.23,h+.23)
            placed.append((x,y,diameter))
    for i,(x,y,h) in enumerate(a.APICES):
        if i==8:
            use("pair",0,x,y,h,-.21,.248)
        elif i==9:
            use("bough",1,x,y,h,1.561,.455)
        else:
            close=i in (2,3,4,5)
            az=-.071 if i in (2,3) else tau*.5+.11 if close else i*2.399
            use("cedar",1 if close else 2*(i%2),x,y,h,az,.347)
    for i,(x,y,h) in enumerate(((46.518,88.76,8.758),(53.148,31.471,8.46),
                    (67.391,30.317,10.22),(73.1,31.291,11.648),
                    (71.698,69.77,10.481),(86.47,74.47,7.269))):
        use("bough",i%2,x,y,h,i*2.71,.395)
    rng=Random(71975)
    for j,(x,y) in enumerate(((65.276,64.436),(66.283,67.98),(67.311,71.448),
                            (69.013,67.81),(68.967,61.69),(70.957,66.387),
                            (64.997,72.657),(66.312,78.278),(71.399,78.54))):
        use("sapling",j%2,x,y,rng.uniform(3.582,6.481),j*1.83,.158)

    wall_line=LineString(a.CUT)
    ditch=LineString(a.DRAIN)
    paths=LineString(a.BRANCH)
    rear=LineString(a.HALL_BAND)
    def shrub(x,y,j,h):
        point=Point(x,y)
        if (wall_line.distance(point)<h*.84+.23 or
                ditch.distance(point)<h*.71+.33 or
                paths.distance(point)<h*.73+a.WIDTH*.5+.35 or
                rear.distance(point)<h*.78+a.REAR_W*.5+.31 or
                any(hypot(x-u,y-v)<w+.32 for u,v,w in placed)):return
        use("low" if j%7 else "round",j%2,x,y,h,rng.random()*tau)
    for i in range(158):
        x=rng.uniform(-14.691,107.867)
        b=1.833+rng.uniform(-.45,1.586)
        if 35.2<x<49.:continue
        shrub(x,a.centre(x)-b,i,rng.uniform(.685,1.916))
    for i in range(172):
        x=rng.uniform(63.,78.173)
        y=rng.uniform(.15,83.92)
        peak=1.29+.861*cos(x*.33+y*.273)
        shrub(x,y,i,rng.uniform(.473,peak))
    # Occasional groups near the foot of the slope. Leave the circular
    # covers and the long lawn immediately beyond the lower walk clear.
    for i in range(29):
        x,y=rng.uniform(45.631,52.),rng.uniform(85.54,92.513)
        shrub(x,y,i,rng.uniform(.521,1.68))
    # Rows of rounded crowns are visible beyond the white wall in 1-07.
    # Their source is the public streetscape only, the trees are schematic.
    for j in range(12):
        x=-9.381+j*5.392
        y=a.centre(x)+2.084
        use("bough",j%2,x,y,rng.uniform(4.329,5.831),rng.uniform(.14,6.23))
    for j in range(7):
        x=56.07+j*5.349
        y=a.centre(x)+1.573
        use("bough",j%2,x,y,rng.uniform(3.838,5.183),j*.913)


def wood(c,s):
    """The interlocking crowns below the 1-07 and 3-05 viewing rays.

    Add only after spacing the rest of the campus, so no other region
    inherits a shifted seed. The fill is schematic, not a tree survey.
    """
    from arbor import spray
    def tree(p,k):
        rng=Random(702864+k*72)
        shade=(2,0,1)[k]
        p.tube((0.,0.,-.56),(.067,.16,7.86),.24,"trunk_brown",7,end=.052)
        for i in range(19):
            t=i/18.
            az=2.399963*i+rng.uniform(-.272,.214)
            r=rng.uniform(1.72,2.736)*(1.-.87*t*t)
            u,v,z=r*cos(az),r*sin(az),3.36+5.97*t+rng.uniform(-.32,.351)
            h=min(7.51,z-1.10)
            p.tube((.067*h/7.86,.16*h/7.86,h),(u,v,z),.073,"bark",5,end=.023)
            tone=min(4,max(0,int(3.*t)+rng.choice((-1,0,0,1))))
            p.oval(u,v,z,1.39,1.247,1.784,f"leaf{shade}_{tone}",7,4,rng,.753)
            for j in range(6):
                b=az+j*2.4
                a0=j*.347-.87
                q=(u+cos(b)*cos(a0),v+sin(b)*cos(a0),z+1.362*sin(a0))
                p.oval(*q,.742,.733,.927,f"leaf{shade}_{tone}",5,3,rng,.984)
                spray(p,rng,(q[0]+.614*cos(b),q[1]+.614*sin(b),q[2]+a0*.58),b,tone,shade,.584)

    templates=[]
    for k in range(3):
        p=c.part(a.TREES,"wood"+str(k))
        tree(p,k)
        templates.append((p,max(v[2] for v in p.vertices)))
    roots=[(x,y) for p,v in c.parts.values() if p.group in ("grove",a.TREES,"lighting")
           for x,y,*_ in v if -121.<x<119. and -32.<y<145.]
    north=LineString(a.NORTH)
    path=LineString(a.BRANCH)
    rng=Random(70193)
    for j in range(430):
        east=j<331
        x,y=((rng.uniform(61.226,103.721),rng.uniform(-13.031,65.79))
             if east else (rng.uniform(-91.,-39.631),rng.uniform(86.315,116.738)))
        q=Point(x,y)
        if (north.distance(q)<6.62 or path.distance(q)<6.756 or
                any((x-u)**2+(y-v)**2<5.126**2 for u,v in roots)):continue
        p,size=templates[j%3]
        z=s.z(x,y)
        height=rng.uniform(8.277,13.051)
        c.instance(p,x,y,z,rng.random()*tau,height/size)
        c.obstacle(a.KEY,x,y,.43,.43,z-.127,height+.127)
        roots.append((x,y))


def build(c,s):
    c.group(a.KEY,"科学会堂东坡与东北门 · 据图推定","prop",
            "2024 property map, w89782182, NJU VR 1-07 / 3-05",
            (a.GATE_X,a.centre(a.GATE_X)))
    paths(c,s)
    wall(c,s)
    mast(c,s)
    access(c,s)
    plant(c,s)
