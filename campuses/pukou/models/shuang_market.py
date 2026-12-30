"""Window screens, shops and east access at the commercial courtyard."""
from math import pi
from random import Random
from shapely.geometry import Polygon,box
from shapely import orient_polygons
from details import sign
from library import conditioner
from shuang_steps import grid,guard,bed,K,polygons
import twin as t


def band(p,x,y,z,w,d,h,mat,trim):
    p.box(x,y,z,w,d,h,mat)
    for s in (-1,1):
        p.box(x,y-d*.5,z+s*h*.5,w+.041,.044,.043,trim)
        p.box(x+s*w*.5,y-d*.5,z,.041,.044,h+.019,trim)


def metal(p,x,y,z,w,h,n,grille=True):
    """Recesses, sliders and the fine metal grilles common to both wings."""
    with p.at(x,y,z):
        p.box(0,.0,h*.5,w,.139,h,"bracket")
        for k in range(n):
            u=(k-(n-1)*.5)*w/n
            p.box(u,-.074,h*.5,w/n-.035,.025,h-.052,
                  ("pane1","pane3","pane2","pane1","pane2")[k%5])
            p.box(u,-.114,h*.74,w/n,.073,.043,"chrome")
        p.box(0,-.087,-.015,w+.1,.314,.076,"stone")
        if grille:
            k=round(w/.136)
            for j in range(k):
                p.box((j-(k-1)*.5)*w/k,-.212,h*.5,.021,.022,h+.047,"brushed")
            for r in (-.01,.37,.702,1.):
                p.box(0,-.209,h*r,w,.041,.033,"chrome")


def frontage(p,x,y,z,w,h,signage=None):
    n=max(2,round(w/.74))
    p.box(x,y+.064,z+h*.5,w,.15,h,"dark")
    for i in range(n):
        u=(i-(n-1)*.5)*w/n+x
        p.box(u,y-.019,z+h*.5,w/n-.027,.037,h-.071,("pane0","pane1","pane0")[i%3])
        p.box(u-w/n*.5,y-.057,z+h*.5,.035,.056,h,"metal")
        p.box(u,y-.043,z+1.17,w/n,.024,.033,"brushed")
        if i!=n//2:
            p.wall(u,y-.057,z+1.02,w/n-.037,.142,"tile_grout")
    for d in (-1,1):
        p.box(x+w*d*.5,y-.063,z+h/2,.051,.093,h+.056,"chrome")
        p.box(x,y-.057,z+(h-.134)*(.5+d*.5)+.067,w,.084,.077,"metal")
        p.box(x+.112*d,y-.118,z+1.18,.031,.042,.455,"brass")
    if signage:
        band(p,x,y-.081,z+h+.393,w,.285,.715,signage,"metal")


