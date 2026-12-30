"""Shuangtingyuan from the west and south. Service annex and rear court.

Wall planes use separate registrations from the street portico. The
construction beyond the roof line and service gate is interpretative.
"""
from math import sin,cos,pi,hypot,atan2,ceil
from random import Random
import numpy as np
from shapely import Polygon,LineString,union_all
from shapely.geometry import box
from shapely.affinity import rotate
from library import conditioner
from motor import on_slope
import well as w
import twin as t
import backcourt as b
from shuang_steps import grid,K,guard,polygons
from shuang_market import metal,frontage
from ribbons import cover

A=b.A
F=b.LEVEL
T=b.TALL
Y=b.V
UL=b.UL
UR=b.UR


def flat(p,body,h,roof,weather,parapet=.483,rim=.161):
    """Real cutouts at the perimeter of the parapet and roof light well."""
    edge=body.difference(body.buffer(-rim,join_style="mitre"))
    p.prism(body,2.526,h-parapet-.123,"weatherboard")
    p.prism(body,h-parapet-.123,h-parapet,roof)
    for poly in polygons(edge):
        p.prism(poly,h-parapet,h-.047,"bracket")
        p.prism(poly,h-.047,h,weather)


def service_door(p,x,y,z,w,h,awning=False):
    n=round(w/.91)
    p.box(x,y-.026,z+h*.5,w,.122,h,"ink")
    for i in range(n):
        a=x-w*.5+(i+.5)*w/n
        p.box(a,y-.104,z+h*.5,w/n-.039,.052,h-.071,"seam")
        p.box(a,y-.139,z+h*.653,w/n-.099,.021,h*.549,"pane0")
        p.box(a,y-.157,z+.412,w/n-.096,.044,.567,"silver")
        p.box(a+w*.15/n,y-.187,z+1.151,.033,.043,.379,"metal")
    p.box(x,y-.073,z+h+.14,w+.18,.122,.341,"pane1")
    for i in (-1,1):
        p.box(x+i*w*.5,y-.046,z+h*.503,.123,.261,h+.117,"stone")
    if awning:
        p.box(x,y-.636,z+h+.241,w+.447,1.348,.13,"flag_light")
        for i in range(10):
            p.box(x+(i-4.5)*(w+.426)/10,y-.686,z+h+.313,.036,1.273,.042,"sand")
        for i in (-1,1):
            a=x+i*w*.454
            p.tube((a,y-.113,z+h+.955),(a,y-1.167,z+h+.318),.035,"iron",7)


