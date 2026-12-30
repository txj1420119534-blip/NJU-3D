"""Left and right wings, open sports floor and curved metal envelope.

The entry lettering is read directly in VR 3-03. Back and interiors are
provisional. See notes/sports.md for the limits of the two-pose fit.
"""
from contextlib import ExitStack
from math import sin,cos,pi,tau
from random import Random

from details import sign,stairs
from vault import (X,Y,Z,WALL,BACK,FLOOR,FIRST,GOING,N,LAND,RAMP,WIDTH,
                   SPAN,CROWN,INSET,CORE,EDGE,TOP,LINTEL,SILL,INSIDE,
                   OUTSIDE,DEPTH,HEIGHT,CANOPY,PORCH,LEVEL,PILLAR,PILLAR_OFFSET,corner)


def stop(c,x,y,w,d,h=3.65):
    c.obstacle("gym",X+x,Y+y,w,d,Z,h)


def shell(p,d,t,era):
    """Longitudinal seams follow the local eave. The two skins and bevel
    share their end rows. No flat cutting plane across the nave."""
    r=Random(303)
    finishes=("shell","cap_warm","cap_cold") if era=="review" else ("bleached","roof_rust","roof_dark")
    seam="metal" if era=="review" else "roof_dark"
    def sample(i,k=0):
        u=sin((2.*i/60-1)*1.027)/sin(1.027)
        return corner(u,k),corner(u,k,True)
    def lift(a,height):return (a[0],a[1],a[2]+height)
    def mix(a,b,t):
        return tuple(u+(v-u)*t for u,v in zip(a,b))
    # The rhythm of the return is visible from below. Split a narrow
    # weather strip from the main soffit and round the lip with a tube.
    for i in range(60):
        a,b=sample(i);u,v=sample(i+1)
        e,f=sample(i,1);j,k=sample(i+1,1)
        for l in range(12):
            lo,hi=l/12.,(l+1)/12.
            A,B,C,D=mix(a,b,lo),mix(u,v,lo),mix(u,v,hi),mix(a,b,hi)
            shade=r.choices(finishes,[8,1,1] if era=="review" else [5,3,2])[0]
            p.panel((A,B,C,D),shade)
            if l>0:d.tube(lift(A,.012),lift(B,.012),.016,seam,4)
        p.panel((e,f,k,j),"porcelain")
        for side,(A,B,C,D) in enumerate(((a,u,j,e),(v,b,f,k))):
            p.panel((B,A,D,C),"pearl")
            m,n=mix(A,D,.23),mix(B,C,.23)
            d.tube(lift(A,.021),lift(B,.021),.061,finishes[0],7)
            d.tube(m,n,.023,"stone",5)
            d.tube(A,D,.018,"seam",5)
            d.tube(D,C,.032,"stone",5)
            d.tube(D,(D[0],BACK if side else 0.,D[2]),.022,"seam",4)
        d.tube(lift(a,.037),lift(b,.037),.049,seam,6)
    a,b=sample(60)
    d.tube(lift(a,.037),lift(b,.037),.048,seam,6)
    for side in (-1,1):
        a,b=sample(0 if side<0 else 60)
        e,f=sample(0 if side<0 else 60,1)
        p.panel((a,b,f,e) if side>0 else (a,e,f,b),"porcelain")
        d.tube(a,b,.14,"metal",9)
        for y in (3.,BACK/2.,BACK-3.):
            d.tube((side*SPAN,y,a[2]),(side*(WALL+.13),y,8.06),.116,"brushed")
            d.cyl(side*(WALL+.13),y,.11,.11,7.95,"metal",10)
    def link(u,y,h=0.):
        x,_,z=corner(u,True)
        return x,y,z-.136-h
    # Steel chord and web geometry spans the playing floor, no intersecting
    # support columns in the courts. Horizontal ties suspend light fittings.
    for row in range(10):
        y=1.14+row*(BACK-2.28)/9
        for j in range(28):
            a,b=-1+j/14.,-1+(j+1)/14.
            t.tube(link(a,y),link(b,y),.103,"white",6)
            t.tube(link(a,y,.981),link(b,y,.981),.087,"clad",6)
            t.tube(link(a,y,.981*(j%2)),link(b,y,.981*(1-j%2)),.046,"white",5)
        for u in (-.72,-.24,.24,.72):
            x,y0,z=link(u,y,.981)
            for dx in (-.724,.724):
                t.tube((x+dx,y0,z+.23),(x+dx,y0,10.814),.023,"rail",4)
            t.box(x,y,10.809,1.98,.76,.163,"rail")
            t.box(x,y,10.712,1.85,.635,.062,"beam")
    for u in (-.8,-.4,0,.4,.8):
        t.tube(link(u,.198,.144),link(u,BACK-.19,.144),.066,"white",6)


