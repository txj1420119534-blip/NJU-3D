"""Open crown wall and fifteen pyramidal skylights from the 2-17 plan view."""
from math import cos,sin,radians,pi
import numpy as np
from random import Random
from seven_shell import b,w,room,facade,slab,cut,DECK,CEILING,KEY,DRAW,LINE


def crown(c):
    # Keep openings above and below the continuous beam.
    walk=[(w.X-w.R,y) for y in np.linspace(w.BACK,w.Y,4)[:-1]]
    walk.extend(w.circle(a,w.R) for a in np.linspace(-90.,90.,29))
    walk.extend((w.X+w.R,y) for y in np.linspace(w.Y,b.WEST[1],7)[1:])
    # Curved stretch set out on the same radius as the western return.
    # End plates carry on past the cladding on outrigger brackets.
    with room(c,"ribbon","open_posts","feet") as (band,pier,shoe):
        for i,(a,d) in enumerate(zip(walk,walk[1:])):
            with facade(a,d,band,pier,shoe) as n:
                band.block(-.018,n+.018,-.15,.15,13.541,14.792,DRAW)
                band.block(-.018,n+.018,-.153,.153,14.792,14.849,"seven_return")
                band.block(-.017,n+.017,-.167,.167,w.H-.263,w.H-.082,LINE)
                band.block(0.,n,-.167,.0,w.H-.082,w.H,"seven_ledge")
                band.block(0.,n,.0,.166,w.H-.082,w.H,"seven_ledge")
                pier.block(-.117,.117,-.127,.129,14.827,w.H-.241,DRAW)
                if i%3==0 or i==len(walk)-2:
                    support=1.842 if i>16 else .178
                    # The chain rounds the outside in the opposite
                    # direction to the walls, so its local -Y faces in.
                    shoe.block(-.164,.164,-support,.132,13.192,13.614,"seven_reveal")
                    pier.block(-.122,.122,-support-.071,-support+.228,DECK-.072,13.479,"porcelain")
        u,v=walk[-1]
        pier.box(-u,v,(w.H+14.798)*.5,.235,.257,w.H-14.798,DRAW)