def tar_and_flags(c,body,h,well):
    p=c.part(K,"roof_tiles",1)
    g=Random(3151)
    # Half weathered bitumen, half pale precast pavers. A secondary
    # local plane keeps the straight roof grid independent of the yaw.
    paved=body.buffer(-.189,join_style="mitre").difference(well.buffer(.044))
    patch=Polygon([b.south(u,r) for u,r in ((.07,4.482),(8.778,4.482),(8.778,.094),
                                               (19.22,.092),(19.22,34.2),(.081,34.2))])
    roof=paved.intersection(patch)
    for piece in polygons(roof):p.prism(piece,h-.495,h-.46,"joint")
    for j in range(37):
        for i in range(22):
            # Partial bays around the well and oblique edge clipped to fit.
            u,r=i*.891+.108,j*.891+.071
            tile=Polygon([b.south(u+du,r+dr) for du,dr in ((0,0),(.878,0),(.878,.878),(0,.878))])
            if not tile.intersects(roof):continue
            for poly in polygons(tile.intersection(roof)):
                if poly.area<.006:continue
                p.prism(poly,h-.462,h-.443+g.random()*.004,
                        g.choice(("flag0","flag1","flag2","flag_grey","flag_dusk","flag_hint")))
    p=c.part(K,"rooftop")
    for pts,z in (([b.south(4.117,4.3),b.south(4.117,b.LENGTH+.264),t.place(-2.677,36.332)],
                   h-.388),([b.west(.639,4.477),b.west(19.34,4.477),t.place(7.85,35.681)],
                               b.WEST_TOP-.38)):
        for a,e in zip(pts,pts[1:]):
            p.tube((*a,z),(*e,z),.047,"chrome_edge",8)
            for q in np.linspace(.01,.99,ceil(hypot(e[0]-a[0],e[1]-a[1])/2.71)):
                p.box(a[0]+q*(e[0]-a[0]),a[1]+q*(e[1]-a[1]),z-.102,.213,.331,.186,"bracket")
    for j in (0,1,2):
        x,y=b.south(16.993,1.182+1.604*j)
        p.cyl(x,y,h-.471,.161,.687,"metal",12)
        p.frustum(x,y,h+.194,.218,.259,.253,"duct",12)
        p.frustum(x,y,h+.455,.348,.142,.091,"chrome",12)
    for i in (0,1):
        x,y,w,d,offset,z=b.GLASS
        # East end is translucent. The higher section sits above a
        # flashed plinth. Return glazing along the opposite end.
        with p.at(x,y,0,A):
            y0=-offset*i
            p.block(-w+.123,-.123,y0-d+.114,y0-.049,h-.451,z-.168,"seam")
            for side in (-1,1):
                with p.at(-w*(1.-side)*.5-.082*side,y0-.5*d,0.,side*pi*.5):
                    metal(p,0.,0.,h-.241,d-.251,1.063,4,False)
            p.block(-w-.049,.051,y0-d-.067,y0+.066,z-.17,z,"flag_hint")
            for j in range(4):
                p.box(-w*(j+.5)*.25,y0-.5*d,z+.017,.027,d+.133,.043,"stone")


