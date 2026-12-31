"""Yuhui façades on the common P23/P24 grid.

The southern bridge is open on columns. The northern glass entrance
remains closed. Exterior corners are constrained by several views,
while the roof services and concealed faces are representative.
"""
from math import pi,sin,cos
from random import Random
import yu as s
from yu import (WEST,INNER,TOP,BRIDGE,EDGE,SOUTH,OUTER,LOW,RIM,ARCH,INSIDE,
                OUTSIDE,REAR,EAVE,BACK,END,ROOF,ANCHOR,ELEV,CARPET,LONG,
                FACE,BOTTOM,ABOVE,BEAM,UPPER,CENTRE,NORTH,BLOCK,HIGH,TOWER,
                TOWER_TOP,GRADE,MIDDLE,MAIN_BACK,PAD,LAWN,LABS,LANDING,GLASS,
                GARDEN)
from labcourt import KEY,local,wall,pillar,wedge,steps,floors
from masonry import SchoolWalls,antenna,coping,roof
from details import sign
from foresteps import clipped_shrub

Q=pi*.5
WHITE="white_tile"
LONG_TILE="running_tile"
POSTS=(MIDDLE-OUTSIDE,MIDDLE-INSIDE,MIDDLE+INSIDE,MIDDLE+OUTSIDE)


def run(p,x,y,a,z,mat="stone",width=.042):
    p.tube((x,y,a),(x,y,z),width,mat,8)
    for i in range(1,round((z-a)/1.8)):
        p.cyl(x,y,a+i*1.8,width+.021,.067,"silver",8)


def slab(walls,p,l,r,a,b,z,h):
    # The outer walls have separate reveals and plinths. Set the slab
    # edges into that masonry so the concrete cannot flash at the joints.
    walls.slab(p,l+.138,r-.14,a+.136,b-.142,z,h)


def slot(p,a,b,h,w=.685,shade="iron"):
    # Inset, shaded louvre with a brighter concrete sill.
    p.box(a,.272,b+h/2,w,.071,h,"dark")
    for x in (a-w/2+.025,a+w/2-.025):p.box(x,.133,b+h/2,.045,.151,h,shade)
    for j in range(1,4):
        p.box(a,.189,b+j*h/4,w,.071,.046,shade)
    for j in range(1,4):
        p.box(a,.086,b+.128*j,w,.097,.054,"metal")
    p.box(a,.105,b+.013,w+.071,.287,.091,"stone")


def panels(p,f,walls,x,y,yaw,span,z,top,rows,lab=False,colour=WHITE):
    """Glazed bays through the wall, flanked by tall ventilation slots."""
    with p.at(x,y,0.,yaw),f.at(x,y,0.,yaw):
        mid=[(-8.635,7.769),(8.635,7.769)] if lab else [(0.,6.246)]
        cut=[(-13.424,.726),(-3.363,.761),(3.363,.761),(13.424,.726)] if lab else [
            (-8.729,.679),(-4.323,.644),(4.323,.644),(8.729,.679)]
        now=z
        for i,(lo,hi,a,b) in enumerate(rows):
            p.block(-span,span,0.,.392,now,lo,colour)
            prev=-span
            for k,(u,w) in enumerate(sorted(mid+cut)):
                l,r=u-w/2,u+w/2
                p.block(prev,l,0.,.392,lo,hi,colour)
                if w>1.:
                    p.block(l,r,0.,.392,lo,a,colour)
                    p.block(l,r,0.,.392,b,hi,colour)
                    walls.window(p,u,a,w,b-a,panels=9 if lab else 7,sash="chrome_edge",seed=2+3*i+k)
                    f.box(u,-.073,a-.021,w+.072,.196,.139,"stone")
                    f.box(u,-.054,b+.074,w+.133,.239,.175,"cool_tile")
                    if lab:
                        f.box(u,-.044,b+.625,w+.417,.177,.123,"stone")
                        f.box(u,-.045,a-.637,w+.397,.161,.122,"stone")
                    for dx in (-1,1):
                        v=u+dx*w*(.334 if lab else .296)
                        f.box(v,-.027,(a+b)/2,.156,.211,b-a+.206,"clad")
                        if lab:f.box(v,-.091,(a+b)/2,.078,.136,b-a+1.13,"pearl")
                else:slot(f,u,lo,hi-lo,w)
                prev=r
            p.block(prev,span,0.,.392,lo,hi,colour)
            now=hi
        p.block(-span,span,0.,.392,now,top,colour)
        if not lab:
            f.box(0.,.079,top-.033,span*2+.091,.406,.086,"stone")
        for j in range(2):
            f.box(0.,-.011,rows[j][0]-.394,2*span,.044,.038,"cool")


def portico(c,walls):
    # Four central posts form three bays of unequal span. There are shallower
    # returns at the abutments. The rear roof rests on cylindrical piers.
    span=(INNER-EDGE)*.5
    with local(c,"bridge") as p,local(c,"bridge_detail",1) as f:
        rows=[(3.143,5.826,3.223,5.236),(7.527,10.106,7.643,9.698)]
        panels(p,f,walls,BRIDGE,MIDDLE,-Q,span,ARCH,RIM,rows)
        panels(p,f,walls,REAR,MIDDLE,Q,span,ARCH,RIM,rows)
        for x in (BRIDGE+.432,REAR-.424):
            for j,y in enumerate([EDGE+.326,*POSTS,INNER-.326]):
                pillar(c,p,x,y,PAD-.188,ARCH+.056,.807,.713 if j in (0,5) else .826)
                f.box(x,y,PAD+.069,.821,.848 if j not in (0,5) else .729,.142,"sandstone")
                p.box(x,y,ARCH-.116,.995,.934,.24,"cool_tile")
        p.block(BRIDGE+.291,REAR-.279,EDGE+.065,INNER-.081,ARCH+.012,ARCH+.285,"cool_tile")
        for y in POSTS:
            p.block(BRIDGE+.019,REAR-.022,y-.184,y+.184,ARCH-.186,ARCH+.019,"cool_tile")
        for i in range(-2,3):
            y=MIDDLE+3.46*i
            f.box(BRIDGE+3.652,y,ARCH-.065,1.64,.287,.143,"metal")
            f.box(BRIDGE+3.652,y,ARCH-.132,1.483,.201,.022,"paper")
        # A pale turquoise open passage with a separate dark membrane roof.
        p.block(BRIDGE+.265,REAR-.265,EDGE+.019,INNER-.018,RIM-1.036,RIM-.718,"cool_tile")
        p.top((BRIDGE+REAR)*.5,MIDDLE,RIM-.711,REAR-BRIDGE-.536,span*2-.18,"court_green")
        for i in range(1,11):
            y=EDGE+(INNER-EDGE)*i/11
            f.box((BRIDGE+REAR)/2,y,RIM-.71,REAR-BRIDGE-.62,.012,.009,"teal")
        for x in (BRIDGE+.123,REAR-.123):
            coping(f,x,MIDDLE,RIM,INNER-EDGE-.165,Q)
        for y in POSTS:
            for x in (ANCHOR+.232,REAR-.42):
                p.cyl(x,y,RIM-.822,.216,EAVE-RIM+.172,"white_tile",18)
                f.cyl(x,y,EAVE-.767,.245,.187,"cool_tile",16)
        wedge(p,ANCHOR,REAR,EDGE,INNER,ELEV,EAVE,.623,"cool_tile")
        wedge(p,ANCHOR+.105,REAR-.104,EDGE+.133,INNER-.133,ELEV+.023,EAVE+.023,.029,"membrane")
        for i in range(1,20):
            y=EDGE+i*(INNER-EDGE)/20
            wedge(f,ANCHOR+.133,REAR-.126,y-.012,y+.012,ELEV+.033,EAVE+.033,.013,"rail")
        for y in (EDGE+.092,INNER-.092):
            wedge(p,ANCHOR-.013,REAR+.015,y-.091,y+.091,ELEV+.211,EAVE+.211,.31,"wall")
        for y in (MIDDLE+3.445,MIDDLE+6.989):
            run(f,BRIDGE-.099,y,7.112,RIM+.057,"rail",.035)
            f.tube((BRIDGE-.098,y,7.128),(BRIDGE-.09,y-.23,6.948),.034,"rail",7)
        walls.ac(f,BRIDGE-.101,MIDDLE+8.116,3.183,-Q)
        # Blind vent behind the short reach under the west wing.
        p.block(BRIDGE+.312,REAR-.311,EDGE-.015,EDGE+.152,ARCH+.016,RIM-.06,"white_tile")
        p.block(BRIDGE+.311,REAR-.312,INNER-.165,INNER+.044,ARCH+.017,RIM-.065,"cool_tile")


