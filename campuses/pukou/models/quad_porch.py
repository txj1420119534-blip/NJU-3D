"""Three-riser entry porches with separate access on the south return."""
from math import pi,sin
from random import Random
import humanities as h
from foresteps import slope
from refectory_stairs import rail
from quad_skin import local,barrier,clad

X=h.DOOR_X
Y=h.DOOR_Y
L,R=h.ENTRY_X,h.ENTRY_R
S=-h.DEEP
Z=h.SILL
BOTTOM=h.YARD
FRONT=h.FIRST


def flight(p,q,width):
    for i in range(3):
        y=i*h.STEP_D
        high=BOTTOM+(i+1)*h.STEP_H
        p.block(-width/2,width/2,y,y+h.STEP_D,h.BASE,high,"quad_floor1")
        p.box(0.,y+.019,high-.015,width+.006,.076,.029,"stone")
        q.box(0.,y+.047,high+.001,width,.025,.004,"quad_grout")
        for k in range(1,10):
            q.box((k*.1-.5)*width,y+.176,high+.001,.01,.33,.004,"quad_grout")


def fins(p,q,l,r):
    for x in (l+.118,(l+r)*.5,r-.118):
        p.box(x,S+.527,Z+1.895,.167,.226,3.817,"lacquer_shadow")
    for k in range(38):
        z=Z+.089+k*.099
        p.box((l+r)*.5,S+.386,z,r-l,.414,.057,"quad_copper" if k%3 else "red_lacquer")
        q.box((l+r)*.5,S+.172,z+.004,r-l,.039,.027,"dining_ceramic")


def south(c):
    half=4.256
    with local(c,"gateSouth") as p,local(c,"gateSouth_trim",1) as q:
        # Two cuts over the flanks, a lower slab in the centre and a bright
        # raised rim. East has a side opening over a sloping approach.
        u=h.CABIN
        down=u-1.04
        inner=-h.ENTRY_DEPTH
        for y in (S,-.446):
            with p.at(X,y):
                clad(p,-h.WIDE/2,h.WIDE/2,down,u,7,depth=.491)
                p.box(0.,.226,u-.018,h.WIDE+.031,.556,.069,"quad_trim")
        for i in (-1,1):
            x0,x1=(L,L+.588) if i<0 else (R-.588,R)
            x=(x0+x1)*.5
            # The front fascia supplies the outer face. Avoid a second
            # face across the same tiles on both of the outside corners.
            p.block(x0,x1,S+.024,-.001,down,u,"quad_ash")
            p.box(x,S*.5,u-.024,.627,-S,.08,"quad_trim")
            for j in range(1,12):
                q.box(x,S+j*(-S)/12,(down+u)/2,.608,.012,u-down,"quad_grout")
            # Short pillar at the front and the long rectangular abutment
            # against the glazed wall. The side aperture remains open.
            for b,t in ((S,S+.914),(-4.204,-1.127)):
                l,r=(L,L+1.218) if i<0 else (R-1.218,R)
                p.block(l,r,b,t,h.BASE,down+.017,"quad_ash")
                barrier(c,l,r,b,t,h.BASE,down)
                for level in range(1,6):
                    q.box((l+r)/2,(b+t)/2,Z+.611*level,r-l+.012,t-b+.009,.009,"quad_grout")
                if b==S:
                    with p.at(l,b-.014):clad(p,0.,r-l,Z,down,2,depth=.018)
            l,r=(L+1.13,X-half) if i<0 else (X+half,R-1.13)
            fins(p,q,l,r)
            barrier(c,l,r,S+.171,S+.718,Z,down)
        a,b=L+3.431,R-3.431
        p.block(a,b,S+.431,-.271,down,u-.377,"quad_trim")
        p.box(X,(S-.134)/2,u-.362,b-a,-S-.345,.048,"quad_dry")
        for x in (a,b):
            p.box(x,S/2.,u-.344,.118,-S-.251,.739,"quad_grout")
        p.block(L,R,inner,-.021,Z+3.037,down+.169,"quad_ash")
        # Stone landing, on axis with the open doors. Avoid a sill across
        # the accessible side. The top three edges share a common elevation.
        p.block(L,h.RAMP_START,S,inner,h.BASE,Z,"quad_floor1")
        p.block(h.RAMP_START,R,S,h.RAMP_Y-h.RAMP_WIDTH/2,h.BASE,Z,"quad_floor1")
        p.block(h.RAMP_START,R,h.RAMP_Y+h.RAMP_WIDTH/2,inner,h.BASE,Z,"quad_floor1")
        for i in range(-4,5):
            q.box(X+i*.955,(S+inner)*.5,Z+.001,.013,inner-S,.004,"quad_dry")
        for i in range(1,4):
            q.box(X,S+i*.965,Z+.001,11.528,.01,.004,"quad_dry")
        with p.at(X,FRONT),q.at(X,FRONT):flight(p,q,2*half)
        q.box(X,-h.ENTRY_DEPTH-.433,Z+.007,4.01,.826,.016,"quad_mullion")
        for i in range(11):
            q.box(X,-h.ENTRY_DEPTH-.071-.071*i,Z+.017,3.977,.025,.007,"quad_hinge")
        for dx in (-2.845,0.,2.845):
            p.box(X+dx,-6.055,down-.023,.418,.408,.068,"tube_light")
    # The upper volume is a separate obstruction in fly mode.
    barrier(c,L,R,S,0.,down,u)


