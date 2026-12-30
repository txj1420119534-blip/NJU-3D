"""District II hall. School VR 1-22 or a provisional light-wood refit.

Local y runs towards the audience. Ground and gallery floors, the splayed
side bays, desks, stairs and upper doors are common to the variants.
"""
from contextlib import ExitStack
from math import pi, sin, cos, hypot, atan2
import shapely as sh

import lecture_site as s
from lecture_site import (SIDE,REAR,RETURN,SHOULDER,EXTENT,CEILING,GALLERY,TOP,
                          WIDTH,DOOR,BACK,TREAD,RISE,STEP_Y,FLIGHT,barrier)


def doors(c,p,f,side,recent):
    # x on this rotated wall runs along +y on the right and -y on the left.
    # The right lower leaf pair is shown open for the review walk.
    with p.at(side*SIDE,0,0,side*pi/2),f.at(side*SIDE,0,0,side*pi/2):
        left,right=sorted([side*(-6.868),side*SHOULDER])
        mid=DOOR*side
        a,b=mid-WIDTH/2,mid+WIDTH/2
        wood="birch" if recent else "cloth"
        for l,r in ((left,a),(b,right)):
            p.block(l,r,-.177,0.,-.04,2.464,"wall")
            f.block(l,r,.001,.037,0.,.131,"stone")
            barrier(c,SIDE*side,(l+r)*.5*side,.18,r-l,0.,2.463)
        p.block(left,right,-.179,0.,2.464,TOP,"pearl")
        p.block(left,right,-.179,0.,TOP,CEILING+.05,"pearl")
        barrier(c,SIDE*side,.5*(left+right)*side,.177,right-left,2.464,CEILING-2.464)
        # The hall floor ends at the inside datum. Bridge the 141 mm clear
        # cut of the surrounding building floor beneath BOTH door pairs.
        p.block(a-.034,b+.034,-.198,.084,-.216,.002,"granite")
        for level,x0,wide,height in ((0.,mid,WIDTH,2.464),(TOP,-3.315*side,1.218,2.051)):
            opening=recent and side==1 and level==0.
            for j in (-1,1):
                x=x0+j*wide*.5
                f.box(x,.046,level+height*.5,.067,.169,height,wood)
                with p.at(x-j*.045,.084,level,j*(-1.55) if opening else 0.):
                    u=-j*(wide/4-.025)
                    p.box(u,0.,height*.5,wide/2-.054,.074,height-.012,
                          "mahogany" if recent else "cloth")
                    if recent:
                        p.box(u,0.,1.653,wide/2-.266,.093,.462,"pane0")
                        p.box(u,0.,1.653,.039,.109,.477,"bronze")
                    p.box(u*1.614,.052,1.073,.057,.039,.223,"rail")
                    p.box(u*1.472,.089,1.137,.134,.048,.029,"iron")
            f.box(x0,.065,level+height,wide+.106,.137,.065,wood)
            f.box(x0,.081,level+height+.177,.415,.051,.144,"teal")
            f.box(x0,.114,level+height+.177,.216,.028,.025,"paper")
            if not level and not opening:
                barrier(c,side*SIDE,DOOR,.175,WIDTH,0.,2.464)
            if opening:
                for j in (-1,1):
                    barrier(c,side*(SIDE-.413),DOOR+j*(WIDTH*.5-.045),.705,.09,0.,height)
        f.box((DOOR+1.296)*side,.249,.263,.561,.457,.526,"red")
        f.box((DOOR+1.296)*side,.485,.431,.148,.027,.043,"cloth")
        for k in (1.32,4.97):
            u=side*(-6.642)
            f.box(u,.32,k+.842,.521,.596,1.672,"black")
            f.box(u,.631,k+.842,.491,.063,1.642,"ink")
            for j in range(14):
                f.box(u,.669,k+.123+j*.106,.465,.032,.011,"iron")
        # Segmented high lights between the upper exit and the end window.
        for i in range(8):
            u=side*(-1.324+i*.887)
            f.box(u,.041,6.197,.862,.063,1.458,"sky_glass")
            f.box(u,.095,6.523,.884,.057,.067,"rail")
            f.box(u-side*.409,.083,6.17,.054,.111,1.497,"metal")
        f.box(1.756*side,.103,5.437,7.255,.213,.182,"birch" if recent else "timber")
        f.box(1.756*side,.101,6.991,7.255,.213,.184,"birch" if recent else "timber")