def east(c,walls):
    with local(c,"east_gallery") as p,local(c,"east_details",1) as f:
        span=(INNER-EDGE)*.5
        rows=[(3.136,5.806,3.222,5.277),(7.433,10.161,7.598,9.708)]
        panels(p,f,walls,BACK,MIDDLE,-Q,span,ARCH,ROOF,rows)
        p.block(BACK+.28,END-.24,EDGE+.037,INNER-.046,ARCH+.01,ARCH+.339,"cool_tile")
        for x in (BACK+.417,END-2.25):
            for y in (EDGE+.423,*POSTS,INNER-.423):
                pillar(c,p,x,y,PAD-.127,ARCH+.055)
                f.box(x,y,PAD+.098,.807,.809,.204,"sandstone")
        wall(c,END-1.34,END,EDGE,INNER,LAWN-.266,ROOF)
        bays=[(MIDDLE+j*4.13,3.412,4) for j in (-2,-1,0,1,2)]
        walls.face(p,END,0.,Q,EDGE+.012,INNER-.028,CARPET-.469,ROOF,
                   [(PAD+.861,PAD+2.897),(3.273,5.372),(7.489,9.615)],bays,
                   skirting=PAD+.275,colour=WHITE,seed=5)
        p.block(END-1.354,END-.322,EDGE+.03,INNER-.03,PAD-.14,ARCH+.216,"cool_tile")
        with f.at(END-1.362,MIDDLE,0.,-Q):
            f.box(0.,0.,PAD+1.404,3.92,.126,2.811,"dark")
            for k in (-1,1):
                f.box(k*.743,-.075,PAD+1.181,1.421,.094,2.301,"pane2")
                f.box(k*.737,-.129,PAD+1.02,1.414,.018,.061,"slate")
            f.box(0.,-.087,PAD+2.513,2.889,.094,.321,"pane3")
        for x in (BACK+.943,(BACK+END)/2,END-1.991):
            f.box(x,MIDDLE,ARCH-.063,.312,1.261,.144,"clad")
            f.box(x,MIDDLE,ARCH-.135,.21,1.12,.046,"paper")
        roof(p,BACK,END,EDGE,INNER,ROOF-.255)
        for x in (BACK+.122,END-.122):coping(f,x,MIDDLE,ROOF,INNER-EDGE-.346,Q)
        for y in (MIDDLE-3.211,MIDDLE+3.217):walls.ac(f,BACK,y,6.831,-Q)
        for y in (MIDDLE-8.941,MIDDLE+8.914):run(f,END+.108,y,CARPET+.171,ROOF-.419)


def laboratory(c,walls):
    """Two teaching floors above a recessed, closed glazed lobby."""
    span=(ABOVE-BOTTOM)/2
    with local(c,"laboratory") as p,local(c,"lab_frames",1) as f:
        # Use the measured midpoint for the portal. The connection to
        # each flank is buried slightly into the corresponding return.
        rows=[(4.109,7.139,4.209,6.482),(8.058,11.118,8.105,10.412)]
        panels(p,f,walls,FACE,CENTRE,-Q,span+.068,BEAM,UPPER,rows,True,LONG_TILE)
        for y in (BOTTOM,ABOVE-.335):
            p.block(FACE,GARDEN-.372,y,y+.335,GRADE-.758,UPPER,LONG_TILE)
        p.block(FACE+.263,GARDEN-.187,BOTTOM+.157,ABOVE-.169,BEAM+.011,BEAM+.294,"cool_tile")
        p.block(GLASS+.104,GARDEN-.193,BOTTOM+.166,ABOVE-.171,LANDING-.365,LANDING-.004,"concrete")
        wall(c,GLASS-.081,GARDEN,BOTTOM,ABOVE,GRADE-.56,UPPER)
        sign(f,"实验大楼",FACE-.043,CENTRE,8.057,1.071,"bright_gold",
             yaw=-Q,spacing=1.526,vertical=True,serif=True,thick=.086)
        coping(f,FACE+.165,CENTRE,UPPER,span*2-.162,Q)
        for y in (CENTRE-14.901,CENTRE+14.937):
            run(f,FACE-.087,y,BEAM-.081,UPPER-.102,"cool",.051)
        for sgn in (-1,1):
            # Recessed end walls flank the entrance stair.
            y=CENTRE+sgn*(11.39+span)*.5
            p.box(GLASS+.165,y,(BEAM+GRADE-.848)*.5,.449,span-11.286,BEAM-GRADE+.848,LONG_TILE)
            p.box(GLASS-.461,y,(BEAM+GRADE-.848)*.5,.988,span-11.3,BEAM-GRADE+.848,LONG_TILE)
            p.box(GLASS-.951,y,LANDING+.613,.191,span-11.208,.227,"cool")
            wall(c,GLASS-.996,GLASS,CENTRE+sgn*11.38-(span-11.38)*(sgn<0),
                 CENTRE+sgn*11.38+(span-11.38)*(sgn>0),GRADE-.73,BEAM)
        # Landing piers carry the lintel. Door mullions, transoms,
        # tape and stirrup pulls are independent of the glass sheets.
        with p.at(GLASS,CENTRE,LANDING,-Q),f.at(GLASS,CENTRE,LANDING,-Q):
            height=BEAM-LANDING
            width=22.92/24
            p.box(0.,2.87,height*.5,23.33,.232,height+.035,"dark")
            p.box(0.,.205,2.543,23.148,.191,.135,"iron")
            for k in range(24):
                u=(k-11.5)*width
                door=abs(k-11.5)<3.75
                p.box(u,.033,1.207,width-.019,.052,2.401,
                      ("pane0","pane1","pane1","pane2")[k%4] if not door else "pane0")
                p.box(u,.043,(2.45+height)*.5,width-.021,.057,height-2.452,"pane1" if k%3 else "pane0")
                f.box(u,-.045,1.157,width-.031,.009,.083,"oxblood")
                f.box(u,-.021,.305,width-.037,.046,.038,"iron")
                if door:
                    a=u+(1 if k%2==0 else -1)*(width/2-.143)
                    for z in (.745,1.521):
                        f.tube((a,-.023,z),(a,-.146,z),.02,"brushed",8)
                    f.cyl(a,-.152,.651,.019,.936,"brushed",10)
                elif k%5 in (0,3):
                    f.box(u,-.033,1.644,.287,.018,.361,"paper")
            for i in range(25):
                f.box((i-12)*width,-.015,height*.5,.049,.116,height,"iron")
            for h in (.04,2.413,height-.067):
                f.box(0.,-.024,h,22.956,.13,.086,"chrome_edge")
        for y in (CENTRE-3.902,CENTRE+3.902):
            pillar(c,p,GLASS-.099,y,LANDING-.092,BEAM+.056,.811,.818,LONG_TILE)
            f.box(GLASS-.502,y,LANDING+.065,.041,.828,.134,"stone")
            f.box(GLASS-.529,y,LANDING+1.341,.035,.491,.615,"metal")
            f.box(GLASS-.552,y,LANDING+1.573,.031,.481,.127,"blue")
        with f.at(GLASS-.065,CENTRE,LANDING,-Q):
            f.box(1.79,-.121,2.122,1.133,.066,.383,"rail")
            f.box(1.79,-.157,2.127,.994,.019,.297,"dark")
        # The central court façade is inferred from neighbouring bays.
        bays=[(CENTRE+j*5.046,4.131,5) for j in range(-2,3)]
        walls.face(p,GARDEN,0.,Q,BOTTOM+.116,ABOVE-.113,GRADE-.748,UPPER,
                   [(LANDING+.703,2.473),(4.21,6.46),(8.154,10.436)],bays,
                   skirting=GRADE+.544,colour=LONG_TILE)
        for y in (CENTRE-6.966,CENTRE+8.054):
            walls.ac(f,GARDEN+.045,y,3.541,Q)
            run(f,GARDEN+.104,y-.788,GRADE+.111,UPPER-.305,"metal")
        roof(p,FACE,GARDEN,BOTTOM,ABOVE,UPPER-.764)
        for y in (BOTTOM+.171,ABOVE-.171):
            coping(f,(FACE+GARDEN)*.5,y,UPPER,GARDEN-FACE-.273)
        for i in range(4):
            p.box(FACE+2.241+1.324*i,ABOVE-1.727,UPPER-.386,.983,1.556,.777,"clad")
            f.cyl(FACE+2.241+1.324*i,ABOVE-1.727,UPPER+.013,.347,.079,"iron",12)


