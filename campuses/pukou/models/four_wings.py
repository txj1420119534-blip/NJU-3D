"""Staggered gables along the west side of the centennial lawn.

The seven window bays stop short of both stair ends. Keep building
modules independent so a single numbered dorm can travel as one GLB.
"""
from math import pi
from random import Random

from shapely.geometry import Polygon
from details import sign,stairs
import orchard as o

H=o.LENGTH*.5
E,W=o.ENDS
L,R=-H+W,H-E
CENTRE=(R+L)*.5
BAY=(R-L)/7
D=o.HALF
T=o.PLINTH
YAW=o.ANGLE
FACE="pale"


def pane(p,x,y,z,w,h,count=4,tint=0,frame="metal"):
    """Inset, four-sided opening. Front faces -Y, glass at y."""
    a=w/count
    for i in range(count):
        u=x-w/2+(i+.5)*a
        col=("pane1","pane2","pane3","pane2","pane0","frost","pane3","pane2")[(tint+i)%8]
        p.wall(u,y,z,a,h,col)
        if i+1<count:
            p.box(u+a*.5,y-.029,z,.055,.085,h-.02,frame)
    for side in (-1,1):
        p.box(x+side*(w-.059)*.5,y-.035,z,.069,.101,h,frame)
        p.box(x,y-.033,z+side*(h-.051)*.5,w,.094,.054,frame)
    p.box(x,y-.067,z-.5*h-.026,w+.095,.267,.061,"cap_cold")


def condenser(p):
    # One shared machine per asset, not one mesh per fan.
    p.box(0,-.197,0,.854,.351,.598,"metal")
    p.tube((-.084,-.379,0),(-.084,-.385,0),.237,"chrome_edge",18)
    p.tube((-.084,-.389,0),(-.084,-.406,0),.057,"metal",10)
    for j in range(-3,4):
        half=max(.217**2-(j*.056)**2,.001)**.5
        p.wall(-.084,-.394,j*.056,half*2,.014,"metal")
    p.wall(.271,-.381,.125,.136,.041,"gunmetal")
    for side in (-1,1):
        p.box(.293*side,-.192,-.326,.046,.421,.055,"rail")
        p.tube((.293*side,-.352,-.336),(.293*side,-.006,-.534),.019,"rail",5)


def bay_geometry(p,variant):
    """Six storeys of identical reveals with varied reflections."""
    p.box(0,.059,T*.5-.399,BAY,.115,T-.798,FACE)
    for floor in range(6):
        base=floor*o.PITCH
        h=1.649
        z=base+o.SILL+h/2
        pane(p,0,-.009,z,3.653,h,4,(floor+variant*2)%7)
        for side in (-1,1):
            pane(p,2.547*side,-.008,z,.807,h,1,(floor-variant+3)%7)
        # Slightly proud white porcelain returns between the three lights.
        for u,w in [(0,3.795),(-2.55,.93),(2.55,.93)]:
            for a,b in [(base+.023,z-h*.5-.05),(z+h*.5+.014,base+o.PITCH-.021)]:
                p.block(u-w*.5,u+w*.5,-.112,.002,a,b,FACE)
        for side in (-1,1):
            p.box(side*2.004,-.064,base+o.PITCH/2,.309,.139,o.PITCH-.031,"ivory_tile")
            p.box(side*(BAY/2-.216),-.068,base+o.PITCH/2,.433,.143,o.PITCH-.031,FACE)
        p.wall(0,-.016,base+.003,BAY,.039,"dryjoint")


def slates(p):
    """Short ribbed runs over the narrow windows, taller wall over the wide ones."""
    for side in (-1,1):
        w=(BAY-3.896)*.5
        x=side*(BAY-w)*.5
        p.box(x,-.027,T-.72,w-.035,.214,.966,"dryjoint")
        for k in range(9):
            a,b=k/9,(k+1)/9
            def edge(f):return -.071-.538*f,T-.041-1.197*f
            y,z=edge(a)
            y2,z2=edge(b)
            p.panel([(x-w/2,y2,z2),(x+w/2,y2,z2),(x+w/2,y,z),(x-w/2,y,z)],"awning_wine")
            p.box(x,y2-.016,z2,w,.061,.041,"awning_lip")
        for end in (-1,1):
            u=x+end*(w-.009)*.5
            cap=[(u,-.071,T-.041),(u,-.609,T-1.238),(u,-.072,T-1.238)]
            p.panel(cap if end<0 else cap[::-1],"awning_lip")
        p.box(x,-.303,T-1.27,w,.619,.073,"cool")
    p.box(0,-.392,T-.654,3.896,.576,1.203,FACE)
    p.box(0,-.381,T-.076,3.96,.676,.114,"cap_cold")
    p.box(0,-.332,T-1.295,3.916,.693,.074,"dryjoint")