def wings(c,s):
    # Build in the local plane. Rectangular wings in the campus frame
    # become two ~45-degree returns at the ends of the portal.
    E,F=t.PITCH*3,t.ENTRY
    west=[(E-.012,F+.127),t.local(-313.37,-133.385),t.local(-313.37,-128.213),
          t.local(-329.626,-128.213),t.local(-329.626,-144.192),
          t.local(-315.422,-144.192),(5.26,26.09),(5.26,20.15)]
    east=[(-E+.012,F+.127),t.local(-294.796,-151.721),t.local(-289.877,-151.721),
          t.local(-289.877,-171.74),(-20.24,34.929),(-5.501,34.929),
          (-5.501,26.338),t.local(-305.417,-154.805),(-5.7,20.15)]
    with grid(c,"wings") as p,grid(c,"returns") as q:
        for side,seq in ((1,west),(-1,east)):
            l=side*5.218
            shell=orient_polygons(Polygon(seq+[(l,19.841),(l,15.386),
                                             (side*7.462,15.386),(side*7.462,F+.119)]))
            p.prism(shell,t.Z-1.392,t.CROWN-.824,"weatherboard")
            top=shell.difference(box(-E-.054,F-.6,E+.054,18.419))
            for poly in polygons(top):
                p.prism(poly,t.CROWN-.824,t.CROWN-.664,"bitumen" if side>0 else "flag_grey")
            # First side wall rises behind the line of columns. Under the
            # upper deck, a real open shop bay at the side of the stair.
            p.box(side*5.403,15.821,(t.DECK+t.UPPER)*.5,4.616,.879,
                  t.UPPER-t.DECK-.085,"wall")
            p.box(l-.051*side,15.945,(t.CROWN-.953+t.UPPER)*.5,.326,5.974,
                  t.CROWN-.953-t.UPPER,"pale")
            guard(c,side*5.271,15.945,.339,5.974,t.UPPER,3.71)
            guard(c,side*8.909,17.214,2.832,7.713,t.Z,9.41)
            frontage(q,side*5.597,15.325,t.DECK+.027,3.278,2.224,
                     "awning_lip" if side==1 else "clay")
            for j in range(2):
                x=side*(4.469+j*2.11)
                q.wall(x,15.116,t.DECK+1.305,.301,.485,"paper")
                for k in range(5):
                    q.wall(x,15.114,t.DECK+1.451-.074*k,.232,.014,
                           "red" if not k else "seam")
            with q.at(l-.227*side,16.66,t.UPPER,-pi/2*side):
                frontage(q,0.,0.,.021,1.548,2.167)
                metal(q,2.017*side,0.,1.137,1.426,1.007,2,False)
            guard(c,side*5.525,15.778,4.412,.688,t.DECK,t.UPPER-t.DECK)
            for j in range(2 if side==1 else 1):
                x=side*(8.745+1.528*j)
                for k in range(2 if not j else 1):
                    conditioner(q,x,F-.341,t.DECK+.157+1.018*k,0.)
                    q.tube((x+.419,F-.237,t.DECK+.318+1.129*k),
                           (x+.879,F-.028,t.DECK+.119+1.067*k),.036,"bracket")
            for dx in (7.421,10.987):
                x=side*dx
                q.cyl(x,F-.125,t.PAD+.175,.051,t.CROWN-t.PAD-.427,"metal",8)
                for j in range(4):
                    q.box(x,F-.123,t.DECK+1.84*j,.146,.151,.026,"bracket")
    # Add the light-coloured parapet and the roof access on each outer wing.
    for side,pts in ((1,west[1:]),(-1,east[1:])):
        with grid(c,"parapets") as p:
            for a,b in zip(pts,pts[1:]):
                p.girder(a,b,t.CROWN-.661,t.CROWN-.147,.164,"stone")
                p.girder(a,b,t.CROWN-.147,t.CROWN-.089,.217,"pale")
    c.obstacle(K,-321.5,-136.174,15.95,15.72,t.Z-.212,9.728)
    c.obstacle(K,-296.83,-161.61,13.832,19.71,t.Z-.231,9.713)
    s.free(-321.53,-136.11,18.2,17.258)
    s.free(-295.095,-161.67,21.66,22.378)


