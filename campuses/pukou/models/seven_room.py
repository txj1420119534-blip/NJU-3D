"""Two representative public rooms under the skylights of former #7.

The posts under the overhang are observed. Inner bays, fittings, queue
lines and service areas are hypotheses. Keep those bays removable and
use the separate campus furniture library. No commercial identities.
"""
from math import pi,cos,sin
from details import sign
from materials import MAT
import shapely as sh
import seven_walk as walk
import dining_room as kit
from seven_shell import (b,w,room,cut,obstacle,STEP,LEVEL,CEILING,
                         UPPER,KEY,WALL,LIMIT,ES,REAR)

# Column grid stops either side of the lightwell. The intermediate
# piers at v=38 form the transfer line between the two frames.
X=tuple(b.EDGE+j*b.SPAN for j in range(1,6))
Y=tuple(b.EDGE+j*b.PITCH for j in range(1,6))
XN=(7.216,13.462,23.111,28.234,34.779)
YN=(38.241,45.599,53.139,59.967,66.575)
U,V,DX,DY,_,_=b.GLASS
WELL=sh.box(U-.5*DX,V-.5*DY,U+2.5*DX,V+4.5*DY)
FOYER=[w.chord(k)[0] for k in range(1,w.N)]+[w.chord(w.N-1)[1],(.076,LIMIT)]
ROOMS=(sh.Polygon([ES,*WALL,*FOYER]),sh.Polygon(UPPER))
SERVE=(40.897,55.415)
DECK=(STEP,LEVEL)
HEAD=(b.SOFFIT,CEILING)
TILE="white_tile"
TRIM="brushed"


def grid():
    for i,(cols,rows) in enumerate(((X,Y),(XN,YN))):
        for j,v in enumerate(rows):
            for k,u in enumerate(cols):
                yield i,j,k,u,v


def frame(c,upper):
    high,deck=HEAD[upper],DECK[upper]
    space=ROOMS[upper]
    columns=[]
    tag="upper" if upper else "lower"
    with room(c,tag+"_supports",tag+"_lintels",(tag+"_trim",1)) as (p,q,d):
        for i,j,k,u,v in grid():
            if not space.contains(sh.box(u-.522,v-.522,u+.522,v+.522)):continue
            side=.226
            columns.append(sh.box(u-.26,v-.26,u+.26,v+.26))
            if not upper and not i and j<3 and k<3:continue  # existing 4x4 portico
            low=REAR if not upper and v>45.015 else deck
            cut(p,u-side,u+side,v-side,v+side,low,high,TILE)
            obstacle(c,u-.251,u+.251,v-.251,v+.251,low,high-low)
            if v>SERVE[upper]:continue
            for lo,hi,r,mat in ((0.,.119,.245,"joint"),(1.141,1.198,.23,"seven_frame"),
                                 (1.198,1.217,.233,TRIM)):
                cut(d,u-r,u+r,v-r,v+r,low+lo,low+hi,mat)
            cut(p,u-.335,u+.335,v-.335,v+.335,high-.416,high,"seven_soffit")
        # Clip each beam to the actual facade and stop it at the well.
        inner=space.buffer(-.171,join_style=2)
        if upper:inner=inner.difference(WELL.buffer(.05))
        def beam(a,end,along):
            for seg in sh.get_parts(inner.intersection(sh.LineString([a,end]))):
                if seg.length<.44:continue
                x,y,l,h=seg.bounds
                dx,dy=(0.,.148) if along else (.161,0.)
                cut(q,x-dx,l+dx,y-dy,h+dy,high-(.279 if along else .351),high+.019,
                    "seven_soffit")
        for y in (*Y,*YN):
            first=20.99 if not upper and y<22. else -10.
            beam((first,y),(46.,y),True)
        for k,(u,x) in enumerate(zip(X,XN)):
            first=25.432 if not upper and k<3 else -.064
            beam((u,first),(u,YN[0]+.041),False)
            beam((x,YN[0]-.041),(x,70.),False)
    return sh.union_all(columns)


