"""Paired links and split stair beyond the atrium, inferred from VR.
Model both the space below the upper gallery and the back of each step.
"""
from math import pi,cos,sin,tau
import shapely as sh
import octagon as o
from octagon import (M,HEIGHT,DIVIDE,LINK,MIDDLE,TURN,DROP,SILL,MOUTH,BASE,
                      WEST_FACE as WEST,EAST_FACE as EAST)
from octagon_shell import (local,reserve,ALL,HIGH,SOFFIT,ROOF,TILES,NORTH,seam,flat)
from atrium_gallery import grate,bins
from details import sign
from foresteps import slope

SOUTH=o.SOUTH_END
S,F,C,R=o.STEPS
LOWER=HEIGHT-.169
ENDDIV=C.hi+.266
START=3*M


def bend(p,u0,u1,l,r,z0,z1,t,mat):
    # Thin ruled course, top slopes with u.
    with p.at(0.,0.,0.,-pi/2):
        slope(p,-r,-l,u0,u1,z0-t,z1-t,z0,z1,mat)


def flight(p,f,s):
    dt=s.tread
    for j in range(s.n):
        y=s.lo+j*dt
        z=s.z1+s.rise*(j+(s.rise>0))
        a=y if s.rise>0 else y-dt
        b=a+dt
        # Every stone cap is an editable tread. The load-bearing
        # stringer under it steps down at the underside as well.
        foot=LOWER if s==R and j==0 else min(z-.178,min(s.z1,s.z2))-.268
        p.block(a,b,s.left,s.right,foot,z-.057,"concrete")
        p.block(a,b,s.left,s.right,z-.057,z,"stair" if s==S else "stone")
        f.box(y,(s.left+s.right)/2,z-.031,.024,s.right-s.left-.018,.025,"slate")
        u=y+(.061 if s.rise>0 else -.061)
        f.box(u,(s.left+s.right)/2,z-.007,.021,s.right-s.left-.035,.016,"rail")
        if s.right-s.left>2.:
            f.box((a+b)/2,(s.left+s.right)/2,z-.009,b-a-.004,.007,.02,"seam")


