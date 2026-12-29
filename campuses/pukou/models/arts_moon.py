"""Art centre's north entry. Circular surround, cracked-ice screens and side ramp."""
from math import pi,sin,cos,sqrt
from random import Random
from shapely.geometry import box,MultiPoint
from shapely import voronoi_polygons,unary_union

from atelier import PAVING,STREET,MOON,DECK,FOOT,STEP,LIFT,START,END,RAMP,HALF,SILL,RECESS
from details import sign,stairs

RED="red_lacquer"
DARK="lacquer_shadow"


def lattice(t,u,v,z,w,h,index):
    """Broken ice pattern between vertical jambs. One copy of each edge."""
    r=Random(310+index)
    for side in (-1,1):
        t.box(u+side*w*.5,v,z,.041,.108,h+.04,DARK)
        t.box(u,v,z+side*h*.5,w+.041,.119,.054,DARK)
    points=[((i+r.uniform(.12,.88))*.25*w,(j+r.uniform(.12,.88))*.2*h)
            for i in range(4) for j in range(5)]
    limit=box(0,0,w,h)
    pieces=voronoi_polygons(MultiPoint(points),extend_to=limit,only_edges=True)
    with t.at(u-w*.5,v,z-h*.5):
        for line in unary_union(pieces.intersection(limit)).geoms:
            (a,b),(c,d)=list(line.coords)[:2]
            if (a-c)**2+(b-d)**2<.000083:continue
            t.tube((a,0,b),(c,0,d),.0124,DARK,5)


def ramp(c,key,p,t):
    # Remain open at both ends. The dark jamb in the old portal cut across
    # the whole approach, and the high end of the old rail had no landing.
    length=END-START
    a=START-STREET
    b=END-STREET
    middle=RAMP-MOON
    lo,hi=middle-HALF,middle+HALF
    p.block(a,b,lo,hi,-.163,-.028,"slate")
    p.panel([(a,lo,DECK),(b,lo,SILL),(b,hi,SILL),(a,hi,DECK)],"stair")
    p.block(b,b+1.705,lo,hi,-.132,SILL,"concrete")
    for q,y in ((-1,lo),(1,hi)):
        coords=[(a,y,-.1),(b,y,-.1),(b,y,SILL),(a,y,DECK)]
        p.panel(coords if q<0 else coords[::-1],"blue_stone")
        for z,r,mat in ((.038,.045,"stone"),(.42,.024,"rail"),(.81,.021,"rail"),(.951,.041,"chrome")):
            t.tube((a,y,DECK+z),(b,y,SILL+z),r,mat,9)
        for j in range(12):
            h=DECK+(SILL-DECK)*j/11
            t.cyl(a+length*j/11,y,h-.003,.027,.957,"rail",8)
        c.obstacle(key,(START+END)*.5,MOON+y,length,.091,PAVING,DECK+.965)
    for j in range(1,39):
        t.box(a+j*length/39,middle,DECK+(SILL-DECK)*j/39,.009,hi-lo-.099,.004,"cap_cold")


def gate(p,t,c,key):
    z0=DECK
    # Central doors are open. Return the dark frame around the entire
    # reveal. The curved glass cheeks stop at the minimum clear opening.
    p.arch(0,-.198,z0,6.193,.414,3.032,1.27,2.687,"pearl",36,rise=1.281)
    def radius(z):return 1.344*sqrt(max(0.,1.-((z-1.99)/1.282)**2))
    for i in range(80):
        a=2*pi*i/80
        b=a+2*pi/80
        # Stop the arc at the jambs. Its bottom used to form a curved
        # obstacle across the sill at the end of the ramp approach.
        if sin(a)<0 and min(abs(1.345*cos(a)),abs(1.345*cos(b)))<.738:continue
        t.tube((1.345*cos(a),-.421,1.99+1.282*sin(a)),
               (1.345*cos(b),-.421,1.99+1.282*sin(b)),.031,"leather",6)
    for side in (-1,1):
        for i in range(26):
            z=z0+2.541*i/26
            h=z+2.541/26
            edge=.689 if z<2.935 else -.014
            for a,b,mat in ((edge,max(edge,radius(z)),"pane0"),
                            (max(.689,radius(z)),1.351,"pearl")):
                if a+.0013>=b:continue
                m=max(edge,radius(h)) if mat=="pane0" else b
                k=edge if mat=="pane0" else max(.689,radius(h))
                coords=[(side*x,-.408,u) for x,u in ((a,z),(b,z),(m,h),(k,h))]
                t.panel(coords if side>0 else coords[::-1],mat)
        p.box(side*.737,-.478,1.809,.076,.197,2.198,"leather")
        t.box(side*.716,-.558,1.809,.046,.044,2.193,"smoke")
        # Open leaves fold against the jambs in this navigable state.
        p.box(side*.759,-.135,1.82,.082,.708,2.171,"wood")
        t.cyl(side*.696,-.157,1.477,.022,.479,"chrome",7)
        c.obstacle(key,STREET+side*1.538,MOON-.224+RECESS,1.678,.73,PAVING+.714,2.75)
    p.box(0,-.502,2.941,1.541,.163,.153,"leather")
    t.box(0,-.474,3.128,.057,.134,.33,"ink")