def returns(c,p,f,recent):
    # Actual slots. The two lower bands look through masonry A's grouped
    # windows. Their jambs are angled by 45 degrees in the hall frame.
    for side in (-1,1):
        start,end=((SIDE,SHOULDER),(RETURN,REAR)) if side==1 else ((-RETURN,REAR),(-SIDE,SHOULDER))
        theta=atan2(end[1]-start[1],end[0]-start[0])
        m=hypot(end[1]-start[1],end[0]-start[0])
        wood="birch" if recent else "timber"
        with p.at(*start,0.,theta),f.at(*start,0.,theta):
            for z,h in ((-.057,1.322),(3.366,5.17),(7.12,CEILING+.037)):
                p.block(0.,m,-.17,0.,z,h,"pearl")
            for z,h in ((1.322,3.366),(5.17,7.12)):
                for u in (0.,m-.514):
                    p.block(u,u+.514,-.17,.025,z,h,"cool_tile")
                for j in range(8):
                    u=.515+(j+.5)*(m-1.03)/8
                    f.box(u,-.055,(z+h)*.5,(m-1.03)/8-.019,.057,h-z-.032,"sky_glass")
                    f.box(u-(m-1.03)/16,-.013,(z+h)*.5,.043,.15,h-z,"iron")
                    f.box(u,.016,h-.469,(m-1.03)/8,.118,.043,"metal")
                f.box(m*.5,.026,z+.011,m,.169,.122,wood)
                for edge in (0.,m-.508):
                    for j in range(9):
                        f.cyl(edge+.064*j,.063,z-.133,.049,h-z+.217,"slate" if j%2 else "cool",8)
            f.box(m*.5,.042,3.625,m,.261,.509,wood)
            barrier(c,(start[0]+end[0])*.5,(start[1]+end[1])*.5,m,.17,0.,CEILING,theta)
    wood="birch" if recent else "wood"
    p.box(0.,REAR+.092,CEILING/2,RETURN*2+.227,.184,CEILING+.133,wood)
    barrier(c,0.,REAR+.091,2*RETURN,.182,0.,CEILING)
    for k in range(15):
        x=(k-7)*.5812
        p.box(x,REAR-.074,1.314,.574,.124,2.647,wood if k not in (0,14) else "mahogany")
        f.box(x,REAR-.103,3.162,.575,.185,1.092,wood)
        m="sky_glass" if recent else ("pane4" if abs(k-7)<=1 else "timber")
        f.box(x,REAR-.125,6.058,.572,.164,1.937,m)
        f.box(x,REAR-.219,6.464,.574,.069,.058,"metal")
    for side in (-1,1):
        f.box(side*7.29,6.359,1.061,.804,.56,2.107,"ivory",side*pi/4)
        with f.at(side*7.29,6.359,0.,-side*pi/4):
            for k in range(8):f.box(0.,-.289,1.588+k*.044,.724,.048,.026,"dark")


def solid(c,p,points,z,h,mat,width=.189):
    for a,b in zip(points,points[1:]):
        p.girder(a,b,z,h,width,mat)
        angle=atan2(b[1]-a[1],b[0]-a[0])
        center=[(i+j)*.5 for i,j in zip(a,b)]
        barrier(c,*center,hypot(b[1]-a[1],b[0]-a[0]),width,z,h-z,angle)


