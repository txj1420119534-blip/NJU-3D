"""West stand press room and open wings. Metres in the roof frame."""
from contextlib import contextmanager
from math import pi,radians,cos,sin,hypot

import press as r
from press import (BACK,FRONT,ROOM,W,R,YARD,THICK,SILL,LINTEL,BAND,
                   GUTTER,PIER,RIB,SUPPORT,DOOR,TRANSOM)

A=radians(r.ANGLE)


@contextmanager
def part(c,label,level=0):
    p=c.part(r.KEY,label,level)
    with p.at(r.X,r.Y,0.,A):
        yield p


def barrier(c,x,y,w,d,z=YARD,h=3.3):
    c.obstacle(r.KEY,*r.world(x,y),w,d,z,h,A)


def folded(p,x,u,y,v,below,above,m,soffit=None):
    """A closed strip with straight vertical edges, split at the valley."""
    if x<GUTTER<u:
        folded(p,x,GUTTER,y,v,below,above,m,soffit)
        folded(p,GUTTER,u,y,v,below,above,m,soffit)
        return
    if not (x<u and y<v and below<above):raise ValueError((x,u,y,v,below,above))
    a=[(x,y),(u,y),(u,v),(x,v)]
    lo=[(s,t,r.eave(s)+below) for s,t in a]
    hi=[(s,t,r.eave(s)+above) for s,t in a]
    p.panel(hi,m)
    p.panel(lo[::-1],soffit or m)
    for j in range(4):
        k=(j+1)%4
        p.panel([lo[j],lo[k],hi[k],hi[j]],soffit or m)


def roof(c):
    # Pale apron, dark central opening. Six sloping panes (two pitches,
    # three glazed bays) meet along a gutter running north/south.
    with part(c,"canopy") as p,part(c,"flashings",1) as d:
        x,u=BACK+THICK,FRONT-.182
        y=ROOM-.185
        folded(p,-W,x,-y,y,-.236,.0,"concrete","white_tile")
        folded(p,u,W,-y,y,-.236,.0,"slate","white_tile")
        for sign in (-1,1):
            v1,v2=sorted([sign*y,sign*R])
            folded(p,-W,W,v1,v2,-.236,.0,"slate","white_tile")
            # The shorter cross-beams in the end bays show through the
            # bare trees on the winter view.
            k=sign*SUPPORT
            folded(p,-W,W,k-.144,k+.144,-.527,.074,"ash2","pearl")
            t=sign*R
            folded(p,-W-.028,W+.028,t-.073,t+.073,-.325,.082,"metal","white")
            folded(d,-W-.045,W+.045,t-.091,t+.091,.065,.104,"chrome")
            for j in range(7):
                v=sign*(y+.594+j*.826)
                folded(d,-W+.095,W-.138,v-.0075,v+.0075,.001,.008,"rail")
            a=sign*W
            folded(p,a-.071,a+.071,-R,R,-.313,.086,"white_tile")
            folded(d,a-.092,a+.092,-R,R,.075,.119,"metal")
            # A narrow curb around the opening supports the glass.
            k=(x if sign<0 else u)
            folded(p,k-.096,k+.096,-y,y,-.312,.067,"cool_tile")
        for i in range(3):
            a=-y+i*(2*y/3)
            b=a+2*y/3
            for s,t in ((x,GUTTER),(GUTTER,u)):
                p.panel([(q,v,r.eave(q)-.049) for q,v in [(s,a),(t,a),(t,b),(s,b)]],"curtain")
                mid=(s+t)/2
                folded(d,mid-.018,mid+.018,a,b,-.089,-.013,"iron")
        for v in (-y,-y/3,y/3,y):
            folded(p,-W+.137,u+.376,v-.139,v+.139,-.451,.114,"stone","pearl")
            folded(d,x,u,v-.082,v+.082,.114,.143,"chrome")
        folded(p,GUTTER-.125,GUTTER+.125,-R,R,-.321,-.012,"slate","clad")
        for q in (GUTTER-.134,GUTTER+.134):
            folded(d,q-.023,q+.023,-R,R,-.053,.084,"metal")
        folded(d,GUTTER-.074,GUTTER+.074,-R,R,.001,.009,"rail")
        # Fascia at the front and rear. The long drip strip returns at
        # both ends. The outer lip projects over the track-side balcony.
        for sign in (-1,1):
            x=sign*(W+.079)
            d.box(x,0.,r.H-.317,.027,2*R+.116,.032,"seam")
            d.box(x,0.,r.H-.116,.021,2*R+.126,.057,"pearl")
        for v in (-ROOM,ROOM):
            folded(p,BACK-.018,FRONT+.084,v-.149,v+.149,-.583,-.168,"porcelain")


