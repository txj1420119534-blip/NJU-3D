"""Art compound, based on school VR 2-15 and the footprints in survey/art.py.

The east garden and through gallery can be crossed on foot. The western
court, kiln and auxiliary façades rely on lower-confidence generalizations.
"""
from math import pi,cos,sin
from random import Random

from details import stairs,sign

GRADE=-2.02
PAVING=-1.937
CENTER=-354.25
GALLERY=-258.05


def roof(p,t,x,y,z,w,d,h,detail=False):
    """Gabled grey tile roof with rolled ridges and curved eaves."""
    w2=w*.5;d2=d*.5
    def crest(v):return z+h*(1-v)**1.42
    def turn(u):return min(1,max(0,(abs(u)/w2-.80)/.20))**2
    for side in (-1,1):
        for j in range(5):
            t0=j/5;t1=(j+1)/5
            # Segment near ends so raised eaves do not pull the roof centre.
            for u,v in zip([-w2,-w2*.90,-w2*.8,w2*.8,w2*.90],
                           [-w2*.9,-w2*.8,w2*.8,w2*.90,w2]):
                coords=[(x+k,y+side*q*d2,crest(q)+.103*q*turn(k))
                        for k,q in ((u,t0),(v,t0),(v,t1),(u,t1))]
                p.panel(coords if side>0 else coords[::-1],"slate")
                low=[(a,b,c-.108) for a,b,c in coords]
                p.panel(low[::-1] if side>0 else low,"shade")
                if j==4:
                    p.tube(coords[2],coords[3],.086,"dark",6)
            for u in (-w2,w2):
                a=(x+u,y+side*d2*t0,crest(t0)+.103*t0)
                b=(x+u,y+side*d2*t1,crest(t1)+.103*t1)
                p.tube(a,b,.113,"ink",7)
        count=max(6,round(w/(.214 if detail else .379)))
        # Ribs follow each slope instead of intersecting a horizontal plane.
        for i in range(count):
            u=w*((i+.5)/count-.5)
            points=[(x+u,y+side*d2*q,crest(q)+.103*q*turn(u)+.008)
                    for q in (0,.4,.8,1)]
            for a,b in zip(points,points[1:]):
                t.tube(a,b,.052 if detail else .073,"rail" if i%5==1 else "dark",5)
            if detail:
                a=points[-1]
                t.tube(a,(a[0],a[1]+side*.056,a[2]-.01),.075,"slate",7)
        p.box(x,y+side*(d2-.12),z-.108,w,.155,.159,"wood")
    p.box(x,y,z+h+.055,w+.23,.238,.227,"dark")
    p.tube((x-w2-.14,y,z+h+.203),(x+w2+.14,y,z+h+.203),.087,"rail",7)
    for i in (-1,1):
        p.box(x+i*w2,y,z+h+.153,.247,.314,.333,"slate")
        t.tube((x+i*(w2-.3),y,z+h+.197),(x+i*(w2+.192),y,z+h+.458),.09,"dark",6)


def window(p,t,u,z,b=1.97,height=1.62):
    p.box(u,-.047,z,b+.188,.204,height+.24,"slate")
    p.box(u,-.147,z,b,.115,height,"wood")
    p.wall(u,-.211,z,b-.097,height-.094,"pane2")
    t.box(u,-.231,z,.059,.075,height-.038,"mahogany")
    t.box(u,-.233,z+.27,.95*b,.069,.052,"iron")
    t.box(u,-.071,z-height/2-.076,b+.27,.409,.069,"stone")
    t.box(u,-.109,z+height/2+.071,b+.23,.427,.089,"shade")


