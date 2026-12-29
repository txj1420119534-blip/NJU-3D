"""One editable static monument, or the covered patch in the summer views."""
from math import tau,sin,cos
from random import Random
import lawn as g
from details import sign


def form(p,rings,material,count=28):
    """Closed tapered section. Smooth changes of profile with small flat facets."""
    vertices=[]
    for z,y,w,d in rings:
        for k in range(count):
            a=k*tau/count
            vertices.append((w*cos(a),y+d*sin(a),z))
    faces=[tuple(reversed(range(count))),tuple(range(len(vertices)-count,len(vertices)))]
    for i in range(len(rings)-1):
        for k in range(count):
            a=i*count+k
            b=i*count+(k+1)%count
            faces.append((a,b,b+count,a+count))
    p.add(vertices,faces,material)


def memorial(p,d):
    # The upper contour, tunic and clasped hands are intentionally
    # schematic. No photogrammetry or person-specific facial detail.
    h=g.STAND[2]
    z=g.HIGH-h
    metal="cast_oxide"
    with p.at(z=h),d.at(z=h):
        form(p,[(-.017,.013,.285,.178),(.098,.008,.292,.172),(.311,.009,.281,.171),
                (.583,.011,.326,.177),(.706,.019,.334,.155),(.787,.021,.291,.125),
                (.834,.017,.207,.111),(.878,.018,.092,.09)],metal,32)
        form(p,[(.813,.014,.084,.075),(.934,.014,.078,.078),(.975,.002,.101,.083)],
             "fresh_cast",22)
        form(p,[(.893,-.031,.046,.072),(.913,-.027,.084,.105),
                (.955,-.02,.107,.119),(.996,-.013,.119,.127),(1.047,-.009,.118,.133),
                (1.099,-.002,.112,.131),(z-.014,.003,.078,.103),(z,.004,.037,.056)],
             metal,28)
        p.oval(.0,.039,z-.093,.123,.114,.088,"fresh_cast",22,10)
        d.tube((0,-.142,1.057),(0,-.171,.988),.014,"fresh_cast",7,end=.023)
        d.tube((-.036,-.132,.955),(.036,-.132,.955),.005,"fresh_cast",6)
        for side in (-1,1):
            def at(x,y,z):return side*x,y,z
            d.tube(at(.016,-.14,1.05),at(.075,-.12,1.046),.01,"fresh_cast",8)
            d.oval(*at(.119,-.007,1.013),.017,.026,.041,"fresh_cast",10,5)
            p.oval(*at(.238,.009,.715),.108,.11,.086,metal,16,7)
            p.tube(at(.236,.011,.728),at(.278,-.073,.496),.099,metal,14,end=.075)
            p.oval(*at(.278,-.075,.491),.081,.079,.077,metal,14,7)
            p.tube(at(.278,-.073,.496),at(.091,-.209,.342),.083,metal,14,end=.063)
            p.oval(*at(.057,-.203,.328),.061,.061,.069,"fresh_cast",14,6)
            d.tube(at(.119,-.059,.807),at(.06,-.156,.608),.018,"wax_cast",8)
            d.tube(at(.06,-.156,.608),at(.14,-.13,.647),.012,"fresh_cast",8)
            d.tube(at(.14,-.13,.647),at(.024,-.162,.341),.013,"fresh_cast",8)
            for k in range(3):
                d.tube(at(.026+.015*k,-.258,.367),at(.044+.016*k,-.253,.309),
                       .009,"wax_cast",7)
        d.tube((0,-.158,.019),(0,-.169,.648),.009,"fresh_cast",6)
        for k in range(5):d.oval(0,-.17,.457+.067*k,.012,.011,.012,"wax_cast",7,4)


def plinth(p,d):
    w,depth=g.BASE
    p.box(0,0,-.327,w-.042,depth-.042,.611,"rim_jet")
    p.box(0,0,-.017,w,depth,.034,"wood_jet")
    a,b,h=g.STAND
    for j in range(3):
        y=h*(j+.5)/3
        p.box(0,0,y,a,b,h/3-.003,("warm_grain","brown_speck","warm_grain")[j])
    p.box(0,0,h*.5,a-.012,b-.012,h-.002,"grain_joint")
    sign(d,"吴有训",0,-b/2-.002,h*.772,.094,"gold",spacing=1.395,serif=True,thick=.004)
    sign(d,"南京大学立",0,-b/2-.002,h*.158,.039,"gold",spacing=1.14,thick=.004)
    # Omit the small illegible line and the original calligraphy.
    memorial(p,d)


