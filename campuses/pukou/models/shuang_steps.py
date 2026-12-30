"""Exterior approach, diagonal steps and broken tile retaining beds."""
from math import pi,hypot,atan2
from random import Random
from shapely.geometry import Polygon,box
from shapely.affinity import rotate
from shapely import orient_polygons
from arbor import topiary
import twin as t

K="twin"


def grid(c,label,d=0):
    return c.part(K,label,d).at(t.X,t.Y,0.,t.ANGLE)


def guard(c,x,y,w,d,z,h,yaw=0.):
    c.obstacle(K,*t.place(x,y),w,d,z,h,yaw+t.ANGLE)


def stairs(p,f,x=None,y=None,angle=0.,finish="flamed_granite",base=None):
    """Local positive Y is uphill. First nosing is at y, not y+tread."""
    a,b,z,n,w,run,rise=f
    x=a if x is None else x
    y=b if y is None else y
    foot=t.Z-.23 if base is None else base
    with p.at(x,y,0,angle):
        for i in range(n):
            j=i*run
            h=z+rise*(i+1)
            back=j+run if i<n-1 or f!=t.LOW else j+.173
            p.block(-w*.5,w*.5,j,back,foot,h-.031,"flamed_face" if finish!="stair" else "rock")
            p.block(-w*.5,w*.5,j-.012,back,h-.031,h,
                    "flamed_grey" if finish=="flamed_granite" and i%4==1 else finish)
            p.box(0,j-.0125,h-.0063,w,.002,.007,"seam")
            # Long granite strips meet at staggered fine joints.
            cuts=max(2,round(w/1.267))
            for k in range(1,cuts):
                p.box(w*((k+.366*(i%2))/cuts-.5),(j+back)*.5,h+.00035,
                      .0042,back-j-.008,.0008,"tile_dark")


def tiles(c):
    shape=Polygon(t.landing())
    dim,yaw,x0,y0=t.TILES
    r=Random(51202)
    with grid(c,"apron") as p:
        p.prism(shape.buffer(-.003,join_style="mitre"),t.Z-.138,t.PAD-.016,"flamed_face")
    # The checker frequency and phase come from 2-08_d. Keep the light
    # areas as a broad, incomplete pattern rather than inventing a legend.
    with grid(c,"paving",1) as p:
        local=rotate(shape.difference(box(t.LOW[0]-t.LOW[4]*.5,t.TAIL-.052,
                                             t.LOW[0]+t.LOW[4]*.5,t.TAIL+.173)),
                     -yaw,(x0,y0),use_radians=True)
        with p.at(x0,y0,0,yaw):
            for j in range(3,31):
                for i in range(-40,41):
                    x,y=i*dim,j*dim
                    b=dim*.4918
                    if 9<=i<=14 and 10<=j<=12 or 0<=i<=2 and j==11 or i in (-7,-8) and 9<=j<=12:
                        mat=r.choice(("checker_cool","checker_cool","checker_dust"))
                    elif (i+j)%2:
                        mat=r.choice(("checker_rose","checker_red","checker_red"))
                    else:mat=r.choice(("checker_grit","checker_fawn","checker_grit"))
                    slab=box(x0+x-b,y0+y-b,x0+x+b,y0+y+b)
                    if local.contains(slab):
                        p.box(x,y,t.PAD-.008,2*b,2*b,.016,mat)
                    elif local.intersects(slab):
                        from shapely.affinity import translate
                        for s in polygons(local.intersection(slab)):
                            if s.area>.00025:p.prism(translate(s,-x0,-y0),t.PAD-.016,t.PAD,mat)


def polygons(g):
    if g.geom_type=="Polygon":yield g
    elif hasattr(g,"geoms"):
        for poly in g.geoms:yield from polygons(poly)


def mosaic(p,a,b,z,h,g):
    """Crushed ceramic fragments on a vertical face with a recessed joint."""
    u,v=a
    m,n=b
    w=hypot(m-u,n-v)
    if w<.13 or h<.134:return
    cols=max(1,round(w/.183))
    rows=max(1,round(h/.188))
    def node(i,j):
        return (w*(i+(g.uniform(-.291,.291) if i>0 and i<cols else 0.))/cols,
                h*(j+(g.uniform(-.287,.287) if j>0 and j<rows else 0.))/rows)
    net=[[node(i,j) for i in range(cols+1)] for j in range(rows+1)]
    with p.at(u,v,z,atan2(n-v,m-u)):
        def chip(pts):
            mat=g.choice(("tile_amber","tile_dark","brick","porcelain","flamed_granite",
                          "tile_dark","porphyry","slate","granite","sandstone","brick"))
            cx=sum(x for x,y in pts)/len(pts)
            cy=sum(y for x,y in pts)/len(pts)
            p.panel([(.966*x+.034*cx,-.006,.966*y+.034*cy) for x,y in pts],mat)
        for j in range(rows):
            for i in range(cols):
                a,b=net[j][i:i+2]
                d,e=net[j+1][i:i+2]
                if g.random()<.36:chip((a,b,e));chip((a,e,d))
                else:chip((a,b,e,d))


