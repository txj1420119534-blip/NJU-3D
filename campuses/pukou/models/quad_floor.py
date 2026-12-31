"""Glazed plinth and two inferred circulation halls at the Humanities ring.

The aerial evidence constrains the offsets at the entrances. Recess and
yard room uses remain unknown. Leave two unbroken straight public axes
with open leaves and no glass or collision boxes across the doorways.
"""
from math import pi
import humanities as h
from quad_skin import barrier,local,ring

VOID=((6.433,9.436,2.26),(13.443,17.351,2.931))
HINGE="quad_dark"
EDGE=h.PROJECT
X=h.LENGTH
Y=h.SPAN
LO=h.SILL
HI=h.SOFFIT
GLASS_TOP=HI-.392


def window(p,l,r,count=None,front=True,seed=0,lo=LO-.143,hi=GLASS_TOP):
    # Coordinates follow a wall. An opaque back closes inaccessible rooms.
    # Above the curtain band a shallow ventilated gap receives the overhang.
    if r-l<.2:return
    height=hi-lo
    w=r-l
    count=count or max(1,round((r-l)/1.412))
    pitch=w/count
    centre=(l+r)*.5
    p.block(l,r,.015,.329,lo-.798,lo+.093,"quad_grout")
    p.block(l,r,.139,.258,lo+.073,hi,"quad_inner")
    p.block(l,r,-.006,.169,hi-.045,hi+.046,HINGE)
    bar=hi-.883
    for k in range(count):
        x=l+pitch*(k+.5)
        tone=(k+seed*3+4*k*k)%17
        # Mottled floor-to-ceiling panes below an opal transom strip.
        glass=("quad_pane6","quad_pane5","quad_pane3","quad_pane6","quad_pane5",
               "quad_pane6","quad_pane5","quad_pane4","quad_pane1","quad_pane5",
               "quad_pane6","quad_pane6","quad_pane1","quad_pane2","quad_pane6",
               "quad_pane5","quad_pane0")[tone]
        p.box(x,.092,hi-.428,pitch-.026,.057,.823,"quad_pane6" if tone%3 else "quad_pane5")
        p.block(x-pitch*.5+.014,x+pitch*.5-.014,.065,.127,lo+.075,bar,glass)
        if tone%6==1:
            p.box(x-pitch*.29,.057,(bar+lo)*.5,.107,.021,bar-lo-.127,"quad_mullion")
        if front and k%3==1:
            p.box(x,.066,hi+.181,.105,.121,.362,"quad_mullion")
    for i in range(count+1):
        x=l+.039+(r-l-.078)*i/count
        p.box(x,.021,(lo+hi)/2,.087,.161,height+.083,HINGE)
        p.box(x,-.065,(lo+hi)/2,.034,.036,height-.021,"quad_hinge")
    for z in (lo+.112,bar):
        p.box(centre,-.014,z,w,.128,.064,HINGE)
    if front:
        p.box(centre,.736,hi+.021,w,1.529,.161,"quad_grout")
        p.box(centre,.117,hi+.108,w+.011,.364,.081,"quad_tin")
        p.box(centre,1.314,hi+.109,w,.471,.108,"quad_dark")
        p.box(centre,1.594,hi+.24,w,.18,.47,"quad_inner")
        for i in range(1,count):
            p.box(l+i*pitch,.86,hi+.113,.03,1.271,.025,"quad_dark")