def wing(c,key,x,y,w,d,z=GRADE,h=7.34,n=2,office=False,salon=False,side=True):
    p=c.part(key,"body")
    t=c.part(key,"fittings",1)
    if not office:c.obstacle(key,x,y,w,d,z,h)
    with p.at(x,y,z),t.at(x,y,z):
        p.box(0,0,-.572,w+.18,d+.18,1.38,"socle")
        if office:
            # Clear the first 4.8 m behind the moon gate. The vestibule
            # depth and furniture are a study, not a surveyed interior.
            centre=-241-x
            for u,v in ((-w*.5,centre-2.369),(centre+2.369,w*.5)):
                p.box((u+v)*.5,0,h*.5,v-u,d,h,"pearl")
                p.box((u+v)*.5,0,.628,v-u,d+.15,1.268,"shade")
                p.box((u+v)*.5,0,1.244,v-u,d+.23,.095,"stone")
                c.obstacle(key,x+(u+v)*.5,y,v-u,d,z,h)
            p.block(centre-2.369,centre+2.369,-d*.5,d*.5,3.62,h,"pearl")
            p.block(centre-2.369,centre+2.369,-d*.5,d*.5,-.03,.659,"stone")
            p.block(centre-2.369,centre+2.369,-.61,d*.5,.659,3.62,"interior")
            c.obstacle(key,-241,y+2.361,4.738,d/2+.61,z,3.62)
            t.box(centre,-.685,1.967,1.95,.108,2.617,"wood")
            for i in (-1,1):
                t.box(centre+i*.46,-.749,1.963,.868,.078,2.412,"mahogany")
                t.box(centre+i*.46,-.797,2.213,.611,.049,.486,"pane0")
                t.cyl(centre+i*.123,-.867,1.79,.023,.519,"chrome",6)
                t.cyl(centre+i*.781,-2.762,3.568,.142,.079,"beam",9)
            for j in range(6):t.box(centre,-5.31+j*.749,.668,4.67,.024,.014,"smoke")
        else:
            p.box(0,0,h*.5,w,d,h,"pearl")
            p.box(0,0,.628,w+.15,d+.15,1.268,"shade")
            p.box(0,0,1.244,w+.228,d+.23,.095,"stone")
        p.box(0,0,h-.097,w+.404,d+.408,.172,"wall")
        turn=d>w
        if turn:
            a,b=d,w
        else:
            a,b=w,d
        with p.at(0,0,0,pi/2 if turn else 0),t.at(0,0,0,pi/2 if turn else 0):
            rise=min(2.69,b*.217)
            for side0 in (-1,1):
                def gable(v):return h+rise*(1-abs(v)/(b*.5+.592))**1.42
                for i in range(-4,4):
                    u=b*i/8;v=b*(i+1)/8
                    p.box(side0*(a-.11)/2,(u+v)/2,h+(min(gable(u),gable(v))-h)*.5,
                          .193,v-u,min(gable(u),gable(v))-h,"pearl")
                    coords=[(side0*a/2,k,q) for k,q in
                            ((u,h-.021),(v,h-.021),(v,gable(v)),(u,gable(u)))]
                    p.panel(coords if side0>0 else coords[::-1],"pearl")
            roof(p,t,0,0,h+.058,a+1.1,b+1.19,rise,office or salon)
        for edge in range(4):
            span,r=(d,w) if edge%2 else (w,d)
            angle=edge*pi/2
            with p.at(sin(angle)*r*.5,-cos(angle)*r*.5,0,angle),t.at(sin(angle)*r*.5,-cos(angle)*r*.5,0,angle):
                if salon and edge==3:
                    window(p,t,0,5.38,1.86)
                    p.box(0,-.146,1.674,2.018,.253,2.705,"mahogany")
                    p.box(0,-.297,1.69,1.697,.104,2.43,"dark")
                    for q in (-1,1):p.cyl(q*1.379,-1.338,.407,.154,2.646,"rust",9)
                    with p.at(0,-.882,0,pi/2),t.at(0,-.882,0,pi/2):
                        roof(p,t,0,0,3.057,2.21,3.767,.67,True)
                    stairs(t,0,-2.257,.061,3.46,3,tread=.26,rise=.122,curbs=False)
                    continue
                if not side and edge in (1,3):continue
                count=max(2,round(span/4.478))
                for j in range(count):
                    u=((j+.5)/count-.5)*span
                    for k in range(n):
                        if office and edge==0 and k==0 and abs(x+u+241)<4.71:continue
                        window(p,t,u,2.183+k*3.362,min(span/count*.566,2.16))
                for q in (-1,1):
                    u=q*(span/2-.617)
                    t.cyl(u,-.163,.066,.053,h-.144,"seam",6)
                    for k in range(4):t.cyl(u,-.163,.416+k*1.899,.062,.052,"slate",6)
                    t.tube((u,-.16,.177),(u,-.323,.102),.057,"seam",6)
        if salon:
            for q in (-1,1):
                p.box(-9.8,q*(d/2+.332),.986,.827,.506,1.883,"pale")
                for k in range(10):
                    t.box(-9.8,q*(d/2+.594),.51+k*.128,.731,.042,.047,"shade")