def facades(c,s):
    p=c.part(K,"kitchen")
    southwest=b.SOUTH
    northwest=b.south(0.,b.LENGTH)
    west_end=b.west(b.WEST_LENGTH,0.)
    # The diagonal line is shared with the existing east frontage.
    outer=b.footprint()
    border=list(outer.exterior.coords)
    x,y,w,d=b.LIGHT
    cut=rotate(box(x-w/2,y-d/2,x+w/2,y+d/2),A,use_radians=True)
    body=outer.difference(cut)
    flat(p,body,b.TOP,"shadowline","tile_dark")
    p.prism(cut,2.409,F+.105,"algae")
    with p.at(x,y,0.,A):
        # A visible green floor, west glazing and a small sill.
        for k in range(2):metal(p,0.,d*.5,F+.34+1.847*k,w-.387,1.632,5,False)
        p.box(.951,-.53,F+.141,2.99,1.772,.084,"teal")
        with p.at(0.,-d*.5,0.,pi):metal(p,0.,0.,F+.573,3.112,1.914,4,False)
    western=Polygon([b.WEST,west_end,t.place(UL,T),t.place(5.26,T),t.place(5.26,26.09),
                     (-315.422,-144.192),(-329.626,-144.192),(-355.12,-145.164),
                     (-359.144,-152.483),(-359.144,-156.951),b.west(0.,7.511)])
    flat(p,western,b.WEST_TOP,"membrane","tile_dark",.509)
    s.reserve.extend([outer.buffer(1.7),western.buffer(1.63)])
    # Solid edges and partitions including the narrow courtyard returns.
    c.obstacle(K,*b.south(b.WIDTH*.5,10.711),b.WIDTH,21.42,F-.413,6.,A)
    c.obstacle(K,*b.west(b.WEST_LENGTH*.5,8.974),b.WEST_LENGTH,17.946,F-.638,6.,A)
    for a,e in [(p,q) for shape in (border,list(western.exterior.coords))
                for p,q in zip(shape,shape[1:])]:
        x,y=(a[0]+e[0])*.5,(a[1]+e[1])*.5
        c.obstacle(K,x,y,hypot(e[0]-a[0],e[1]-a[1]),.216,F-2.611,8.27,atan2(e[1]-a[1],e[0]-a[0]))
    tar_and_flags(c,body,b.TOP,cut)
    p=c.part(K,"delivery_doors")
    with p.at(*b.WEST,0.,A):
        metal(p,2.752,-.013,F+1.012,.805,1.739,2)
        service_door(p,6.916,.026,F+.081,.897,2.156)
        service_door(p,13.949,.028,F+.06,2.091,2.471)
        for x in (11.084,16.844):metal(p,x,-.033,F+1.145,1.952,1.821,3)
        for x in (2.361,19.018):
            conditioner(p,x,-.269,F+.598)
        p.box(13.949,-1.217,F+.016,2.607,2.58,.197,"aggregate")
        for a in (.422,8.915,20.69):p.cyl(a,-.094,F-.013,.067,4.598,"chrome",9)
    with p.at(*southwest,0.,A-pi/2):
        # This face runs from north to south.
        for x,width in ((-17.227,1.672),(-10.786,1.693),(-7.337,1.289),(-2.733,.873)):
            metal(p,x,-.014,F+1.234,width,1.861,3)
        service_door(p,-13.763,.026,F+.139,2.434,2.536,True)
        for x,z in ((-19.685,.647),(-8.441,.438),(-8.441,1.339)):conditioner(p,x,-.253,F+z)
        p.cyl(-.846,-.102,F+.144,.063,4.688,"ash2",8)
    with p.at(*southwest,0.,A):
        for x in (1.56,5.491):metal(p,x,-.021,F+2.219,1.175,.939,2)
        service_door(p,16.731,.029,F+.328,1.16,2.052)
        p.box(16.731,-.104,F+1.343,1.183,.189,2.046,"door_ochre")
        for j in range(4):p.wall(9.911,-.003,F+1.431+j*.913,18.123,.014,"cool_tile")
    for u,w0 in ((UL,Y),(UR,Y)):
        right=u==UL
        length=t.local(*(west_end if right else northwest))[1]-w0
        with grid(c,"notch") as notch:
            with notch.at(u,w0+length*.5,0.,(-1 if right else 1)*pi/2):
                for j in (-1,1):
                    metal(notch,j*1.232,-.023,F+1.278,1.034,1.719,2)
    return western,outer