def bed(c,p,pts,z,h,g):
    body=orient_polygons(Polygon(pts))
    p.prism(body,z,h-.038,"tile_grout")
    inner=body.buffer(-.081,join_style="mitre")
    if not inner.is_empty:
        p.prism(body.difference(inner),h-.038,h,"porphyry_grey")
        p.prism(inner,h-.038,h-.017,"peat")
    else:p.prism(body,h-.038,h,"porphyry_grey")
    for a,b in zip(body.exterior.coords,list(body.exterior.coords)[1:]):
        mosaic(p,a,b,z,h-z-.039,g)


def beds(c):
    g=Random(51203)
    kit=[]
    for k,shade in enumerate((0,1,2)):
        p=c.part(K,f"clipped_{k}",1)
        topiary(p,g,shade)
        kit.append(p)
    # Narrow clipped shrubs on the two tapering beds. Horizontal radii
    # are smaller at their tips, vertical height is kept independent.
    inner=[]
    for j,(radius,height) in enumerate(((.519,.685),(.377,.836))):
        p=c.part(K,"narrow_"+str(j),1)
        topiary(p,Random(1712+j),j)
        p.vertices=[(x*radius,y*radius,z*height) for x,y,z in p.vertices]
        inner.append(p)
    def bush(x,y,z,scale,k):
        c.instance(kit[k],*t.place(x,y),z-.037,g.uniform(0.,2*pi),scale)
    with grid(c,"raised_beds") as p:
        for s in (-1,1):
            # A stepped triangular infill between the central and diagonal
            # stairs. Each course follows a real flight on both sides.
            def flank(j):
                d=(t.END-t.START)*(11-j)/11.
                return s*t.W,t.END-d,s*(t.W+d*2**-.5),t.END-d*2**-.5
            for j,k in ((0,3),(3,7),(7,11)):
                x,y,u,v=flank(j)
                a,b,d,e=flank(k)
                q=[(x,y),(u,v),(a,b)] if k==11 else [(x,y),(u,v),(d,e),(a,b)]
                top=t.PAD+(k+.53)*t.HIGH[-1]
                bed(c,p,q,t.Z+.711,top,g)
            bush(s*(t.W+.879),t.START+.565,t.PAD+.498,.613,int(s>0))
            for j,(a,b,h) in enumerate(((.544,1.298,.983),(.27,2.001,1.552))):
                c.instance(inner[j],*t.place(s*(t.W+a),t.START+b),t.PAD+h,t.ANGLE+.37*s,1.)
            guard(c,s*(t.W+.542),t.START+.971,1.028,1.507,t.PAD,1.46)
            # Outer shoulders flanking the low flight.
            lo=t.LOW[0]+s*(t.LOW[4]*.5+.13)
            x=s*t.PAD_EDGE
            dx=abs(x-lo)
            bed(c,p,[(lo,.135),(x,.133),(x,t.TAIL-.003),(lo,t.TAIL-.003)],t.Z-.029,t.PAD+.073,g)
            for j in range(3):
                bush(lo+s*(.492+(dx-.962)*j*.5),.692,t.PAD+.07,.481+.018*j,(j+1)%3)
            for k in range(2):
                bush(x+s*(.373+.823*k),t.TAIL+.236+.807*k,t.Z+.413,.493,k)
            guard(c,(lo+x)*.5,.69,dx,1.13,t.Z,1.27)