def meander(t,x,y,z,w,h,mat):
    # Narrow repeated fret under the upper gallery beam.
    count=max(1,round(w/.51))
    b=w/count
    for i in range(count):
        u=x-w/2+b*(i+.5)
        t.box(u,y,z+.366*h,b,.068,.047,mat)
        t.box(u,y,z-.35*h,b,.068,.047,mat)
        for q in (-1,1):
            t.box(u+q*b*.235,y,z+q*h*.103,.046,.069,h*.451,mat)
            t.box(u+q*b*.34,y,z-q*h*.104,.263*b,.069,.043,mat)


def lion(p,x,y,z,side):
    with p.at(x,y,z,side*.17):
        p.box(0,0,.194,.469,.468,.406,"stone")
        p.box(0,0,.447,.496,.493,.121,"granite")
        p.oval(0,.013,.719,.187,.184,.252,"sandstone",9,4)
        p.oval(0,-.047,.944,.183,.176,.169,"granite",9,4)
        for j in (-1,1):
            p.oval(j*.124,-.033,1.052,.075,.062,.069,"stone",7,3)
            p.oval(j*.112,-.16,.634,.046,.078,.14,"sandstone",7,3)
        p.oval(0,-.187,.89,.112,.082,.069,"stone",7,3)


def gallery(c,key):
    """Two-storey open breezeway connecting the A and B wings."""
    p=c.part(key,"gallery")
    t=c.part(key,"fretwork",1)
    with p.at(GALLERY,CENTER,PAVING,pi/2),t.at(GALLERY,CENTER,PAVING,pi/2):
        p.box(0,0,.177,22.11,7.188,.395,"granite")
        p.box(0,0,3.719,22.023,7.187,.326,"stone")
        p.box(0,0,.377,22.07,7.176,.006,"joint")
        for j in range(9):
            for i in range(-13,14):
                t.top(i*.815,(j-4)*.797,.386,.806,.788,"flag"+str((i*i+5*j)%4))
        roof(p,t,0,0,7.004,23.81,8.71,1.559,True)
        stations=(-10.642,-7.227,-3.891,-2.399,2.399,3.891,7.227,10.642)
        for q in (-1,1):
            with p.at(0,0,0,0 if q<0 else pi),t.at(0,0,0,0 if q<0 else pi):
                p.box(0,-3.385,3.597,21.94,.36,.431,"rust")
                p.box(0,-3.42,6.829,21.98,.297,.379,"mahogany")
                for u in stations:
                    central=abs(u)<3
                    p.cyl(u,-3.328,.392,.185 if not central else .232,6.551,"rust",14)
                    p.cyl(u,-3.328,.241,.259,.437,"slate",10)
                    p.cyl(u,-3.328,.661,.256,.074,"stone",10)
                    for h in (3.247,6.448):
                        t.box(u,-3.291,h,.517,.517,.116,"brick")
                        t.box(u,-3.343,h+.145,.706,.683,.139,"mahogany")
                        t.box(u,-3.36,h+.248,.884,.81,.089,"rust")
                    x,y,_=p.pos(u,-3.328,0)
                    c.obstacle(key,x,y,.414,.414,PAVING+.372,6.617)
                for u,v in zip(stations,stations[1:]):
                    k=(u+v)/2
                    p.box(k,-3.34,4.062,v-u-.16,.158,.361,"stone")
                    t.box(k,-3.369,4.773,v-u-.203,.193,.096,"rust")
                    if abs(k)>1.7:
                        meander(t,k,-3.38,4.49,v-u-.269,.589,"rust")
                        p.box(k,-3.38,.676,v-u-.161,.216,.14,"wood")
                        t.box(k,-3.379,1.135,v-u-.166,.107,.087,"mahogany")
                        for j in range(5):
                            t.box(k+(j-2)*(v-u-.35)/5,-3.379,.919,.051,.069,.439,"rust")
                    for level in (3.17,6.516):
                        meander(t,k,-3.389,level,v-u-.244,.411,"mahogany")
                for i in range(-31,32):
                    t.box(i*.34,-3.784,6.917,.129,1.013,.157,"rust")
                stairs(p,0,-4.589,0,4.076,3,tread=.333,rise=.125,curbs=False)
                for i in (-1,1):lion(t,i*2.143,-4.109,.005,i)
                p.box(0,-3.616,4.129,4.371,.133,1.077,"mahogany")
                p.box(0,-3.689,4.129,4.199,.063,.943,"wood")
                sign(t,"美為道原",0,-3.728,4.117,.709,"frost",spacing=1.36,serif=True,thick=.025)
                for u in (-2.406,2.406):
                    p.box(u,-3.537,1.997,.247,.095,2.219,"iron")
        for u in stations:
            t.box(u,0,6.862,.182,7.896,.194,"rust")
            t.box(u,0,3.471,.211,6.886,.214,"mahogany")
        for j in range(-7,8):
            t.box(0,j*.437,3.539,21.111,.066,.162,"timber")