def flanks(c,key,i):
    ac=c.part(key,"condenser",1)
    condenser(ac)
    can=c.part(key,"tiled_head")
    slates(can)
    facades={}
    rain=c.part(key,"downspouts",1)
    rng=Random(113*i)
    z=o.AT[i]
    for side in (-1,1):
        angle=YAW+(pi if side>0 else 0)
        for j in range(7):
            u=CENTRE+(j-3)*BAY
            x,y=o.world(i,u,side*D)
            idx=rng.randrange(4)
            if idx not in facades:
                facades[idx]=c.part(key,f"room{idx}")
                bay_geometry(facades[idx],idx)
            for obj in (can,facades[idx]):
                c.instance(obj,x,y,z,angle)
            for f in range(6):
                for bias in (-1,1):
                    if f==0 and (j+i+bias)%3==0:continue
                    x2,y2=o.world(i,u+bias*1.276,side*(D+.135))
                    c.instance(ac,x2,y2,z+o.PITCH*f+.325,angle)
        for j in (0,2,5,7):
            u=L+.122 if j==0 else R-.122 if j==7 else L+j*BAY
            x,y=o.world(i,u,side*D)
            with rain.at(x,y,z,angle):
                rain.cyl(0,-.215,0,.069,T-1.187,"chrome",7)
                for k in range(6):
                    rain.cyl(0,-.215,.48+k*o.PITCH,.083,.056,"rail",7)
                rain.tube((0,-.215,T-1.32),(0,-.575,T-1.268),.071,"chrome",7)


def medallion(p,off,x,y,z,yaw):
    # Smooth dark disc. No numeral is visible on the roundel in June 2018.
    with p.at(x,y,z,yaw):
        p.tube((0,.008,0),(0,-.061,0),.687,"bronze",40)
        p.tube((0,-.057,0),(0,-.084,0),.666,"dorm_sign",40)
        p.box(0,-.142,1.228,.112,.127,2.563,"teal")
        p.box(0,-.091,2.411,.843,.081,.085,"dorm_sign")
        for side in (-1,1):
            p.tube((0,-.139,.861),(side*.412,-.128,1.423),.047,"teal",6)
            p.box(side*.409,-.055,2.412,.078,.122,.091,"teal")
            u=side*(off*.25+.204)
            span=off*.5-.408
            p.box(u,-.036,1.934,span,.127,1.454,FACE)
            for h in (1.263,1.419):
                p.wall(u,-.106,h,span-.021,.022,"dryjoint")
            p.wall(side*.875,-.02,.083,.337,1.627,FACE)
            p.wall(side*.694,-.028,.046,.026,1.626,"stone")
        for h in (-.724,.773,.99):
            p.wall(0,-.012,h,1.411,.023,"dryjoint")


def guard(p,u,v,w):
    # Vertical bars at street level, kept away from the glass.
    for j in range(1,10):
        p.box(u+w*(j/10-.5),-.154,v,.018,.022,1.663,"dorm_sign")
    for h in (-.743,.071,.747):
        p.box(u,-.151,v+h,w,.032,.024,"dorm_sign")