def north_stairs(c):
    with local(c,"flight") as p,local(c,"nosings",1) as f:
        # Nine rises to the first rest, then thirteen on the east
        # before turning back via six in the opposite direction.
        bend(p,o.RAMP_START,o.JOINT,0.,M,0.,BASE,.281,"terrazzo")
        p.block(o.JOINT,F.lo,.0,M,-.243,BASE,"terrazzo")
        for s in (F,C,R):
            flight(p,f,s)
        p.block(F.hi+F.tread,LINK,EAST,WEST,-.318,MIDDLE,"gallery_stone")
        p.block(LINK,C.lo,EAST,C.right,-.242,MIDDLE,"stone")
        p.block(C.hi+C.tread,NORTH,EAST,WEST,TURN-.346,TURN,"gallery_stone")
        p.block(R.hi,C.hi+C.tread,R.left,WEST,TURN-.346,TURN,"gallery_stone")
        p.block(C.hi+C.tread-.054,C.hi+C.tread,C.right,R.left,TURN-.331,TURN,"stone")
        # West stop below the flight. The face also supports the
        # upper landing. No passage straight through at this level.
        p.block(LINK-.133,LINK+.066,DIVIDE,WEST,-.312,LOWER,"pearl")
        reserve(c,p,LINK-.032,(DIVIDE+WEST)/2,.212,WEST-DIVIDE,-.31,LOWER)
        p.block(START,R.lo-R.tread,0.,M,LOWER,HEIGHT,"stone")
        p.block(R.lo-R.tread,LINK,0.,R.left,LOWER,HEIGHT,"stone")
        # A separate soffit joint keeps the deck from crossing the upper tread.
        p.block(START-.011,START+.013,0.,M,SOFFIT,LOWER,"pearl")
        # Lower wall and upper handrail along the divider.
        for a,b,z,t in ((LINK,R.hi,HEIGHT,TURN),(R.hi,ENDDIV,TURN,TURN)):
            bend(p,a,b,C.right,R.left,z+.589,t+.589,.624,"pearl")
            p.block(a,b,C.right,R.left,-.195,TURN,"pearl")
            if a==LINK:
                bend(p,a,b,C.right,R.left,z-.028,t-.028,HEIGHT-TURN+.013,"pearl")
            f.tube((a,DIVIDE,z+.75),(b,DIVIDE,t+.75),.051,"timber",12)
            for j in range(5):
                x=j/5
                f.cyl(a+x*(b-a),DIVIDE,z+(t-z)*x+.567,.015,.169,"brass",9)
            reserve(c,p,(a+b)/2,DIVIDE,b-a,R.left-C.right,-.191,z+.77)
        # First landing seen at the rear of 1-24.
        with p.at(LINK-.468,3.17,0.,-pi/2),f.at(LINK-.468,3.17,0.,-pi/2):
            bins(c,p,f,0.,0.,MIDDLE)
        f.box(LINK-.163,2.494,2.891,.073,.789,.322,"ivory")
        f.box(LINK-.201,2.431,2.807,.034,.389,.152,"guide_blue")
        f.box(LINK-.187,2.779,2.661,.036,.247,.133,"guide_blue")
        # Trim follows the nose line rather than the smoothed camera path.
        for y in (EAST,WEST):
            bend(f,F.lo-F.tread,F.hi,y-.017,y+.017,BASE+.128,MIDDLE+.128,.157,"smoke")
            if y==WEST:
                bend(f,R.lo,R.hi+R.tread,y-.022,y+.018,
                     HEIGHT+.128,TURN+.128,.182,"smoke")
            else:
                bend(f,C.lo-C.tread,C.hi,y-.016,y+.023,MIDDLE+.128,TURN+.128,.178,"smoke")
        f.box(LINK-.151,2.553,MIDDLE+.061,.043,1.672,.129,"smoke")
    with local(c,"stair_guard") as p,local(c,"wayfinding",1) as f:
        width=DIVIDE-EAST
        y=(EAST+DIVIDE)/2
        p.block(LINK-.154,LINK,EAST,DIVIDE,HEIGHT-.166,HEIGHT+.529,"pearl")
        reserve(c,p,LINK-.073,y,.168,width,HEIGHT-.125,HEIGHT+.767)
        p.box(LINK-.076,y,HEIGHT+.519,.116,width,.026,"timber")
        p.box(LINK-.063,y,HEIGHT+.737,.092,width+.095,.072,"mahogany")
        p.tube((LINK-.061,EAST-.035,HEIGHT+.771),(LINK-.061,DIVIDE+.029,HEIGHT+.771),
               .04,"timber",10)
        for k in range(6):
            v=EAST+.041+k*(width-.082)/5
            for d in (-.022,.022):
                f.cyl(LINK-.054,v+d,HEIGHT+.529,.012,.192,"brass",8)
        f.cyl(LINK-.057,DIVIDE,HEIGHT-.017,.057,.814,"wood",10)
        # Two level markers and opposing arrows, facing the upper stair.
        with f.at(LINK+.004,0.,HEIGHT,pi/2):
            for x,d in ((1.051,1),(1.524,2)):
                h=.055 if d==1 else .321
                f.panel([(x+.176*cos(j*tau/22),0.,h+.176*sin(j*tau/22)) for j in range(22)],
                        "green_glass" if d==1 else "rail")
                sign(f,str(d),x,-.007,h,.321,"ink",thick=.009)
                a=x-.245
                f.box(a,-.016,.309,.113,.027,.314,"ink")
                z=.186 if d==1 else .434
                for dx in (-.043,.043):
                    f.tube((a,-.036,z),(a+dx,-.036,z+(.037 if d==1 else -.037)),.011,"cloth",7)
                f.box(a,-.035,.313,.015,.011,.194,"cloth")