def tower(c):
    # Recess between the two outer wings. The roof slopes laterally
    # from the high block, leaving a tall blank end facing the service yard.
    l,r=b.R-b.W,b.R
    z=b.CAP
    back=Y-b.D
    with grid(c,"tower") as p:
        p.block(UR,UL,T,Y,4.359,12.993,"pale")
        p.block(l,r,back,Y,12.993,z-.156,"white_tile")
        p.box((l+r)*.5,(Y+back)*.5,z-.088,b.W+.152,b.D+.213,.176,"tile_dark")
        count=37
        for j in range(count):
            x=l+(j+.5)*b.W/count
            p.box(x,(Y+back)*.5,z+.019,.152,b.D+.189,.053,
                  ("tile_maroon","rust","clay","brick","rust")[j%5])
        for side,end,outer in ((1,r,UL),(-1,l,UR)):
            with p.at(end,(Y+back)*.5,0.,side*pi*.5):
                for i in (-2.512,-.847,.848,2.521):
                    metal(p,i,-.029,14.468,.576,3.193,2,False)
                    p.box(i,-.116,15.711,.588,.061,.052,"shadowline")
                    p.box(i,-.117,16.852,.603,.071,.059,"shadowline")
            a=outer+side*.174
            inset=end-side*.034
            xa,xb=min(a,inset),max(a,inset)
            def slope(x):return 14.331-.866*(x-end)/(a-end)
            front,deep=Y+.063,back-.113
            pts=[(x,y,slope(x)-e) for e in (.129,0.) for x,y in
                 ((xa,deep),(xb,deep),(xb,front),(xa,front))]
            p.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                       (2,3,7,6),(3,0,4,7)],"rust")
            for j in range(32):
                y=deep+.097+(front-deep-.194)*j/31
                p.tube((xa,y,slope(xa)),(xb,y,slope(xb)),.038,"clay",7)
            # A wedge of wall beneath each of the two narrow wings.
            xa,xb=min(end,outer),max(end,outer)
            pts=[(x,y,slope(x)-.078 if top else 12.91) for top in (False,True)
                 for x,y in ((xa,back),(xb,back),(xb,Y),(xa,Y))]
            p.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                       (2,3,7,6),(3,0,4,7)],"pale")
            with p.at(outer,(Y+back)*.5,0.,side*pi*.5):
                metal(p,0.,-.056,11.893,5.772,1.083,7,False)
        # Rear entrance, screened panes, awning, condensing units and
        # the visible meandering cable, with no identifying signs.
        with p.at(0.,Y,0.,pi):
            service_door(p,-.046,.031,F+.115,1.576,2.349)
            for x in (-1.979,1.917,-3.725,4.516):
                metal(p,x,-.047,F+.816,1.269 if x>-3. else .832,1.606,2)
            for x in (-2.956,3.152):conditioner(p,x,-.313,F+2.633)
            p.box(.174,-.567,F+2.997,5.411,1.284,.104,"honey")
            for j in range(12):
                p.box(-2.271+j*.447,-.539,F+3.061,.034,1.202,.036,"sand")
            for x in (-2.429,2.672):
                p.tube((x,-1.117,F+2.939),(x,-.024,F+2.44),.036,"brass")
            xz=[(-4.744,11.747),(-2.53,11.556),(-.421,11.534),
                (3.594,11.191),(5.531,11.309),(6.661,11.735)]
            for (a,i),(m,n) in zip(xz,xz[1:]):
                p.tube((a,-.117,i),(m,-.117,n),.022,"dark",6)
        p.box((UL+UR)/2,T+1.083,13.183,UL-UR-.048,2.212,.391,"wall")
    guard(c,(UL+UR)/2,(Y+T)/2,UL-UR,Y-T,F-.694,7.231)
    guard(c,(l+r)/2,(Y+back)/2,b.W,b.D,12.91,z-12.91)


