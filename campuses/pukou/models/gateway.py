"""Xuefu Road entrance. Survey origin is the centre of the tower pair.
Keep the carved faces, drum course, fencing and foliage separately editable.
"""
from math import cos, pi, sin, sqrt, tau
from random import Random

from details import sign
from forms import Part
from stations import GATE, STONE, ENTRY, SLAB, EAVE, TOP, RADIUS


def island(c, key):
    p = c.part(key, "island")
    turf = c.part(key, "verge", 1)
    r = Random(171201)
    with p.at(0, STONE, ENTRY):
        # Individual chamfered curbstones. The narrow radial gaps open onto
        # a dark bedding course, never onto the sky.
        p.cyl(0, 0, -.15, RADIUS-.012, .343, "socle", 144)
        n = 48
        for j in range(n):
            verts = []
            section = [(RADIUS-.19, .107), (RADIUS, .107), (RADIUS, .193),
                       (RADIUS-.013, .213), (RADIUS-.035, .217),
                       (RADIUS-.175, .217), (RADIUS-.19, .202)]
            for k in range(4):
                a = tau*(j+.006+.988*k/3)/n
                verts.extend((cos(a)*rho, sin(a)*rho, z) for rho, z in section)
            m = len(section)
            faces = [tuple(range(m)), tuple(reversed(range(3*m, 4*m)))]
            for k in range(3):
                for i in range(m):
                    u, v = k*m+i, k*m+(i+1)%m
                    faces.append((u, u+m, v+m, v))
            p.add(verts, faces, r.choice(("sandstone", "edge", "sand", "plaza")))
        # Turf rises slightly towards the stela. Use a single shared profile.
        p.frustum(0, 0, .186, RADIUS-.178, 3.31, .162, "turf0", 120)
    with turf.at(0, STONE, ENTRY):
        # Less vigorous grass along the worn edge. No photo textures.
        for j in range(3600):
            a = r.random()*tau
            d = sqrt(r.uniform(3.41**2, 6.012**2))
            x, y = d*cos(a), d*sin(a)
            z = .348 - (d-3.31)*.162/(RADIUS-.178-3.31)
            if sin(3*x+y)+.61*cos(5*y)+r.random() < -.29:
                continue
            shade = r.choice(("reed", "turf4", "turf3", "turf2", "base", "grass"))
            for k in (-1, 1):
                b = a + k*.91
                dx, dy = .009*cos(b), .009*sin(b)
                turf.panel([(x-dx, y-dy, z-.007), (x+dx, y+dy, z-.007),
                            (x-dy*3, y+dx*3, z+r.uniform(.017, .046))], shade)


def stela(c, key):
    """Three independent tapered slabs. Fit both ENDS of each block.
    Side-local y points into the triangle. Labels follow the slope.
    """
    p = c.part(key, "stela")
    legend = c.part(key, "stone_letters", 1)
    rear = c.part(key, "inscription_relief", 1)
    w, z0, z1, rb, rt, gap = SLAB
    d = (w*.5 + gap)/sqrt(3) + rb
    slope = (rb-rt)/(z1-z0)

    def face(z):
        return -rb+(z-z0)*slope

    def wedge(x, width, bottom, top, mat, depth=0):
        # Section tapers in y only. The stone end planes are vertical.
        # The inner edge is almost vertical in the close-up. Only the
        # lettered plane inclines; a symmetric taper opened the upper seam.
        verts = [(x+u*width*.5, (rb+depth) if v>0 else face(z)-depth, z)
                 for z in (bottom, top) for u, v in ((-1,-1),(1,-1),(1,1),(-1,1))]
        p.add(verts, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                      (2,3,7,6),(3,0,4,7)], mat)

    def legend_line(text, u, z, size, spacing, serif=False):
        relief = Part("type","limestone",1)
        sign(relief, text, u, 0, z, size, "ochre_type", spacing=spacing,
             thick=.012 if serif else .006, serif=serif)
        legend.add([(x, y+face(v)-.002, v) for x,y,v in relief.vertices],
                   relief.faces, "ochre_type")

    for j in range(3):
        a = pi/3 + j*tau/3
        x, y = d*sin(a), STONE-d*cos(a)
        with p.at(x, y, ENTRY, a), legend.at(x, y, ENTRY, a), rear.at(x, y, ENTRY, a):
            p.box(0, 0, .318, w-.035, rb*1.83, .284, "foundation")
            # Visible slab faces and coping stones have different spacing.
            wedge(0, w-.023, z0+.007, z1-.021, "sandstone", -.014)
            for i in range(4):
                u = (i-1.5)*w/4
                wedge(u, w/4-.006, z0, z1-.153, ("ivory", "marble_warm", "pearl", "marble_warm")[i])
            for i in range(14):
                u = (i-6.5)*w/14
                wedge(u, w/14-.0055, z1-.148, z1, "marble_cap", -.007)
                p.box(u, 0, .385, w/14-.005, .478, .172, "stone" if i%4==0 else "marble_warm")
            for i in (-1,1):
                p.box(i*2.64,-.136,.303,.44,.623,.328,"marble_warm")
                p.box(i*2.64,-.471,.307,.437,.107,.303,"sandstone")
                p.box(i*2.64,-.479,.443,.449,.199,.052,"marble_cap")
            if j != 1:
                legend_line("南京大学", 0, 1.081, .586, 3.529, True)
                legend_line("NANJING", -1.05, .636, .148, .81)
                legend_line("UNIVERSITY", 1.04, .636, .148, .81)
            else:
                # 1-12_b shows vertical writing and small marks. Neutral
                # engraving cuts stand for the illegible text, not its content.
                rng = Random(1217)
                for col in range(25):
                    u = (col-12)*.176
                    for line in range(7 if col not in (0,1,24) else 5):
                        v = 1.32 - line*.09
                        for k in range(3):
                            vv = v+.017*(k-1)
                            rear.wall(u+rng.uniform(-.01,.01), face(vv)-.004, vv,
                                      rng.uniform(.013,.048), .009, "carving")
                for i in range(6):
                    v = 1.324-i*.11
                    rear.wall(-2.419,face(v)-.004,v,.056,.033,"carving")
        c.obstacle(key, x, y, w, rb*2, ENTRY+.17, z1-.17, a)