def ends(c,key,i):
    outer=c.part(key,"stairs")
    detail=c.part(key,"end_grid",1)
    plaque=c.part(key,"roundel")
    cx,cy,roof=o.BLOCKS[i]
    z=o.AT[i]
    long=1 if i==15 else -1
    east,west=o.RETURNS[i]
    with outer.at(cx,cy,z,YAW),detail.at(cx,cy,z,YAW),plaque.at(cx,cy,z,YAW):
        for side,off,b in ((1,E,east),(-1,W,west)):
            for wing in (1,-1):
                extra=off if wing==long else 0.
                dist=(H-off+extra)*side
                mid=(D*wing+b)*.5
                width=abs(wing*D-b)
                yaw=side*pi/2
                with outer.at(dist,mid,0,yaw),detail.at(dist,mid,0,yaw):
                    for j in range(6):
                        h=o.PITCH*j
                        # Tile joints track the sill, head and floor level.
                        for f in (.241,.894,2.52):
                            detail.wall(0,-.009,h+f,width,.039,"dryjoint")
                        if wing!=long:
                            if not j and side>0 and i!=12:
                                for where in (-1.461,1.461):
                                    pane(outer,where,-.036,1.719,1.287,1.694,2,1,"chrome")
                                    guard(detail,where,1.719,1.287)
                            continue
                        a=side*wing
                        top=j==5
                        u=.061*a if top else -1.472*a
                        w=4.532 if top else 1.585
                        pane(outer,u,-.033,h+1.694,w,1.637,6 if top else 2,
                             0 if top else j%3,"chrome")
                        if not j:guard(detail,u,h+1.694,w)
                    if wing==long:
                        if side==1:
                            # Visible on 15. The other plaques follow its location.
                            loc=.612*wing
                            outer.box(loc,-.063,3.713,.868,.092,.472,"dorm_sign")
                            sign(outer,str(i),loc,-.117,3.705,.379,"ivory",spacing=.644,thick=.016)
                        for u in (-2.395,.716,2.395):
                            detail.wall(u,-.012,T*.5,.029,T-.167,"dryjoint")
            for row,bound in ((long,long*D),(-long,b)):
                u=side*(H-.5*off)
                yaw=pi if row>0 else 0
                medallion(plaque,off,u,bound,T-2.719,yaw)
                with outer.at(u,bound,0,yaw),detail.at(u,bound,0,yaw):
                    for j in range(5):
                        height=o.PITCH*j
                        # At the stairs a tall two-light window sits over
                        # two narrow three-light returns and a solid panel.
                        pane(outer,0,-.037,height+1.612,1.383,1.707,2,j%2,"chrome")
                        for edge in (-1,1):
                            a=edge*.545
                            detail.box(a,-.043,height+.247,.291,.018,.883,"pane1")
                            for h in (.272,.531):
                                detail.box(a,-.059,height+h,.296,.025,.021,"metal")
                        for dz in (.012,.761,2.466):
                            detail.wall(0,-.014,height+dz,off,.027,"dryjoint")


def shell(c,key,i):
    x,y,roof=o.BLOCKS[i]
    z=o.AT[i]
    block=c.part(key,"wings")
    contour=Polygon(o.outline(i))
    # Recess the core behind the long sash modules, retaining the gables.
    from shapely.geometry import box
    notch=contour
    for g in (1,-1):
        cy=g*D
        notch=notch.difference(box(L+.001,cy-.111,R-.001,cy+.111))
    with block.at(x,y,z,YAW):
        block.prism(contour.buffer(.01,join_style="mitre"),-2.089,.049,FACE)
        block.prism(notch,.048,T-.782,FACE)
        block.prism(contour.buffer(-.042,join_style="mitre"),T-.785,T-.687,"bitumen")
        rim=contour.difference(contour.buffer(-.206,join_style="mitre"))
        cap=contour.buffer(.033,join_style="mitre").difference(
            contour.buffer(-.234,join_style="mitre"))
        for side,off,b in ((1,E,o.RETURNS[i][0]),(-1,W,o.RETURNS[i][1])):
            u=side*(H-.5*off)
            for v in (b,D if i==15 else -D):
                cut=box(u-.407,v-.271,u+.407,v+.271)
                rim=rim.difference(cut)
                cap=cap.difference(cut)
        from shapely import get_parts
        for ring in get_parts(rim):block.prism(ring,T-.704,T-.086,FACE)
        for lid in get_parts(cap):block.prism(lid,T-.097,T,"cap_cold")
    def barrier(u,v,w,h):
        c.obstacle(key,*o.world(i,u,v),w,h,z-.87,T+.88,YAW)
    barrier(CENTRE,0,R-L,D*2)
    for side,w,offset in ((1,E,o.RETURNS[i][0]),(-1,W,o.RETURNS[i][1])):
        end=D*(1 if i==15 else -1)
        barrier(side*(H-w*.5),(offset+end)*.5,w,abs(end-offset))