def moon(c,key):
    """Circular facing and recessed doorway, porch with carved side screens."""
    p=c.part(key,"portal")
    t=c.part(key,"portal_trim",1)
    with p.at(-241,-339.54,PAVING),t.at(-241,-339.54,PAVING):
        # Model the recess as a real circular surround with a deep centre.
        # A semicircle sprung from a straight threshold. The inside is
        # geometrically open. Narrow, dark cheeks imply the lower arc.
        p.arch(0,-.191,.508,6.349,.406,3.214,1.291,2.921,"pale",36,rise=1.322)
        for i in range(48):
            a=2*pi*i/48;b=2*pi*(i+1)/48
            x,z=1.454*cos(a),1.804+1.327*sin(a)
            u,v=1.454*cos(b),1.804+1.327*sin(b)
            t.tube((x,-.426,z),(u,-.426,v),.043,"leather",6)
        # A pair of dark radial cheeks with an open central rectangle.
        for i in range(-11,11):
            z=1.803+i*.11
            def span(h):return max(.819,1.448*max(0.,1.-((h-1.805)/1.323)**2)**.5)
            for sign0 in (-1,1):
                coords=[(sign0*k,-.409,h) for k,h in
                        ((.812,z),(span(z),z),(span(z+.11),z+.11),(.812,z+.11))]
                t.panel(coords if sign0>0 else coords[::-1],"ink")
        p.box(0,-.454,3.045,1.853,.129,.292,"ink")
        c.obstacle(key,-239.417,-339.749,1.504,.424,PAVING+.51,2.96)
        c.obstacle(key,-242.583,-339.749,1.504,.424,PAVING+.51,2.96)
        for i in (-1,1):
            p.cyl(i*2.453,-2.113,.607,.18,3.16,"rust",14)
            p.cyl(i*2.453,-2.113,.586,.252,.223,"slate",10)
            for j in range(5):
                t.box(i*(2.662+.147*j),-2.104,1.949,.039,.067,2.642,"rust")
            for j in range(13):t.box(i*2.958,-2.115,.68+j*.221,.799,.061,.033,"rust")
            p.box(i*3.422,-1.249,2.097,.237,2.121,2.934,"rust")
            for j in range(8):t.box(i*3.393,-.337-.22*j,2.041,.126,.046,2.69,"mahogany")
            p.box(i*.859,-.58,1.613,.133,.104,2.26,"wood")
            t.box(i*.782,-.634,1.524,.038,.049,.529,"chrome")
        p.box(0,-2.181,3.489,7.145,.29,.229,"mahogany")
        p.box(0,-2.332,3.211,3.129,.154,.639,"mahogany")
        sign(t,"正公行德",0,-2.422,3.195,.477,"sky_glass",serif=True,spacing=1.4,thick=.024)
        p.box(-1.967,-.448,2.727,.706,.107,.528,"red")
        sign(t,"A", -1.96,-.507,2.747,.346,"ivory",thick=.022)
        roof(p,t,0,-1.271,3.667,7.746,3.59,.849,True)
        stairs(p,0,-3.689,0,5.796,4,tread=.348,rise=.144)
        p.box(0,-1.173,.247,6.74,2.387,.658,"slate")
        # Long access ramp indicated at the right in 2-15_l.
        a=(3.393,-1.05,.574);b=(10.27,-1.05,.011)
        p.panel([(a[0],-1.902,a[2]),(b[0],-1.902,b[2]),
                 (b[0],-.198,b[2]),(a[0],-.198,a[2])],"stair")
        for y in (-1.902,-.198):
            t.tube((a[0],y,1.413),(b[0],y,.85),.042,"rail")
            t.tube((a[0],y,.942),(b[0],y,.379),.036,"rail")
            p.panel([(a[0],y,-.116),(b[0],y,-.116),(b[0],y,b[2]),(a[0],y,a[2])],"slate")
            for j in range(10):t.cyl(a[0]+j*.7641,y,.573-j*.0625,.031,.863,"rail",6)