def court(c,s):
    floor=t.DECK
    with grid(c,"court") as p:
        p.block(-5.528,5.278,20.915,T+.073,4.871,floor,"flag_dusk")
        # Complete the angled recess beneath the east windows. The outer
        # polygon turns away from the well at the diagonal portal joint.
        p.prism([(-5.501,19.988),(-5.501,26.428),(-7.697,24.132),(-5.792,19.988)],
                t.Z-.785,t.CROWN-.785,"weatherboard")
        for i in range(14):
            p.box(0.,21.174+i,floor+.001,10.53,.012,.003,"seam")
        for i in range(-4,5):
            p.box(i*1.048,27.952,floor+.003,.012,13.931,.003,"seam")
        # Window lintels seen between the stairs belong to a lower
        # two-storey wall in front of the taller service tower.
        depth=w.PLANE
        height=w.CROWN
        p.block(-5.578,5.757,depth,T+.082,floor-.274,height-.478,"pale")
        p.block(-5.58,5.768,depth-.018,T+.092,height-.482,height-.384,"bitumen")
        p.block(-5.553,5.411,depth-.023,depth+.124,height-.392,height-.044,"weatherboard")
        p.block(-5.597,5.461,depth-.069,depth+.171,height-.044,height,"sand")
        # The long west return steps down outside the well. The upper
        # windows need their own backing above the low outer workroom.
        p.block(5.243,6.693,25.748,T+.069,b.WEST_TOP-.715,height-.439,"pale")
        p.block(5.231,6.714,25.733,T+.084,height-.444,height-.318,"bitumen")
        p.block(5.249,5.417,25.923,depth+.139,height-.321,height-.051,"weatherboard")
        p.block(5.215,5.436,25.936,depth+.184,height-.051,height+.012,"sand")
        # Both outer shells already supply continuous walls below.
        for side,u in ((1,5.26),(-1,-5.501)):
            with p.at(u,0.,0.,-side*pi*.5):
                # Local x along the wall goes towards the lobby on the west.
                for v in (22.953,27.061,30.961):
                    if side<0 and v>24.:
                        a,span,n=(30.936,1.103,2) if v>29. else (28.112,2.978,4)
                        metal(p,a,-.074,10.687,span,1.718,n,True)
                    else:metal(p,-side*v,-.057,w.UPPER[0]-w.UPPER[1],3.292,1.571,5,False)
                    if v<24.:
                        frontage(p,-side*v,-.082,floor+.043,3.284,2.866)
                    elif side<0 and v>29.:
                        metal(p,v,-.107,8.128,.897,.568,1,False)
                        conditioner(p,v-1.231,-.317,8.306)
                    else:metal(p,-side*v,-.109,7.369,3.104,1.541,5)
                p.box(-side*26.974,-.092,t.UPPER-.556,12.167,.213,.186,"pearl")
                p.box(-side*26.979,-.065,height-.479,12.231,.178,.087,"shadowline")
            guard(c,u,27.064,.32,12.397,floor-.145,7.444)
        # A drain at the junction with the side grilles and the upper cable.
        p.cyl(-5.337,depth-.244,floor+.036,.062,height-floor-.053,"metal",11)
        for j in range(4):
            p.box(-5.383,depth-.225,7.073+1.818*j,.231,.193,.039,"bracket")
        line=[(-5.35,depth-.249,13.66),(-2.211,depth-.332,13.213),
              (1.56,depth-.305,13.262),(5.14,depth-.283,13.689)]
        for a,m in zip(line,line[1:]):p.tube(a,m,.012,"dark",6)
        for j in (-1,0,1):
            u=w.ORIGIN+w.PITCH*j
            for z,h in (w.UPPER,w.LOWER):
                metal(p,u,depth-.051,z-h,w.OPENING,h,4,False)
            p.box(u,depth-.164,w.UPPER[0]-.379,w.OPENING,.063,.054,"metal")
        p.box(-.15,depth-.014,t.UPPER-.621,10.742,.049,.038,"ash2")
    guard(c,-.092,w.PLANE+.853,10.917,1.709,floor-.269,7.947)
    import inner_garden
    inner_garden.build(c)
    s.free(*t.place(0.,27.49),14.177,18.216,t.ANGLE)


def apron(c,s):
    p=c.part(K,"service_paving")
    # Match the asphalt at the mouth. Make a flared apron with a real
    # gap in the hedge. The neighbouring hillside road owns the edge.
    court=Polygon([b.west(-.074,.078),b.west(21.7,.071),t.place(UL-.05,Y-.091),
            t.place(UR+.064,Y-.107),b.south(.062,21.511),b.south(.021,-.017),
            (-326.674,-197.454),(-329.198,-196.081),
            (-335.44,-189.684),(-342.751,-181.802),b.entry(1.765,4.281),
            b.entry(1.772,2.934),b.entry(-1.817,2.939),b.entry(-1.895,4.491),
            (-350.542,-174.868),(-351.874,-170.829),(-354.616,-166.114)])
    if not court.is_valid:raise ValueError(court.wkt)
    x,y,a,length,width,_=b.LEAN
    rim=Polygon([b.at(x,y,a,u,w) for u,w in
                 ((0.,-.16),(length+.11,-.16),(length+.11,width+.11),(0.,width+.11))])
    court=court.union(rim)
    cover(s,p,court,"concrete",b.DEPTH)
    s.reserve.append(court.buffer(1.946))
    mat=Polygon([b.south(u,r) for u,r in ((-.051,12.528),(-1.553,12.528),
                                          (-1.553,15.089),(-.051,15.089))])
    cover(s,p,mat,"red",b.DEPTH+.024)
    p=c.part(K,"drainage",1)
    grille=LineString([b.entry(-1.469,6.352),b.entry(1.471,6.352)])
    cover(s,p,grille.buffer(.096,cap_style="flat"),"iron",b.DEPTH+.006,False)
    for i in range(34):
        x,y=grille.interpolate((i+.5)/34,normalized=True).coords[0]
        p.box(x,y,s.z(x,y)+b.DEPTH+.015,.033,.201,.021,"rail",-.902)
    seams=[[b.entry(-1.73,9.361),b.entry(1.754,9.361),(-330.131,-173.524)],
           [(-350.637,-167.293),(-342.519,-173.118),(-334.521,-181.95)],
           [(-327.471,-191.17),(-327.632,-179.369),(-339.181,-166.361)],
           [(-337.337,-185.706),(-333.828,-182.319),(-324.487,-182.284)]]
    patches=union_all([LineString(q).buffer(.019,cap_style="flat") for q in seams])
    cover(s,p,patches.intersection(court).difference(mat),"flag1",b.DEPTH+.004,False)
    for x,y in ((-329.017,-174.684),(-344.595,-169.207)):
        p.cyl(x,y,s.z(x,y)+b.DEPTH-.054,.338,.072,"seam",16)
        p.cyl(x,y,s.z(x,y)+b.DEPTH+.017,.29,.007,"iron",16)
    return court