def light(p,x,y,z,w,h,rows,cols,mat="curtain",frame="porcelain",bars=False):
    """A framed window or transom runs along local X. z is its sill."""
    p.wall(x,y,z+h*.5,w,h,mat)
    for j in range(cols+1):
        p.box(x+w*(j/cols-.5),y-.016,z+h*.5,.074,.147,h+.058,frame)
    for i in range(rows+1):
        p.box(x,y-.014,z+h*i/rows,w+.109,.136,.068,frame)
    if bars:
        for i in range(cols*4):
            p.box(x+w*((i+.5)/(cols*4)-.5),y+.046,z+h/2,.02,.052,h,"duct")


def gable(p,d,north):
    # Outer pilasters and masonry arch infill. Back uses a plain closed
    # lower door and paired windows. No duplicate public name on the north.
    inside=SPAN-INSET
    top=9.795
    # The finished floor sits above the exterior pavement. Close the
    # spandrel below every floor-height light, including the rear door.
    p.box(0,.033,FLOOR*.5-.043,inside*2,.388,FLOOR+.086,"stone")
    for j in range(56):
        def pt(i):
            x,_,h=corner(-1+i/28,True)
            return x,-.057,h+.04
        a,b=pt(j),pt(j+1)
        # Split at the exact boundary of the curtain wall instead of
        # stepping diagonally across the high windows.
        knots=[a[0]]+[u for u in (-EDGE,-CORE,CORE,EDGE) if a[0]<u<b[0]]+[b[0]]
        for l,r in zip(knots,knots[1:]):
            def h(u):return a[2]+(b[2]-a[2])*(u-a[0])/(b[0]-a[0])
            base=TOP if abs(l+r)/2<CORE else (LINTEL if abs(l+r)/2<EDGE else top)
            p.add([(l,y,base)for y in (-.057,.262)]+[(r,y,base)for y in (-.057,.262)]+
                  [(l,y,h(l))for y in (-.057,.262)]+[(r,y,h(r))for y in (-.057,.262)],
                  [(0,2,6,4),(3,1,5,7),(4,6,7,5),(1,3,2,0)],"wheat")
    for side in (-1,1):
        # The four clerestories flank a horizontally undulating glass bay.
        for a,b in ((CORE,CORE+.64),((EDGE+CORE+.64)/2-.269,(EDGE+CORE+.64)/2+.269)):
            p.box((a+b)*.5*side,.028,12.01,b-a,.391,3.85,"wheat")
        width=(EDGE-CORE-.64-.538)/2
        for i in range(2):
            x=side*(CORE+.64+width*.5+i*(width+.538))
            light(p,x,-.106,SILL,width,LINTEL-SILL,1,3,"curtain","rail",True)
            for k in range(16):
                d.box(x+width*((k+.5)/16-.5),-.204,(LINTEL+SILL)/2,.031,.077,LINTEL-SILL,"rail")
        p.box(side*(EDGE+CORE)/2.,.052,(SILL+9.46)/2.,EDGE-CORE,.402,SILL-9.46,"wheat")
        p.box(side*(EDGE+CORE)/2.,-.199,SILL-.112,EDGE-CORE,.191,.199,"pale")
        p.box(side*(EDGE+CORE)/2.,-.187,LINTEL+.064,EDGE-CORE,.172,.151,"wheat")
        p.box(side*(EDGE+.09),-.18,8.34,.528,.559,16.77,"pale")
        for x in (6.87,12.93,19.39):
            half=1.234 if x<16 else 1.058
            # Low exterior lights stop above the wing roof. The solid
            # panel below is also the internal wall of each wing. It must
            # remain on the north even though that gable has no wings.
            low=FLOOR if x<10 else HEIGHT-.08
            high=8.349 if x<16 else 8.011
            if x>=10:
                p.box(x*side,.042,(FLOOR+low)/2,half*2,.387,low-FLOOR+.016,"wheat")
            light(p,x*side,-.139,low,half*2,high-low,7 if x<10 else 3,2,"curtain","metal",True)
            if x<16:
                for j in (-1,0,1):
                    w=.29 if j==0 else .23
                    h=high-low+(.68 if j==0 else .11)
                    p.box(side*x+j*(half+.095),-.397,low+h/2,w,.811,h,"wheat")
            p.box(side*x,.012,(high+9.56)/2.,half*2,.363,9.56-high,"wheat")
        stops=(CORE,5.636,8.104,11.696,14.164,18.332,20.448,inside)
        for a,b in zip(stops[::2],stops[1::2]):
            p.box(side*(a+b)/2,.049,4.72,b-a,.39,9.63,"wheat")
        p.box(side*(EDGE+inside)/2,.063,(top+9.41)/2,inside-EDGE,.435,top-9.41,"wheat")
        p.box(side*(CORE+.105),-.394,9.54,.534,.983,19.35,"pale")
        p.box(side*(CORE+.105),-.585,5.45,.619,1.17,.216,"pearl")
        p.box(side*(CORE+.105),-.448,.673,.687,1.161,.634,"stone")
    # A thin moving reflection line at each change of floor, not a decal.
    low=SILL-2.17
    def curve(x):
        return -.195-.321*(1+cos(pi*x/CORE))
    for i in range(36):
        x=CORE*(i/18.-1);u=x+CORE/18
        for j,h in enumerate((low,low+2.52,TOP-2.46,TOP)):
            d.tube((x,curve(x)-.031,h),(u,curve(u)-.031,h),.067,"metal",6)
        p.panel([(x,curve(x),low),(u,curve(u),low),(u,curve(u),TOP),(x,curve(x),TOP)],"curtain")
        p.panel([(x,curve(x),TOP),(u,curve(u),TOP),(u,.07,TOP),(x,.07,TOP)],"pale")
        d.cyl(x,curve(x),low,.034,TOP-low,"rail",5)
        p.panel([(x,curve(x),low-.56),(u,curve(u),low-.56),(u,curve(u),low),(x,curve(x),low)],"pale")
        p.panel([(x,.07,low-.56),(u,.07,low-.56),(u,curve(u),low-.56),(x,curve(x),low-.56)],"pale")
    p.box(0,.022,(low+3.57)*.5,CORE*2,.431,low-3.57,"wheat")
    for level in range(3):
        w=CORE-.44-level*.873
        y=-.137-level*.114
        d.panel([(-w,y,TOP+3.42-level*.55),(0,y,TOP+.66+level*.21),(w,y,TOP+3.42-level*.55)],"sand" if level==0 else "pale")
        for side in (-1,1):
            d.tube((side*w,y,TOP+3.42-level*.55),(0,y,TOP+.66+level*.21),.068,"stone")
    light(p,0,-.29,2.949,CORE*2,.663,1,7)
    for side in (-1,1):
        light(p,side*(CORE+1.387)*.5,-.29,FLOOR,CORE-1.387,2.535,2,2)
        if north:light(p,side*.6935,-.29,FLOOR,1.387,2.535,1,1,"green_glass")
        else:
            # Fold back two door leaves along the lobby axis.
            with d.at(side*1.381,-.309,FLOOR,-side*pi/2):
                light(d,.63*side,0,0,1.26,2.525,1,1)
                d.cyl(1.07*side,.11,.812,.036,.843,"chrome",8)
                for z in (.812,1.655):d.tube((1.07*side,0,z),(1.07*side,.11,z),.029,"chrome")
    if not north:
        sign(d,"左涤江",-9.81,-.297,14.978,1.547,"sign_gold",spacing=2.09,serif=True,thick=.11)
        sign(d,"运动馆",9.81,-.297,14.978,1.547,"sign_gold",spacing=2.09,serif=True,thick=.11)


