"""Open stair hall, upper bridge, metal window guards and parapet.

Local placement from twin_fit.py. The court and the upper floor are
interpretations of the openings, not surveyed interiors.
"""
from math import sin,cos,pi
import twin as t
from shuang_steps import grid,K,guard,flights,street
from details import sign,handrail

R=t.RETURN
F=t.ENTRY
END=3*t.PITCH
W=t.POST
G=t.DECK
P=t.PITCH
B=t.SOFFIT
S=t.SILL
U=t.UPPER
L=t.LINTEL
H=t.CROWN


def angled(p,w,d,h,z,mat,depth=.148):
    """A true incline, section in the Y/Z plane, front to rear."""
    pts=[(s*w*.5,y,z+e) for s in (-1,1)
         for y,e in [(0,-depth),(d,h-depth),(d,h),(0,0)]]
    p.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)


def stairs(p,x,y,z,yaw,n,w,run,rise,colour,rail=0):
    with p.at(x,y,z,yaw):
        with p.at(0,.032):
            angled(p,w-.047,n*run-.052,n*rise-.033,.018,"wall")
        for k in range(n):
            h=(k+1)*rise
            p.block(-w/2,w/2,k*run,(k+1)*run,h-rise-.027,h-.028,colour)
            p.block(-w/2,w/2,k*run-.011,(k+1)*run,h-.028,h,"stair")
            for j in (1,2):p.box(0,k*run+.022*j,h+.0005,w,.006,.0012,"rock")
        for s in (-1,1) if not rail else (rail,):
            # Top rail follows the actual visible ends. At the end of
            # each flight the first horizontal run closes the small gap.
            u=(w/2-.031)*s
            z0=.923 if not rail else .925
            z1=n*rise+.893
            end=(n-1)*run if not rail else n*run
            for j in range(2*n-1 if not rail else 2*n+1):
                v=j*.5*run
                top=z0+v/end*(z1-z0)
                a=(min(n,j//2+1))*rise
                p.cyl(u,v,a-.041,.027 if j%6==0 else .012,top-a+.054,
                      "brushed" if j%6==0 else "chrome",8)
            p.tube((u,0,z0),(u,end,z1),.045,"red_lacquer",10)
            p.tube((u,0,z0-.091),(u,end,z1-.091),.015,"brushed",6)


def stairhall(c):
    a,b=t.INNER[4]/2,t.TURN_Y
    x=t.TURN_X
    y=t.TURN_FIRST
    w=t.TURN_WIDTH
    u=x+R[0]*R[1]
    with grid(c,"inner_flight") as p:
        stairs(p,0.,t.INNER[1],G,0.,*t.INNER[3:],"flag1")
        p.block(-x,x,b+t.INNER[-2],y+w,t.MID-.181,t.MID,"stair")
        p.box(0,y+w+.047,t.MID+.259,2*x+.25,.135,.873,"pale")
        p.box(0,y+w+.047,t.MID+.704,2*x+.291,.17,.033,"sand")
        for i in (-1,0,1):
            p.frustum(i*.749,y+w+.047,t.MID+.721,.075,.119,.146,"terra",10)
            for j in range(7):
                r=j*2.399
                p.tube((i*.749,y+w+.047,t.MID+.863),
                       (i*.749+.171*cos(r),y+w+.047+.151*sin(r),t.MID+1.043+.065*cos(3*r)),
                       .025,"leaf2_2",5,end=.004)
        d=t.INNER[1]
        for s in (-1,1):
            guard(c,s*(a-.021),(b+d)*.5,.065,b-d,G,3.716)
            p.box(s*(a-.034),d+.387,G+.204,.066,.873,.186,"granite")
    guard(c,0,y+w+.064,2*x,.146,t.MID,.764)
    with grid(c,"turns") as p:
        for s in (-1,1):
            stairs(p,s*x,y+w/2,t.MID,-s*pi/2,R[0],w,R[1],R[2],"flag0",s)
            # A level railing at the upper edge, facing the well.
            p.tube((s*(a-.031),b,t.MID+.893),(s*x,y+.031,t.MID+.925),.045,"red_lacquer",10)
            guard(c,s*(x+u)*.5,y+.028,u-x,.071,t.MID,2.21)
            # The return's rear guard also holds plants above the court.
            p.tube((s*x,y+w,t.MID+.824),(s*u,y+w,U+.989),.039,"brushed")
            for i in range(R[0]+1):
                z=t.MID+i*R[2]
                p.cyl(s*(x+i*R[1]),y+w-.018,z,.023,.838+.165*i/R[0],"brushed",7)
            guard(c,s*(x+u)*.5,y+w-.012,u-x,.094,t.MID,2.37)
    with grid(c,"bridge") as p:
        # The well stays open over the ascent. The building's roof is
        # continuous until the rear fascia at y ~18.46.
        p.block(-END+.047,END-.047,F+.18,15.206,U-.336,U,"pale")
        p.box(0,15.127,U+.486,2*u,.13,.989,"weatherboard")
        handrail(p,(-u,15.092),(u,15.092),U,.995,1.242)
        guard(c,0,15.127,2*u,.132,U,1.2)
        for s in (-1,1):
            p.box(s*(END+u)*.5,(y+w+15.206)*.5,U-.15,END-u,y+w-15.206,.3,"pale")
            p.box(s*(END+u)*.5,y+w+.063,U+.52,END-u,.129,1.06,"weatherboard")
            handrail(p,(s*u,15.126),(s*u,y+.03),U,.962,.83,"brushed")
            guard(c,s*u,(15.123+y)*.5,.08,y-15.123,U,1.123)


def shutter(p,left,right,y,n):
    w=right-left
    x=(left+right)*.5
    p.box(x,y+.157,(S+L)*.5,w,.058,L-S,"pane1")
    panes=round(w/.79)
    for j in range(panes):
        p.wall(left+(j+.5)*w/panes,y+.123,(S+L)*.5,
               w/panes-.039,L-S-.047,("pane2","pane3","pane2","pane1")[j%4])
    for j in range(1,n+1):
        p.cyl(left+j*w/(n+1),y-.052,S,.0127,L-S,"brushed",6)
    for j in (0.,.327,.669,1.):
        z=S+j*(L-S)
        p.box(x,y-.048,z,w,.063,.045,"brushed")
        if j<.986:p.box(x,y-.049,z+.067,w,.038,.017,"chrome")
    p.box(x,y-.042,S-.061,w+.012,.22,.071,"stone")


def coping(p,x,y,w,z):
    # Red roof tiles and the white ribbed strip directly below them.
    with p.at(x,y,0.):
        p.box(0,.464,z-.856,w,.791,.414,"weatherboard")
        k=round(w/.132)
        for j in range(k):
            u=(j+.5)*w/k-w*.5
            p.box(u,.05,z-.861,.037,.046,.398,"wall")
        angled(p,w,.427,.598,z-.652,"tile_maroon",.092)
        k=round(w/.188)
        for j in range(k):
            u=(j+.5)*w/k-w*.5
            p.tube((u,.0,z-.648),(u,.432,z-.052),.021,"rose_eave",7)
        for j in range(6):
            p.box(0,.085*j,z-.643+.119*j,w,.031,.022,"rose_band")
        p.box(0,.427,z-.047,w,.113,.102,"rose_eave")


def portal(c):
    with grid(c,"facade") as p:
        for side in (-1,1):
            # Two solid end bays beside the three openings.
            m=2.5*P*side
            p.box(m,F+.232,(t.Z+H-.826)*.5,P,.389,H-.824-t.Z,"weatherboard")
            guard(c,m,F+.23,P,.386,G,7.34)
            for j in (1,2,3):
                x=side*j*P
                p.box(x,F+.233,(G+H)*.5,W,.591,H-G,"pale")
                p.box(x,F+.211,H-.333,W+.034,.692,.653,"wall")
                guard(c,x,F+.237,W,.593,G,H-G)
            for x in (side*(P-.018),side*(3*P+.022)):
                # Slightly darker low plinth on the inner jambs.
                p.box(x,F+.22,G+.048,W+.014,.552,.126,"stone")
        p.block(-2*P,2*P,F+.072,F+.418,B,S,"weatherboard")
        p.block(-2*P,2*P,F+.071,F+.416,L,H-.765,"weatherboard")
        guard(c,0,F+.238,4*P,.348,B,H-B-.59)
        p.box(0,F+.204,B-.001,4*P,.367,.043,"stone")
        for a,b,n in ((-2*P,-P,27),(-P,P,60),(P,2*P,27)):
            shutter(p,a+W*.46,b-W*.46,F+.073,n)
        for a,b in ((-3,-2),(-2,-1),(-1,1),(1,2),(2,3)):
            coping(p,(a+b)*.5*P,F+.002,(b-a)*P-W+.039,H-.063)
        for s in (-1,1):
            for z in (G+1.,B,S,L):
                p.box(s*P*2.5,F+.031,z,P-W,.016,.014,"bracket")
            for j in range(4):
                p.box(s*P*2.5,F+.032,L+.191*j,P-W,.016,.016,"tile_grout")
        # Keep the well physically open. The air photo resolves the rear
        # edge of this central roof separately from the upper floor.
        p.block(-END,END,F+.409,18.436,H-.94,H-.708,"membrane")
        p.box(0,18.406,H-.58,2*END+.043,.158,.621,"wall")
        p.box(0,18.395,H-.257,2*END+.134,.246,.04,"granite")
    with grid(c,"letters",1) as p:
        sign(p,"双亭园",0,F+.048,(B+S)*.5,.988,"gilt",spacing=1.884,serif=True,thick=.082)
    with grid(c,"ceiling") as p:
        # Vestibule, bridge beams, open arch toward the trees inside.
        for b in (F+.663,14.967):
            p.box(0,b,(U-.318+B+.07)*.5,4*P,.241,U-.318-B-.07,"pale")
        p.box(0,14.228,G-.009,14.624,2.154,.018,"flag2")
        p.box(0,18.11,G-.069,12.184,5.61,.138,"flag3")
        p.block(-7.358,7.358,F+.202,16.03,t.Z-.351,G-.001,"granite")
        for side in (-1,1):
            x=side*P
            # Rear posts avoid the upper landing cut-out.
            p.box(x,15.017,(U+G-.18)*.5,.441,.381,U-G-.18,"wall")
            guard(c,x,15.017,.441,.381,G,U-G-.18)
            p.box(x,F+1.353,B+.336,.431,2.486,.677,"pale")
            p.box(x,14.673,H-2.166,.351,.422,2.794,"pale")
            p.box(0.61*x,F+1.35,U-.357,1.173,.174,.041,"tube_light")
            # Bear on the upper post, ending just inside the membrane.
            # Extending this profile past the slab put beams in the open sky.
            p.block(x-.195,x+.195,14.664,18.406,H-1.157,H-.789,"wall")
            for j in range(4):
                p.box(side*(1.197+j*1.324),F+1.711,G+.0007,.006,3.507,.0018,"shadowline")


def build(c,s):
    c.group(K,"双亭园 · 门楼与商业院落",ref="w89782149 · VR 2-02 / 2-08 / 2 / 2-10",xy=t.place(0.,19.))
    s.free(*t.place(0.,14.1),32.74,28.7,t.ANGLE)
    flights(c)
    street(c,s)
    portal(c)
    stairhall(c)
    import shuang_market as shops
    shops.wings(c,s)
    shops.corners(c)
    shops.market(c,s)
    import service_yard
    service_yard.build(c,s)
    import bike_street
    bike_street.build(c,s)
    import west_shops
    west_shops.build(c,s)
    import tree_lane
    tree_lane.build(c,s)
    cameras(c)


def cameras(c):
    def cam(key,title,origin,dest,lens):
        c.camera("Twin"+key,"双亭园 · "+title,t.station(*origin),t.station(*dest),lens)
    cam("Steps","街沿五级",(-.456,-3.704,t.Z+1.53),(0.,9.673,G+.336),17.194)
    cam("Front","前场正视",(0.,-6.625,t.Z+1.623),(0.,F,G+2.685),22.827)
    cam("Letter","金字与窗棂",(-.285,3.451,t.PAD+1.66),(0.,F,B+1.227),24.851)
    cam("Garden","西侧斜梯",(8.974,5.478,t.PAD+1.66),(5.03,10.755,G+.468),18.652)
    cam("Across","两侧折梯",(-3.073,3.125,t.PAD+1.66),(3.4,8.247,G+1.49),18.84)
    cam("Rise","门内分流推定",(-.032,10.62,G+1.664),(0.,19.,t.MID+.732),18.016)
    cam("Fork","双分梯推定",(0.,14.23,G+1.65),(0.,18.17,t.MID+.691),15.666)
    cam("Out","由内向外推定",(-.357,17.311,G+3.421),(0.,12.4,G+.195),18.354)
    cam("Turn","上廊向东推定",(4.399,18.864,U+1.623),(-2.522,19.,U-.818),16.887)
    cam("Yard","围合院落上空",(-18.46,31.66,23.17),(0.,17.83,U),21.147)
    cam("Roof","斜向鸟瞰",(17.883,-19.601,31.618),(0.,12.7,G),28.31)
    c.camera("TwinOrtho","双亭园 · 门楼正立面",t.station(0.,-14.877,9.313),
             t.station(0.,F,9.313),ortho=31.474)
    # The entrance is diagonal. Keep the other four views parallel to
    # the campus axes and show both low annexes against the rear tower.
    for key,title,dx,dy,width in (("South","南",0.,-68.,91.456),("North","北",0.,68.,91.456),
                                  ("East","东",74.,0.,74.78),("West","西",-74.,0.,74.78)):
        cx,cy,z=-316.81,-161.184,10.657
        c.camera("Twin"+key+"Ortho","双亭园 · "+title+"立面",
                 (cx+dx,cy+dy,z),(cx,cy,z),ortho=width)