def roofwork(c,key,i):
    p=c.part(key,"tanks")
    d=c.part(key,"supply",1)
    x,y,z=o.BLOCKS[i]
    with p.at(x,y,z,YAW),d.at(x,y,z,YAW):
        for side in (-1,1):
            u=side*8.705-.415
            for a in (-1,1):p.box(u+a*1.396,.004,-.416,.42,2.219,.562,"cool")
            p.box(u,.004,-.02,3.992,2.319,.298,"gunmetal")
            mat="tray_green" if i==15 or (i==12 and side>0) else "chrome"
            p.box(u,0,1.03,3.873,2.236,1.831,mat)
            p.box(u,0,1.991,3.989,2.342,.125,"cool")
            p.cyl(u-1.107,.276,2.053,.302,.086,"smoke",12)
            p.box(u+.547,-.27,2.072,1.572,1.073,.074,"dryjoint")
            for j in range(1,6):
                for g in (-1,1):
                    d.box(u-1.947+j*.649,g*1.124,1.032,.021,.036,1.877,"rail")
            for a in (-1,1):
                for g in (-1,1):d.box(u,g*1.13,1.035+a*.629,3.849,.04,.033,"chrome_edge")
        for y0,a,b in ((1.625,-21.799,22.502),(-1.874,-21.645,21.41),(-.82,-6.776,6.007)):
            p.tube((a,y0,-.268),(b,y0,-.268),.115,"metal",8)
            for j in range(12):
                u=a+(b-a)*(j+.5)/12
                d.box(u,y0,-.488,.237,.431,.397,"seam")
        for u in (-22.18,-8.7,6.91,21.415):
            d.tube((u,-6.834,-.393),(u,6.82,-.393),.061,"chrome",7)
        for u in (-22.,-12.,1.,16.,21.73):
            for v in (-5.313,5.276):
                d.cyl(u,v,-.687,.101,.356,"iron",7)
                d.cyl(u,v,-.356,.171,.081,"metal",8)


def wing(c,s,i):
    x,y,roof=o.BLOCKS[i]
    osm=(89782166,89782178,89782150,89782187)[i-12]
    key=c.group("home"+str(i),"学生公寓 · "+str(i)+" 幢",
                ref=f"w{osm} · NJU VR 2-04/2/2-17/2-20",xy=(x,y))
    shell(c,key,i)
    flanks(c,key,i)
    ends(c,key,i)
    roofwork(c,key,i)
    s.free(x,y,o.LENGTH+3,2*D+2,YAW)