# South elevation of the high bar. The window positions in the centre
# come from cube 1-06. The outer bays are extrapolated to the end faces.
MAIN_GRID=[WEST+.526]+[159.36+6.825*j for j in range(-5,5)]+[LONG-.486]
SILL=(4.709,8.133,11.557,14.981)
HEAD=2.009
BALCONY=17.436
LIFT=2.279


def guard(p,x,y,z,w):
    for j in range(round(w/1.423)+1):
        u=x+w*(j/round(w/1.423)-.5)
        p.box(u,y,z+.482,.051,.047,.965,"bronze")
    for j in range(5):
        p.box(x,y,z+.197+j*.189,w+.025,.048,.041 if j<4 else .068,"bronze")


def blades(p,x,y,z,w,h,n):
    for k in range(n):
        a=z+(k+.5)*h/n
        p.box(x,y,a,w,.336,.115,"stone")
        p.box(x,y-.171,a+.009,w+.006,.048,.035,"cool_tile")


def west_tower(c,p,f,walls):
    # The name is on a blind wall. Alongside, two recessed strips are
    # quite different in the photographs: tall sun-breakers and open decks.
    side=24.303
    ledge=18.942
    with p.at(WEST,0.,0.,-Q),f.at(WEST,0.,0.,-Q):
        p.block(-side+.139,-INNER-.18,.071,3.979,LIFT+.009,LIFT+.264,"cool_tile")
        p.block(-ledge,-INNER-.053,0.,.403,LIFT+1.059,TOP-.027,LONG_TILE)
        p.block(-side,-ledge,0.,.43,TOP-1.178,TOP,LONG_TILE)
        for a,b in ((-side,-side+.422),(-21.431,-20.586),(-ledge,-ledge+.45)):
            p.block(a,b,0.,.516,CARPET-.484,TOP,LONG_TILE)
        p.block(-side+.086,-ledge-.052,2.031,2.288,CARPET-.492,TOP-.141,"cool_tile")
        p.block(-ledge+.112,-INNER-.106,.214,.422,CARPET-.454,-.094,"cool_tile")
        p.block(-ledge,-INNER-.117,.146,.419,-.094,.634,LONG_TILE)
        p.block(-ledge+.113,-INNER-.107,.162,.441,LIFT-.131,LIFT+.113,"cool_tile")
        for a in (-17.873,-13.155):p.box(a,.215,2.811,.302,.447,1.113,LONG_TILE)
        p.box(-15.441,.356,1.491,6.24,.274,1.68,LONG_TILE)
        p.box(-15.131,.683,2.887,7.069,.048,1.087,"stone")
        p.block(-INNER-1.037,-INNER-.029,.022,2.342,CARPET-.385,LIFT+1.137,LONG_TILE)
        p.block(-ledge,-INNER-.821,.611,1.973,CARPET-.381,TOP-.13,LONG_TILE)
        for i in range(5):
            z=3.43+i*3.43
            p.block(-side+.218,-ledge+.035,.106,2.097,z-.531,z+.11,LONG_TILE)
            f.box(-19.783,.231,z+1.501,1.69,.079,2.829,"pane1")
            blades(f,-19.768,.153,z+.13,1.664,2.769,4)
            f.box(-19.771,.238,z+1.546,.06,.08,2.941,"chrome")
            f.box(-22.173,1.953,z+1.147,.904,.097,2.126,"dark")
            f.box(-23.091,1.948,z+1.337,.805,.104,1.423,"pane0")
            guard(f,-22.635,.177,z+.056,2.423)
            f.cyl(-22.659,1.211,z+2.811,.146,.06,"metal",10)
        f.box(-19.776,.134,1.205,1.667,.124,1.695,"smoke")
        f.box(-19.776,.108,.179,1.667,.15,.292,"clad")
        p.block(-side,-ledge+.124,.058,2.067,20.67,TOP,LONG_TILE)
        # Stair tower with a square cross-braced vent and recessed return.
        p.block(-MAIN_BACK,-side,.001,5.797,CARPET-.994,21.709,LONG_TILE)
        p.block(-MAIN_BACK,-side,.001,5.797,23.683,TOWER_TOP,LONG_TILE)
        p.block(-MAIN_BACK,-side,.431,5.797,21.679,23.696,LONG_TILE)
        p.block(-MAIN_BACK,-27.548,.001,.451,21.709,23.683,LONG_TILE)
        p.block(-25.605,-side,.001,.451,21.709,23.683,LONG_TILE)
        f.box(-26.576,.274,22.696,1.966,.086,2.01,"pane0")
        for q in (-1,1):
            f.tube((-26.576+.941*q,.136,21.752),(-26.576-.941*q,.136,23.619),.038,"rail",6)
        p.box(-26.543,2.925,TOWER_TOP+.041,4.593,5.927,.164,"cool_tile")
        p.box(-26.543,3.764,TOWER_TOP+.26,3.186,4.041,.32,"membrane")
        f.box(-26.543,-.034,TOWER_TOP-.293,4.421,.081,.042,"seam")
    sign(f,"玉辉楼",WEST-.047,15.139,12.844,1.331,"bright_gold",yaw=-Q,
         spacing=2.608,vertical=True,serif=True,thick=.086)
    wall(c,WEST,WEST+2.207,INNER,side,CARPET-.55,TOP)
    wall(c,WEST,WEST+5.797,side,MAIN_BACK,CARPET-.995,TOWER_TOP)
    # Upright drink cabinets visible in 1-04, beside the pilotis.
    for k,x in enumerate((WEST+2.751,WEST+3.911)):
        y=INNER+2.271
        f.box(x,y,CARPET+1.042,1.114,.813,2.076,("red","metal")[k])
        f.box(x,y-.415,CARPET+1.361,.916,.056,1.079,"dark")
        f.box(x,y-.45,CARPET+.372,.593,.042,.216,"iron")
        for j in range(5):
            f.box(x,y-.45,CARPET+.856+.189*j,.896,.031,.025,"paper")
            for b in range(7):
                f.box(x+(b-3)*.123,y-.461,CARPET+.945+.189*j,.064,.025,.118,
                      ("blue","ginger","red","cloth")[(b+j)%4])
        wall(c,x-.561,x+.561,y-.462,y+.42,CARPET,CARPET+2.111)