def south_gate(c):
    key=c.group("porch","艺术区门楼",ref="w593198422 · VR 2-15_r",xy=(-241,-373))
    p=c.part(key,"posts")
    t=c.part(key,"cap_tiles",1)
    with p.at(-241,-373,PAVING),t.at(-241,-373,PAVING):
        for sign0 in (-1,1):
            u=2.562*sign0
            p.box(u,0,2.096,1.086,3.768,4.241,"shade")
            p.box(u,0,.274,1.269,3.976,.62,"slate")
            p.box(u,0,3.904,1.249,3.961,.308,"granite")
            c.obstacle(key,u-241,-373,1.169,3.961,PAVING,4.139)
            for j in range(19):
                for k in (-1,1):t.wall(u,k*1.894,.663+j*.169,1.091,.021,"slate")
            for j in range(5):
                t.box(u+sign0*(1.389+j*1.614),0,1.21,1.608,.327,2.39,"wall")
                t.box(u+sign0*(1.389+j*1.614),0,2.427,1.619,.569,.172,"dark")
        p.box(0,0,3.788,6.178,3.758,.768,"shade")
        p.box(0,0,4.143,6.763,4.167,.173,"slate")
        roof(p,t,0,0,4.294,7.007,4.65,.919,True)


def path(c,s,key):
    p=c.part(key,"garden_walk")
    t=c.part(key,"brickwork",1)
    s.free(-268,-354,137,53)
    # Map tie w593198432 wraps around the western wing. The east through
    # axis uses the better-fitting panorama hypothesis from survey/art.py.
    s.road("艺术楼西庭", [(-325.45,-321.88),(-325.61,-333.78),(-318.03,-341.63),
                        (-312.34,-345.86),(-302.45,-350.13),(-298.55,-351.36),
                        (-292.53,-351.41),(-291.01,-348.42),(-285.26,-344.88),
                        (-269.02,-345.31),(-264.86,-351.32),(-262.83,-354.25)],
           1.717,"walk",False,offset=.08)
    s.road("陶艺工作室东", [(-325.61,-333.78),(-326.13,-370.23),(-326.27,-387.90)],
           2.13,"walk",False,offset=.083)
    s.road("艺术楼入口",[(-241,-389),(-241,-374.96),(-241,-343.4)],3.72,"walk",False,offset=.069)
    s.road("艺术楼廊下",[(-241,CENTER),(-296.43,CENTER)],3.44,"walk",False,offset=.071)
    r=Random(2047)
    # Nadir joint estimate from survey/brick.py. The 5:1 ratio is a
    # working hypothesis from the visible ends, not a measured brick size.
    module=.045
    diagonal=module/2**.5
    start=1.335
    rows=48
    outer=start+rows*diagonal
    brick=["bluebrick"+str(i) for i in range(5)]
    flag=["flag"+str(i) for i in range(4)]
    with p.at(-241,-375,PAVING),t.at(-241,-375,PAVING):
        p.box(0,16.81,-.083,2*outer+.138,33.67,.158,"joint")
        for j in range(46):
            for i in range(3):
                p.top((i-1)*.838,(j+.5)*.725,.001,.829,.716,r.choice(flag))
        for q in (-1,1):
            p.box(q*1.293,16.718,.007,.067,33.391,.016,"bluebrick3")
            p.box(q*(outer+.035),16.718,.007,.061,33.391,.019,"granite_wet")
            # Each group of ten diagonals accommodates five horizontal
            # runs and five vertical runs. All seams stay in the same plane.
            for u in range(554):
                for v in range(-5-u,rows-u):
                    phase=(u-v)%10
                    if phase==0:a,b=5,1
                    elif phase==9:a,b=1,5
                    else:continue
                    y=(u-v)*diagonal
                    if y<.176 or y>33.176:continue
                    coords=[(q*(start+(u+du+v+dv)*diagonal),(u+du-v-dv)*diagonal,.007)
                            for du,dv in ((.044,.044),(a-.044,.044),(a-.044,b-.044),(.044,b-.044))]
                    # Trim the end bricks against each straight kerb. An
                    # omitted partial brick leaves a visible sawtooth gap.
                    if u+v<0 or u+v>rows-6:
                        for edge,sense in ((start,1),(outer,-1)):
                            trimmed=[]
                            for before,after in zip(coords[-1:]+coords,coords):
                                prev=(q*before[0]-edge)*sense
                                now=(q*after[0]-edge)*sense
                                if prev*now<0 and min(abs(prev),abs(now))>1e-7:
                                    alpha=prev/(prev-now)
                                    trimmed.append((q*edge,before[1]+(after[1]-before[1])*alpha,.007))
                                if now>=-1e-7:trimmed.append(after)
                            coords=trimmed
                    if len(coords)>=3:t.panel(coords[::-1] if q>0 else coords,r.choice(brick))
            # A few grass shoots in the shaded mortar around the borders.
            for j in range(178):
                u=q*(r.choice((start,outer))+.046*r.uniform(-1,1))
                v=r.uniform(.27,33.12)
                h=r.uniform(.019,.079)
                t.panel([(u,v,.006),(u+.013,v,.006),(u+.041,v+.013,h)],"hedge")
        # Remnants of inset garden pavers. In the reference these are
        # broken lines across the lawn, not a broad additional terrace.
        for j in range(21):
            x=3.113+j*.53
            y=17.07-j*.116
            if j in (5,9,10,19):continue
            with t.at(x,y,-.111,-.215+r.uniform(-.049,.056)):
                t.box(0,0,r.uniform(-.008,.008),.443,.251,.079,r.choice(brick))
    for x,y,span in ((-247.946,CENTER,8.01),(-280.02,CENTER,35.04)):
        p.box(x,y,PAVING-.073,span,3.519,.171,"joint")
        count=round(span/.287)
        for j in range(count):
            for i in range(13):
                t.top(x-span/2+(j+.5)*span/count,y+(i-6)*.268,PAVING+.021,
                      span/count-.011,.258,r.choice(brick))
    for x,y,yaw in [(-229.5,-361.2,-.218),(-271.7,-348.9,-.17)]:
        t.cyl(x,y,PAVING-.078,.284,.669,"slate",9)
        t.cyl(x,y,PAVING+.557,.659,.098,"granite",14)
        for j in range(4):
            a=yaw+j*pi/2
            u=x+.883*cos(a);v=y+.883*sin(a)
            t.cyl(u,v,PAVING-.081,.167,.413,"shade",8)
            t.cyl(u,v,PAVING+.315,.259,.087,"granite",11)
    for x,y,k in [(-234.1,-360.4,.57),(-232.8,-359.1,.22),(-231.17,-356.48,1.04),(-245.7,-362.06,.283),
                  (-266.4,-358.72,.62),(-289.76,-344.14,1.1)]:
        t.oval(x,y,GRADE+.348*k,.367*k,.321*k,.707*k,"rock",7,4,r,.286)
    for x,y in [(-249.11,-349.64),(-225.64,-351.2),(-234.92,-344.44),(-286.69,-363)]:
        t.frustum(x,y,GRADE,.229,.184,.841,"porcelain",12)
        t.cyl(x,y,GRADE+.791,.206,.103,"blue",12)
        t.frustum(x,y,GRADE+.853,.145,.114,.337,"frost",12)
        t.oval(x,y,GRADE+1.226,.411,.36,.37,"hedge",7,4,r,.22)