def outside(c):
    # Each extension terminates at a visible full-height return. Multiple
    # cuts on the east facade distinguish the service alcoves from the door.
    with local(c,"street_glass") as p:
        for y,angle in ((-EDGE,0.),(Y+EDGE,pi)):
            with p.at(X*.5,y,0,angle):
                left,right=-X*.5-EDGE,X*.5+EDGE
                for i,(l,r) in enumerate(((left,-h.WIDE/2),(h.WIDE/2,right))):
                    window(p,l,r,seed=i+3)
        for east in (True,False):
            edge=X+EDGE if east else -EDGE
            with p.at(edge,0 if east else Y,0,pi/2 if east else -pi/2):
                end=-EDGE
                gaps=[*VOID,(h.DOOR_Y-3.933,h.DOOR_Y+3.933,EDGE+.442)]
                if not east:gaps=[(Y-h.DOOR_Y-3.922,Y-h.DOOR_Y+3.922,3.19)]
                for i,(l,r,d) in enumerate(gaps):
                    window(p,end,l,seed=i)
                    for x,turn in ((l,pi/2),(r,-pi/2)):
                        if east and i<2 and x==r:
                            p.block(x,x+.143,.026,d+.028,h.YARD,HI,"quad_trim")
                            p.box(x-.016,d*.54,-1.16,.04,.206,.181,"quad_dark")
                            p.box(x-.019,d*.54,-1.153,.043,.141,.022,"quad_tin")
                            continue
                        with p.at(x,0.,0.,turn):
                            window(p,-d if turn<0 else 0,0 if turn<0 else d,
                                   front=False,seed=2+i)
                    if not east or i<2:
                        with p.at(0.,d,0.):
                            window(p,l,r,front=False,seed=i,lo=h.YARD+.034,hi=HI-.087)
                        p.block(l,r,0.,d+.12,h.BASE,h.YARD+.027,"quad_floor0")
                        p.block(l,r,.135,d+.11,HI-.858,HI+.051,"quad_ash")
                        if east:
                            p.block(l,r,.051,.139,HI-.903,HI-.328,"quad_pane5")
                            for a in (l,(l+r)/2,r):
                                p.box(a,.013,HI-.601,.086,.126,.637,HINGE)
                            for a in (HI-.936,HI-.316):
                                p.box((l+r)/2,.014,a,r-l,.14,.076,HINGE)
                    end=r
                window(p,end,Y+EDGE,seed=11)
        # North centre is covered by the continuous glazed base behind
        # a deliberately modest return. Exact door placement uncertain.
        with p.at(X/2,Y+.719,0.,pi):
            window(p,-h.WIDE/2,h.WIDE/2,11,False,8)
            for u in (-h.WIDE/2,h.WIDE/2):
                p.box(u,.09,-1.514,.192,1.76,3.692,"quad_ash")
        # Yard walls face into the void.
        with p.at(h.WEST,h.NORTH):
            window(p,0,h.EAST-h.WEST,32,False,3,LO,HI-.118)
        with p.at(h.WEST,h.SOUTH,0,pi/2):
            window(p,0,h.NORTH-h.SOUTH,15,False,2,LO,HI-.118)
        with p.at(h.DOOR_X,h.SOUTH,0,pi):
            window(p,h.DOOR_X-h.EAST,-h.CORRIDOR/2,front=False,lo=LO,hi=HI-.118)
            window(p,h.CORRIDOR/2,h.DOOR_X-h.WEST,front=False,lo=LO,hi=HI-.118)
        with p.at(h.EAST,h.DOOR_Y,0,-pi/2):
            window(p,h.DOOR_Y-h.NORTH,-h.CORRIDOR/2,front=False,lo=LO,hi=HI-.118)
            window(p,h.CORRIDOR/2,h.DOOR_Y-h.SOUTH,front=False,lo=LO,hi=HI-.118)