def high_front(p,f,walls):
    """Horizontal light, full sash and narrow ventilators per bay."""
    for x in MAIN_GRID:
        p.box(x,INNER+.315,(LIFT+20.528)*.5,.794,.834,20.528-LIFT,WHITE)
        f.box(x,INNER+.096,3.266,.807,.538,.155,"cool_tile")
    for i,(a,b) in enumerate(zip(MAIN_GRID,MAIN_GRID[1:])):
        length=b-a
        mid=(a+b)/2
        span=length-.692
        wide=span-2.471
        with p.at(mid,INNER+.187,0.),f.at(mid,INNER+.187,0.):
            last=LIFT
            for row,z in enumerate(SILL):
                p.block(-span/2,span/2,0.,.361,last,z,WHITE)
                walls.window(p,0.,z,wide,HEAD,panels=max(4,round(wide/.763)),seed=i+row*4+2)
                p.box(0.,.084,z+1.418,wide+.088,.191,.224,LONG_TILE)
                for k in (-1,1):
                    u=k*(span/2-.515)
                    p.box(k*(wide/2+.113),.083,z+HEAD/2,.235,.393,HEAD,LONG_TILE)
                    p.box(u,.248,z+1.007,1.032,.078,HEAD,"pane0" if i%3 else "pane3")
                    f.box(u,.138,z+.689,.042,.084,1.413,"chrome_edge")
                    p.box(u,.049,z+1.421,1.056,.228,.209,"cool_tile")
                    for j in range(5):
                        f.box(u,.108,z+1.553+j*.102,.997,.115,.049,"smoke")
                    # Narrow tiled ledges support AC units and drains.
                    f.box(u,-.023,z-.839,1.036,.542,.121,"sandstone")
                    if (i*17+row*11+k)%7<3 or (row==3 and i in (4,5,6)):
                        walls.ac(f,u,.006,z-.744)
                        if (i*5+row+k)%4==0:
                            prev=(u,-.102,z-.572)
                            for j in range(1,8):
                                end=(u-k*j*.359,-.092,z-.572-.319*sin(pi*j/7))
                                f.tube(prev,end,.022,"dark",5)
                                prev=end
                last=z+HEAD
            p.block(-span/2,span/2,-.132,.294,last,18.158,WHITE)
            p.block(-span/2-.026,span/2+.026,-.162,1.938,BALCONY-.33,BALCONY,"cool_tile")
            p.block(-span/2,span/2,1.716,1.943,BALCONY,20.453,LONG_TILE)
            p.block(-span/2-.026,span/2+.026,-.145,1.942,20.259,20.591,"cool_tile")
            f.box(0.,1.629,18.979,3.559,.111,1.368,"pane0" if i%3 else "pane3")
            for j in range(7):f.box((j-3)*.587,1.534,18.974,.052,.099,1.38,"chrome_edge")
            for j in (-1,1):
                f.box(j*2.384,1.648,18.561,.818,.088,2.278,"iron")
                f.box(j*2.384,1.582,18.738,.739,.037,1.75,"pane1")
            for j in range(5):
                f.box((j-2)*span/4,-.033,18.352,.036,.043,.405,"bronze")
            for h in (18.297,18.507):
                f.box(0.,-.034,h,span+.11,.046,.04,"bronze")
    p.block(WEST+.115,LONG-.108,INNER,INNER+.406,20.255,TOP,WHITE)
    p.block(WEST+.023,WEST+.552,INNER+.021,INNER+.803,LIFT-.021,TOP-.029,LONG_TILE)
    p.block(LONG-.511,LONG,INNER,INNER+.826,LIFT,TOP,WHITE)
    coping(f,(WEST+LONG)/2,INNER+.177,TOP,LONG-WEST-.352)


def cooler(p):
    p.box(0.,0.,.186,1.731,1.829,.369,"cool")
    p.box(0.,0.,.891,1.572,1.624,1.133,"clad")
    for i in (-1,1):
        for k in range(6):
            p.box(0.,i*.813,.487+k*.153,1.37,.049,.083,"shadowline")
    p.cyl(0.,0.,1.451,.721,.112,"metal",16)
    p.cyl(0.,0.,1.547,.682,.087,"iron",16)
    for j in range(1,8):
        t=j*pi/4
        p.tube((0.,0.,1.637),(.682*cos(t),.682*sin(t),1.638),.017,"metal",5)
    p.cyl(0.,0.,1.618,.132,.081,"metal",10)


def high_bar(c,walls):
    with local(c,"high_bar") as p,local(c,"high_trim",1) as f:
        west_tower(c,p,f,walls)
        high_front(p,f,walls)
        wall(c,WEST,LONG,INNER,MAIN_BACK,LIFT,TOP)
        slab(walls,p,WEST,LONG,INNER,MAIN_BACK,LIFT+.222,TOP)
        p.block(WEST+.147,LONG-.148,INNER+.115,MAIN_BACK-.151,LIFT-.159,LIFT+.089,"cool_tile")
        for x in MAIN_GRID:
            p.block(x-.223,x+.223,INNER+.189,MAIN_BACK-.137,LIFT-.514,LIFT-.132,"cool_tile")
        for y in (INNER+.433,INNER+7.471,MAIN_BACK-.421):
            p.block(WEST+.563,LONG-.368,y-.219,y+.219,LIFT-.381,LIFT-.102,"cool_tile")
        # Open bays from the road to the foot of the high bar. The plant
        # rooms close off the inboard half of the structure.
        p.block(BRIDGE-.049,LONG-.107,INNER-.058,MAIN_BACK-.243,CARPET-.618,CARPET,"concrete")
        for x in MAIN_GRID[1:]:
            for y in (INNER+.476,INNER+7.413):
                pillar(c,p,x,y,CARPET-.19,LIFT-.114,.884,.917)
                f.box(x,y,CARPET+.126,.926,.956,.271,"stone")
            for j in range(2):
                f.box(x-3.074,INNER+3.553+6.661*j,LIFT-.223,.313,1.315,.146,"metal")
                f.box(x-3.074,INNER+3.553+6.661*j,LIFT-.289,.213,1.154,.077,"paper")
        p.block(WEST+2.095,LONG-.018,INNER+10.386,MAIN_BACK-.025,CARPET-.611,LIFT+.015,"cool_tile")
        wall(c,WEST+2.086,LONG,INNER+10.386,MAIN_BACK,CARPET-.536,LIFT)
        for i,x in enumerate(MAIN_GRID[1:]):
            f.box(x-2.164,INNER+10.327,CARPET+1.413,1.722,.139,2.821,"rail")
            for k in (-1,1):
                f.box(x-2.164+k*.405,INNER+10.243,CARPET+1.352,.762,.072,2.564,"pane1")
            f.box(x-4.594,INNER+10.306,CARPET+1.826,2.178,.182,1.612,"pane0")
            blades(f,x-4.594,INNER+10.083,CARPET+1.004,2.183,1.602,5)
        for x,y in ((135.271,INNER+4.844),(167.543,INNER+4.844),(189.136,INNER+4.844)):
            p.box(x,y,(CARPET+LIFT)/2,.327,9.703,LIFT-CARPET,WHITE)
            wall(c,x-.171,x+.171,INNER,INNER+9.74,CARPET-.121,LIFT)
        # North wall and east end of the main bar.
        levels=[(z,z+HEAD) for z in SILL]+[(18.239,19.887)]
        bays=[(-(a+b)/2,5.437,7) for a,b in zip(MAIN_GRID,MAIN_GRID[1:])][::-1]
        walls.face(p,0.,MAIN_BACK,pi,-LONG,-WEST-5.716,LIFT-.115,TOP,levels,bays[:-1],
                   colour=LONG_TILE,guard=False,seed=5)
        ends=[(INNER+3.827,4.285,5),(INNER+9.927,4.442,5),(INNER+15.435,2.42,3)]
        walls.face(p,LONG,0.,Q,INNER+.078,MAIN_BACK-.371,LIFT-.153,TOP-.018,levels,ends,guard=False,seed=4)
        for i,x in enumerate(MAIN_GRID[1:-1]):
            f.box(x,MAIN_BACK+.051,(TOP+LIFT)*.5,.715,.227,TOP-LIFT-.224,LONG_TILE)
            for j in range(4):
                if (i*5+j)%4!=0:walls.ac(f,x-1.194,MAIN_BACK,SILL[j]-.833,pi)
            if i%3==0:run(f,x+.456,MAIN_BACK+.109,LIFT,TOP-.259,"cool")
        for j in (-1,1):
            run(f,LONG+.104,INNER+7.251+j*.523,LIFT-.058,TOP-.321,"metal",.073)
        for pos in (INNER+1.263,INNER+14.932):
            for z in SILL[::2]:walls.ac(f,LONG,pos,z-.809,Q)
        # Flanking stair shafts, inferred from the reverse view. One shaft
        # projects above the parapet with a long slit on either side.
        for x,h,w,d in ((126.171,TOP+1.016,5.436,5.881),
                        (154.372,25.866,10.142,7.624),(187.783,23.756,6.836,5.065)):
            y=MAIN_BACK+.577
            p.block(x-w/2,x+w/2,y-d,y,LIFT-.554,h,LONG_TILE)
            p.box(x,y-d/2,h+.096,w+.097,d+.095,.198,"cool_tile")
            roof(p,x-w/2,x+w/2,y-d,y,h+.241)
            f.box(x,y+.033,h-1.551,w*.586,.105,1.425,"pane1")
            f.box(x,y-d-.034,h-1.556,w*.567,.11,1.249,"pane2")
            for k in (-1,0,1):
                f.box(x+k*w*.154,y+.124,h-1.558,.051,.11,1.411,"rail")
                f.box(x+k*w*.143,y-d-.123,h-1.566,.053,.088,1.217,"rail")
            for z in SILL:
                f.box(x-w*.269,y+.043,z+.219,w*.267,.144,2.831,"pane0")
                blades(f,x-w*.269,y+.193,z-1.159,w*.278,2.782,5)
            if x>151.:antenna(f,x+1.334,y-1.212,h+.229)
        # Visible air handlers in two banks on the eastern roof.
        for x in (162.568,164.622,166.657,169.672,171.7,173.733,175.776,177.809):
            for y in (INNER+2.321,INNER+5.188):
                walls.repeat(f,"fan_unit",(x,y,TOP-.391,0.),cooler)
        for y in (INNER+3.408,INNER+4.016):
            f.tube((158.587,y,TOP+.128),(179.78,y,TOP+.128),.126,"metal",9)
            for x in (158.6,179.74):f.cyl(x,y,TOP-.432,.126,.587,"metal",9)
        coping(f,(WEST+LONG)/2,MAIN_BACK-.181,TOP,LONG-WEST-.543)
        coping(f,LONG-.137,(INNER+MAIN_BACK)/2,TOP,MAIN_BACK-INNER-.552,Q)
        # Connection at the south jamb of the laboratory, visible on 1-23.
        p.block(WEST+1.147,FACE+2.26,MAIN_BACK-.287,BOTTOM,GRADE-.711,TOP-.308,WHITE)
        wall(c,WEST+1.147,FACE+2.26,MAIN_BACK-.187,BOTTOM,GRADE-.711,TOP-.309)
        for z in (-.887,*SILL,18.118):
            f.box(FACE-4.948,BOTTOM+.043,z+.889,4.969,.172,2.537,"pane0")
            blades(f,FACE-4.948,BOTTOM+.227,z-.334,4.99,2.416,4)