def covered(p,d,s,cx,cy,base,a):
    # Low folds of the cover in 2_d. No claim about what was beneath it.
    rng=Random(472)
    n,k=47,38
    scale=.046
    rows=[]
    for j in range(n+1):
        x=(j-n*.5)*scale
        row=[]
        for i in range(k+1):
            y=(i-k*.5)*scale
            side=max(0.,.89-abs(x))
            end=max(0.,.84-abs(y))
            sag=.029*sin(23*x+1.6*y)+.012*cos(25*y+2*x)
            z=-.094+sag+min(.163,side*.77,end*.652)
            u,v=x+.037*sin(3*x+5*y),y+.036*sin(8*x-3*y)
            soil=s.z(cx+u*cos(a)-v*sin(a),cy+u*sin(a)+v*cos(a))-base
            blend=min(1.,min(i,k-i,j,n-j)/3)
            row.append((u,v,soil-.009+(z-soil+.009)*blend))
        rows.append(row)
    for j in range(n):
        for i in range(k):
            p.panel([rows[j][i],rows[j+1][i],rows[j+1][i+1],rows[j][i+1]],
                    "cloth_cool" if i%4<2 else "cloth_light")
    for x,y in [(-.92,-.29),(-.98,-.63),(.83,.51),(.879,-.41),(.32,.752)]:
        d.oval(x,y,-.092,.126,.086,.067,"gneiss",8,4,rng,.146)


def relief(p,d):
    # The 2018 cylindrical photo shows a single rough rock with a shallow
    # relief facing the plaza. No legible inscription or certain identity.
    n,m=36,42
    rng=Random(180607)
    points=[]
    for j in range(m+1):
        v=j/m
        centre=.119*v-.047*sin(v*tau)
        for k in range(n):
            t=k*tau/n
            peak=2.484+.186*cos(t-.245)+rng.uniform(-.025,.012)
            z=-.318+v*(peak+.318)
            q=1+.036*sin(4*t+v)+.048*cos(7*t-v*3.)+rng.uniform(-.048,.048)
            w=(.754-.124*v-.091*v**15)*q
            x=centre+w*cos(t)
            y=.48*q*sin(t)
            # Chipped recess around the lighter, polished carving.
            if y<-.14:
                h=(x/.474)**2+((z-1.696)/.633)**2
                y+=max(0.,min(1.,1.47-1.344*h))*.157
                y+=rng.uniform(-.032,.022)
            points.append((x,y,z))
    faces=[tuple(reversed(range(n))),tuple(range(m*n,(m+1)*n))]
    for j in range(m):
        for k in range(n):
            a=j*n+k
            b=j*n+(k+1)%n
            faces.append((a,b,b+n,a+n))
    first=len(p.faces)
    p.add(points,faces,"porphyry")
    from materials import MAT
    for i in range(first,len(p.faces)):
        p.materials[i]=MAT[rng.choice(("porphyry","porphyry_lite","porphyry_grey"))]
    d.oval(0,-.331,1.518,.366,.126,.237,"porphyry_worn",20,8)
    d.oval(-.026,-.362,1.861,.168,.131,.226,"porphyry_face",21,10)
    d.oval(-.014,-.384,2.019,.156,.119,.084,"porphyry_worn",18,7)
    d.tube((-.056,-.486,1.883),(-.071,-.519,1.818),.019,"porphyry_face",7,end=.034)
    d.tube((-.139,-.454,1.931),(.048,-.48,1.954),.026,"porphyry_face",8)
    d.tube((-.075,-.396,1.642),(.084,-.412,1.698),.077,"porphyry_worn",9)
    for a in (-1,1):
        d.tube((a*.16,-.398,1.587),(a*.04,-.449,1.348),.025,"porphyry_face",7)


def build(c,s):
    era=c.garden_era
    x,y,z,a=g.BUST[era]
    key=c.group("gardenStone",g.TITLES[era],"prop","2012, 2018 xqfj / 2_d / 2-04_f / 2-17_l / 2024 map",
                (x,y),"historical" if era in ("2012","2018") else "estimated")
    p=c.part(key,"body")
    d=c.part(key,"detail",1)
    with p.at(x,y,z,a),d.at(x,y,z,a):
        if era=="covered":covered(p,d,s,x,y,z,a)
        elif era=="2018":relief(p,d)
        else:plinth(p,d)
    w,depth=g.BASE
    if era=="covered":
        c.obstacle(key,x,y,2.12,1.72,z-.256,.321,a)
    elif era=="2018":c.obstacle(key,x,y,1.573,1.116,z-.312,2.986,a)
    else:c.obstacle(key,x,y,w,depth,z-.401,g.HIGH+.401,a)
    s.free(x,y,3.53,3.526,a)


def cameras(c):
    from math import radians
    x,s,z,h,p,r,f=g.ARCHIVE
    a,b=radians(h),radians(p)
    c.camera("GardenArchive","亭前 · 2012 机位复看",(x,-s,z),
             (x+7*cos(b)*sin(a),-s+7*cos(b)*cos(a),z+7*sin(b)),23.18)
    c.camera("GardenPlaque","百年亭南面",(-294.098,-230.886,12.693),
             (-293.395,-223.56,14.02),27.3)
    c.camera("GardenBronze","小广场 · 校图点位",(-381.227,-224.931,5.277),
             (-376.951,-222.041,5.182),30.9)
    c.camera("GardenRear","小广场 · 草地一侧",(-372.395,-220.962,5.342),
             (-377.102,-222.031,5.194),25.84)