def flights(c):
    with grid(c,"street_steps") as p:
        stairs(p,t.LOW,finish="stair")
        for s in (-1,1):
            x=t.LOW[0]+s*(t.LOW[4]*.5+.079)
            for j in range(5):
                p.box(x,(j+.5)*t.LOW[-2],(t.Z+t.Z+(j+1)*t.LOW[-1])*.5,.15,
                      t.LOW[-2],(j+1)*t.LOW[-1]+.034,"granite")
    tiles(c)
    with grid(c,"outside") as p:
        stairs(p,t.HIGH)
        for s in (-1,1):
            stairs(p,(*t.HIGH[:4],t.SIDE_WIDTH,*t.HIGH[5:]),*t.cross(s),s*pi/4)
        w=t.W+t.SIDE_WIDTH*2**-.5
        # The top treads are level with, and included in, the landing.
        p.prism([(-t.W,t.END+.025),(t.W,t.END+.025),(w,t.END+w-t.W+.025),(w,t.ENTRY+.73),
                 (-w,t.ENTRY+.73),(-w,t.END+w-t.W+.025)],t.Z-.193,t.DECK-.0015,"flag1")
    beds(c)


def street(c,s):
    # The meandering polygon of the 10 m road did not touch the first
    # riser. Clip a second draped entrance to the stair and the shop side.
    from ribbons import cover
    shape=Polygon([(-317.72,-122.872),(-306.98,-122.023),(-298.96,-123.863),
                   (-289.90,-129.399),(-283.50,-135.65),(-279.81,-138.97),
                   (-276.91,-142.106),(-281.77,-144.081),(-284.21,-144.551),
                   (-288.997,-144.771),(-289.37,-146.56),(-302.267,-132.18),
                   (-309.94,-130.743),(-310.153,-126.692),(-317.94,-126.009)])
    cover(s,s.p,shape,"asphalt",.118)
    s.reserve.append(shape)
    with grid(c,"toe") as p:
        p.box(0,-.134,t.Z-.026,15.081,.35,.06,"tar")
        # Kerb just under the round shrubs off the stair opening.
        for sign in (-1,1):
            with p.at(t.PAD_EDGE*sign,t.TAIL,0.,-sign*pi*.25):
                length=(t.CORNER-t.PAD_EDGE)*2**.5
                p.box(0,length*.449,t.Z+.171,.61,length*.964,.738,"porphyry_face")
                p.box(0,length*.449,t.Z+.557,.601,length*.968,.037,"soil")
    # The ground of the east entry climbs gently before the four risers.
    p=c.part(K,"shop_apron")
    xa,xb=t.SX-2.546,t.SX+2.547
    a,b=t.SY+3.892,t.SY-.17
    p.add([(xa,a,t.Z+.004),(xa,b,t.BASE),(xb,b,t.BASE),(xb,a,t.Z+.004),
           (xa,a,t.Z-.19),(xa,b,t.Z-.19),(xb,b,t.Z-.19),(xb,a,t.Z-.19)],
          [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)],"asphalt")
    p=c.part(K,"market_steps")
    for f in (t.SHOP1,t.SHOP2):stairs(p,f,angle=pi,finish="stair")
    p.block(t.SX-t.LOWER_W/2-.023,t.SX+t.LOWER_W/2+.023,t.SEP-.41,
            t.SY-3*t.SHOP1[5]-.092,t.Z-.228,t.STAGE-.002,"flag_grey")
    p.block(t.SX-2.697,-275.26,t.UNIT_Y-.538,t.EAST_END-.089,t.Z-.228,
            t.STORE-.001,"ash2")
    for j in range(6):
        p.box(t.SX+4.15,t.EAST_END-j*.527,t.STORE+.0008,13.494,.007,.002,"seam")
    for j in range(25):
        p.box(t.SX-2.498+j*.538,(t.EAST_END+t.UNIT_Y)*.5,t.STORE+.0005,.006,
              t.EAST_END-t.UNIT_Y,.001,"seam")
    g=Random(51210)
    for sign in (-1,1):
        x=t.SX+sign*(t.UPPER_W*.5+.405)
        for j in range(4):
            y=t.SEP-j*.905
            z=t.STAGE+.588+j*.39
            bed(c,p,[(x-.389,y),(x+.389,y),(x+.389,y-.903),(x-.389,y-.903)],t.Z-.125,z,g)
            c.instance(c.part(K,"clipped_"+str((j+1)%3)),x,y-.476,z-.027,1.41*j,.555)
        p.box(x+sign*.095,t.SEP-.126,t.STAGE-.23,.958,.939,.385,"porphyry_face")
        c.obstacle(K,x,t.SEP-1.818,.766,3.631,t.STAGE,1.94)
    c.camera("TwinStorefront","双亭园 · 超市临街台阶",(-290.184,-134.45,t.Z+1.68),
             (t.SX,-149.93,7.519),22.647)