def gable(p,x,u,a,b,z):
    """Closure of one side through the changing soffit height."""
    if x<GUTTER<u:
        gable(p,x,GUTTER,a,b,z)
        gable(p,GUTTER,u,a,b,z)
        return
    base=[(x,a),(u,a),(u,b),(x,b)]
    lo=[(s,t,z) for s,t in base]
    hi=[(s,t,r.eave(s)-.194) for s,t in base]
    p.panel(hi,"porcelain")
    p.panel(lo[::-1],"wall")
    for i in range(4):
        j=(i+1)%4
        p.panel([lo[i],lo[j],hi[j],hi[i]],"pearl")


def window(p,x,a,b,low,high,n,tone):
    p.panel([(x,b,low),(x,a,low),(x,a,high),(x,b,high)],"curtain")
    for j in range(n+1):
        y=a+(b-a)*j/n
        p.box(x,y,(low+high)*.5,.109,.072,high-low+.021,tone)
    for z in (low,high):
        p.box(x,(a+b)/2,z,.125,b-a+.045,.065,tone)


def walls(c):
    with part(c,"booth") as p,part(c,"casements",1) as d:
        # Rear elevation, v positive north. Break the wall at all three
        # window groups. The central group has four lights.
        x=BACK+THICK
        for z,h in ((YARD-.032,SILL),(LINTEL,r.eave(BACK)-.18)):
            p.block(BACK,x,-ROOM,ROOM,z,h,"pearl")
        p.block(FRONT-THICK,FRONT,-ROOM,ROOM,YARD-.028,YARD+.887,"white_tile")
        p.block(FRONT-THICK,FRONT,-ROOM,ROOM,YARD+2.875,r.eave(FRONT)-.166,"pearl")
        for l in (BACK,FRONT-THICK):
            barrier(c,l+THICK*.5,0.,THICK,ROOM*2)
            p.box(l+THICK*.5,0.,YARD+.086,THICK+.056,ROOM*2+.015,.182,"stone")
        for a,b in zip([-ROOM,*[t for s,t,n in BAND]],[*[s for s,t,n in BAND],ROOM]):
            p.block(BACK,x,a,b,SILL,LINTEL,"pearl")
        for a,b,n in BAND:
            window(p,BACK+.091,a,b,SILL,LINTEL,n,"metal")
            d.box(BACK+.034,(a+b)/2,SILL-.016,.294,b-a+.13,.076,"granite")
            d.box(BACK+.031,(a+b)/2,LINTEL+.027,.201,b-a+.077,.079,"porcelain")
            for v in (a+.081,b-.073):
                d.box(x-.003,v,(LINTEL+SILL)/2,.023,.149,LINTEL-SILL+.016,"frost")
        # Front parapet facing the pitch. The glazed front and open
        # side doors are estimates. They can change independently.
        m=FRONT-.112
        for i in (-1,0,1):
            mid=i*(ROOM*2/3)
            a,b=mid-ROOM/3+.118,mid+ROOM/3-.118
            window(p,m,a,b,YARD+.88,YARD+2.88,4,"brushed")
            d.box(m,mid,YARD+2.473,.127,b-a+.026,.054,"rail")
            d.box(m,mid,YARD+.898,.46,b-a+.236,.076,"granite")
        for y in (-ROOM+.056,-ROOM/3,ROOM/3,ROOM-.056):
            p.box(m,y,YARD+1.876,.291,.251,2.024,"porcelain")
        for side in (-1,1):
            v=side*(ROOM-THICK/2)
            a,b=v-THICK/2,v+THICK/2
            gable(p,x,FRONT-THICK,a,b,TRANSOM)
            for l,h in ((x,DOOR[0]),(DOOR[1],FRONT-THICK)):
                p.block(l,h,a,b,YARD-.029,TRANSOM,"pearl")
                d.box((l+h)/2,v,YARD+.061,h-l,THICK+.046,.13,"slate")
                barrier(c,(l+h)/2,v,h-l,THICK)
            for j,u in enumerate(DOOR):
                d.box(u,v,(YARD+TRANSOM)/2,.07,THICK+.089,TRANSOM-YARD+.03,"iron")
                # The two leaves fold back into the room, parallel to
                # the walk. No closed sheet across the opening.
                t=side*(ROOM-THICK-.46)
                u+=(1-2*j)*.092
                d.box(u,t,YARD+.452,.066,.895,.904,"teal")
                d.box(u,t,YARD+2.318,.066,.891,.191,"teal")
                d.panel([(u,t-.422,YARD+.881),(u,t+.422,YARD+.881),
                         (u,t+.422,YARD+2.246),(u,t-.422,YARD+2.246)],"curtain")
                for k in (-1,1):
                    d.box(u,t+k*.413,YARD+1.207,.089,.068,2.417,"rail")
                d.tube((u+.064,t-side*.328,YARD+.891),(u+.064,t-side*.328,YARD+1.31),.021,"chrome")
                barrier(c,u,t,.069,.887)
            d.box(sum(DOOR)/2,v,TRANSOM-.016,DOOR[1]-DOOR[0]+.07,THICK+.094,.085,"rail")
            d.box(sum(DOOR)/2,v,YARD+.0074,DOOR[1]-DOOR[0],THICK+.035,.0148,"granite")