def tread_bays(c,p,f,side,recent):
    """26 small risers outside a flight of seven stepped writing desks."""
    wood="birch" if recent else "wood"
    desk="oak_light" if recent else "oak"
    edge=7.487
    x=side*(edge+SIDE)*.5
    for j in range(FLIGHT):
        y=STEP_Y+(j+.5)*TREAD
        z=RISE*(j+1)
        p.box(x,y,z/2-.029,SIDE-edge,TREAD,z+.058,"wall")
        p.top(x,y,z+.0017,SIDE-edge,TREAD,wood if recent else "stair")
        f.box(x,y-TREAD*.442,z-.001,SIDE-edge-.061,.026,.011,"brass")
    # Handrail runs on the outside, not in the centre of the aisle.
    x=side*(SIDE-.087)
    for j in range(1,26,4):
        f.box(x,STEP_Y+(j+.5)*TREAD,RISE*(j+1)+.442,.046,.047,.899,"rail")
    f.tube((x,STEP_Y,.991),(x,STEP_Y+TREAD*FLIGHT,TOP+.991),.038,"rail",8)
    x=side*7.414
    for j in range(7):
        start=STEP_Y+(3+3*j)*TREAD
        depth=TREAD*3
        y=start+depth/2
        z=RISE*(6+3*j)
        inside=side*6.429
        p.box(side*6.943,y,z*.5-.042,1.081,depth,z+.084,"pearl")
        p.box(side*6.93,y,z-.048,1.04,depth,.113,wood)
        p.box(x,y,z+.176,.088,depth,.989,wood)
        p.box(inside,y,z+.114,.091,depth,1.073,wood)
        p.box(side*6.927,start+.073,z+.361,.993,.082,.731,wood)
        p.box(side*6.924,start+.128,z+.752,1.054,.255,.052,desk)
        f.box(side*6.908,y+.104,z+.416,.561,.338,.072,desk)
        f.box(side*6.908,y+.293,z+.617,.561,.069,.412,desk)
        f.box(side*6.909,y+.129,z+.211,.097,.086,.404,"metal")
        for u in (start+.032,start+depth-.04):
            f.cyl(x,u,z+.575,.022,.277,"chrome",6)
        f.box(x,y,z+.833,.081,depth,.042,"brass")
        f.box(side*6.922,start+.044,z+.833,.984,.055,.042,"brass")
        if j<6:f.cyl(x,start+depth-.023,z+.827,.034,RISE*3,"iron",6)
    barrier(c,side*6.94,STEP_Y+13.5*TREAD,1.117,21*TREAD,0.,TOP+.843)
    # Independent cantilever by the door above the floor exit. It has no
    # connection to the stepped desks below. A chamfer returns to the wall.
    shape=[(SIDE,-3.971),(7.814,-3.971),(7.21,-3.22),(SIDE,-1.437)]
    poly=[(side*a,b) for a,b in shape]
    p.prism(poly,3.914,TOP,"pearl")
    for a,b in zip(poly,poly[1:]):
        p.girder(a,b,3.908,4.601,.095,wood)
        for t in (.064,.94):
            f.cyl(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,4.554,.024,.237,"brass",8)
        f.tube((*a,4.802),(*b,4.802),.042,"metal",8)
    for h in (-3.849,-3.28):
        p.box(side*8.286,h,3.863,1.012,.213,.137,"wall")


def gallery(c,p,f,recent):
    wood="birch" if recent else "wood"
    desk="maple" if recent else "oak"
    corner=3.515
    outer=[(SIDE,SHOULDER),(RETURN,REAR),(-RETURN,REAR),(-SIDE,SHOULDER)]
    inner=[(-7.41,4.684),(-corner,GALLERY),(corner,GALLERY),(7.41,4.684)]
    end=STEP_Y+TREAD*FLIGHT
    poly=outer+[(-SIDE,end),(-7.41,end)]+inner+[(7.41,end),(SIDE,end)]
    p.prism(poly,3.845,TOP,"pearl")
    for a,b in zip(inner,inner[1:]):
        w=hypot(b[0]-a[0],b[1]-a[1])
        angle=atan2(b[1]-a[1],b[0]-a[0])
        with p.at(*a,0.,angle),f.at(*a,0.,angle):
            p.block(0.,w,-.058,.154,3.827,4.929,wood)
            f.box(.5*w,.043,4.923,w,.215,.069,desk)
            for i in range(1,round(w/.632)):
                f.box(i*w/round(w/.632),-.064,4.379,.01,.029,1.079,"leather")
            for i in range(9):
                f.cyl(.088+(w-.176)*i/8,.023,4.925,.018,.236,"brass",8)
            f.tube((0.,.023,5.16),(w,.023,5.16),.037,"brass",8)
            if recent:
                f.box(.5*w,-.069,4.797,w-.091,.036,.04,"beam")
            for j in range(3):
                f.cyl((j+.5)*w/3,.465,3.809,.081,.041,"beam",10)
        barrier(c,(a[0]+b[0])/2,(a[1]+b[1])/2,w,.215,3.824,1.35,angle)
    # Unfenced returns on a narrow walking aisle would be misleading.
    for side in (-1,1):
        x=7.41*side
        p.box(x,(end+4.684)/2,4.423,.132,4.684-end,1.172,wood)
        f.box(x,(end+4.684)/2,5.057,.161,4.684-end,.067,"brass")
        # A narrow infill below the end of the last writing station.
        p.block(*sorted((6.452*side,x)),STEP_Y+24*TREAD,end,0.,TOP,"pearl")
        p.block(*sorted((6.452*side,x)),end,4.185,0.,TOP,"pearl")
        p.girder((x,4.181),(side*6.452,4.181),TOP,5.039,.127,wood)
        barrier(c,side*6.942,3.786,1.046,.862,0.,TOP+.892)
        barrier(c,x,(end+4.684)/2,.143,4.684-end,TOP,1.139)
    # The rear faces in 1-22 are mostly occluded by the parapet.
    # Leave a standing gallery with access both ways and no invented rows.
    f.box(0.,8.806,3.549,.471,.415,.233,"pearl")
    f.box(.003,8.62,3.518,.213,.146,.134,"ink")
    f.cyl(.116,8.553,3.582,.046,.111,"metal",8)