def shelters(c,s):
    poses=[]
    g=Random(21465)
    for j,(x,y,a,length,width,top) in enumerate((b.GARAGE,b.LEAN)):
        beams=c.part(K,("car_port","cycle_port")[j])
        p=c.part(K,"corrugated",1)
        n=(7,4)[j]
        h=top-.067
        with beams.at(x,y,0.,a),p.at(x,y,0.,a):
            beams.box(length*.5,width*.5,h,length,width,.108,"tile_dark")
            # Whole sheets and raised narrow seams. Apply missing and
            # newer panels as materials, without any image textures.
            m=round(length/.189)
            for k in range(m):
                u=(k+.5)*length/m
                paint=g.choice(("car_blue","blue","denim") if j and u<2.63 else
                    ("rust","rust","tile","roof_rust","clay","muted_eave"))
                if not j and k in (17,19,28,29,47,82):paint="ash1"
                p.box(u,width*.5,h+.059,length/m-.003,width+.034,.026,paint)
                p.box(u-length/m*.5,width*.5,h+.066,.031,width+.027,.048,paint)
            for v0 in (.252,width-.266):
                beams.box(length*.5,v0,h-.114,length-.224,.114,.167,"iron")
            for i in range(n+1):
                u=.22+(length-.44)*i/n
                beams.box(u,width*.5,h-.115,.137,width-.109,.143,"silver")
                for v0 in (.252,width-.266):
                    qx,qy,_=beams.pos(u,v0)
                    ground=s.z(qx,qy)+b.DEPTH
                    beams.cyl(u,v0,ground-.118,.061,h-ground+.049,"rail",8)
                    for k in range(6):
                        p.cyl(u,v0,ground+.169*k,.066,.168,"iron" if k%2 else "yellow",8)
                    beams.cyl(u,v0,ground-.023,.163,.194,"rock",8)
                    beams.tube((u,v0,ground+1.746),(u,v0+(.619 if v0<1 else -.619),h-.1),
                               .033,"rail",7)
                    c.obstacle(K,qx,qy,.178,.176,ground-.016,h-ground,a)
            if not j:
                for i in (0,2,3,5):
                    u=.24+(i+.5)*(length-.44)/n
                    qx,qy,_=beams.pos(u,width*.5+.092)
                    poses.append((qx,qy,a,{0:"white",2:"car_gray",3:"white",5:"chrome"}[i]))
            c.obstacle(K,*b.at(x,y,a,length*.5,width*.5),length,width,h-.19,.259,a)
    poses.append((-335.431,-168.912,-.147,"car_gray"))
    on_slope(c,K,s,poses,b.DEPTH)
    from life import bicycle
    x,y,a,length,width,z=b.LEAN
    fleet=[]
    for j,col in enumerate(("ginger","teal","metal","car_blue")):
        bike=c.part(K,"delivery_cycle"+str(j))
        bicycle(bike,col)
        fleet.append(bike)
    for i in range(13):
        dx=.629+i*.745
        qx,qy=b.at(x,y,a,dx,width*.516+g.uniform(-.102,.118))
        angle=a+g.uniform(-.077,.069)
        c.instance(fleet[i%4],qx,qy,s.z(qx,qy)+b.DEPTH+.008,angle,g.uniform(.951,1.023))
        c.obstacle(K,qx,qy,.533,1.613,s.z(qx,qy)+b.DEPTH,1.116,angle)