def maple(p,r):
    """Slender whitewashed courtyard trees with visible forks and branchlets."""
    low=(.092,-.078,.966)
    fork=(.073,.178,2.237)
    p.tube((0,0,-.271),low,.198,"whitewash",8,end=.145)
    p.tube(low,fork,.146,"bark",8,end=.121)
    for a in (0,1.263,2.561,4.14,5.05):
        p.tube((.051,-.048,.278),(.39*sin(a),.386*cos(a),-.11),.116,"whitewash",6,end=.026)
    def limb(origin,direction,radius,length,angle,depth):
        u,v,w=origin
        dx=length*sin(angle)*cos(direction)
        dy=length*sin(angle)*sin(direction)
        dz=length*cos(angle)
        mid=(u+dx*.441+.048,v+dy*.473-.036,w+dz*.548)
        end=(u+dx,v+dy,w+dz)
        p.tube(origin,mid,radius,"bark",5,end=.801*radius)
        p.tube(mid,end,.822*radius,"bark",5,end=.689*radius)
        if depth>0:
            limb(end,direction+r.uniform(-.387,.341),radius*.702,length*.756,
                 r.uniform(.128,.921),depth-1)
            limb(mid,direction+r.choice((-1,1))*r.uniform(.467,1.873),radius*.584,length*.807,
                 r.uniform(.55,1.27),depth-1)
        else:
            # Open sprays at branch tips rather than an opaque crown. The
            # VR is leafless and the September lighting study has leaves.
            for i in range(5):
                d=direction+i*2.399
                tip=(end[0]+.344*cos(d),end[1]+.35*sin(d),end[2]+r.uniform(-.056,.497))
                p.tube(end,tip,.009,"bark",4,end=.004)
                for j in range(5):
                    az=d+j*1.34
                    size=r.uniform(.12,.211)
                    x=tip[0]+.021*j*cos(d)
                    y=tip[1]+.027*j*sin(d)
                    z=tip[2]-.024*j
                    dx,dy=size*cos(az),size*sin(az)
                    shade="leaf4_"+str(r.randrange(1,5))
                    p.panel([(x,y,z),(x+dx*.39+dy*.27,y+dy*.39-dx*.27,z+.056),
                             (x+dx,y+dy,z-.018),(x+dx*.4-dy*.27,y+dy*.4+dx*.27,z+.038)],shade)
    for i in range(6):
        a=i*2.399
        limb(fork,a,r.uniform(.068,.106),r.uniform(1.593,2.491),r.uniform(.161,1.04),4)