def chair(c,wood):
    f=c.part("room109","chair",1)
    u=y=0.
    f.box(u,y,.416,.411,.355,.064,wood)
    # Rounded shoulders above the bent steel support of each folding seat.
    f.box(u,y+.162,.63,.414,.063,.357,wood)
    f.box(u,y+.162,.833,.325,.062,.052,wood)
    f.box(u,y+.162,.813,.391,.061,.03,wood)
    f.box(u,y-.028,.214,.086,.106,.387,"chrome")
    f.box(u,y-.032,.034,.223,.339,.046,"rail")
    for side in (-1,1):
        v=u+side*.173
        f.box(v+side*.032,y+.142,.589,.028,.069,.414,"rail")
        f.box(v,y+.14,.344,.052,.126,.121,"iron")
        f.oval(v-.013*side,y+.162,.811,.047,.031,.048,wood,8,4)
    return f


def stalls(c,p,f,recent):
    """Separate pedestals and continuous joined tops in each bank."""
    wood="maple" if recent else "oak"
    template=chair(c,wood if recent else "desk_edge")
    front="birch" if recent else "desk_edge"
    seats=0
    for j,x,y,n in s.seat_banks():
        seats+=n
        w=.45*n
        y0=s.DESK if j==0 else y-.516
        p.box(x,y0+.146,.702,w,.292,.046,wood)
        p.box(x,y0+.031,.546,w,.054,.296,wood)
        f.box(x,y0-.009,.411,w,.031,.026,front)
        for i in range(n):
            u=x+(i-(n-1)*.5)*.45
            f.box(u,y0+.176,.319,.054,.083,.604,"metal")
            f.box(u,y0+.176,.024,.083,.431,.047,"rail")
            for t in (-1,1):
                f.cyl(u,y0+.176+t*.155,.041,.012,.012,"rail",6)
            c.instance(template,*s.world(u,y-.092),s.ANGLE)
        barrier(c,x,.5*(y0+y+.186),w,.244+y-y0,0.,.889)
    return seats