def lobby(c,s,i):
    """Low connecting room on the east side, entered from the shared lane."""
    cy,z,high=o.ANNEX[i]
    tall=high-z
    deep=13.421
    x=o.FRONT
    key=c.group("lobby"+str(i),f"{i}、{i+1} 幢之间 · 东门厅",kind="bld",
                ref="NJU campus view 2018 · 2024 guide · VR 2_l / 2-17_d,l",xy=(x-deep*.5,cy))
    p=c.part(key,"hall")
    d=c.part(key,"interior",1)
    trim=c.part(key,"sill")
    w=5.849
    with p.at(x,cy,z,pi/2),d.at(x,cy,z,pi/2),trim.at(x,cy,z,pi/2):
        p.block(-w,w,.003,deep,-1.374,-.04,FACE)
        p.block(-w+.021,w-.021,0,deep,-.04,0,"marble_warm")
        p.block(-w,w,0,deep,tall-1.081,tall-.79,FACE)
        p.block(-w+.025,w-.025,.024,deep-.024,tall-.79,tall-.651,"bitumen")
        for side in (-1,1):
            p.box(side*(w-.107),deep*.5,tall-.334,.213,deep,.651,"stone")
            p.box(side*(w-.106),deep*.5,tall-.041,.247,deep+.028,.082,"cap_warm")
            p.box(side*(w-.141),deep*.5,(tall-1.08)*.5,.282,deep,tall-1.08,FACE)
            p.box(side*(w-.204),deep*.5,.101,.236,deep-.041,.186,"blue_stone")
            # Lean opaque jambs and the two smaller sidelights are distinct
            # from a second pair of wide display windows.
            a=o.DOOR*.5
            p.box(side*(w+a)*.5,.168,1.135,w-a,.36,4.746,FACE)
            for h in (.162,.664,2.084,2.596,3.043):
                d.wall(side*(w+a)*.5,-.017,h,w-a,.025,"dryjoint")
            for u in (1.556,2.336):
                p.box(side*u,.082,1.296,.066,.129,2.589,"chrome")
            p.box(side*1.947,.125,1.036,.721,.033,2.027,"pane1")
            p.box(side*1.946,.1,.047,.754,.096,.092,"chrome")
            # Inward leaf, seen edge-on. Preserve both lanes past the mullion.
            p.box(side*1.485,.781,1.028,.052,1.395,2.012,"chrome")
            for a in (-1,1):
                with d.at(side*1.485,.78,1.025,a*pi/2):
                    d.wall(0,-.029,.027,1.284,1.829,"glass")
                    d.box(-a*.533,-.063,.026,.03,.048,.496,"brushed")
            if i==14:
                # Two small freestanding notices. The lettering is illegible.
                u=1.955*side
                for k in (-1,1):
                    for j in (-1,1):
                        d.tube((u+j*.249,-.102+.142*k,.008),
                               (u+j*.249,-.09,1.135),.019,"chrome",6)
                d.box(u,-.09,1.134,.551,.061,.046,"chrome")
                d.panel([(u-.242,-.212,.23),(u+.242,-.212,.23),(u+.242,-.108,1.11),
                         (u-.242,-.108,1.11)],"red" if side<0 else "blue")
                for h in (.35,.449,.79,.884):
                    d.box(u,-.252+.115*h,h,.379,.021,.025,"wheat" if side<0 else "ivory")
            d.box(side*4.94,5.86,.295,.47,3.96,.094,"oak")
            for yy in (4.24,5.86,7.454):
                d.box(side*4.94,yy,.143,.353,.124,.291,"chrome_edge")
            for k in range(3):
                d.box(side*1.915,1.613+2.353*k,3.296,1.346,.306,.052,"brushed")
                d.box(side*1.915,1.613+2.353*k,3.261,1.239,.277,.037,"tube_light")
            for yy in (2.23,4.69,7.44,10.13,11.9):
                with d.at(side*w,yy,1.733,side*pi/2):
                    pane(d,0,-.025,0,1.453,1.561,3,2,"chrome")
        p.box(0,.081,1.036,.082,.134,2.071,"chrome")
        p.box(0,.084,2.069,o.DOOR,.144,.069,"chrome")
        p.box(0,.127,2.318,o.DOOR,.022,.451,"pane2")
        p.box(0,.081,2.564,o.DOOR,.131,.049,"chrome")
        p.box(0,.074,2.326,.061,.119,.488,"chrome")
        p.box(0,.159,3.052,o.DOOR,.344,.933,FACE)
        d.wall(0,-.021,3.045,o.DOOR,.022,"dryjoint")
        p.box(0,.187,tall-.615,11.688,.329,.955,FACE)
        p.box(0,-.021,tall-.756,11.724,.131,.107,"cap_cold")
        for yy in (.069,deep-.063):
            p.box(0,yy,tall-.309,11.491,.145,.604,"awning_wine")
            for j in range(5):
                d.box(0,yy-.073,tall-.105-j*.118,11.53,.05,.026,"awning_lip")
            for j in range(-44,45):
                d.box(j*.128,yy-.085,tall-.327,.018,.048,.565,"claret_band")
            p.box(0,yy,tall-.023,11.496,.206,.047,"awning_lip")
        for yy in (8.184,deep-.147):
            p.box(0,yy,1.676,11.33,.223,3.373,"pale")
            for side in (-1,1):
                a=side*2.826
                p.box(a,yy-.137,1.176,1.896,.147,2.353,"gunmetal")
                with d.at(a,yy-.207,0):
                    for leaf in (-1,1):
                        d.box(.447*leaf,-.028,1.144,.867,.058,2.272,"door_ochre")
                        d.wall(leaf*.446,-.062,1.478,.619,.598,"pane1")
                        d.box(.117*leaf,-.106,1.123,.047,.079,.359,"brushed")
        # Optional residential fittings, not a reconstruction of room use.
        # A recessed bank of boxes, a shelf and clock kept behind the route.
        d.box(0,7.957,1.257,2.472,.221,1.184,"chrome_edge")
        d.box(0,7.841,.661,2.526,.376,.069,"oak")
        for j in range(5):
            for k in range(8):
                xx=(k-3.5)*.302
                zz=.823+j*.221
                d.box(xx,7.829,zz,.287,.052,.207,
                      "metal" if (k*5+j*7)%3==1 else "dove")
                d.wall(xx,7.801,zz+.043,.196,.028,"dorm_sign")
                d.wall(xx+.061,7.799,zz-.039,.066,.027,"ivory")
                d.tube((xx-.103,7.797,zz-.04),(xx-.103,7.781,zz-.04),.018,"brass",6)
        d.tube((0,8.063,2.413),(0,7.933,2.413),.276,"dorm_sign",32)
        d.tube((0,7.939,2.413),(0,7.928,2.413),.249,"ivory",32)
        for hand in ((-.118,2.492),(.179,2.482)):
            d.tube((0,7.912,2.413),(hand[0],7.912,hand[1]),.013,"ink",6)
        for a in range(-6,7):
            d.top(a*.824,4.08,.0008,.008,8.141,"dryjoint")
        for b in range(10):
            d.top(0,.436+.824*b,.0012,11.217,.008,"dryjoint")
        for side in (-1,1):
            d.box(4.632*side,8.042,1.643,1.17,.076,1.577,"sandstone")
            d.wall(4.632*side,7.997,1.644,.969,1.324,"buff_glass")
            d.wall(4.632*side,7.994,2.191,.886,.132,"awning_wine")
            for k in range(2):
                for j in range(2):
                    d.wall(4.632*side+(j-.5)*.428,7.991,1.302+k*.533,.375,.476,"porcelain")
        # Five broad treads below a short step the width of the frame.
        run,rise,width=o.FLIGHTS[i]
        stairs(trim,0,-run*o.STEPS,-o.STEPS*rise,width,o.STEPS-1,run,rise,
               base=-1.139,curbs=False)
        stairs(trim,0,-run,-rise,o.DOOR,1,run,rise,base=-1.114,curbs=False)
        for j in range(o.STEPS):
            for u in (-1.621,-.54,.54,1.621):
                trim.top(u,-run*(j+.5),-j*rise+.0008,.006,run-.018,"dryjoint")
        # The small ground-level connectors follow the two campus map bars.
        for side,which in ((-1,i),(1,i+1)):
            target=o.BLOCKS[which][1]-side*D
            length=abs(target-cy)-w+.251
            channel=8.705
            for end in (-1,1):
                p.box(side*(w+length*.5),channel+end*1.712,1.251,length,.312,4.181,FACE)
                if end==-1:
                    pane(d,side*(w+length*.5),channel-1.89,1.478,length*.63,1.456,3,3)
            p.box(side*(w+length*.5),channel,3.378,length+.027,3.766,.23,"chrome")
            p.box(side*(w+length*.5),channel,3.529,length+.013,3.774,.072,"bitumen")
            c.obstacle(key,x-channel,cy+side*(w+(length-.396)*.5),3.766,length-.396,z-.777,4.316)
    # Admit both doors and block the centre post and door leaves.
    c.obstacle(key,x-.072,cy,.164,.082,z,2.095)
    for side in (-1,1):
        c.obstacle(key,x-4.026,cy+side*3.634,8.043,4.436,z-.854,tall+.83)
    c.obstacle(key,x-10.738,cy,5.361,11.693,z-.763,tall+.89)
    s.free(x-deep*.5,cy,deep+6.3,24.54)
    s.strip(s.paths,(x+.191,cy),(o.AXIS-.435,cy),5.954,"concrete",.086,.495)