def plant(n):
    # A few trees are intentionally anchored inside this reserved courtyard.
    from landscape import bamboo
    original=n.r
    r=n.r=Random(22211)
    for i,(x,y,k) in enumerate([
        (-247.27,-365.79,.838),(-249.13,-361.44,.659),(-249.28,-364.49,.714),
        (-247.92,-348.85,.918),(-235.97,-349.08,.893),(-238.0,-365.42,.773),
        (-235.26,-366.8,.672),(-230.36,-368.59,.627),(-226.26,-349.28,.986),
        (-283.18,-360.99,1.147),(-272.43,-347.06,.793),(-293.32,-346.81,1.08),
    ]):
        if i in (0,1,3,4,5,6,7):
            p=n.asset(n.grove,"courtmaple_4_0_0",maple)
            n.use(p,x,y,n.s.z(x,y)-.024,k)
        else:n.tree(x,y,k,i%3,True,False,True)
    for i in range(28):
        x=-222.14+r.uniform(-.611,2.868)
        y=-359.89+i*.63+r.uniform(-.541,.48)
        if i%5==3:n.tree(x,y,r.uniform(.55,.78),0,False,True,True)
        p=n.asset(n.bamboo,"clump"+str(i%3),bamboo)
        n.use(p,x,y,n.s.z(x,y),r.uniform(.84,1.39))
    for i in range(20):
        n.shrub(-223.153+r.uniform(-.172,.096),-359.38+i*.883,r.uniform(.669,.802))
    for i in range(9):
        n.shrub(-251.37 if i%2 else -250.61,-359.1-.991*i,.938)
        n.shrub(-251.19 if i%2 else -250.43,-350.23+.833*i,.837)
    n.r=original


def precinct(c,s):
    key=c.group("atelier","艺术楼 · 院落",ref="w89782164 · VR 2-04_b / 2-15",xy=(-269,-356))
    wing(c,key,-248.81,-334.19,48.13,10.681,office=True)
    wing(c,key,-273.48,-337.579,22.857,10.802)
    wing(c,key,-286.98,-372.556,65.19,14.193)
    wing(c,key,-311.659,-358.729,15.69,13.624)
    wing(c,key,-300.899,-360.509,6.61,10.288,h=4.12,n=1)
    gallery(c,key)
    moon(c,key)
    path(c,s,key)
    south_gate(c)
    key=c.group("salon","艺术沙龙",ref="w473604010 · VR 2-15_f",xy=(-206.581,-370.209))
    wing(c,key,-206.581,-370.209,24.076,16.64,salon=True)
    key=c.group("kiln","陶艺工作室",ref="w593198423",xy=(-349,-367))
    wing(c,key,-346.61,-373.54,29.759,12.413)
    wing(c,key,-355.72,-361.339,11.585,12.02)
    wing(c,key,-349.94,-356.58,15.019,11.263)
    key=c.group("power","配电附房",ref="w593198424",xy=(-349,-336))
    wing(c,key,-349.0,-336.348,37.04,20.217,h=4.21,n=1)