def skylights(c):
    u,v,dx,dy,z,f=b.GLASS
    u0,u1=u-.5*dx,u+2.5*dx
    v0,v1=v-.5*dy,v+4.5*dy
    with room(c,"lanterns","lantern_frames","clerestory") as (p,t,g):
        for i in range(3):
            for j in range(5):
                x,y=u+i*dx,v+j*dy
                peak=(-x,y,z)
                corners=[(-x+dx*a,y+dy*d,f) for a,d in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
                for k,a in enumerate(corners):
                    d=corners[(k+1)%4]
                    p.panel([a,d,peak],"curtain")
                    t.tube(a,peak,.043,"chrome_edge",6)
                t.box(-x,y,z-.034,.182,.184,.078,"silver")
        # Continuous purlins span between the bearing walls of the light well.
        for i in range(4):
            x=u0+dx*i
            cut(t,x-.071,x+.071,v0-.074,v1+.074,f-.172,f+.026,"rail")
        for i in range(6):
            y=v0+dy*i
            cut(t,u0-.039,u1+.039,y-.068,y+.068,f-.243,f+.022,"chrome_edge")
        corners=[(u0,v0),(u0,v1),(u1,v1),(u1,v0),(u0,v0)]
        for a,d in zip(corners,corners[1:]):
            with facade(a,d,g) as n:
                g.block(0.,n,-.247,0.,CEILING-.066,13.062,DRAW)
                g.block(0.,n,-.247,0.,13.678,f,"white_tile")
                for h in (13.084,13.643):
                    g.box(n*.5,-.131,h,n,.187,.04,"steel_sheet")
                g.wall(n*.5,-.093,13.362,n,.596,"curtain")
                count=round(n/1.536)
                for j in range(count):
                    g.box(n*j/count,-.127,13.368,.127,.217,.64,"brushed")


def cabin(c):
    a,s,d,n,z=b.CABIN
    with room(c,"roof_hatch","hatch_frame") as (p,k):
        cut(p,a,d,s,n,DECK,z-.164,DRAW)
        cut(p,a,d,s,n,z-.164,z-.115,"seven_roof")
        for u in (a+.073,d-.073):
            cut(p,u-.073,u+.073,s,n,z-.124,z,"seven_reveal")
        for v in (s+.073,n-.073):
            cut(p,a,d,v-.073,v+.073,z-.127,z,"seven_return")
        cut(p,d-4.46,d+.032,s-1.417,s+.16,z-1.13,z-.983,"seven_return")
        for j in range(3):
            k.box(-d+.91+.959*j,s-.043,(z+DECK-.37)*.5,.921,.095,z-DECK-.742,"pane1")
            k.box(-d+.91+.959*j,s-.105,DECK+.147,.957,.149,.24,"metal")
        for u in (a+1.437,d-6.941):
            k.box(-u,s-.065,DECK+1.161,1.162,.138,1.211,"seven_reveal")
            for v in (-.263,.263):
                k.wall(-u+v,s-.139,DECK+1.161,.469,1.08,"pane2")
        # Handrail on the roof around the maintenance access.
        for u0,u1,y in [(a,d-4.677,s-1.043),(d-4.379,d+.188,s-1.538)]:
            for h in (.486,.959):
                k.tube((-u0,y,DECK+h),(-u1,y,DECK+h),.026,"chrome",6)
            for x in np.linspace(u0,u1,6):
                k.cyl(-x,y,DECK-.014,.023,.986,"chrome",6)


def towers(c):
    e,s,h,n,z=b.EAST
    with room(c,"south_fin","ventilation","roof_tower","tower_windows") as (p,f,t,q):
        cut(p,e,h,s,n,DECK,z-2.773,DRAW)
        cut(p,e,h,s,n,z-2.773,z-2.55,LINE)
        cut(p,e,h,s,n,z-.708,z,LINE)
        step=(n-s)/6
        for i in range(7):
            a=s+step*i
            cut(p,e,h,max(s,a-.229),min(n,a+.229),z-2.55,z-.708,DRAW)
        for i in range(6):
            a=s+step*i+.229
            d=s+step*(i+1)-.229
            cut(f,e+.237,e+.297,a,d,z-2.55,z-.708,"unlit")
            cut(f,h-.393,h-.341,a,d,z-2.55,z-.708,"seven_glass")
            for y in (a+.083,d-.083):
                cut(f,e+.136,e+.184,y-.042,y+.042,z-2.55,z-.711,"brushed")
        # Taller stack to the west. Wall defines the roof horizon across
        # the back of the kitchen. Roof machinery is visible from the east.
        e,s,h,n,z=b.WEST
        x=e-2.517
        cut(t,x,h+.568,s-.224,n+.193,DECK,17.511,DRAW)
        for v in (13.988,16.468,17.446):
            cut(t,x-.041,h+.602,s-.267,n+.228,v-.146,v+.112,LINE)
        cut(t,e,h,s,n,17.465,z-.613,"seven_reveal")
        cut(t,e,h,s,n,z-.613,z,"white_tile")
        cut(t,e-.044,h+.038,s-.035,n+.035,z-.707,z-.541,"seven_ledge")
        for j in range(3):
            v=s+(j+.5)*(n-s)/3
            q.box(-x+.021,v,14.013,.051,2.017,1.397,"rail")
            for i in range(3):
                q.box(-x+.059,v+(i-1)*.65,14.013,.033,.589,1.287,"pane1")
        cut(t,e-1.29,e+.494,s,n,17.372,19.488,DRAW)
        cut(t,e-1.319,e+.513,s-.035,n+.035,19.384,19.611,LINE)
        cut(q,e-.853,e,s+.132,n-.132,19.611,21.563,"charcoal")
        for i in range(23):
            y=s+.294+i*(n-s-.588)/22
            cut(q,e-1.244,e-.809,y-.047,y+.047,19.618,21.69,"seven_reveal")
        cut(t,e-1.619,e+.067,s-.046,n+.046,21.583,22.064,"stone")
        cut(t,e-1.649,e+.101,s-.097,n+.097,22.036,22.133,"slate")


def build(c):
    crown(c)
    skylights(c)
    cabin(c)
    towers(c)