def service(c,s):
    key="lobby13"
    p=c.part(key,"rear")
    z=o.AT[13]-.128
    # Detached white roof seen between 13 and 14 towards the western end.
    with p.at(-464.708,-280.27,z):
        p.box(0,0,1.476,8.19,6.828,4.467,"pale")
        p.box(0,0,3.735,8.388,7.071,.134,"chrome")
        for k in range(-7,8):
            p.box(.533*k,0,3.837,.042,7.085,.071,"dove")
        for side in (-1,1):
            with p.at(side*4.097,0,0,side*pi/2):
                for u in (-1.344,1.344):pane(p,u,-.043,1.962,1.576,1.492,2,3)
            with p.at(0,side*3.419,0,pi if side>0 else 0):
                for u in (-2.695,2.695):pane(p,u,-.019,1.697,1.359,1.735,2,3)
                p.box(0,-.052,1.065,1.563,.133,2.412,"rail")
    c.obstacle(key,-464.708,-280.27,8.39,7.082,z-.789,4.641)
    s.free(-464.708,-280.27,9.52,10.)
    for y in (-275.72,-235.653):
        s.road("公寓内院",[(-489.7,y),(-476.46,y),(-458.644,y),(-437.17,y)],2.145,"walk",False)
        s.road("公寓后场",[(-443.23,y-9.996),(-443.541,y),(-443.34,y+9.897)],1.842,"walk",False)