def entrance(c,p,d):
    for a,b in ((-INSIDE,RAMP-WIDTH/2),(RAMP+WIDTH/2,INSIDE)):
        stairs(p,(a+b)*.5,FIRST,0,b-a,N,GOING,FLOOR/N,"stair",base=-.159,curbs=False)
    # A short bridging board appears at the west end in 3_f. Do not
    # model it as level, or describe that incline as an accessible route.
    a,b=RAMP-WIDTH/2,RAMP+WIDTH/2
    p.add([(a,FIRST,0),(b,FIRST,0),(a,LAND,FLOOR),(b,LAND,FLOOR),
           (a,FIRST,-.152),(b,FIRST,-.152),(a,LAND,-.152),(b,LAND,-.152)],
          [(0,1,3,2),(4,0,2,6),(1,5,7,3),(3,7,6,2),(5,1,0,4),(6,7,5,4)],"plaza")
    p.block(-INSIDE,INSIDE,LAND,0,-.232,FLOOR,"plaza2")
    for j in range(21):
        d.box((j-10)*.944,LAND*.5,FLOOR,.017,-LAND,.005,"slate")
    for j in range(5):
        d.box(0,LAND+j*.856,FLOOR+.0005,INSIDE*2,.019,.006,"slate")
    for side in (-1,1):
        # The 459 mm cap should bear entirely on the upper level.
        x=PILLAR*side;y=-PORCH+PILLAR_OFFSET
        p.cyl(x,y,FLOOR,.425,LEVEL-FLOOR,"brushed",24)
        stop(c,x,y,.86,.86)
        p.cyl(x,y,FLOOR,.459,.167,"iron",24)
        p.cyl(x,y,LEVEL-.546,.452,.345,"metal",24)
        for j in range(1,5):d.cyl(x,y,FLOOR+1.046*j,.431,.026,"chrome_edge",24)
        # Frameless sidelight panels on the front door, a push plate
        # and a ribbed mat at the threshold. Keep the middle clear.
        p.box(side*(CORE+1.386)/2,-.218,.338,CORE-1.386,.284,.24,"socle")
        stop(c,side*(WALL+1.381)/2,0,WALL-1.381,.56)
        stop(c,side*1.381,-.942,.091,1.285)
        p.box(side*2.47,-1.1,FLOOR+.011,1.892,1.13,.029,"tread")
        for j in range(14):
            d.top(side*2.47,-1.62+j*.077,FLOOR+.028,1.88,.017,"chrome_edge")
    full=CANOPY*2
    p.box(0,-PORCH/2,LEVEL-.16,full,PORCH,.227,"rail")
    p.box(0,-PORCH/2,LEVEL-.292,full-.128,PORCH-.088,.094,"stone")
    p.box(0,-PORCH+.032,LEVEL-.062,full+.16,.136,.106,"metal")
    for j in range(10):d.box(0,-.096-j*.59,LEVEL-.373,full-.179,.058,.111,"duct")
    for x in (-3,-1,1,3):
        for y in (-1.52,-3.98):
            d.cyl(x,y,LEVEL-.471,.224,.129,"metal")
            d.cyl(x,y,LEVEL-.49,.18,.023,"beam")
    # Hipped metal apron with a flattened ridge and raked battens.
    low=[(-CANOPY,-PORCH,LEVEL),(CANOPY,-PORCH,LEVEL),
         (CANOPY,.035,LEVEL),(-CANOPY,.035,LEVEL)]
    high=[(-CANOPY+.617,-PORCH+.71,LEVEL+.71),(CANOPY-.617,-PORCH+.71,LEVEL+.71),
          (CANOPY-.617,.035,LEVEL+.957),(-CANOPY+.617,.035,LEVEL+.957)]
    p.panel(high,"silver")
    for j in (0,1,3):
        k=(j+1)%4
        p.panel((low[j],low[k],high[k],high[j]),"chrome_edge")
        d.tube(low[j],high[j],.043,"brushed")
        d.tube(low[j],low[k],.065,"metal")
        d.tube(high[j],high[k],.057,"brushed")
    for j in range(13):
        x=(j-6)*(CANOPY-.617)/6
        d.tube((x,-PORCH+.71,LEVEL+.725),(x,.028,LEVEL+.973),.03,"metal",5)
        d.tube((x,-PORCH+.71,LEVEL+.725),(x,-PORCH,LEVEL+.018),.028,"silver",4)
    for j in range(1,5):
        y=-PORCH+.71+(PORCH-.69)*j/5
        z=LEVEL+.717+.246*j/5.
        d.tube((-CANOPY+.617,y,z),(CANOPY-.617,y,z),.031,"metal",5)