def condenser(p):
    u=BACK-.213
    v,z=r.VENT
    p.box(u,v,z,.381,.89,.568,"cool_tile")
    k=u-.202
    p.tube((k,v+.094,z),(k-.052,v+.094,z),.217,"rail",28)
    p.tube((k-.053,v+.094,z),(k-.076,v+.094,z),.067,"slate",16)
    for i in range(-4,5):
        b=i*.044
        d=(.212**2-b*b)**.5
        p.tube((k-.067,v+.094+b,z-d),(k-.067,v+.094+b,z+d),.0064,"metal",6)
    p.box(k-.005,v-.315,z+.147,.017,.124,.064,"canopy_cyan")
    for side in (-1,1):
        t=v+.276*side
        p.box(u,t,z-.323,.451,.054,.064,"chrome")
        p.tube((BACK-.023,t,z-.531),(u-.079,t,z-.351),.026,"chrome")
    p.tube((u,v-.367,z-.141),(BACK-.111,v-.681,z-.481),.038,"white_tile")
    p.tube((BACK-.111,v-.681,z-.481),(BACK-.104,v-.748,YARD+.084),.03,"white_tile")


def wings(c):
    with part(c,"piers") as p,part(c,"grilles",1) as d:
        condenser(d)
        for sign in (-1,1):
            # The wide rear piers show most clearly over the north end
            # of the notice board. The outside is left open for access.
            for x,y,w,t in ((PIER,sign*RIB,.697,.906),
                            (FRONT-.694,sign*SUPPORT,.642,.762)):
                high=r.eave(x)-.14
                p.box(x,y,(high+YARD)/2,w,t,high-YARD+.06,"pearl")
                p.box(x,y,YARD+.164,w+.084,t+.064,.396,"stone")
                p.box(x,y,high-.323,w+.096,t+.121,.37,"porcelain")
                barrier(c,x,y,w,t)
            # Pair of short beams into the different pier positions.
            folded(p,PIER-.291,PIER+.29,*sorted((sign*(RIB-.433),sign*(SUPPORT+.431))),
                   -.552,-.193,"wall")
            g=PIER-.138
            a,b=sorted((sign*ROOM,sign*(RIB-.429)))
            z=YARD
            p.box(g,(a+b)/2,z+.079,.193,b-a,.17,"stone")
            barrier(c,g,(a+b)/2,.123,b-a,h=1.437)
            for j in range(5):
                y=a+(b-a)*j/4
                d.box(g,y,z+.746,.069,.061,1.342,"rig_green")
                d.box(g,y,z+.205,.138,.139,.096,"rail")
            for h in (.233,.491,1.168,1.407):
                d.box(g,(a+b)/2,z+h,.06,b-a+.017,.052,"rig_fade" if h>1.39 else "rig_green")
            for j in range(1,16):
                if j%4:
                    d.box(g,a+(b-a)*j/16,z+.829,.027,.028,.736,"rig_green")
            # Drop pipes behind the outside pillars. Each receives a
            # short branch from the valley on the open end of the roof.
            v=sign*(RIB+.544)
            x=PIER+.115
            d.tube((GUTTER,v,r.eave(GUTTER)-.21),(x,v,r.eave(GUTTER)-.38),.063,"metal")
            d.tube((x,v,r.eave(GUTTER)-.38),(x,v,YARD+.155),.068,"white_tile",12)
            d.tube((x,v,YARD+.155),(x-.175,v,YARD+.086),.072,"slate",12)
            for i in (1.27,2.611):d.cyl(x,v,YARD+i,.081,.049,"chrome")