def build(c,s):
    facades(c,s)
    tower(c)
    court(c,s)
    apron(c,s)
    shelters(c,s)
    border(c,s)
    def eye(k,label,w,end,angle):
        x,y=w
        c.camera("Twin"+k,"双亭园 · "+label,(x,y,s.z(x,y)+1.724),end,angle)
    eye("Loading","后门与塔",(-339.221,-175.721),t.station(-2.,Y,10.916),19.724)
    eye("South","南立面",(-313.881,-202.079),(*b.south(10.,0.),9.333),15.92)
    eye("Bays","斜向车棚",(-342.667,-176.281),(-330.71,-189.669,8.288),23.176)
    eye("West","面向西翼",(-335.001,-176.222),(*b.west(12.14,0.),8.69),20.111)
    c.camera("TwinLight","双亭园 · 侧廊看内院",t.station(-4.1,19.112,t.UPPER+1.644),
             t.station(.547,29.478,t.UPPER+.078),19.852)
    c.camera("TwinCourtAir","双亭园 · 后场鸟瞰",(-371.082,-205.314,42.516),
             (-325.066,-165.339,10.814),28.814)


def border(c,s):
    """Clusters of pots visible around both doors in the yard."""
    from arbor import spray
    g=Random(27311)
    pots=[]
    for i in range(3):
        p=c.part(K,"delivery_pot"+str(i))
        p.frustum(0,0,-.013,.146,.219,.354,("sand","terra","teal")[i],14)
        p.cyl(0,0,.324,.231,.067,"clay" if i==1 else "weatherbar",14)
        p.cyl(0,0,.39,.192,.007,"peat",14)
        for j in range(7):
            a=j*2.4
            h=g.uniform(.527,.816)+i*.043
            x,y=cos(a)*.181,sin(a)*.181
            p.tube((0,0,.38),(x,y,h),.019,"bark",6,end=.007)
            for k in range(3):spray(p,g,(x,y,h),a+k*2.,1+i,i,.134)
            if i==1:
                for k in range(3):
                    p.oval(x+g.uniform(-.061,.071),y+g.uniform(-.041,.084),
                           h+.053,.056,.052,.049,"azalea",7,4)
        pots.append(p)
    points=[t.place(u,Y+w) for u,w in ((-5.55,.72),(-5.48,1.374),(-5.18,1.94),
             (-4.91,2.473),(-4.446,.582),(-3.76,.538),(-3.074,.61),
             (2.183,.62),(3.1,.631),(2.723,1.243),(3.671,1.269),(4.079,2.221))]
    points+=[b.west(x,y) for x,y in ((19.442,-1.005),(18.692,-.812),(17.742,-.689),
             (5.071,-.471),(5.566,-.879),(4.272,-1.066),(3.514,-1.478),(1.231,-.874))]
    for j,(x,y) in enumerate(points):
        z=s.z(x,y)+b.DEPTH
        r=g.uniform(.817,1.386)
        c.instance(pots[(j+1)%3],x,y,z,g.random()*6.28,r)
        c.obstacle(K,x,y,.443*r,.443*r,z,.826*r)