def bridge_sides(c,p,f,u0,u1,right,left,n,north=False):
    # All reveal axes look towards the exterior. The upper sill runs
    # level past the descending stair in 209-1.
    width=(u1-u0)/n
    for side,(u,y,angle) in enumerate(((u0,left,0.),(u1,right,pi))):
        with p.at(u,y,0.,angle),f.at(u,y,0.,angle):
            run=n*width
            if north:
                p.block(0.,run,0.,.189,-.353,HEIGHT-.121,"pearl")
                p.block(0.,run,.189,.242,-.353,HEIGHT-.121,"white_tile")
                reserve(c,p,run/2,.112,run,.243,-.356,HEIGHT)
            p.block(0.,run,0.,.233,HEIGHT-.153,HEIGHT+.963,"pearl")
            p.block(0.,run,.0,.236,HIGH-.155,ROOF,"white_tile")
            p.box(run/2,.118,ROOF+.035,run,.309,.074,"stone")
            reserve(c,p,run/2,.115,run,.247,HEIGHT-.171,ROOF)
            for j in range(n):
                a,b=j*width+.251,(j+1)*width-.224
                sill=HEIGHT+.963
                head=HIGH-.155
                p.block(j*width,a,0.,.248,sill,head,"pearl")
                p.block(b,(j+1)*width,0.,.248,sill,head,"pearl")
                grate(p,f,a,b,sill,head,2)
                f.box((a+b)/2,-.003,sill-.024,b-a+.034,.327,.048,"stone")
                f.box((a+b)/2,.079,sill-.181,b-a+.074,.122,.026,"metal")
            for j in range(n+1):
                x=max(.087,min(run-.087,j*width))
                down=HEIGHT-.122 if not north else -.267
                p.box(x,.06,(TILES+down)/2,.221,.316,TILES-down,"pearl")
                if north or j in (1,n-1):
                    y=.032
                    f.box(x,y,HEIGHT+.353,.226,.389,.037,"stone")
                elif j!=n or side==0:
                    p.block(x-.167,x+.167,-.094,.264,-.295,HEIGHT-.066,"white_tile")
                    reserve(c,p,x,.082,.336,.363,-.327,HEIGHT)
                if j<n and j%2==0:
                    f.cyl(x,.312,-.129,.05,ROOF-.024,"metal",8)
                    for z in (.447,2.52,5.37,7.97):f.box(x,.251,z,.125,.205,.047,"rail")
            f.box(run/2,-.028,HIGH-.041,run,.044,.042,"metal")
    p.block(u0,u1,right,left,HIGH+.129,TILES-.334,"porcelain")
    for j in range(n):
        a=u0+width*j+.103
        p.box(a,(left+right)/2,HIGH-.009,.243,left-right,.32,"pearl")
        x=u0+width*(j+.5)
        f.box(x,(left+right)/2,HIGH+.108,.211,.184,.051,"ivory")
        f.frustum(x,(left+right)/2,HIGH+.015,.012,.055,.091,"brass",10)
        f.cyl(x,(left+right)/2,HIGH-.012,.023,.028,"tube_light",9)
    flat(p,f,sh.box(u0,right-.081,u1,left+.08),0.,161 if north else 157)


def closure(c,p,f,x,v,z,yaw,width=3.324):
    # Neither the interior height nor the access into the wings has
    # been measured. Preserve the alignment with a closed pair of doors.
    with p.at(x,v,z,yaw),f.at(x,v,z,yaw):
        p.block(-width/2,width/2,0.,.074,-.105,2.855,"pearl")
        p.box(0.,-.041,1.305,2.219,.086,2.611,"wood")
        p.box(0.,-.093,1.278,2.117,.065,2.507,"mahogany")
        for k in (-1,1):
            f.wall(k*.52,-.128,1.576,.87,.989,"pane2")
            f.wall(k*.52,-.128,2.312,.87,.299,"pane1")
            f.box(.066*k,-.171,1.103,.026,.054,.387,"chrome")
        f.box(0.,-.117,1.268,.037,.082,2.52,"leather")
        f.box(0.,-.123,2.746,.578,.064,.163,"guide_blue")
        reserve(c,p,0.,-.025,width,.165,-.096,2.821)