def portal(c, key, side, historic):
    """Four piers, genuine openings on both axes, staggered cornice profiles."""
    x = 12*side
    body = c.part(key, "towers")
    trim = c.part(key, "flutes", 1)
    signs = c.part(key, "old_plate" if historic else "address", 1)
    with body.at(x, GATE, ENTRY), trim.at(x, GATE, ENTRY), signs.at(x, GATE, ENTRY):
        body.box(0,0,.098,3.86,3.86,.196,"granite")
        for u in (-1,1):
            for v in (-1,1):
                body.block(1.284*u-.476,1.284*u+.476,1.284*v-.476,1.284*v+.476,
                           .183,8.65,"wall")
                c.obstacle(key,x+u*1.284,GATE+v*1.284,1.11,1.11,ENTRY,8.65)
        for j in range(4):
            a = j*pi/2
            with body.at(yaw=a), trim.at(yaw=a):
                # Only span the opening. The side piers are shared by two faces.
                n = 24
                ring = []
                for i in range(n+1):
                    t = pi*(1-i/n)
                    u,v = .808*cos(t), 6.08+.84*sin(t)
                    ring.extend(((u,-1.76,v),(u,-.808,v),(u,-.808,8.65),(u,-1.76,8.65)))
                    if i:
                        t0 = t+pi/n
                        trim.panel([(.808*cos(t0),-1.773,6.08+.84*sin(t0)),
                                    (.808*cos(t),-1.773,6.08+.84*sin(t)),
                                    (.889*cos(t),-1.773,6.08+.928*sin(t)),
                                    (.889*cos(t0),-1.773,6.08+.928*sin(t0))],
                                   "marble_cap" if i%4 else "pearl")
                        if i%2==0:
                            trim.tube((u,-1.776,v),(.889*cos(t),-1.776,6.08+.928*sin(t)),.007,"edge",4)
                faces=[(3,2,1,0),tuple(range(n*4,n*4+4))]
                for k in range(n):
                    for i in range(4):
                        u,v = k*4+i,k*4+(i+1)%4
                        faces.append((u,v,v+4,u+4))
                body.add(ring,faces,"wall")
                for u in (-1,1):
                    mid = 1.304*u
                    body.box(mid,-1.784,4.235,.831,.087,7.93,"pearl")
                    for k in range(6):
                        trim.cyl(mid+(k-2.5)*.129,-1.831,.522,.041,7.507,"marble_warm",8)
                    for z, w, h, d, m in ((.351,.96,.287,.273,"stone"),
                                          (.563,.89,.141,.215,"marble_cap"),
                                          (8.03,.884,.122,.196,"marble_warm"),
                                          (8.153,.971,.102,.288,"marble_cap"),
                                          (8.24,.943,.074,.241,"ash2")):
                        body.box(mid,-1.777,z,w,d,h,m)
                    # One shared impost per corner, not two coplanar caps.
                    if u>0:
                        trim.box(1.284,-1.284,6.046,1.07,1.07,.139,"pale")
                # Pier-top courses and horizontal stone joints.
                for k in range(4):
                    trim.wall(0,-1.764,7.23+k*.30,1.89,.012,"edge")
                for k in range(1,6):
                    trim.wall(0,-1.78,8.826+k*.527,3.544,.013,"edge")
                for u in (-.89,0,.89):
                    trim.wall(u,-1.781,10.367,.014,2.934,"edge")
                # Recessed shield fixings. No facsimile of the university seal.
                shield=[(-.661,-1.797,10.96),(-.658,-1.797,10.016),(-.49,-1.797,9.747),
                        (0,-1.797,9.47),(.49,-1.797,9.747),(.658,-1.797,10.016),(.661,-1.797,10.96)]
                trim.panel(shield,"bronze")
                for a0,b0 in zip(shield,shield[1:]+shield[:1]):
                    trim.tube(a0,b0,.024,"gold",6)
                trim.box(0,-1.823,10.605,.943,.03,.036,"brass")
                for k in range(-2,3):
                    trim.box(k*.179,-1.827,10.264,.039,.036,.503-.05*abs(k),"brass")
                trim.tube((-.36,-1.821,9.918),(0,-1.821,9.738),.018,"brass")
                trim.tube((.36,-1.821,9.918),(0,-1.821,9.738),.018,"brass")
        body.box(0,0,10.284,3.55,3.55,3.365,"wall")
        for z,w,h,mat in ((8.383,3.706,.127,"stone"), (8.506,3.783,.12,"marble_cap"),
                          (8.622,3.888,.127,"stone"), (8.728,EAVE,.11,"marble_warm"),
                          (8.827,3.956,.09,"pale"),(11.937,3.673,.135,"stone"),
                          (12.094,3.789,.18,"marble_warm"),(12.261,3.952,.142,"stone"),
                          (TOP-.052,EAVE,.104,"marble_cap"),(TOP+.09,3.714,.18,"wall")):
            body.box(0,0,z,w,w,h,mat)
        if side>0:
            # The old VR carries the Jinling College name on the inner pier.
            # The smaller street number is independently supported by the guide.
            signs.box(1.31,-1.904,4.224,.55,.067,.329,"blue")
            sign(signs,"8",1.31,-1.941,4.218,.215,"white",thick=.006)
            if historic:
                signs.box(-1.3,-1.905,2.852,.574,.078,3.68,"marble_cap")
                sign(signs,"南京大学金陵学院",-1.30,-1.947,2.84,.351,"logo",
                     vertical=True,serif=True,spacing=1.251,thick=.009)
        else:
            signs.box(1.299,-1.9,4.189,.54,.068,.365,"brass")
            for k in range(2):
                signs.wall(1.299,-1.941,4.141+.093*k,.39,.017,"bronze")