SOUTH_AXIS=(147.765,152.561,158.147,163.819,169.491,175.166,180.089)
SOUTH_SILLS=(-1.819,.892,6.832,11.031,15.084)


def low_bar(c,walls):
    """Lower, shorter bar on the south of the lawn."""
    with local(c,"low_bar") as p,local(c,"low_detail",1) as f:
        bottom=LAWN-.612
        wall(c,SOUTH,END,OUTER,EDGE,bottom,LOW)
        slab(walls,p,SOUTH,END,OUTER,EDGE,CARPET,LOW)
        # The long blank end carries one column of stair lights.
        levels=[(-1.562,1.338),(2.587,5.142),(6.593,9.461),
                (10.654,13.597),(14.86,17.818)]
        walls.face(p,SOUTH,0.,-Q,-EDGE+.372,-OUTER-.372,bottom+.018,LOW-.013,levels,[(23.81,1.991,3)],
                   guard=False,colour=LONG_TILE)
        with f.at(SOUTH,0.,0.,-Q):
            for z,t in levels:blades(f,23.81,-.047,z,2.007,t-z,4)
            f.box(17.65,-.016,10.681,.057,.031,17.968,"cool_tile")
        # Moderately recessed windows in paired bays, three rows of
        # projecting solar shades over the taller ground-floor lights.
        spans=[]
        for i,x in enumerate(SOUTH_AXIS):
            if i in (0,6):spans.append((x,2.893,4))
            else:spans.extend(((x-1.273,2.012,3),(x+1.273,2.012,3)))
        windows=[(z,z+h) for z,h in zip(SOUTH_SILLS,(1.132,3.641,1.696,1.817,1.766))]
        walls.face(p,0.,OUTER,0.,SOUTH,END,bottom,LOW,windows,spans,
                   skirting=LAWN+.082,colour=LONG_TILE,guard=False,sash="chrome_edge",seed=4)
        with f.at(0.,OUTER,0.):
            for i,x in enumerate(SOUTH_AXIS):
                width=2.91 if i in (0,6) else 4.559
                blades(f,x,-.081,2.467,width,2.023,3)
                for h in (5.449,9.499,10.924,13.661,14.426):
                    f.box(x,-.008,h,width,.194,.198,"stone" if (i+h)%4<2 else "cool_tile")
                for z in (6.551,10.422,14.341):
                    if (i*2+round(z))%7>3 and z>7.:
                        f.box(x,-.022,z,width-.053,.171,.508,"cool")
                        for j in range(3):f.box(x,-.132,z+.134*(j-1),width,.068,.036,"rail")
                for j in range(4):
                    if (i,j) in ((1,1),(2,1),(3,1),(3,2),(5,1),(5,2),(6,1)):
                        for k in ((-1,1) if i in (1,3,5) and (i!=3 or j>1) else (1,)):
                            walls.ac(f,x+(.708 if i==6 else 1.241)*k,-.069,SOUTH_SILLS[j+1]-.95)
                if i in (3,5,6):
                    f.box(x-.6,-.022,17.568,.035,.047,1.463,"weatherbar")
                    f.box(x-.529,-.019,17.711,.066,.047,1.209,"sandstone")
            for a,b in zip(SOUTH_AXIS,SOUTH_AXIS[1:]):
                f.box((a+b)*.5,-.057,(bottom+17.719)/2,.986,.28,17.683-bottom,WHITE)
        # Eight equal panels facing the inner lawn. The pier centres are
        # tied to 1-06; the ends of the bar are blank beside the galleries.
        grid=[158.77+4.786*k for k in range(-3,6)]
        inner=[]
        for a,b in zip(grid,grid[1:]):
            for k in (-1,1):inner.append((-(a+b)*.5+k*1.039,1.678,3))
        inner_levels=[(-.818,1.105),(3.137,5.381),(7.652,9.468),(11.527,13.446),(15.986,17.31)]
        walls.face(p,0.,EDGE,pi,-END,-SOUTH,bottom,LOW,inner_levels,sorted(inner),
                   guard=False,colour=WHITE,sash="chrome_edge",seed=6)
        for x in grid:
            p.box(x,EDGE+.084,(LOW+bottom)/2,.894,.363,LOW-bottom-.099,"white_tile")
        for i,(a,b) in enumerate(zip(grid,grid[1:])):
            x=(a+b)*.5
            for z in (2.91,6.946,10.912,14.636):
                f.box(x,EDGE+.047,z,4.051,.251,.164,"stone")
                f.box(x,EDGE+.032,z-.196,4.042,.153,.112,"sandstone")
            for j,(z,t) in enumerate(inner_levels[1:]):
                if (i+j)%4!=2:walls.ac(f,x+1.183,EDGE+.097,z-.853,pi)
                if i%2==0 and j<2:walls.ac(f,x-1.124,EDGE+.087,z-.843,pi)
            if i%3==0:run(f,x+1.767,EDGE+.089,CARPET+.229,LOW-.325,"rail")
        walls.face(p,END,0.,Q,OUTER+.372,EDGE-.372,bottom+.018,LOW-.021,windows,
                   [(OUTER+3.573,3.739),(EDGE-5.637,4.227)],skirting=LAWN+.104,
                   guard=False,colour=LONG_TILE,seed=4)
        for y in (OUTER+1.283,EDGE-1.973):
            run(f,END+.121,y,CARPET+.064,LOW-.259,"stone")
        for y in (OUTER+.146,EDGE-.151):
            coping(f,(SOUTH+END)*.5,y,LOW,END-SOUTH-.314)
        # Roof equipment only where it breaks the silhouette from 1-05.
        for j in range(6):
            x=153.381+2.024*j
            f.box(x,OUTER+2.755,LOW-.122,1.934,1.021,.622,"pale")
            for k in (-1,1):
                f.tube((x+.458*k,OUTER+2.23,LOW-.101),(x+.458*k,OUTER+2.152,LOW-.101),.254,"rail",12)
        p.box(164.118,EDGE-4.158,LOW+.207,4.028,3.246,1.259,"rust")
        p.box(164.118,EDGE-4.158,LOW+.851,4.315,3.488,.177,"slate")
        antenna(f,153.67,OUTER+9.753,LOW-.398,1.297)


NORTH_LEVELS=((-1.017,.885),(2.516,4.452),(6.018,7.969),(9.662,11.672),(13.25,15.332))


def regular(a,b,count,frac=.67):
    step=(b-a)/count
    return [(a+(j+.5)*step,step*frac) for j in range(count)]


