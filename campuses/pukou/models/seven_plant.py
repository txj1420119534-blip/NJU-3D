"""Canteen service plant. Dimensions outside each case are photo estimates.

Only externally visible elements are modelled. Ribs, filters, supports
and duct returns are inferred, with no claim as to equipment type.
"""
from math import pi
from seven_shell import room,cut,KEY,b,DECK
import seven_back as r


def cases(c):
    for i,(key,(u,v,x,y,z)) in enumerate(r.BOXES.items()):
        a=r.SKEW if key=="lean" else 0.
        steel="collector_edge" if not i else "metal"
        side=("pane3","cool","canopy_weathered")[i]
        top=("rust","pearl","whitewash")[i]
        with room(c,"box_"+key,("battens_"+key,1)) as (p,f):
            with p.at(-u,v,0.,-a),f.at(-u,v,0.,-a):
                # The top of the oblique hood projects over the coping.
                # Its legs and the foot of the casing are inside the deck.
                seat=y-.442 if key=="lean" else y
                for q in (-.143,.143-x):
                    f.box(q,seat*.5,DECK+.094,.148,seat-.297,.188,"rail")
                p.block(-x,0.,0.,seat,DECK+.157,z-.066,side)
                if seat<y:p.block(-x,0.,seat,y,b.TOP+.023,z-.066,side)
                p.block(-x,0.,0.,y,z-.066,z,top)
                if i<2:
                    for k in range(5):
                        f.box(k*(-x/4.),y*.5,z+.008,.048,y,.026,steel)
                    for k in range(3):
                        f.box(-x*.5,k*y*.5,z+.012,x,.041,.029,steel)
                    for x0 in (-x,0.):
                        for k in range(3):
                            f.box(x0,k*y*.5,(DECK+.129+z)*.5,.055,.066,z-DECK-.136,steel)
                        for k in range(1,8 if i else 4):
                            h=(z-DECK-.31)*k/(8 if i else 4)
                            f.box(x0,y*.5,DECK+.197+h,.062,y-.119,.033,"chrome_edge")
                    for k in range(4):
                        f.box(-x*k/3.,.0,(DECK+.18+z)*.5,.051,.047,z-DECK-.18,steel)
                    if i:f.box(-x*.5,-.014,(DECK+.21+z)*.5,x,.032,.073,steel)
                else:
                    for k in range(10):
                        f.box(-x*.5,k*y/10.,z+.004,x,.023,.013,"wall")
                    for k in range(8):
                        h=DECK+.284+.222*k
                        run=seat if h<b.TOP+.05 else y
                        f.box(-x-.016,run*.5,h,.038,run-.058,.031,"dining_reveal")
                    p.box(.013,seat*.5,(DECK+.214+z)*.5,.048,seat-.132,z-DECK-.318,"unlit")
                    for k in range(9):
                        f.box(.046,seat*.5,DECK+.371+k*.174,.057,seat-.199,.046,"rail")
                    for k in range(7):
                        f.box(-x*.5,y+.007,b.TOP+.126+.158*k,x-.033,.032,.031,"canopy_rib")
                # Returns towards the open crown and the east plinth.
                if i==0:
                    p.block(-x-1.932,-x,.461,y-.464,DECK+.457,z-.141,"tile")
                    p.block(-x-1.932,-x-1.338,.457,y-.461,DECK,DECK+.471,"rust")
                    f.box(-x-1.455,y*.5,z-.14,.052,y-.817,.038,"chrome_edge")
                elif i==1:
                    p.block(-x-1.878,-x,.421,y-.332,z-1.124,z-.249,"chrome")
                    p.block(-x-2.215,-x-1.374,.367,y-.286,DECK,z-.198,"cool")
                    f.box(-x-1.786,y*.5,z-.153,.925,y-.557,.103,"metal")
                else:
                    f.cyl(-x-.641,y*.516,DECK,.501,1.042,"rail",16)
                    f.cyl(-x-.641,y*.516,DECK+1.028,.523,.093,"brushed",16)
                    f.cyl(-x-.641,y*.516,DECK+1.116,.346,.058,"seam",16)