def south_gate(c,p,f,z,opened):
    # Looking south from the centre. Two outer fixed lights and two
    # leaves. The central opening is 1.58 m for the walkthrough.
    a,b=-M+.163,-.151
    gap=(b-a)/4
    l,r=a+gap,b-gap
    high=2.334
    mid=(a+b)/2
    with p.at(-MOUTH,0.,z,pi/2),f.at(-MOUTH,0.,z,pi/2):
        p.block(a-.103,b+.126,-.102,.052,2.707,HEIGHT-.145 if not z else TILES-.334,"pearl")
        p.wall(mid,0.,(high+2.714)/2,b-a,2.714-high,"curtain")
        for x in (a,l,r,b):
            p.box(x,.0,1.357,.067,.097,2.714,"black")
        for h in (high,2.705):
            p.box(mid,.0,h,b-a,.097,.053,"black")
        p.box(mid,-.067,2.531,.586,.068,.167,"dark")
        sign(f,"安全出口",mid,-.107,2.53,.096,"mint",spacing=1.183,thick=.005)
        for x in (a,b-gap):
            p.wall(x+gap/2,0.,high/2,gap,high,"curtain")
            p.box(x+gap/2,0.,.057,gap,.09,.089,"black")
            f.box(x+gap/2,-.009,1.264,gap,.042,.109,"red")
            sign(f,"教学楼",x+gap/2,-.036,1.264,.071,"sand",spacing=2.,thick=.004)
            reserve(c,p,x+gap/2,0.,gap,.113,0.,high)
        for k in (-1,1):
            x=l if k<0 else r
            turn=-k*pi/2 if opened else 0.
            with p.at(x,0.,0.,turn),f.at(x,0.,0.,turn):
                centre=-k*gap*.5
                p.wall(centre,.0,high/2,gap,high,"curtain")
                for h in (.087,high-.054):
                    p.box(centre,0.,h,gap,.093,.088,"mahogany")
                for u in (.032,gap-.032):
                    p.box(-k*u,0.,high/2,.063,.092,high-.065,"black")
                f.box(centre,-.014,1.264,gap,.041,.096,"red")
                sign(f,"教学楼",centre,-.039,1.264,.071,"sand",spacing=1.984,thick=.004)
                f.cyl(-k*(gap-.121),-.081,.792,.02,.376,"brushed",10)
                for h in (.846,1.091):f.box(-k*(gap-.121),-.04,h,.044,.142,.044,"chrome")
                reserve(c,p,centre,0.,gap,.126,.018,high)

def south_deck(c,p,f):
    p.block(SOUTH,-START,-M,0.,HEIGHT-.198,HEIGHT,"gallery_stone")
    seam(f,sh.box(SOUTH+.013,-M+.167,-START-.011,-.182),HEIGHT,1.013,0.,"seam")
    p.block(SOUTH,-START,-M,.0,HEIGHT-.29,HEIGHT-.198,"cool_tile")
    # A shallow covered bend before the exterior steps.
    bend(p,o.GATE_START,-MOUTH,-M,S.right,DROP,0.,.278,"aggregate")
    # The last stone projects 347 mm past the side of the bridge.
    # Carry its full width through the level threshold and sloping apron.
    p.block(S.hi,o.GATE_START,-M,S.right,-.29,DROP,"aggregate")
    p.block(-MOUTH,-START,-M,0.,-.29,0.,"aggregate")
    flight(p,f,S)
    p.block(SOUTH,S.lo-S.tread,S.left,S.right,-.306,SILL,"white_tile")
    # Half-height walls at the elevated approach keep the sides safe.
    for y in (S.left-.105,S.right+.106):
        p.block(SOUTH,S.hi+.109,y-.111,y+.111,-.237,1.307,"sand")
        f.box((SOUTH+S.hi+.109)/2,y,1.347,S.hi+.115-SOUTH,.239,.092,"stone")
        reserve(c,p,(SOUTH+S.hi+.109)/2,y,S.hi+.109-SOUTH,.226,-.233,1.374)
    closure(c,p,f,SOUTH+.103,(S.left+S.right)/2,SILL,pi/2,2.913)
    closure(c,p,f,SOUTH+.099,-M*.5,HEIGHT,pi/2)
    for x in (SOUTH+.147,-START-.089):
        for y in (-M+.067,-.107):
            p.box(x,y,2.035,.279,.273,4.322,"white_tile")
            reserve(c,p,x,y,.283,.283,-.157,4.105)
    south_gate(c,p,f,0.,True)
    # The upper bridge is roofed. Continue into the vestibule with an open arch.
    for y in (-M+.122,-.124):
        p.box(-START-.081,y,HEIGHT+1.536,.171,.229,3.251,"pearl")
    p.box(-START-.091,-M/2,HIGH-.046,.197,M,.289,"white_tile")


def links(c):
    north_stairs(c)
    with local(c,"north_bridge") as p,local(c,"north_lights",1) as f:
        bridge_sides(c,p,f,START,NORTH,EAST,WEST,5,True)
        closure(c,p,f,NORTH-.089,(EAST+WEST)/2,TURN,-pi/2,WEST-EAST)
        p.block(NORTH-.116,NORTH,EAST,WEST,-.416,TURN-.211,"wall")
        p.block(NORTH-.114,NORTH,EAST,WEST,TURN+2.74,TILES-.272,"wall")
        reserve(c,p,NORTH-.073,(EAST+WEST)/2,.142,WEST-EAST,-.326,TURN)
    with local(c,"south_bridge") as p,local(c,"south_lights",1) as f:
        bridge_sides(c,p,f,SOUTH,-START,-M+.163,-.151,4)
        south_deck(c,p,f)