def north_towers(c,p,f,walls):
    """A braced square grille faces west at the top of the stair tower."""
    a,b=ABOVE,ABOVE+4.996
    top=HIGH+1.614
    with p.at(BLOCK,0.,0.,-Q),f.at(BLOCK,0.,0.,-Q):
        p.block(-b,-a,0.,6.104,GRADE-.744,12.517,LONG_TILE)
        p.block(-b,-a,0.,6.104,14.533,top,LONG_TILE)
        p.block(-b,-a,.371,6.104,12.487,14.599,LONG_TILE)
        for j in (a+.727,b-.729):
            p.box(-j,.132,13.527,1.514,.375,2.045,LONG_TILE)
        f.box(-a-2.496,.237,13.527,2.029,.061,2.039,"pane0")
        for sgn in (-1,1):
            f.tube((-a-2.496+sgn*.95,.157,12.527),(-a-2.496-sgn*.95,.157,14.489),.037,"rail",8)
        p.box(-a-2.49,3.,top+.023,5.132,6.266,.128,"stone")
        for lo,hi in NORTH_LEVELS:
            # Recessed stair landings with dark horizontal guard rails.
            p.block(-b-3.228,-b,.019,2.327,lo-.284,lo+.337,WHITE)
            p.block(-b-3.103,-b+.082,2.127,2.328,lo+.067,lo+3.422,"cool_tile")
            f.box(-b-.828,2.059,lo+1.604,.831,.113,2.226,"pane0")
            f.box(-b-2.114,2.069,lo+1.862,1.133,.099,1.312,"pane1")
            guard(f,-b-1.542,.092,lo+.328,3.071)
        p.block(-b-3.254,-b,.014,2.224,NORTH_LEVELS[-1][0]+3.177,HIGH,LONG_TILE)
    wall(c,BLOCK,BLOCK+6.114,a,b+3.25,GRADE-.644,top)
    for z,t in NORTH_LEVELS:
        f.box(BLOCK+1.533,a-.014,z+.841,2.514,.186,2.943,"iron")
        blades_at=BLOCK+1.533
        with f.at(blades_at,a,0.):
            blades(f,0.,-.142,z-.566,2.584,2.981,4)
            f.box(0.,-.204,z+.873,.055,.047,2.963,"chrome")
    run(f,BLOCK+2.98,a-.095,GRADE+.18,top-.461,"slate")
    # The far turret is wider and higher than the entrance turret.
    x=LONG-3.361
    p.box(x,NORTH-4.249,(HIGH+2.417+GRADE)/2,6.811,8.719,HIGH+2.417-GRADE,LONG_TILE)
    p.box(x,NORTH-4.249,HIGH+2.427,6.998,8.896,.185,"cool_tile")
    for z,t in NORTH_LEVELS:
        f.box(LONG-5.094,NORTH+.134,z+1.41,1.021,.058,1.24,"pane1")
        f.box(LONG+.087,NORTH-3.517,z+.791,.057,1.014,1.149,"pane0")
    f.box(x,NORTH+.123,17.501,1.076,.086,1.253,"pane1")
    f.box(x,NORTH-7.317,HIGH+2.534,6.026,.914,.144,"clad")
    roof(p,x-3.166,x+3.166,NORTH-8.237,NORTH-.173,HIGH+2.634)


def northern(c,walls):
    """Two long parallel wings around a skylit service court.

    The setback, shafts and lightwell are reconstructed from the high
    views. Inner divisions of the closed wings remain deliberately empty.
    """
    lo,hi=75.032,84.311
    l,r=BLOCK+9.287,LONG-9.54
    base=GRADE-.721
    with local(c,"north_wings") as p,local(c,"north_detail",1) as f:
        north_towers(c,p,f,walls)
        wall(c,BLOCK,LONG,ABOVE,NORTH,base,HIGH)
        for a,b in ((ABOVE,lo),(hi,NORTH)):
            slab(walls,p,BLOCK,LONG,a,b,GRADE,HIGH)
        for x,t in ((BLOCK,l),(r,LONG)):
            slab(walls,p,x,t,lo,hi,GRADE,HIGH)
        # Main northern elevation, with dark vents separating the wider
        # partly shaded runs of glass. Pairs of bent downpipes span two floors.
        bays=regular(-LONG+7.046,-BLOCK-6.743,8,.719)
        walls.face(p,0.,NORTH,pi,-LONG,-BLOCK,base,HIGH,NORTH_LEVELS,bays,
                   skirting=GRADE+.357,colour=LONG_TILE,guard=False,seed=2)
        unit=(LONG-BLOCK-13.789)/8
        for j in range(9):
            x=LONG-7.046-j*unit
            f.box(x,NORTH+.041,(HIGH+base)*.5,.937,.217,HIGH-base-.229,"white_tile")
            if j in (2,3,6):
                for a,b in (((x+.65,NORTH+.29,HIGH+.232),(x+.65,NORTH+.362,HIGH-2.981)),
                            ((x+.65,NORTH+.362,HIGH-2.981),(x-.38,NORTH+.535,HIGH-3.601)),
                            ((x-.38,NORTH+.535,HIGH-3.601),(x-.38,NORTH+.737,HIGH-7.829))):
                    f.tube(a,b,.174,"metal",10)
                f.box(x+.67,NORTH-.217,HIGH+.179,.524,.937,.481,"teal")
        for j,(z,t) in enumerate(NORTH_LEVELS):
            f.box((LONG+BLOCK)/2,NORTH+.208,z-.262,LONG-BLOCK-12.7,.827,.261,"cool_tile")
            if j>1:
                for i in range(1,7,2):
                    x=LONG-6.099-i*unit
                    walls.ac(f,x,NORTH+.095,z-.097,pi)
        # Remaining exterior runs and inner reveals of the narrow court.
        walls.face(p,0.,ABOVE,0.,BLOCK+6.104,LONG,base,HIGH,NORTH_LEVELS,
                   regular(BLOCK+7.12,LONG-1.047,10,.739),skirting=GRADE+.611,
                   colour=LONG_TILE,seed=2)
        for x,a,b,turn,spans in (
            (BLOCK,-NORTH+.372,-ABOVE-8.086,-Q,regular(-NORTH+2.247,-ABOVE-8.429,4,.72)),
            (LONG,ABOVE+.372,NORTH-8.479,Q,regular(ABOVE+.774,NORTH-9.417,4,.697))):
            walls.face(p,x,0.,turn,a,b,base,HIGH,NORTH_LEVELS,spans,skirting=GRADE+.665,
                       colour=LONG_TILE,seed=3)
        for x in (BLOCK+2.441,LONG-1.697):
            run(f,x,NORTH+.128,GRADE+.164,HIGH-.194,"cool")
        for y in (ABOVE+10.227,NORTH-1.711):
            run(f,BLOCK-.123,y,GRADE+.057,HIGH-.254,"metal")
        for z,t in NORTH_LEVELS[1:]:
            for x in (BLOCK+8.198,BLOCK+16.784,BLOCK+27.434,BLOCK+38.407,BLOCK+55.72):
                walls.ac(f,x,ABOVE,z-.875)
        for y,turn,a,b in ((lo,pi,-r,-l),(hi,0.,l,r)):
            walls.face(p,0.,y,turn,a,b,GRADE,HIGH,NORTH_LEVELS,
                       regular(a+.481,b-.493,9,.721),guard=False,seed=1)
        for x,turn,a,b in ((l,Q,lo,hi),(r,-Q,-hi,-lo)):
            walls.face(p,x,0.,turn,a,b,GRADE,HIGH,NORTH_LEVELS,regular(a,b,2),guard=False)
        p.block(l-.052,r+.06,lo-.081,hi+.082,GRADE-.293,GRADE,"concrete")
        # Raised monitor strips, air vents and the small cyan ridged cover.
        for y in (ABOVE+5.724,NORTH-4.131):
            x=(l+r)*.5
            p.box(x,y,HIGH+.672,r-l,3.413,2.21,"white_tile")
            p.box(x,y,HIGH+1.796,r-l+.285,3.729,.173,"cool_tile")
            for j in range(7):
                u=l+(j+.5)*(r-l)/7
                f.box(u,y+1.706,HIGH+.772,5.716,.082,.512,"rail")
                f.box(u,y-1.706,HIGH+.759,5.332,.086,.514,"smoke")
                f.box(u+2.973,y+1.756,HIGH+.47,.16,.114,2.136,"clad")
            for j in range(21):
                u=l+(j+.5)*(r-l)/21
                f.box(u,y+1.127,HIGH+2.073,.793,.771,.406,"metal")
                f.box(u,y+1.126,HIGH+2.297,.619,.604,.061,"slate")
        x=l+(r-l)*.529
        p.block(x-3.518,x+3.518,lo,hi,GRADE-.153,HIGH+.078,LONG_TILE)
        wedge(p,x-1.692,x,lo,hi,HIGH+.111,HIGH+1.319,.117,"green_glass")
        wedge(p,x,x+1.686,lo,hi,HIGH+1.319,HIGH+.111,.117,"green_glass")
        for j in range(7):
            y=lo+(j+.32)*(hi-lo)/7
            for i in (-1,1):
                f.tube((x,y,HIGH+1.331),(x+i*1.692,y,HIGH+.117),.041,"metal",6)
        for x in (BLOCK+.141,LONG-.145):coping(f,x,(ABOVE+NORTH)/2,HIGH,NORTH-ABOVE-.26,Q)
        for y in (ABOVE+.132,NORTH-.124):coping(f,(BLOCK+LONG)/2,y,HIGH,LONG-BLOCK-.249)
        # Narrow link along the east edge between the north block and
        # the main bar, and a low shaft at its courtyard end.
        x=181.321
        a,b=MAIN_BACK,ABOVE
        wall(c,x,LONG,a,b,base,HIGH)
        slab(walls,p,x,LONG,a,b,GRADE,HIGH)
        for d,turn,begin,end in ((LONG,Q,a,b),(x,-Q,-b,-a)):
            walls.face(p,d,0.,turn,begin,end,base,HIGH,NORTH_LEVELS,
                       regular(begin+.772,end-.871,6,.611),skirting=GRADE+.471,
                       colour=LONG_TILE,seed=1)
            for j in range(1,6):
                y=a+j*(b-a)/6
                for z,t in NORTH_LEVELS[1:]:
                    if j%3:walls.ac(f,d,y,z-.781,turn)
            coping(f,d-.115 if turn>0 else d+.115,(a+b)/2,HIGH,b-a-.312,Q)
        p.block(LONG-6.77,LONG-.664,ABOVE-10.26,ABOVE-4.18,HIGH-.408,HIGH+.89,"cool_tile")
        roof(p,LONG-6.751,LONG-.696,ABOVE-10.201,ABOVE-4.22,HIGH+.979)
        for j in range(4):
            walls.repeat(f,"fan_unit",(LONG-4.231,MAIN_BACK+4.784+j*2.147,HIGH-.391,Q),cooler)