def wings(c,p,d):
    w=OUTSIDE-INSIDE
    for side in (-1,1):
        x=side*(INSIDE+OUTSIDE)/2
        p.box(x,-DEPTH/2,.097,w,DEPTH,.634,"concrete")
        p.box(x,-DEPTH/2,HEIGHT-.261,w,DEPTH,.34,"wall")
        p.box(x,-DEPTH/2,HEIGHT-.063,w,DEPTH,.062,"duct")
        p.box(x,-DEPTH+.016,HEIGHT-.127,w+.04,.234,.441,"pale")
        p.box(x,-DEPTH,HEIGHT+.099,w+.089,.268,.054,"metal")
        p.box(x,-DEPTH+.015,.36,w,.276,.99,"wall")
        p.box(x,-DEPTH+.015,4.147,w,.276,1.296,"wall")
        p.box(x,-DEPTH+.015,.853,w,.311,.115,"stone")
        p.box(x,-DEPTH+.015,3.583,w,.311,.151,"stone")
        stop(c,x,-DEPTH,w,.292)
        stop(c,OUTSIDE*side,-DEPTH/2,.288,DEPTH)
        p.box(OUTSIDE*side,-DEPTH/2,HEIGHT/2,.244,DEPTH,HEIGHT,"wall")
        p.box(OUTSIDE*side,-DEPTH/2,HEIGHT+.07,.293,DEPTH,.128,"pale")
        p.box(side*(OUTSIDE+WALL)/2,0,HEIGHT*.5,OUTSIDE-WALL,.24,HEIGHT,"wall")
        stop(c,side*(OUTSIDE+WALL)/2,0,OUTSIDE-WALL,.276)
        # Open wing entrances in the flank of the terrace.
        for a,b in ((-DEPTH,-3.477),(-1.53,.081)):
            p.box(INSIDE*side,(a+b)/2,HEIGHT/2,.264,b-a,HEIGHT,"wall")
            stop(c,INSIDE*side,(a+b)/2,.28,b-a)
        p.box(INSIDE*side,-2.501,4.044,.266,2.01,2.064,"wall")
        p.box(INSIDE*side,-DEPTH/2,HEIGHT+.056,.286,DEPTH,.112,"metal")
        p.box((INSIDE-.18)*side,-2.5,3.167,.072,.828,.273,"teal")
        for j in (-3.47,-1.53):d.box((INSIDE-.062)*side,j,1.718,.27,.11,2.71,"duct")
        windows=[(INSIDE+.65,INSIDE+6.12,4)]
        windows.extend([(INSIDE+9.36+j*2.03,INSIDE+10.21+j*2.03,1) for j in range(4)])
        start=INSIDE
        for a,b,n in windows:
            p.box(side*(a+start)/2.,-DEPTH+.015,2.167,a-start,.276,2.638,"wall")
            light(p,side*(a+b)/2,-DEPTH-.04,.884,b-a,2.64,3,n,"curtain","metal",True)
            d.box(side*(a+b)/2,-DEPTH-.122,.866,b-a+.11,.284,.11,"clad")
            start=b
        p.box(side*(OUTSIDE+start)/2,-DEPTH+.015,2.167,OUTSIDE-start,.276,2.638,"wall")
        # Compact wall-mounted compressor with grille, mounting angles and pipe.
        u=side*(INSIDE+6.956)
        d.box(u,-DEPTH-.423,3.184,1.049,.508,.729,"porcelain")
        for j in range(9):d.box(u,-DEPTH-.682,2.895+j*.071,.881,.05,.022,"rail")
        for k in (-1,1):
            d.box(u+.381*k,-DEPTH-.402,2.78,.079,.608,.087,"iron")
            d.tube((u+k*.381,-DEPTH-.62,2.78),(u+k*.381,-DEPTH-.143,2.38),.034,"iron")
        d.tube((u+.473,-DEPTH-.373,3.18),(u+.781,-DEPTH-.168,3.024),.061,"pearl")
        # All wing fittings are assumptions except the activity itself.
        if side>0:
            d.box(26.881,-DEPTH-.626,1.087,1.731,.958,2.18,"red")
            d.box(26.881,-DEPTH-1.116,1.445,1.426,.063,1.077,"pane1")
            d.box(26.881,-DEPTH-1.136,.486,1.068,.11,.237,"ink")
            for j in range(4):
                d.box(26.88,-DEPTH-1.166,1.023+j*.267,1.361,.054,.034,"white")
                for k in range(7):d.box(26.29+.196*k,-DEPTH-1.183,1.142+j*.267,.105,.04,.181,
                                           ("lemon","blue","red","chalk")[(k+j)%4])
            stop(c,26.881,-DEPTH-.62,1.741,.962)