def build(c,s):
    for i in o.BLOCKS:wing(c,s,i)
    for i in o.ANNEX:lobby(c,s,i)
    service(c,s)


def cameras(c):
    cam=c.camera
    cam("OrchardAerial","公寓南区 · 从草坪看院落",(-356.56,-204.96,56.88),(-445,-253,10.463),32.)
    cam("OrchardWest","西山路 · 宿舍端墙",(-489.046,-316.848,2.388),(-473.313,-276.406,7.123),21.)
    cam("OrchardEast","13、14 幢院落 · 南门厅",(-409.269,-275.957,1.99),(-431.631,-275.95,3.417),19.)
    cam("OrchardCourt","14、15 幢之间 · 草坪",(-441.231,-235.115,4.238),(-481.131,-237.675,8.9),21.)
    cam("OrchardDoor","14、15 幢之间 · 北门厅",(-417.311,-235.687,3.098),(-424.11,-235.66,3.306),23.)
    cam("OrchardStep","13、14 幢门台",(-418.941,-275.087,1.939),(-424.788,-275.86,2.183),17.)
    cam("OrchardFoyer","公寓门厅 · 推定",(-425.344,-275.877,2.733),(-430.654,-275.767,2.935),20.)
    cam("OrchardInside","公寓 · 向外看推定",(-428.903,-235.459,3.976),(-420.08,-235.68,4.16),21.)
    cam("OrchardTwelve","12 幢东山墙",(-331.694,-278.5,3.587),(-360,-299,6.448),26.)
    cam("OrchardDisc","12 幢东端 · 圆盘",(-358.056,-282.369,15.963),(-355.84,-294.943,18.582),52.)
    cam("OrchardPlaque","15 幢 · 门牌",(-418.459,-207.788,4.863),(-426.996,-213.29,6.29),29.)
    cam("OrchardRun","12、13 幢之间 · 由南向北",(-417.24,-317,2.663),(-417.56,-284,6.611),21.)
    cam("OrchardRoof","12–15 幢 · 楼顶",(-492.423,-311.513,44.661),(-442.46,-265.93,16.731),32.5)
    for label,i,direction in (("South",13,-1),("North",12,1),("Court",14,1)):
        x,y,roof=o.BLOCKS[i]
        h=roof-9.703
        cam("Orchard"+label+"Ortho",str(i)+" 幢 · "+("北" if direction>0 else "南")+"立面",
            (x,y+direction*60,h),(x,y,h),ortho=65.34)
    for label,i,direction in (("East",15,1),("West",12,-1)):
        x,y,roof=o.BLOCKS[i]
        h=roof-9.694
        cam("Orchard"+label+"Ortho",str(i)+" 幢 · "+("东" if direction>0 else "西")+"端",
            (x+direction*47,y,h),(x,y,h),ortho=47.44)
    cam("OrchardDoorOrtho","14、15 幢间门厅 · 推定",(-389,-235.681,4.089),(-430,-235.681,4.089),ortho=29.)