def moon(c,key):
    from artcourt import roof
    p=c.part(key,"portal")
    t=c.part(key,"portal_trim",1)
    glass=c.part(key,"screens",1)
    with p.at(STREET,MOON,PAVING),t.at(STREET,MOON,PAVING),glass.at(STREET,MOON,PAVING):
        p.block(-3.3,START-STREET,-2.344,.018,-.19,DECK,"stone")
        p.box(0,-1.15,DECK+.0008,6.417,.013,.0016,"slate")
        # Embed the complete reveal in the wall. A surface-mounted frame
        # previously pinched the upper landing beside the eastern ramp.
        with p.at(0,RECESS,0),t.at(0,RECESS,0):
            gate(p,t,c,key)
        for side in (-1,1):
            u=side*1.969
            for x in (u,side*3.222):
                p.cyl(x,-2.136,DECK,.186,3.198,RED,16)
                p.cyl(x,-2.136,DECK-.055,.208,.076,"slate",14)
                t.box(x,-2.136,3.742,.456,.45,.193,DARK)
                c.obstacle(key,STREET+x,MOON-2.136,.38,.38,PAVING+DECK,3.198)
            p.cyl(side*3.222,-2.136,-.186,.226,.85,"blue_stone",14)
            for j,z in enumerate((1.531,2.963)):
                lattice(glass,side*2.599,-2.149,z,.936,1.164,2*j+side+3)
            p.box(side*2.598,-2.149,2.231,1.023,.161,.238,DARK)
            t.box(side*2.598,-2.241,2.231,.926,.061,.157,RED)
            c.obstacle(key,STREET+side*2.599,MOON-2.149,1.35,.099,PAVING+DECK,3.116)
            if side<0:
                # The opposite side is the ramp entrance.
                with glass.at(-3.175,-.991,0,pi/2):
                    lattice(glass,0,0,2.227,1.784,2.719,18)
                c.obstacle(key,STREET-3.175,MOON-.991,.147,1.784,PAVING+DECK,3.17)
            # Brick cheek and level coping beside all five nosings.
            x=side*2.595
            p.box(x,-2.853,.311,.337,1.561,.809,"blue_stone")
            t.box(x,-2.853,.733,.374,1.611,.089,"flag_grey")
            for j in range(8):
                t.box(x,-3.638,.018+.086*j,.346,.011,.008,"cap_cold")
            c.obstacle(key,STREET+x,MOON-2.853,.335,1.568,PAVING,.786)
        p.box(0,-2.108,3.771,6.893,.345,.242,DARK)
        p.box(0,-2.306,3.443,2.516,.162,.655,"mahogany")
        sign(t,"正公行德",0,-2.397,3.438,.397,"pale_script",serif=True,spacing=1.42,thick=.021)
        p.box(-1.826,RECESS-.447,2.751,.688,.108,.527,"red")
        sign(t,"A",-2.044,RECESS-.517,2.883,.206,"ivory",thick=.012)
        sign(t,"办公科研区",-1.825,RECESS-.521,2.703,.102,"shell",spacing=1.17,thick=.011)
        roof(p,t,0,-1.225,3.982,7.223,3.586,.734,True,.061)
        t.tube((0,-1.419,4.79),(0,-1.316,4.79),.191,"stone",20)
        # The short threshold is part of the landing on the last step.
        stairs(p,0,FOOT-MOON,0,4.866,5,tread=STEP,rise=LIFT,curbs=False)
        ramp(c,key,p,t)