def bases(c):
    # Closed core solids stop before each walkable passage, including in
    # the 2.5-D collision map. The courtyard has its own continuous slab.
    a,b=h.SOUTH_LEFT,h.SOUTH_RIGHT
    c0,d=h.EAST_LEFT,h.EAST_RIGHT
    cores=[(-EDGE+.152,h.ENTRY_X,-EDGE+.145,h.SOUTH),
           (h.ENTRY_R,X+EDGE-.193,-EDGE+.145,h.SOUTH),
           (h.ENTRY_X,a,.044,h.SOUTH),(b,h.ENTRY_R,.044,h.SOUTH),
           (-EDGE+.235,X+EDGE-.292,h.NORTH,Y+.475),
           (-EDGE+.26,h.WEST-.193,h.SOUTH,h.NORTH),
           (h.EAST+.16,X+EDGE-.171,h.SOUTH,c0),
           (h.EAST+.16,X+EDGE-.181,d,h.NORTH)]
    with local(c,"core") as p:
        for l,r,y0,y1 in cores:
            # Pull back the bulk behind the shallow recesses at both ends.
            left=max(l,1.92) if l<0 else l
            right=min(r,X-1.992) if r>X else r
            p.block(left,right,y0+.216,y1-.193,h.BASE,HI+.013,"quad_ash")
            if l<0. or r>X:
                # Place the collider at the inside face of each recess.
                # Extend it back to the curb only under the solid glazing.
                l0=l if l>=0 else 1.583
                r0=r if r<=X else X-1.458
                barrier(c,l0,r0,y0,y1,h.BASE,HI)
                for east in (False,True):
                    if east and r<=X or not east and l>=0:continue
                    a0,b0=(r0,r) if east else (l,l0)
                    start=y0
                    holes=(*VOID,(h.DOOR_Y-3.933,h.DOOR_Y+3.933,EDGE+.442)) if east else (
                            (h.DOOR_Y-3.922,h.DOOR_Y+3.922,3.19),)
                    for s,t,depth in holes:
                        if t<=y0 or s>=y1:continue
                        if s>start:barrier(c,a0,b0,start,s,h.BASE,HI)
                        stop=X+EDGE-depth
                        if east and stop>r0:barrier(c,r0,stop,max(s,y0),min(t,y1),h.BASE,HI)
                        start=min(y1,t)
                    if y1>start:barrier(c,a0,b0,start,y1,h.BASE,HI)
            else:
                barrier(c,l,r,y0,y1,h.BASE,HI)
        for l,r,b0,t0 in ring():
            p.block(l+.003,r-.002,b0+.004,t0-.003,HI-.134,HI+.039,"quad_trim")
        # Keep the two room entrances in full shade. The plate above the
        # glazed band is a return of the lower curtain-wall profile.
        p.box(X*.5,Y-.21,HI-.29,h.WIDE+.07,2.133,.702,"quad_inner")
        p.box(.417,h.DOOR_Y,HI-.32,1.248,11.39,.731,"quad_inner")
        for x in (.12,X-.12):
            p.box(x,Y*.5,HI-.219,.213,Y-.31,.578,"quad_inner")
    with local(c,"courtSlab") as p:
        for l,r,b,t in [(h.WEST-.121,h.EAST+.123,h.SOUTH-.023,h.NORTH+.051),
                        (a-.381,b+.379,-h.ENTRY_DEPTH,h.SOUTH),
                        (h.EAST,h.EAST_GATE,h.EAST_LEFT-.417,h.EAST_RIGHT+.417)]:
            p.block(l,r,b,t,h.BASE,LO,"quad_floor1")
        # Inside apron follows two axes, with the sunny centre left open.
        for i in (-1,1):
            x=h.DOOR_X+i*1.872
            y=h.DOOR_Y+i*1.811
            p.box(x,(h.SOUTH+h.DOOR_Y)/2,LO+.004,.118,h.DOOR_Y-h.SOUTH,.009,"quad_stain")
            p.box((h.DOOR_X+h.EAST)/2,y,LO+.006,h.EAST-h.DOOR_X,.115,.009,"quad_stain")
        for i in range(1,31):
            p.box(h.WEST+(h.EAST-h.WEST)*i/31,(h.SOUTH+h.NORTH)/2,LO+.002,
                  .012,h.NORTH-h.SOUTH,.005,"quad_dry")
        for i in range(1,14):
            p.box((h.WEST+h.EAST)/2,h.SOUTH+(h.NORTH-h.SOUTH)*i/14,LO+.001,
                  h.EAST-h.WEST,.012,.004,"quad_dry")


def threshold(p,width,door):
    # The jambs and open sliding panels occupy the side lights. Keeping
    # the central volume completely free is important even on low LOD.
    high=2.342
    for k in (-1,1):
        a,b=(door*.5,width*.5) if k>0 else (-width*.5,-door*.5)
        if b-a<.28:raise ValueError("No space for door stiles")
        p.wall((a+b)/2,-.02,1.172,b-a-.048,2.292,"curtain")
        p.box((a+b)/2,-.068,1.085,b-a,.033,.053,"rear_rust")
        p.box((a+b)/2,-.064,.103,b-a,.132,.145,HINGE)
        for x in (a+.035,b-.035):
            p.box(x,.004,1.569,.078,.138,3.164,HINGE)
        x=k*(door*.5+.088)
        p.box(x,-.078,1.179,.072,.067,high,HINGE)
        p.tube((x,-.149,.593),(x,-.149,1.565),.019,"chrome_edge",8)
        for z in (.64,1.49):
            p.tube((x,-.148,z),(x,-.075,z),.018,"chrome_edge",8)
        for z in (.428,1.839):
            p.box(k*(door*.5+.039),-.04,z,.043,.13,.279,"quad_tin")
    p.box(0,0,high+.045,width,.197,.153,"quad_mullion")
    p.box(0,0,3.021,width,.183,.229,HINGE)
    p.box(0,0,3.181,width+.096,.185,.31,"quad_trim")
    p.wall(0.,-.019,2.698,width,.577,"curtain")
    for dx in (-door*.5,0.,door*.5):p.box(dx,0.,2.728,.043,.077,.619,"quad_hinge")