def ramp(c):
    y=h.RAMP_Y
    x,w,d=h.RAMP_START,h.RAMP_WIDTH*.5,h.RAMP_LENGTH
    with local(c,"ramp") as p,local(c,"rampBars",1) as q:
        with p.at(x,y,0.,-pi/2),q.at(x,y,0.,-pi/2):
            slope(p,-w,w,0.,d,h.BASE,h.BASE,Z,BOTTOM,"quad_floor2")
            for s in (-1,1):
                a=s*(w-.066)
                slope(p,a-.066,a+.066,0.,d,h.BASE,h.BASE,Z+.112,BOTTOM+.112,"quad_grout")
                rail(p,a,.028,Z+.107,a,d-.092,BOTTOM+.111,6,.854)
                for i in range(1,38):
                    v=i*d/38
                    b=Z+(BOTTOM-Z)*i/38
                    q.cyl(a,v,b+.128,.012,.793,"brushed",6)
                barrier(c,x,x+d,y-a-.086,y-a+.086,h.BASE,Z+.968)
            for k in range(1,7):
                v=k*d/7
                z=Z+(BOTTOM-Z)*k/7
                q.box(0.,v,z-.003,1.754,.026,.011,"quad_grout")
        p.box(x+d+.076,y,BOTTOM-.091,.219,w*2,.189,"quad_stain")
        for i in range(17):
            q.box(x+d+.079,y+.109*(i-8),BOTTOM+.009,.161,.071,.018,"quad_tin")


def east(c):
    # The three steps face the star and run parallel to the glass sides.
    with local(c,"gateEast") as p,local(c,"gateEast_trim",1) as q:
        toe,end=h.EAST_FIRST,h.EAST_END
        with p.at(toe,Y,0,pi/2),q.at(toe,Y,0,pi/2):
            flight(p,q,7.656)
        p.block(h.EAST_GATE,end,Y-3.84,Y+3.84,h.BASE,Z,"quad_floor1")
        for i in range(-3,4):
            q.box((end+h.EAST_GATE)/2,Y+.935*i,Z+.001,end-h.EAST_GATE,.012,.004,"quad_grout")
        p.box((toe+h.LENGTH)/2,Y,.982,toe-h.LENGTH+.32,8.121,.083,"quad_dark")
        p.box((toe+h.LENGTH)/2,Y,1.029,toe-h.LENGTH+.28,8.087,.028,"quad_tin")
        for i in range(-4,5):
            y=Y+.986*i
            q.box((toe+h.LENGTH)/2,y,.921,toe-h.LENGTH+.017,.098,.107,"quad_mullion")
            q.box((toe+h.LENGTH)/2,y,1.041,toe-h.LENGTH,.041,.042,"quad_dry")
            if i%2==0:
                p.tube((h.LENGTH,y,.384),(toe-.21,y,.938),.044,"quad_dark",7)
        for x in (h.LENGTH+.223,toe-.08):
            p.box(x,Y,.906,.125,8.002,.116,"quad_mullion")
        for i in (-1,1):
            # No solid rail is visible between this entry and the walk.
            p.block(end-.22,toe,Y+3.834*i-.075,Y+3.834*i+.075,
                    h.BASE,Z+.019,"quad_ash")


def troughs(c):
    # Two low boxes visible in the 1-08 return. The taller red mass
    # is closer to the louvres. Colours and bloom state are seasonal.
    rng=Random("PK/quad/entry")
    with local(c,"boxes") as p,local(c,"petals",1) as q:
        for sign in (-1,1):
            u=X+5.941*sign
            v=S-.779
            barrier(c,u-1.594,u+1.594,v-.682,v+.682,BOTTOM,BOTTOM+.667)
            with p.at(u,v,BOTTOM),q.at(u,v,BOTTOM):
                p.box(0,0,.123,3.194,1.374,.355,"quad_mullion")
                p.box(0,0,.304,3.221,1.398,.09,"chrome")
                p.box(0,0,.351,3.067,1.277,.057,"soil")
                for j in range(3):
                    for i in range(10):
                        x=(i-4.5)*.307
                        y=(j-1)*.406
                        z=.419+.059*j+.063*sin((i+.5)*pi/10)
                        p.oval(x,y,z,.261,.264,.173,"hedge" if (i+j)%2 else "hedge2",7,4,rng,.39)
                        for k in range(12):
                            t=(k//4-1)*.132
                            a=x+(k%4-1.5)*.079+rng.uniform(-.031,.029)
                            b=y+t+rng.uniform(-.038,.037)
                            height=z+.169-2*t*t+rng.uniform(-.023,.031)
                            mat=rng.choice(("yellow","rig_yellow","notice_yellow") if not j else
                                           ("hydrant_red","hydrant_ruby","hydrant_rose"))
                            q.oval(a,b,height,.078,.079,.067,mat,5,3,rng,.51)


def build(c):
    south(c)
    east(c)
    ramp(c)
    troughs(c)