def coffered(h,recent):
    """Cut each tray against the actual plan and the stage soffit."""
    from shapely.affinity import rotate
    cap=sh.Polygon(s.OUTLINE).buffer(-.436,join_style="mitre")
    cap=cap.difference(sh.box(-4.592,-10.,4.592,-3.426))
    cap=cap.intersection(sh.box(-8.56,-4.631,8.56,9.233))
    for row in range(-5,9):
        for col in range(-5,9):
            pitch=2.665 if recent else 2.605832
            x,y=col*pitch,row*pitch
            if not recent:
                x,y=(x-y)*.707107,(x+y)*.707107-1.611
            if not sh.Point(x,y).buffer(2.32).intersects(cap):continue
            if recent:
                trays=((1.272,7.248,"maple"),(1.205,7.201,"beam"),(1.143,7.168,"birch"))
            else:
                trays=((.845,7.244,"timber"),(.813,7.203,"chrome"),(.762,7.167,"desk_edge"))
            for r,z,mat in trays:
                panel=sh.box(x-r,y-r,x+r,y+r)
                if not recent:panel=rotate(panel,45.,origin=(x,y))
                geom=panel.intersection(cap)
                for shape in sh.get_parts(geom):
                    if shape.area>.107:h.prism(shape,z-.036,z+.037,mat)
            if geom.area<.469:continue
            u,v=geom.centroid.coords[0]
            if not cap.contains(sh.Point(u,v).buffer(.141)):continue
            h.cyl(u,v,7.091,.129,.061,"brass" if not recent else "metal",10)
            h.cyl(u,v,7.061,.081,.047,"beam" if recent or (row+2*col)%4 else "ink",10)
            if not recent and (row+2*col)%4:
                h.oval(u,v,7.024,.06,.06,.078,"beam",8,4)
    # Grilles at the black intersections. Keep air slots off the trays.
    for j in range(4):
        for k in (-1,1):
            x,y=3.616*k,-3.386+j*3.673
            h.box(x,y,7.143,.51,.51,.231,"ink")
            for i in range(4):
                a=.225-.05*i
                for m in (-a,a):
                    h.box(x+m,y,7.034,.025,2*a,.041,"metal")
                    h.box(x,y+m,7.034,2*a,.025,.041,"metal")
    for k in (-1,1):
        h.box(k*2.23,-1.483,6.782,.039,.039,.888,"rail")
    h.box(0.,-1.483,6.354,6.483,.126,.089,"iron")
    for i in range(8):
        x=(i-3.5)*.814
        h.tube((x,-1.48,6.367),(x,-1.538,6.106),.046,"iron")
        h.tube((x,-1.488,6.267),(x,-1.647,5.984),.161,"ink",10)
        h.tube((x,-1.647,5.984),(x,-1.672,5.947),.141,"rail",10)
        h.tube((x,-1.672,5.947),(x,-1.682,5.924),.114,"beam",10)
    if not recent:
        # The overhead view has a narrow green surround with orange and
        # yellow specks. Represent the strand as removable decoration.
        from random import Random
        rng=Random(2283)
        for j in (-1,1):
            h.box(0.,-1.461+j*.631,6.339,7.044,.042,.061,"iron")
            h.box(j*3.497,-1.461,6.341,.055,1.289,.064,"iron")
            for x in (-3.31,-1.791,1.791,3.31):
                h.box(x,-1.461,6.359,.036,1.263,.044,"iron")
            for i in range(140):
                a=-3.486+i*.05
                y=-1.461+j*.631+rng.uniform(-.081,.081)
                h.oval(a,y,6.291+rng.random()*.073,.074,.044,.059,
                       ("turf0","hedge","grass","gold","turf1","hedge")[rng.randrange(6)],5,2)
    h.box(-.154,-.067,5.949,.689,.702,.197,"ivory")
    h.box(-.154,-.067,6.661,.068,.074,1.354,"metal")
    h.cyl(.053,-.326,5.892,.094,.128,"black",8)
    h.box(-.154,-.419,5.963,.273,.048,.093,"ink")


def room109(c):
    from renewal import stage
    recent=getattr(c,"lecture","vr")=="review"
    title="二区 · 109 报告厅"+(" · 近年候选" if recent else " · 全景旧貌")
    credit="四月 2025 活动 · 同厅待核" if recent else "VR 1-22"
    key=c.group("room109",title,ref="VR 198-5 · "+credit,
                xy=(s.X,s.Y),confidence="signed room, approximate direction and layout")
    p=c.part(key,"lining")
    f=c.part(key,"window",1)
    t=c.part(key,"gallery")
    j=c.part(key,"rail",1)
    a=c.part(key,"stage")
    d=c.part(key,"desk",1)
    h=c.part(key,"ceiling",1)
    with ExitStack() as stack:
        for part in (p,f,t,j,a,d,h):
            stack.enter_context(part.at(s.X,s.Y,s.Z,s.ANGLE))
        p.prism(s.OUTLINE,-.227,0.,"pearl" if recent else "shade")
        p.prism(s.OUTLINE,CEILING,CEILING+.179,"white" if recent else "ink")
        solid(c,p,s.OUTLINE[:4],-.047,CEILING+.048,"birch" if recent else "timber")
        for side in (-1,1):
            doors(c,p,f,side,recent)
            tread_bays(c,t,j,side,recent)
        returns(c,p,f,recent)
        gallery(c,t,j,recent)
        stage(c,a,d,recent)
        total=stalls(c,p,d,recent)
        coffered(h,recent)
    c.groups[key]["seats"]={"stalls":total,"side":14,"status":"estimate, excludes standing gallery"}