def hall(p,q,length,side):
    # X spans the hall, +Y points into the open yard. Closed lateral bays
    # and finishes are inferred from the facade grid, not a room survey.
    width=h.CORRIDOR
    for i in (-1,1):
        wall=width*.5*i
        with p.at(wall,length*.5,0,i*pi/2),q.at(wall,length*.5,0,i*pi/2):
            reverse=-i
            p.box(0.,-.13,1.603,length,.243,3.287,"quad_ash")
            p.box(0.,.009,.084,length,.078,.168,"quad_dark")
            p.box(0.,.004,2.741,length,.13,.174,"quad_grout")
            count=3 if length>14. else 2
            for j in range(count):
                x=length*((j+.5)/count-.5)*reverse
                p.box(x,.035,1.14,1.228,.099,2.28,"quad_mullion")
                p.box(x,.094,1.09,1.047,.039,2.178,"quad_dry" if j%2 else "grain_joint")
                p.box(x+.207,.137,1.645,.396,.049,.783,"quad_pane5")
                p.box(x-.398,.127,.93,.046,.071,.275,"quad_tin")
                p.box(x-.349,.175,.985,.173,.041,.034,"chrome_edge")
                q.box(x+.792,.081,1.54,.214,.024,.146,"quad_dark")
                for k in range(2):
                    q.box(x+.795,.095,1.58-k*.05,.121,.013,.011,"quad_trim")
    p.box(0,length*.5,3.209,width+.096,length,.156,"quad_trim")
    n=round(length/2.764)
    for k in range(n):
        v=(k+.5)*length/n
        p.box(0,v,3.109,.988,.349,.073,"quad_tin")
        p.box(0,v,3.061,.883,.286,.039,"tube_light")
    for x in (-1.667,1.667):
        q.box(x,length*.5,3.121,.044,length,.055,"quad_grout")
        p.box(x,length*.5,.004,.129,length,.012,"quad_grout")
    for k in range(round(length/.963)):
        q.box(0.,k*.963,.005,width,.013,.006,"quad_grout")
    for k,door in enumerate((side,3.22)):
        with p.at(0,k*length):
            threshold(p,width,door)


def through(c):
    # Recessed east entry and a deeper southern lobby. Yard door is clear.
    with local(c,"walkHall") as p,local(c,"walkTrim",1) as q:
        for x,y,turn,d,door in ((h.DOOR_X,-h.ENTRY_DEPTH,0,h.SOUTH+h.ENTRY_DEPTH,h.SOUTH_OPEN),
                                 (h.EAST_GATE,h.DOOR_Y,pi/2,h.EAST_GATE-h.EAST,h.EAST_OPEN)):
            with p.at(x,y,LO,turn),q.at(x,y,LO,turn):
                hall(p,q,d,door)
    for i in (-1,1):
        a=h.DOOR_X+i*(h.CORRIDOR/2+.093)
        b=h.DOOR_Y+i*(h.CORRIDOR/2+.093)
        barrier(c,a-.121,a+.121,-h.ENTRY_DEPTH,h.SOUTH,h.BASE,HI)
        barrier(c,h.EAST,h.EAST_GATE,b-.121,b+.121,h.BASE,HI)
        # Both ends of the two passages have tall stationary side lights.
        # Keep the sliding doorway clear and block the sheets themselves.
        for y,w in ((-h.ENTRY_DEPTH,h.SOUTH_OPEN),(h.SOUTH,3.22)):
            l,r=sorted([h.DOOR_X+i*w/2,a])
            barrier(c,l,r,y-.086,y+.073,h.BASE,HI)
        for x,w in ((h.EAST_GATE,h.EAST_OPEN),(h.EAST,3.22)):
            l,r=sorted([h.DOOR_Y+i*w/2,b])
            barrier(c,x-.073,x+.086,l,r,h.BASE,HI)
    with local(c,"underCanopy") as p:
        for sign in (-1,1):
            q=h.DOOR_X+sign*h.CORRIDOR*.5
            x0,x1=(h.ENTRY_X,q) if sign<0 else (q,h.ENTRY_R)
            with p.at(0.,-h.ENTRY_DEPTH):
                window(p,x0,x1,4,False,4,LO,HI-.117)
            barrier(c,x0,x1,-h.ENTRY_DEPTH,.167,h.BASE,HI)
            p.block(x0,x1,-h.ENTRY_DEPTH+.298,.414,h.BASE,HI+.021,"quad_ash")
            e=h.DOOR_Y+sign*h.CORRIDOR*.5
            y0,y1=(h.DOOR_Y-3.933,e) if sign<0 else (e,h.DOOR_Y+3.933)
            with p.at(h.EAST_GATE,0.,0.,pi/2):
                window(p,y0,y1,1,False,4,LO,HI-.109)
        p.box(h.DOOR_X,-h.ENTRY_DEPTH+.312,HI-.06,h.WIDE,.882,.35,"quad_ash")


def build(c):
    bases(c)
    outside(c)
    through(c)