def controls(c,key):
    p=c.part(key, "gate_lanes", 1)
    with p.at(0,GATE,ENTRY):
        # The small booth, galvanized low guard rails and a mobile sign are
        # in the historical panorama. Open lane for the through walk.
        with p.at(-7.427,-2.085):
            p.cyl(0,0,.092,.791,.142,"rail",16)
            p.cyl(0,0,.213,.729,.878,"metal",16)
            p.cyl(0,0,1.076,.71,1.203,"reflect",16)
            for j in range(12):
                with p.at(yaw=j*tau/12):
                    p.box(0,-.707,1.693,.048,.052,1.148,"rail")
            for z in (.286,.492,.736,.927,1.088,2.209):
                p.cyl(0,0,z,.749,.048,"rail",16)
            p.cyl(0,0,2.256,.864,.161,"rail",16)
            p.cyl(0,0,2.406,.82,.044,"metal",16)
        for side in (-1,1):
            for b in (0,1):
                y0=-8.66+b*3.61
                for j in range(12):
                    p.box(side*4.26,y0+j*.296,.538,.034,.041,.722,"paint")
                for h in (.248,.883):
                    p.box(side*4.26,y0+1.629,h,.05,3.382,.071,"pearl")
                for j in (0,1):
                    p.box(side*4.26,y0+j*3.34,.558,.084,.08,.976,"rail")
                    p.box(side*4.26,y0+j*3.34,.186,.121,.116,.215,"blue")
            p.box(side*7.66,-3.738,.361,3.51,.37,.088,"rail")
            for j in range(8):
                u=side*(6.601+j*.355)
                p.frustum(u,-3.742,.403,.095,.15,.181,"terra",9)
                for k in range(4):
                    p.oval(u+.088*cos(k*1.57),-3.75+.085*sin(k*1.57),.633,
                           .086,.073,.132,"hedge2",6,3)
                p.oval(u,-3.751,.725,.099,.102,.071,"rose" if j%2 else "yellow",7,3)
            c.obstacle(key,side*4.26,GATE-5.17,.15,7.22,ENTRY,.99)
            c.obstacle(key,side*5.87,GATE-3.87,.94,7.53,ENTRY,1.62,side*.074)
            c.obstacle(key,side*8.257,GATE,3.49,1.473,ENTRY,1.55)
        # Markers by the centre lane also block ground-level navigation.
        for j in range(5):
            c.obstacle(key,0,GATE-1.21-j*1.96,.36,.36,ENTRY,.878)
        c.obstacle(key,-7.427,GATE-2.085,1.57,1.58,ENTRY,2.45)
        p.box(5.005,-8.341,.795,1.02,.082,1.302,"rail")
        p.wall(5.005,-8.387,.809,.912,1.157,"paint")
        p.wall(5.005,-8.391,1.266,.804,.091,"rust")
        for j in range(5):
            p.wall(5.005,-8.393,1.088-j*.107,.634 if j<4 else .502,.008,"smoke")
        for u in (4.588,5.42):
            p.box(u,-8.321,.26,.047,.625,.109,"rail")
            p.cyl(u,-8.341,.091,.028,.632,"rail",7)
        c.obstacle(key,5.005,GATE-8.34,1.083,.298,ENTRY,1.462)