def corners(c):
    # A plant-filled strip flanks the OUTSIDE of each smaller stair.
    g=Random(51139)
    with grid(c,"corner_beds") as p:
        for s in (-1,1):
            ax,ay=t.DIAG
            for j in range(3):
                h=t.PAD+.519+j*.549
                def pos(d,l):
                    return s*(ax-d*.70710678+.70710678*l),ay+.70710678*(d+l)
                a=j*.894
                d=(j+1)*.894
                bed(c,p,[pos(a,.012),pos(a,1.453),pos(d,1.453),pos(d,.012)],t.Z-.079,h,g)
                u,v=pos(a+.438,.742)
                c.instance(c.part(K,"clipped_"+str(2-j)),*t.place(u,v),h-.024,1.36*j,.609)
            guard(c,s*(ax-.411),ay+1.132,2.58,1.099,t.PAD,1.361,s*pi*.25)
            # Fill the triangular strip from each portal column to the
            # adjacent small canopy and shutter threshold.
            wall=[t.local(-309.453,-128.32),t.local(-309.453,-133.324)] if s==1 else [
                  t.local(-289.65,-147.541),t.local(-294.79,-147.541)]
            poly=Polygon([(s*t.CORNER,t.LIP),(s*ax,ay),*wall[::-1]])
            if not poly.is_valid:poly=poly.convex_hull
            p.prism(poly,t.Z-.129,t.PAD-.002,"granite")
    # Upper corner windows visible in the lateral faces.
    body=c.part(K,"flank_windows")
    for x,y,yaw,w in [(-313.369,-130.837,pi/2,5.133),(-292.329,-151.721,pi,4.879)]:
        with body.at(x,y,0,yaw):
            metal(body,0.,-.014,t.SILL,w-.384,t.LINTEL-t.SILL,5)
            metal(body,0.,-.036,t.PAD+3.292,w-.659,1.418,5)
            for side in (-1,1):
                body.box(side*(w/2-.041),-.099,9.511,.278,.392,10.514,"pale")
            body.box(0,-.214,t.CROWN-.662,w,.297,.596,"tile_maroon")
            for j in range(5):
                body.box(0,-.377,t.CROWN-.894+j*.115,w,.044,.036,"rose_eave")
            for side in (-1,1):conditioner(body,side*1.529,-.367,t.UPPER-.361)
        c.obstacle(K,x,y,w-.143,.437,t.STORE,7.638,yaw)
    # Unbranded projecting shutters at the former service outlets.
    with body.at(-292.292,-147.564,t.PAD,pi):
        body.box(0.,2.1,1.462,4.956,4.183,2.976,"pale")
        body.box(0.,-.04,1.07,4.247,.106,2.142,"ash2")
        for j in range(26):
            body.box(0.,-.106,.068+j*.08,4.206,.037,.012,"cool")
        for s in (-1,1):
            body.box(s*2.131,-.127,1.157,.245,.201,2.33,"terra")
        band(body,0,-.112,2.589,5.023,.283,.913,"dining_ceramic","white")
        sign(body,"培训",0,-.266,2.571,.506,"pale",spacing=1.317)
        body.box(0.,2.018,3.138,5.197,4.351,.212,"blue")
        for j in range(39):
            body.box(-2.483+j*.13,2.018,3.257,.036,4.382,.046,"car_blue")
    c.obstacle(K,-292.29,-149.63,4.927,4.198,t.Z,3.832)
    with body.at(-309.452,-130.842,t.PAD,pi/2):
        body.box(0,2.083,1.298,5.011,3.986,2.819,"bracket")
        metal(body,0.,.049,.081,4.81,2.281,6)
        for j in range(-10,11):
            for signum in (-1,1):
                body.tube((j*.21,-.21,.322),(j*.21+signum*.239,-.21,2.198),
                          .015,"brushed",6)
        body.box(0.,1.819,2.539,5.11,4.321,.124,"clad")
        for j in range(39):
            body.box(-2.488+j*.132,1.819,2.621,.048,4.39,.056,"ash3")
    c.obstacle(K,-311.481,-130.842,4.002,4.95,t.Z,3.535)


def market(c,s):
    p=c.part(K,"market")
    x,y,h=t.UNIT_X,t.UNIT_Y,t.STORE
    a=-289.684
    b=-274.492
    mid=(a+b)*.5
    w=b-a
    p.block(a,b,-171.718,y,t.Z-1.704,10.991,"wall")
    p.block(a-.137,b+.119,-171.88,y+.13,10.991,11.151,"bitumen")
    for u in (a+.036,b-.025):
        p.box(u,-161.731,11.194,.175,20.241,.252,"smoke")
    for j in range(4):
        p.box(mid,-154.217-j*4.417,11.218,w-.047,.169,.129,"seam")
    c.obstacle(K,mid,-161.703,w,19.912,t.Z,7.186)
    s.free(mid,-159.92,w+2.6,24.27)
    with p.at(x,y+.039,h,pi):
        frontage(p,0.,0.,.023,3.841,2.297)
        p.box(0.,-.043,2.45,3.906,.076,.257,"frost")
        p.box(-2.876,-.097,1.53,1.62,.044,1.024,"white")
        p.wall(-2.876,-.122,1.52,1.393,.781,"court_green")
        for j in range(4):
            p.wall(-2.876,-.124,1.791-.173*j,1.148,.033,"paper")
    with p.at(mid,y+.059,0.,pi):
        band(p,0.,-.162,10.249,w+.052,.489,2.089,"lemon","cyan_pottery")
        sign(p,"教育超市",2.611,-.429,10.427,1.029,"cyan_pottery",spacing=1.075,thick=.032)
        sign(p,"南大店",5.681,-.427,10.236,.422,"cyan_pottery",spacing=1.113,thick=.03)
        for j in range(2):metal(p,-5.781+2.442*j,0.,7.484,2.103,1.549,3,False)
    # The sign lettering describes one photo. No contemporary business
    # claim and no copied graphic marks or external vendor advertisements.
    return mid