def perimeter(c,p,d):
    # Recessed east and west elevations. Their cadence is an estimate.
    for side in (-1,1):
        stop(c,side*(WALL-.317),BACK/2,.647,BACK,9.9)
        with p.at(side*(WALL-.317),BACK/2,0,side*pi/2),d.at(side*(WALL-.317),BACK/2,0,side*pi/2):
            p.box(0,0,1.914,BACK,.649,4.23,"wheat")
            p.box(0,0,8.509,BACK,.649,3.046,"wheat")
            p.box(0,-.349,3.92,BACK,.267,.272,"pale")
            p.box(0,-.349,7.06,BACK,.267,.221,"pale")
            p.box(0,-.23,9.92,BACK,1.05,.218,"stone")
            for j in range(16):
                step=BACK/16
                x=(j-7.5)*step
                p.box(x-step/2,0,5.53,.722,.647,3.081,"wheat")
                light(p,x,-.114,3.997,step-.712,3.03,2,3,"curtain","metal")
                d.box(x-step/2,.308,5.24,.52,.213,10.123,"pale")
                if j%2==0:d.box(x-step/2,-.38,4.85,.656,.25,9.806,"stone")
            p.box(BACK/2-.155,0,5.52,.352,.649,3.08,"wheat")
    stop(c,0,BACK,WALL*2,.764,10.)
    for side in (-1,1):
        with p.at(0,0 if side==1 else BACK,0,0 if side==1 else pi),d.at(0,0 if side==1 else BACK,0,0 if side==1 else pi):
            gable(p,d,side<0)


def build(c,s):
    from training import routes
    from sports_floor import install
    key=c.group("gym","左涤江运动馆 · 体育馆与健身房",
                ref="w89782162 · VR 3 / 3-03 / 3-11 · 2026-08/09",xy=(X,Y+BACK*.5))
    with ExitStack() as stack:
        def part(name,detail=0):
            p=c.part(key,name,detail)
            stack.enter_context(p.at(X,Y,Z))
            return p
        shell(part("vault"),part("ribs",1),part("trusses",1),c.gym_era)
        perimeter(c,part("walls"),part("mullions",1))
        entrance(c,part("forecourt"),part("canopy",1))
        wings(c,part("wings"),part("plant",1))
        install(c,part,stop)
    c.glazing(key)
    from fieldhouse import Approach,register
    routes(c,Approach(s),key)
    register(c)
    import gym_planter
    gym_planter.build(c,s)
    from training import square
    square(c,s)