def collectors(p,x,y,z,tone="rose"):
    """One roof cylinder and sloped collector with triangular feet."""
    with p.at(x,y,z):
        for u in (-.756,.756):
            for v in (.0,1.91):
                p.box(u,v,.071,.194,.196,.142,"concrete")
            p.tube((u,.0,.072),(u,1.51,1.209),.048,tone,6)
            p.tube((u,1.922,.084),(u,1.51,1.209),.048,tone,6)
            p.tube((u,.0,.114),(u,1.932,.114),.035,tone,6)
        for i in range(15):
            u=-.701+.1*i
            p.tube((u,.061,.139),(u,1.474,1.203),.046,
                   "collector" if i%3 else "collector_sky",8)
        p.tube((-.824,.057,.136),(.824,.057,.136),.066,tone,8)
        p.tube((-.884,1.517,1.286),(.884,1.517,1.286),.193,"metal",14)
        for s in (-1,1):
            p.tube((s*.747,1.517,1.286),(s*.81,1.517,1.286),.199,tone,14)


def equipment(c):
    # Four compact pale units on the eastern parapet. The uppermost rib
    # on the dark front is slightly behind the coping, as in 2-08.
    p=c.part(KEY,"rim_units")
    p.box(0.,.0,.416,.963,.564,.861,"pearl")
    p.box(0.,-.285,.394,.842,.033,.753,"rail")
    p.box(0.,.0,.883,1.018,.609,.074,"metal")
    for j in range(8):
        p.box(0.,-.309,.108+j*.08,.836,.022,.023,"seam")
    for u in (-.31,.31):
        p.box(u,.0,-.044,.056,.576,.102,"brushed")
    for t in (5.012,11.555,18.1,24.678):
        c.instance(p,*b.world(.209,t),b.TOP+.095,b.YAW+pi*.5)
    # Repeated vent pipes with rain cap and flashing.
    stack=c.part(KEY,"stack",1)
    stack.cyl(.0,.0,-.013,.147,.06,"seven_reveal",9)
    stack.cyl(.0,.0,.031,.074,.361,"whitewash",8)
    stack.cyl(.0,.0,.39,.082,.036,"rail",8)
    stack.cyl(.0,.0,.424,.104,.026,"pearl",8)
    for u,v in r.STACKS:
        c.instance(stack,*b.world(u,v),DECK,b.YAW)
    with room(c,"blue_shed",("blue_shed_rails",1)) as (p,f):
        u,l=-4.633,.938
        a,d=31.348,34.4
        h=14.087
        for x in (u+.189,l-.187):
            for y in (a+.177,d-.177):
                cut(f,x-.154,x+.154,y-.174,y+.174,DECK,DECK+.126,"concrete")
                cut(f,x-.062,x+.062,y-.062,y+.062,DECK+.114,h,"rail")
            cut(f,x-.174,x+.174,a,d,h-.171,h-.069,"steel_sheet")
        cut(p,u,l,a,d,h-.092,h,"canopy_weathered")
        for k in range(21):
            x=u+.057+k*(l-u-.113)/20.
            cut(f,x-.017,x+.017,a,d,h-.017,h+.026,"canopy_cyan")
    with room(c,"thermal",("motors",1)) as (solar,k):
        for v in (54.553,61.924):
            collectors(solar,-39.805,v,DECK,"azalea")
        # Small cluster south of the skylight service roof.
        for x,y,n in [(15.226,32.673,3),(21.802,32.536,2)]:
            for j in range(n):
                with k.at(-x-.797*j,y,DECK):
                    k.box(.0,.0,.106,.692,.972,.212,"cool")
                    k.box(.0,.0,.371,.568,.734,.336,"lemon" if j==1 else "brushed")
                    k.tube((0.,-.427,.51),(0.,.463,.51),.226,"rail" if j==1 else "honey",12)
                    k.tube((0.,-.527,.51),(0.,-.41,.51),.201,"chrome",12)
                    k.tube((0.,.458,.51),(0.,.993,.51),.084,"yellow",8)
                    k.tube((0.,.961,.51),(0.,.961,.0),.083,"silver",8)


def build(c):
    cases(c)
    equipment(c)