def booth(c):
    # All movable furniture is a single removable part, outside the
    # circulation strip. There is no photographic record of the layout.
    with part(c,"tables",1) as p:
        for sign in (-1,1):
            v=sign*2.887
            p.box(.848,v,YARD+.802,.884,4.085,.084,"oak")
            p.box(1.224,v,YARD+.442,.089,4.011,.668,"timber")
            for y in (-1.939,0.,1.939):
                p.box(.829,v+y,YARD+.386,.733,.085,.762,"mahogany")
            barrier(c,.826,v,.877,4.078,h=.844)
            for offset in (-.976,.976):
                y=v+offset
                # Small work lights, score sheet and microphone with a
                # black foam head, kept clear of the camera axis.
                p.top(.824,y-.233,YARD+.847,.278,.402,"paper")
                for i in range(5):
                    p.top(.72+i*.04,y-.232,YARD+.85,.0027,.367,"smoke")
                p.cyl(.835,y+.274,YARD+.845,.111,.034,"ink")
                a=(.489,y+.146,YARD+1.153)
                p.tube((.835,y+.274,YARD+.867),a,.014,"dark")
                p.oval(*a,.096,.047,.05,"black",10,5)
                u=-.249
                for x in (-.198,.198):
                    for t in (-.204,.204):
                        p.cyl(u+x,y+t,YARD,.023,.454,"chrome",8)
                p.box(u,y,YARD+.465,.512,.547,.08,"leather")
                p.box(u-.244,y,YARD+.784,.059,.523,.442,"seat")
                for t in (-.213,.213):
                    p.box(u-.229,y+t,YARD+.621,.035,.035,.353,"chrome")
                barrier(c,u,y,.537,.514,h=1.)
        for x in (-3.138,1.087):
            for v in (-4.,0.,4.):
                z=r.eave(x)-.397
                p.box(x,v,z,.254,1.307,.107,"metal")
                p.box(x,v,z-.064,.18,1.228,.036,"beam")
                for sign in (-1,1):
                    p.cyl(x,v+sign*.552,z+.045,.026,.165,"chrome",8)


def views(c):
    c.camera("BankBooth","主席台 · 从北侧门看室内",
             r.world(-2.176,5.316,YARD+1.66),r.world(-.213,-2.76,YARD+1.029),20)
    c.camera("BankWing","主席台 · 南廊入口",
             r.world(-2.319,-11.565,YARD+1.66),r.world(-2.211,-4.825,YARD+1.762),21)
    c.camera("BankBoothBack","主席台 · 从车位看布告栏",
             (-363.881,209.978,5.092),(-353.771,209.466,5.232),18.53)
    c.camera("BankFold","主席台 · 折檐与天窗",
             r.world(-17.246,-14.265,31.514),r.world(-.583,0.,5.14),34.68)
    c.camera("BankLower","主席台 · 台前横梯",
             r.xy(-.18,r.Y-r.POST-.049,r.DECK+1.66),r.xy(4.712,r.Y-r.POST+.042,4.147),18)
    c.camera("BankBalcony","主席台 · 台前平台向北",
             r.xy(.218,r.Y-r.LAND+.894,r.DECK+1.66),r.xy(.178,r.Y+4.467,2.455),21)
    c.camera("BankPodiumNorth","主席台 · 望向北台阶",
             r.xy(4.747,r.Y+r.POST+.082,YARD+1.66),r.xy(.241,r.Y+r.POST,2.238),22)


def build(c,s):
    roof(c)
    walls(c)
    wings(c)
    booth(c)
    c.glazing(r.KEY)
    views(c)
    s.free(r.X,r.Y,W*2,R*2,A,1.03)