def counter(c,upper):
    z,ceiling=DECK[upper],HEAD[upper]
    scale=.884 if not upper else .974
    v=SERVE[upper]
    count=10 if not upper else 9
    # Keep the backs of the upper hatches inside the sloping wall.
    a=4.741 if not upper else 8.322
    pitch=kit.MODULE*scale
    d=a+count*pitch
    tag="upper" if upper else "lower"
    # The return behind the counter is private. Keep the floor transition
    # to the raised service wing beyond the public windows.
    meshes=[]
    for j in range(3):
        p=c.part(KEY,tag+"_hatch"+str(j))
        kit.service(p,j)
        meshes.append(p)
    for j in range(count):
        u=a+(j+.5)*pitch
        c.instance(meshes[(j+upper)%3],*b.world(u,v),z,b.YAW+pi*.5,scale)
    obstacle(c,a,d,v-.57*scale,v+2.921*scale,z,ceiling-z)
    with room(c,tag+"_service",tag+"_valance",(tag+"_wash",1)) as (p,f,q):
        cut(p,a,d,v-.137,v+.24,z+3.505*scale,ceiling,"ivory")
        cut(f,a,d,v-.159,v+.216,z+3.48*scale,z+3.591*scale,"seven_vinyl")
        cut(p,a,d,v+2.787*scale,v+2.908*scale,z+3.422*scale,ceiling,"wall")
        for u in (a,d):
            cut(p,u-.071,u+.071,v-.151,v+2.825*scale,z,ceiling,"alabaster")
        # Solid returns include a closed pair of staff doors.
        for l,h in zip((-6.577 if not upper else 2.831,d),(a,42.42 if not upper else 41.164)):
            cut(p,l,h,v-.097,v+.143,z,ceiling,"wall")
            cut(p,l,h,v-.119,v+.115,z,z+.189,"joint")
            cut(p,l,h,v-.129,v+.138,z+.998,z+1.104,"seven_vinyl")
            obstacle(c,l,h,v-.117,v+.143,z,ceiling-z)
        center=d+3.182
        for n in (-1,1):
            x=-center+n*.443
            q.box(x,v-.169,z+1.115,.875,.169,2.228,"dining_ceramic")
            q.wall(x,v-.257,z+1.545,.335,.482,"frost")
            q.box(x-n*.352,v-.291,z+1.021,.071,.09,.442,TRIM)
        q.box(-center,v-.179,z+2.251,1.838,.198,.082,"steel_sheet")


def table_centers(upper,columns):
    routes=[sh.LineString([b.uv(*q) for q in line]) for key,_,__,line in walk.walks()
            if (key in walk.UPPER)==bool(upper)]
    # Leave a set of open cross aisles independent of the recorded tour.
    space=ROOMS[upper].buffer(-.794)
    space=space.difference(columns.buffer(.491))
    space=space.difference(sh.union_all(routes).buffer(.542))
    space=space.difference(sh.box(27.137,7.613,33.141,13.151))
    space=space.difference(sh.box(9.38,4.881,18.893,11.329))
    space=space.difference(sh.box(-10.,SERVE[upper]-4.88,47.,70.))
    if upper:space=space.difference(sh.box(14.95,38.76,21.174,52.67))
    sh.prepare(space)
    rows=[(i+1)*b.PITCH+b.EDGE+offset for i in range(-1,4)
          for offset in (1.784,4.682)]
    if upper:rows.extend([36.514,40.601,43.228,47.391,50.109])
    for j,v in enumerate(rows):
        cols=X if j<10 else XN
        positions=[a+offset for a in (b.EDGE,*cols) for offset in (1.851,4.542)]
        if not upper:positions[2:8]=[8.69,12.775,15.677,19.314,22.647,26.067]
        for i,u in enumerate(positions):
            if not space.contains(sh.box(u-.806,v-.959,u+.806,v+.959)):continue
            style=(i*13+j*5+upper)%13
            yield float(u),float(v),(1 if style==0 else 2 if style in (5,12) else 0)


def seat(c,upper,columns):
    z=DECK[upper]
    tag="upper" if upper else "lower"
    series={}
    for u,v,kind in table_centers(upper,columns):
        if kind not in series:
            p=c.part(KEY,tag+"_table"+str(kind))
            kit.dining_set(p,kind)
            if upper:
                p.materials[:]=[MAT["canopy_weathered"] if m==MAT["tray_green"] else m
                                for m in p.materials]
            series[kind]=p
        c.instance(series[kind],*b.world(u,v),z,b.YAW)
        obstacle(c,u-.789,u+.789,v-.947,v+.947,z,.932)


def light(c,upper):
    # Modelled ceiling fittings. Keep two shallow diffusers separate
    # from the box, ending before the beams, service windows and well.
    z=HEAD[upper]
    mesh=c.part(KEY,("upper" if upper else "lower")+"_lights",1)
    mesh.box(0.,0.,-.058,1.412,.312,.116,"steel_sheet")
    for d in (-.066,.066):
        mesh.box(0.,d,-.126,1.334,.114,.035,"tube_light")
    enclose=ROOMS[upper].buffer(-.461)
    if upper:enclose=enclose.difference(WELL.buffer(.557))
    for j in range(8):
        v=Y[0]+(j-.5)*b.PITCH
        if v>SERVE[upper]-1.:continue
        if v>36.:v=(39.814,47.783,50.651)[j-5]
        for i in range(11):
            u=X[0]+(i-1.5)*b.SPAN*.5
            if enclose.contains(sh.box(u-.712,v-.177,u+.712,v+.177)):
                c.instance(mesh,*b.world(u,v),z,b.YAW)