def pine_and_stone(f):
    """Low pine and light and dark garden stones just south of the axis."""
    rng=Random(485)
    for j,(x,y,w,d,h) in enumerate(((.186,.661,.342,.402,.833),(-.329,.353,.21,.321,.622),
                                    (-.541,.775,.132,.231,.237),(.411,.288,.335,.192,.282))):
        f.oval(x,y,h*.384,w,d,h*.61,["schist","rock","gneiss","stone"][j],7,4,rng,.356)
    f.tube((0.,0.,-.063),(-.103,.073,1.113),.098,"bark",7,end=.059)
    f.tube((-.103,.073,1.081),(.113,.052,1.889),.064,"bark",7,end=.027)
    for i in range(16):
        a=i*2.3993
        rad=(1-i/21.)*rng.uniform(.748,1.057)
        x,y=cos(a)*rad,sin(a)*rad
        z=.538+.093*i
        f.tube((.018,.043,z-.264),(x,y,z),.046,"bark",7,end=.016)
        f.oval(x*.788,y*.786,z,.424,.37,.223,"leaf2_"+str(1+i%3),10,4,rng,.233)
        for j in range(7):
            u=x*.78+rng.uniform(-.286,.289)
            v=y*.78+rng.uniform(-.258,.245)
            f.oval(u,v,z+rng.uniform(-.019,.198),.143,.132,.084,"pine" if j%2 else "leaf2_2",6,3,rng,.284)


def weeping_willow(p,r):
    """Scaffold, radial branches and swaying sprays above the south lawn."""
    fork=(.082,.071,3.32)
    p.tube((0.,0.,-.237),(-.116,.018,1.68),.194,"bark",12,end=.166)
    p.tube((-.116,.018,1.64),fork,.171,"bark",10,end=.145)
    for i in range(14):
        a=i*2.3999
        radius=r.uniform(1.899,2.831)
        z=r.uniform(4.381,6.542)
        x,y=cos(a)*radius,sin(a)*radius
        base=(x*.543,y*.526,z-.435)
        p.tube(fork,base,.107,"bark",7,end=.073)
        p.tube(base,(x,y,z),.075,"bark",6,end=.043)
        p.oval(x*.709,y*.699,z-.168,1.027,.938,.882,
               "leaf0_"+str(1+i%3),10,5,r,.293)
        for j in range(4):
            s=a+(j-1.5)*.141
            q=radius+r.uniform(.274,.718)
            h=z+r.uniform(-.42,.176)
            tip=(q*cos(s),q*sin(s),h)
            p.tube((x,y,z),tip,.034,"bark",6,end=.017)
            for k in range(5):
                u=s+.053*(k-2)
                tx,ty,qz=tip
                dx,dy=cos(u),sin(u)
                length=r.uniform(1.427,min(4.168,h-1.082))
                last=tip
                for m in range(14):
                    t=(m+1)/14
                    width=.073-t*.039
                    travel=.154*k*(t**.41)+.247*sin(3.12*t)
                    cx,cy=tx+travel*dx+.07*t,ty+travel*dy+(k-2)*.072*t
                    end=(cx,cy,h-length*t)
                    # Thin branches and pointed paired leaves retain sky gaps.
                    a0=(last[0]+.009*dy,last[1]-.009*dx,last[2])
                    a1=(cx+.006*dy,cy-.006*dx,end[2])
                    p.panel([last,a0,a1,end],"leaf2_1")
                    for side in (-1,1):
                        phi=u+side*r.uniform(.464,1.471)
                        x1,y1=cos(phi),sin(phi)
                        far=(cx+.119*x1,cy+.119*y1,end[2]-r.uniform(.142,.35))
                        v=(cx+.055*x1-width*y1,cy+.055*y1+width*x1,end[2]-.07)
                        w=(cx+.061*x1+width*y1,cy+.061*y1-width*x1,end[2]-.099)
                        p.panel([end,v,far,w],"leaf1_"+str(r.choice((1,2,2,3,3,4))))
                    last=end