def build(c):
    for upper in (0,1):
        columns=frame(c,upper)
        counter(c,upper)
        seat(c,upper,columns)
        light(c,upper)
        finish(c,upper)
    courtyard(c)


def sink(p):
    p.box(0.,.0,.108,2.72,.586,.216,"seven_reveal")
    p.box(0.,.0,.421,2.774,.612,.535,"cool_tile")
    p.box(0.,.0,.737,2.798,.662,.124,"brushed")
    p.box(0.,.0,.794,2.632,.521,.055,"chrome_edge")
    p.box(0.,.251,.846,2.747,.103,.233,"brushed")
    for k in (-1,1):
        p.box(k*.697,.271,1.465,1.294,.08,.924,"seven_frame")
        p.wall(k*.697,.223,1.465,1.242,.861,"reflect")
        for j in (.322,.958):
            x=k*j
            p.cyl(x,.182,.819,.042,.297,"chrome",8)
            p.tube((x,.182,1.103),(x,-.084,1.103),.021,"brushed",8)
            p.cyl(x,-.082,1.047,.029,.073,"chrome",8)
            p.cyl(x,.0,.822,.064,.004,"ink",9)
    p.box(.0,.0,1.981,2.748,.402,.126,"seven_frame")
    p.box(.0,.034,1.912,2.613,.124,.037,"tube_light")


def finish(c,upper):
    z=DECK[upper]
    v=SERVE[upper]
    tag="upper" if upper else "lower"
    with room(c,tag+"_sinks",(tag+"_floor_border",1),(tag+"_signals",1)) as (p,q,t):
        # Discrete strips on the perimeter of the two queue areas.
        for u in (4.26,33.276):
            cut(q,u,u+.083,v-6.49,v-.233,z+.0002,z+.0018,"seven_edge")
        for y in (v-6.497,v-6.296,v-1.674):
            q.top(-18.805,y,z+.002,29.088,.082,"seven_edge")
        # The sinks are on the closed returns at the end of the pass.
        x=4.923 if upper else 1.397
        with p.at(-x,v-.427,z):sink(p)
        obstacle(c,x-1.406,x+1.406,v-.772,v-.091,z,2.054)
        with t.at(-x,v-.184,z+2.317):
            t.box(0.,0.,0.,1.072,.137,.32,"seven_vinyl")
            sign(t,"洗手处",0.,-.072,0.,.181,"chalk",spacing=1.367,thick=.011)
        for x in (11.662,26.631):
            depth=HEAD[upper]-z-2.746
            f=v-3.235
            with t.at(-x,f,z+2.736):
                t.box(0.,0.,0.,1.465,.116,.324,"teal")
                t.box(0.,0.,.173,1.514,.149,.047,"brushed")
                for d in (-.561,.561):
                    t.cyl(d,0.,.179,.014,depth-.163,"chrome_edge",7)
                sign(t,"取餐区",0.,-.063,.0,.171,"chalk",spacing=1.411,thick=.009)


def evergreen(p):
    p.frustum(0.,0.,0.,.186,.274,.482,"porcelain",12)
    p.cyl(0.,0.,.437,.288,.084,"ivory",12)
    p.cyl(0.,0.,.517,.253,.008,"soil",12)
    for j in range(31):
        a=j*2.39996
        c,s=cos(a),sin(a)
        r=.161+.227*(j%5)/4.
        z=.723+.391*(1.-r)+.239*(j%3)/2.
        start=(.037*c,.037*s,.521)
        stem=(.176*c,.176*s,z-.087)
        p.tube(start,stem,.012,"culm",5,end=.005)
        left=(r*.712*c-s*.057,r*.712*s+c*.057,z+.063)
        right=(r*.712*c+s*.057,r*.712*s-c*.057,z+.064)
        tip=(r*c,r*s,z+.047-r*.281)
        mid=(r*.69*c,r*.69*s,z+.105)
        p.panel([stem,right,mid],"pine")
        p.panel([mid,left,stem],"hedge2")
        p.panel([mid,right,tip],"hedge")
        p.panel([mid,tip,left],"hedge2")


def courtyard(c):
    p=c.part(KEY,"indoor_plants",1)
    evergreen(p)
    for x,y,z in [(13.941,39.21,LEVEL),(22.439,39.224,LEVEL),
                  (13.961,51.962,LEVEL),(22.536,52.074,LEVEL),
                  (18.094,6.471,STEP),(7.948,10.856,STEP)]:
        c.instance(p,*b.world(x,y),z,b.YAW+x*.813)
        obstacle(c,x-.296,x+.296,y-.296,y+.296,z,1.179)