def grounds(c,walls):
    from landscape import palm
    from arbor import canopy
    from life import bicycle
    rng=Random(50379)
    plane=-3.55-s.Z
    with local(c,"planting",1) as p,local(c,"yard_accents",1) as f:
        with f.at(157.248,.644,LAWN):pine_and_stone(f)
        wall(c,156.392,158.224,-.06,1.857,LAWN,LAWN+2.)
        # Crown centres read from 1-06. Limit the lower branches to keep
        # the central sight line between the two flights open.
        params=((1.183,1.956,0),(1.396,1.443,2),(2.425,4.312,0),
                (1.095,1.322,1),(1.258,1.503,0),(2.074,3.125,2),
                (2.013,3.387,1),(.752,1.131,0),(2.387,4.876,0),(1.741,3.461,1))
        def bush(x,y,z,index):
            r,h,k=params[index]
            walls.repeat(p,"shrub"+str(index),(x,y,z,rng.random()*6.28),clipped_shrub,
                         0.,0.,0.,r,h,991+index,k)
            pad=.689*r
            wall(c,x-pad,x+pad,y-pad,y+pad,z-.075,z+h)
        for i,(x,y) in enumerate(((148.861,8.036),(155.301,6.42),(164.404,8.673),
                                 (170.49,7.189),(154.986,-4.16),(147.951,-6.329),(170.199,-6.469))):
            bush(x,y,LAWN,i)
        for j in range(146):
            x=rng.uniform(REAR+.377,BACK-.303)
            y=rng.uniform(EDGE+.383,INNER-.766)
            p.top(x,y,LAWN+.003,rng.uniform(.079,.271),rng.uniform(.05,.19),
                  rng.choice(("turf0","turf3","turf4","grass")))
        # West end of the high wing. Roadside lamps sit behind the edge
        # facing south and outside the crossing from the avenue.
        for x,y,k in ((111.752,14.977,9),(113.936,18.278,8),(112.142,21.451,7),
                      (115.169,22.2,4),(116.71,28.91,5),(111.11,27.621,9)):
            bush(x,y,plane,k)
        import yu_drive
        for x,y in ((124.81,EDGE-3.812),(128.046,EDGE-4.141),(129.661,EDGE-5.47),
                    (112.731,13.058),(114.163,12.572)):
            walls.repeat(p,"yu_palm",(x,y,plane,x),palm,Random(678))
            wall(c,x-.249,x+.249,y-.248,y+.249,plane-.153,plane+3.04)
        for x,y in ((114.729,EDGE-5.661),(118.713,EDGE-4.942)):
            walls.repeat(p,"yu_willow",(x,y,plane,x),weeping_willow,Random(294))
            wall(c,x-.151,x+.564,y-.23,y+.657,plane-.099,plane+3.611)
        for x,y in ((108.71,EDGE-3.276),(129.361,EDGE-9.87),(111.293,ABOVE+5.237)):
            walls.repeat(p,"yu_elm",(x,y,plane,x),canopy,Random(20774),0)
            wall(c,x-.256,x+.254,y-.26,y+.252,plane-.223,plane+4.573)
        for j in (*range(8),*range(16,24)):
            bush(98.86+j*1.345,EDGE-1.676,plane,7 if j%4 else 3)
        # Short rail, paired refuse containers and the bent arm of the
        # approach light occupy the gap in the hedge at the path edge.
        with f.at(115.031,EDGE-.262,plane):
            for i in range(7):
                f.box((i-3)*1.261,0.,.487,.042,.052,1.114,"rail")
            for j in range(55):
                f.cyl((j-27)*.137,0.,.144,.014,.621,"chrome",6)
            for z in (.132,.771,.985):f.box(0.,0.,z,7.603,.056,.037,"metal")
            for k in (-.207,.207):
                f.box(-4.746+k,0.,.347,.388,.518,.694,"clad")
                f.box(-4.746+k,.261,.567,.331,.042,.184,"dark")
                f.box(-4.746+k,.258,.307,.201,.034,.18,"teal" if k>0 else "blue")
                f.box(-4.746+k,0.,.731,.408,.531,.117,"slate")
        wall(c,111.187,118.902,EDGE-.324,EDGE-.204,plane-.134,plane+1.045)
        wall(c,109.812,110.772,EDGE-.532,EDGE+.034,plane-.024,plane+.819)
        for j,(x,y) in enumerate(yu_drive.SHADE):
            scale=(.727,.792,.829,.754,.711,.815,.764,.795)[j]
            tree=c.part(KEY,"parkGrove"+str(j%2),1)
            if not tree.vertices:
                from materials import MAT
                canopy(tree,Random(1471+j%2),j%2)
                # Narrower at the tips, with a heavier drooping skirt.
                tree.vertices=[(u*(.914+.117*sin(v*1.46)-max(0.,w-6.)*.086),
                                v*(.823+.092*sin(u*2.07)),w*.994-.092*abs(v))
                               for u,v,w in tree.vertices]
                tree.materials=[MAT["bark"] if a==MAT["whitewash"] else a for a in tree.materials]
            c.instance(tree,*p.pos(x,y,plane),x+s.ANGLE,scale)
            wall(c,x-.252,x+.253,y-.241,y+.251,plane-.126,4.548)
        for j in range(3):
            bush(111.771+j*3.912,ABOVE+6.571,plane,7+j%2)
        with f.at(109.83,EDGE-.743,plane):
            f.cyl(0.,0.,-.083,.089,4.377,"metal",10)
            f.tube((0.,0.,4.212),(-2.018,0.,4.296),.061,"metal",8)
            f.tube((0.,0.,3.687),(-1.396,0.,4.269),.028,"metal",7)
            f.cyl(-1.926,0.,3.954,.063,.342,"metal",8)
            f.oval(-1.926,0.,3.844,.132,.115,.146,"paper",8,5)
            f.frustum(-1.926,0.,3.868,.165,.046,.142,"metal",10)
        wall(c,109.716,109.921,EDGE-.854,EDGE-.627,plane-.1,plane+4.322)
        for j in range(7):
            x=139.172+j*.628
            y=EDGE+1.048
            walls.repeat(p,"yu_cycle"+str(j%2),(x,y,PAD+.013,-.141+(.082 if j%2 else .0)),
                         bicycle,("chrome","blue")[j%2])
        wall(c,138.86,143.26,EDGE+.133,EDGE+1.95,PAD,PAD+1.234)
        # Two ranks of trees in the enclosed northern court. Retain the
        # separate gallery walls on the east and west of this space.
        for x in (146.763,155.784,164.89,174.081):
            for y in (38.882,53.594):bush(x,y,plane,8 if x<157. else 6)


def yuhui(c):
    c.group(KEY,"玉辉楼 · 实验大楼",ref="w89782128 · VR 1/04/05/06/07/08/23",
            xy=s.world(153.263,34.825),confidence="multi-view estimate")
    windows=SchoolWalls(c,KEY)
    floors(c)
    steps(c)
    portico(c,windows)
    east(c,windows)
    laboratory(c,windows)
    high_bar(c,windows)
    low_bar(c,windows)
    northern(c,windows)
    grounds(c,windows)


def cameras(c):
    import yu_drive
    foot=yu_drive.ROAD-s.Z+1.66
    for key,title,eye,target,lens in (
        ("YuSouthRamp","玉辉楼 · 架空区向南下坡",(134.12,-3.644,CARPET+1.66),
         (134.12,-21.13,foot-.517),19.639),
        ("YuCycleRow","玉辉楼 · 自行车停放带向西",(171.724,-45.54,foot),
         (148.25,-45.54,foot+.108),18.965),
        ("YuSouthWing","玉辉楼 · 从草坪回望南翼",(161.67,-50.891,foot),
         (164.064,-26.618,6.875),17.12),
        ("Yuhui","玉辉楼 · 大道东望",(86.992,-.115,-.45),(136.56,1.217,5.276),19.78),
        ("YuLetters","玉辉楼 · 西端题字",(90.937,22.853,-.383),(119.226,18.961,9.916),17.94),
        ("YuPortal","玉辉楼 · 两级入口",(126.477,1.588,CARPET+1.66),(141.073,1.06,3.318),18.654),
        ("YuBridge","玉辉楼 · 西廊桥下",(141.154,.694,PAD+1.66),(157.107,.88,1.711),18.916),
        ("YuCourt","玉辉楼 · 南院回望",(166.199,-2.431,LAWN+1.66),(145.087,1.227,4.516),18.74),
        ("YuHigh","玉辉楼 · 中庭挑廊",(153.684,-1.657,13.617),(158.486,11.243,14.037),19.5),
        ("YuRoof","玉辉楼 · 架空屋面",(155.672,1.023,18.361),(139.33,.78,12.043),20.5),
        ("YuRear","玉辉楼 · 东北侧",(225.783,112.316,26.74),(161.797,48.958,6.815),26.917),
        ("YuSouth","玉辉楼 · 南翼",(155.996,-72.869,8.631),(163.14,-24.388,8.125),24.591),
        ("YuSide","玉辉楼 · 西南角",(107.624,-32.221,9.993),(146.84,1.471,6.244),24.24),
        ("YuAerial","玉辉楼 · 两院鸟瞰",(49.47,-38.723,86.868),(157.55,34.73,5.017),31.093),
        ("Experiment","实验大楼 · 门前广场",(91.194,47.304,-.324),(126.942,46.809,4.984),21.072),
        ("ExperimentWalk","实验大楼 · 十五级踏步",(115.074,47.098,GRADE+1.66),(128.127,46.834,1.154),17.136),
        ("LaboratoryReturn","实验大楼 · 回望教学楼",(127.356,49.097,LANDING+1.66),(93.895,47.936,.956),20.08),
        ("YuBackCourt","实验大楼 · 东院推定",(166.37,49.143,5.278),(138.812,46.816,6.197),19.42)):
        c.camera(key,title,s.world(*eye),s.world(*target),lens)
    x=(WEST+LONG)/2
    y=(OUTER+NORTH)/2
    for key,title,dx,dy,w in (
        ("YuhuiOrtho","西立面",-176.,0.,134.7),("YuhuiBackOrtho","东立面",176.,0.,134.7),
        ("YuhuiNorthOrtho","北立面",0.,173.,85.7),("YuhuiSouthOrtho","南立面",0.,-173.,85.7)):
        c.camera(key,"玉辉楼 · "+title,s.world(x+dx,y+dy,11.2),s.world(x,y,11.2),ortho=w)
