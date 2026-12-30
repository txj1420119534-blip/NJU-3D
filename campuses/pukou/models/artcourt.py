"""Art compound, based on school VR 2-15, 2-04_b and survey/atelier_fit.py.

The east garden and through gallery can be crossed on foot. The western
court, kiln and auxiliary façades rely on lower-confidence generalizations.
"""
from math import pi,cos,sin
from random import Random

from details import stairs,sign

from atelier import (GRADE,PAVING,CENTER,GALLERY,SALON_X,SALON_Y,SALON_RISE,
                     SALON_STEP,SALON_DECK,SALON_TOE)
from arts_gallery import gallery
from arts_moon import moon


def roof(p,t,x,y,z,w,d,h,detail=False,lift=.103):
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
                coords=[(x+k,y+side*q*d2,crest(q)+lift*q*turn(k))
                        for k,q in ((u,t0),(v,t0),(v,t1),(u,t1))]
                p.panel(coords if side>0 else coords[::-1],"slate")
                low=[(a,b,c-.108) for a,b,c in coords]
                p.panel(low[::-1] if side>0 else low,"shade")
                if j==4:
                    p.tube(coords[2],coords[3],.086,"dark",6)
            for u in (-w2,w2):
                a=(x+u,y+side*d2*t0,crest(t0)+lift*t0)
                b=(x+u,y+side*d2*t1,crest(t1)+lift*t1)
                p.tube(a,b,.113,"ink",7)
        count=max(6,round(w/(.214 if detail else .379)))
        # Ribs follow each slope instead of intersecting a horizontal plane.
        for i in range(count):
            u=w*((i+.5)/count-.5)
            points=[(x+u,y+side*d2*q,crest(q)+lift*q*turn(u)+.008)
                    for q in (0,.4,.8,1)]
            for a,b in zip(points,points[1:]):
                t.tube(a,b,.052 if detail else .073,"rail" if i%5==1 else "dark",5)
            if detail:
                a=points[-1]
                t.tube(a,(a[0],a[1]+side*.056,a[2]-.01),.075,"slate",7)
        for u,v in zip((-1,-.92,-.8,.8,.92),(-.92,-.8,.8,.92,1)):
            a,b=u*w2,v*w2
            t0=(x+a,y+side*(d2-.12),z+lift*turn(a)-.108)
            t1=(x+b,y+side*(d2-.12),z+lift*turn(b)-.108)
            p.tube(t0,t1,.102,"wood",8)
        if lift>.25:
            for q in (-1,1):
                # A returned edge, not a straight ridge across the wings.
                points=[(x+q*(w2+.17*(v-.7)),y+side*d2*v,
                        crest(v)+lift*v+.16+.33*max(0.,(v-.8)/.2)**2)
                        for v in (0,.24,.6,.83,.9,.96,1.)]
                for a,b in zip(points,points[1:]):t.tube(a,b,.08,"slate",9)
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


def wing(c,key,x,y,w,d,z=GRADE,h=7.34,n=2,office=False,salon=False,side=True,
         flat=False,oculus=False,covered=False):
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
                # Wrap the offset plinth and coping around each end.
                # Avoid a coplanar band on the visible west gable.
                end=-1 if u<centre else 1
                p.box((u+v)*.5+end*.0375,0,.628,v-u+.075,d+.15,1.268,"shade")
                p.box((u+v)*.5+end*.0575,0,1.244,v-u+.115,d+.23,.095,"stone")
                c.obstacle(key,x+(u+v)*.5,y,v-u,d,z,h)
            p.block(centre-2.369,centre+2.369,-d*.5,d*.5,3.816,h,"pearl")
            p.block(centre-2.369,centre+2.369,-d*.5,d*.5,-.03,.803,"stone")
            p.block(centre-2.369,centre+2.369,-.61,d*.5,.803,3.816,"interior")
            c.obstacle(key,-241,y+2.361,4.738,d/2+.61,z,3.816)
            t.box(centre,-.685,2.113,1.95,.108,2.617,"wood")
            for i in (-1,1):
                t.box(centre+i*.46,-.749,2.109,.868,.078,2.412,"mahogany")
                t.box(centre+i*.46,-.797,2.359,.611,.049,.486,"pane0")
                t.cyl(centre+i*.123,-.867,1.79,.023,.519,"chrome",6)
                t.cyl(centre+i*.781,-2.762,3.763,.142,.079,"beam",9)
            for j in range(7):
                t.box(centre,-5.31+j*.749,.806,4.67,.014,.009,"smoke")
            for side0 in (-1,1):
                t.box(centre+side0*2.303,-2.97,.907,.127,4.67,.208,"slate")
                # Side panels and a pair of benches in the unmeasured vestibule.
                t.box(centre+side0*2.326,-3.057,2.703,.071,2.48,.878,"wood")
                t.box(centre+side0*2.275,-3.057,2.703,.05,2.377,.769,"wheat")
                for i in range(3):
                    t.box(centre+side0*2.224,-3.81+i*.765,2.75,.035,.48,.566,"shell")
                t.box(centre+side0*2.027,-2.911,1.247,.498,2.023,.079,"wood")
                for i in (-1,1):
                    t.box(centre+side0*2.027,-2.91+i*.842,1.014,.384,.086,.41,"iron")
                c.obstacle(key,-241+side0*2.039,y-2.91,.46,2.02,z+.802,.49)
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
            rise=3.813 if office else 3.602 if salon else min(2.91,b*.223)
            for side0 in (() if flat else (-1,1)):
                def gable(v):return h+rise*(1-abs(v)/(b*.5+.592))**1.42
                for i in range(-4,4):
                    u=b*i/8;v=b*(i+1)/8
                    p.box(side0*(a-.11)/2,(u+v)/2,h+(min(gable(u),gable(v))-h)*.5,
                          .193,v-u,min(gable(u),gable(v))-h,"pearl")
                    coords=[(side0*a/2,k,q) for k,q in
                            ((u,h-.021),(v,h-.021),(v,gable(v)),(u,gable(u)))]
                    p.panel(coords if side0>0 else coords[::-1],"pearl")
                if oculus:
                    for depth,radius,mat in ((.082,.488,"pale"),(.139,.416,"ink")):
                        t.tube((side0*a*.5,0,h+1.042),(side0*(a*.5+depth),0,h+1.042),
                               radius,mat,24)
                    for j in (-1,0,1):
                        t.box(side0*(a*.5+.153),j*.193,h+1.042,.041,.026,.785-.08*abs(j),"wood")
                    t.box(side0*(a*.5+.156),0,h+1.042,.044,.784,.039,"wood")
            if not flat:roof(p,t,0,0,h+.058,a+1.1,b+1.19,rise,office or salon)
            else:
                p.box(0,0,h+.048,a,b,.096,"smoke")
                for q in (-1,1):
                    p.box(0,q*(b*.5-.1),h+.312,a,.203,.633,"pale")
                    p.box(q*(a*.5-.1),0,h+.312,.203,b,.633,"pale")
                    t.box(0,q*(b*.5-.1),h+.647,a+.099,.301,.07,"stone")
                    t.box(q*(a*.5-.1),0,h+.647,.301,b+.099,.07,"stone")
                p.box(3.052,-.966,h+.514,2.95,1.706,.947,"wall")
                for i in (-1,1):t.cyl(3.052+i*.883,-.966,h+.941,.178,.267,"slate",9)
        for edge in range(4):
            span,r=(d,w) if edge%2 else (w,d)
            angle=edge*pi/2
            with p.at(sin(angle)*r*.5,-cos(angle)*r*.5,0,angle),t.at(sin(angle)*r*.5,-cos(angle)*r*.5,0,angle):
                if salon and edge==3:
                    window(p,t,.121,5.592,1.648,1.872)
                    roof(p,t,.121,-.341,6.786,2.223,.917,.262,True)
                    p.box(0,-.146,1.674,2.018,.253,2.705,"mahogany")
                    # Estimate closed timber leaves in the deeply shaded opening.
                    p.box(0,-.297,1.69,1.697,.104,2.43,"pane0")
                    top=SALON_DECK-z
                    toe=SALON_TOE-SALON_X
                    p.block(-1.732,1.732,toe+3*SALON_STEP,-.067,-.09,top,"stair")
                    t.box(0,-.288,top+.023,1.971,.37,.046,"granite")
                    for j in range(-2,3):
                        t.box(j*.647,-.793,top+.001,.007,1.284,.0019,"slate")
                    for q in (-1,1):
                        u=.425*q
                        p.box(u,-.354,1.685,.827,.052,2.413,"seat")
                        t.box(u,-.382,.874,.689,.019,.572,"mahogany")
                        t.box(u,-.378,1.964,.694,.023,1.448,"pane1")
                        for j in range(-1,2):
                            t.box(u+.181*j,-.399,1.964,.019,.024,1.451,"mahogany")
                            t.box(u,-.401,1.964+j*.539,.702,.027,.025,"seat")
                        t.box(u,-.396,.541,.702,.043,.084,"bronze")
                        t.box(.086*q,-.391,1.486,.068,.029,.356,"brass")
                        t.cyl(.086*q,-.478,1.358,.019,.289,"brass",8)
                        for k in (1.378,1.619):
                            t.tube((q*.086,-.489,k),(q*.086,-.391,k),.019,"brass",8)
                    for q in (-1,1):
                        p.cyl(q*1.128,-1.274,top,.129,3.053-top,"red_lacquer",12)
                        t.cyl(q*1.128,-1.274,top-.005,.184,.219,"slate",10)
                        c.obstacle(key,SALON_X-1.274,SALON_Y-q*1.128,.308,.308,SALON_DECK,2.628)
                    c.obstacle(key,SALON_X-.211,SALON_Y,.437,1.978,SALON_DECK,2.613)
                    with p.at(0,-.882,0,pi/2),t.at(0,-.882,0,pi/2):
                        roof(p,t,0,0,3.057,2.21,3.767,.67,True)
                    stairs(t,0,toe,.061,3.46,3,tread=SALON_STEP,rise=SALON_RISE,curbs=False)
                    continue
                if not side and edge in (1,3):continue
                if office and edge==0:
                    # Wider middle light above the porch, then a paired
                    # narrow bay to either side. No window across the entrance.
                    window(p,t,centre,5.856,2.419,1.404)
                    for offset in (-29.271,-25.26,-21.16,-17.06,-12.96,-8.94,-5.084,5.084,8.94,12.96):
                        for k in range(2):
                            window(p,t,centre+offset,2.625+3.201*k,1.569,1.348)
                    continue
                if salon and edge==2:
                    for i in range(6):
                        for k in range(2):
                            window(p,t,10.371-i*4.184,2.613+3.291*k,1.324,1.523)
                    p.box(11.324,-.279,4.413,.692,.052,.498,"red")
                    sign(t,"C",11.17,-.31,4.428,.233,"ivory",thick=.012)
                    continue
                if covered and edge==2:
                    for k in (0,1):
                        for j in range(4):
                            u=((j+.5)*.25-.5)*w
                            window(p,t,u,.047+k*3.41+2.084,1.869,1.782)
                        p.box(0,-.805,k*3.41+.443,w,1.69,.25,"stone")
                        p.box(0,-1.576,k*3.41+.902,w,.13,.641,"pearl")
                        t.box(0,-1.582,k*3.41+1.241,w,.257,.118,"lacquer_shadow")
                    for j in range(5):
                        p.cyl((j*.25-.5)*(w-.29),-1.48,.424,.144,h-.508,"red_lacquer",10)
                    roof(p,t,0,-.696,h-.261,w+.16,2.869,.502)
                    continue
                count=max(2,round(span/4.478))
                for j in range(count):
                    u=((j+.5)/count-.5)*span
                    for k in range(n):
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


def boundary(c,key,p,t,x0,x1,y,width,height):
    """Tiled garden wall with openwork panels. Leave the lane west of it open."""
    n=max(1,round((x1-x0)/width))
    span=(x1-x0)/n
    with p.at(x0,y,PAVING),t.at(x0,y,PAVING):
        for i in range(n):
            x=(i+.5)*span
            p.box(x,0,.243,span,.35,.692,"blue_stone")
            p.box(x,0,.812,span,.293,.496,"pearl")
            p.block(x-span/2,x-.332,-.14,.14,1.048,height,"pearl")
            p.block(x+.332,x+span/2,-.14,.14,1.048,height,"pearl")
            p.block(x-.332,x+.332,-.14,.14,1.719,height,"pearl")
            for q in (-1,1):
                t.box(x,0,1.389+q*.341,.799,.361,.079,"slate")
                t.box(x+q*.34,0,1.389,.077,.361,.676,"slate")
            for j in (-1,1):
                for k in (-1,1):
                    a=(x+j*.279,0,1.391)
                    b=(x,0,1.391+k*.279)
                    t.tube(a,b,.032,"blue_stone",5)
                    t.tube((a[0],0,1.391+k*.278),((a[0]+b[0])*.5,0,(a[2]+b[2])*.5),.031,"slate",5)
            t.box(x,0,height+.047,span+.011,.498,.096,"slate")
            for j in range(max(4,round(span/.204))):
                u=i*span+(j+.5)*span/max(4,round(span/.204))
                for q in (-1,1):t.tube((u,0,height+.166),(u,q*.341,height+.076),.063,"dark",6)
            p.box(x,0,height+.164,span,.171,.097,"ink")
    c.obstacle(key,(x0+x1)*.5,y,x1-x0,.355,PAVING,height+.173)


def south_gate(c):
    key=c.group("porch","艺术区门楼",ref="w593198422 · VR 2-15_r",xy=(-241,-373))
    p=c.part(key,"posts")
    t=c.part(key,"cap_tiles",1)
    with p.at(-241,-373,PAVING),t.at(-241,-373,PAVING):
        for sign0 in (-1,1):
            u=2.323*sign0
            p.box(u,0,1.844,.887,3.506,3.97,"blue_stone")
            p.box(u,0,3.637,1.025,3.615,.178,"granite")
            c.obstacle(key,u-241,-373,.94,3.604,PAVING,3.871)
            for j in range(32):
                for k in (-1,1):
                    t.box(u,k*1.757,.083+j*.106,.893,.009,.009,"seam")
                    t.box(u+(j%2-.5)*.303,k*1.758,.136+j*.106,.009,.009,.103,"seam")
                    t.box(u+k*.445,0,.083+j*.106,.009,3.503,.009,"seam")
        p.box(0,0,3.416,4.826,3.543,.382,"pale")
        p.box(0,0,3.695,5.946,3.881,.223,"stone")
        roof(p,t,0,0,3.911,6.489,4.437,.852,True,.033)
    boundary(c,key,p,t,-254.394,-243.717,-372.666,3.337,2.213)
    boundary(c,key,p,t,-238.283,-227.96,-372.666,3.439,2.213)


def path(c,s,key):
    p=c.part(key,"garden_walk")
    t=c.part(key,"brickwork",1)
    s.free(-268,-354,137,53)
    # Map tie w593198432 wraps around the western wing. The east through
    # axis uses the five-face adjustment in survey/atelier_fit.py.
    s.road("艺术楼西庭", [(-325.437,-317.996),(-325.61,-333.78),(-318.03,-341.63),
                        (-312.34,-345.86),(-302.45,-350.13),(-298.55,-351.36),
                        (-292.53,-351.41),(-291.01,-348.42),(-285.26,-344.88),
                        (-269.02,-345.31),(-264.86,-351.32),(-262.83,CENTER)],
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
    start=.992
    rows=54
    outer=start+rows*diagonal
    brick=["bluebrick"+str(i) for i in range(5)]
    flag=["flag"+str(i) for i in range(4)]
    with p.at(-241,-375,PAVING),t.at(-241,-375,PAVING):
        p.box(0,16.81,-.083,2*outer+.138,33.67,.158,"joint")
        # Centre slabs run diagonally, including the clipped edges.
        from shapely.geometry import Polygon,box
        limit=box(-.924,0,.924,33.52)
        half=.3633
        for j in range(92):
            for i in range(-3,4):
                if (i+j)%2:continue
                x,y=i*half,(j+.74)*half
                panel=Polygon([(x,y-half+.006),(x+half-.006,y),
                               (x,y+half-.006),(x-half+.006,y)])
                piece=limit.intersection(panel)
                if piece.area<.00071:continue
                points=[(u,v,.001) for u,v in list(piece.exterior.coords)[:-1]]
                p.panel(points if piece.exterior.is_ccw else points[::-1],r.choice(flag))
        for q in (-1,1):
            p.box(q*.958,16.718,.007,.059,33.391,.016,"bluebrick3")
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
    for x,y,span in ((-248.704,CENTER,9.916),(-280.02,CENTER,35.04)):
        p.box(x,y,PAVING-.073,span,3.519,.171,"joint")
        count=round(span/.287)
        for j in range(count):
            for i in range(13):
                t.top(x-span/2+(j+.5)*span/count,y+(i-6)*.268,PAVING+.021,
                      span/count-.011,.258,r.choice(brick))
    for x,y,yaw in [(-229.161,-362.694,-.218),(-271.7,-348.9,-.17)]:
        c.obstacle(key,x,y,2.047,2.054,PAVING,.773)
        t.cyl(x,y,PAVING-.078,.284,.669,"slate",9)
        t.cyl(x,y,PAVING+.557,.659,.098,"granite",14)
        for j in range(4):
            a=yaw+j*pi/2
            u=x+.883*cos(a);v=y+.883*sin(a)
            t.cyl(u,v,PAVING-.081,.167,.413,"shade",8)
            t.cyl(u,v,PAVING+.315,.259,.087,"granite",11)
    for x,y,k in [(-235.92,-357.63,.269),(-235.71,-355.09,.58),(-245.04,-365.13,.244),
                  (-266.4,-358.72,.62),(-289.76,-344.14,1.1)]:
        t.oval(x,y,GRADE+.348*k,.367*k,.321*k,.707*k,"rock",7,4,r,.286)
    from arts_yard import yard
    yard(c,key)


def maple(p,r,depth=4):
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
        limb(fork,a,r.uniform(.068,.106),r.uniform(1.593,2.491),r.uniform(.161,1.04),depth)


def plant(n):
    # A few trees are intentionally anchored inside this reserved courtyard.
    from landscape import bamboo
    original=n.r
    r=n.r=Random(22211)
    for i,(x,y,k) in enumerate([
        (-245.07,-365.398,.901),(-244.86,-367.75,.738),(-249.28,-364.49,.714),
        (-245.82,-349.936,1.071),(-234.26,-346.62,.969),(-236.94,-362.63,.813),
        (-235.26,-366.8,.672),(-231.568,-364.326,.649),(-226.26,-349.28,.986),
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
    for i in range(8):
        n.shrub(-251.37 if i%2 else -250.61,-359.1-.991*i,r.uniform(.425,.705))
        n.shrub(-251.19 if i%2 else -250.43,-350.23+.833*i,r.uniform(.317,.621))
    from arts_yard import plant as garden
    garden(n)
    n.r=original


def precinct(c,s):
    key=c.group("atelier","艺术楼 · 院落",ref="w89782164 · VR 2-04_b / 2-15",xy=(-269,-356))
    wing(c,key,-248.81,-334.19,48.13,10.681,h=7.032,office=True)
    wing(c,key,-278.89,-337.579,12.027,10.802,oculus=True)
    # Infill south of the office and a short flat return at the north
    # end of the gallery. Leave the covered opening and both stair flights.
    wing(c,key,-267.469,-341.421,10.812,3.778,h=7.142,flat=True,side=False)
    wing(c,key,-257.724,-341.421,8.672,3.778,h=7.012,flat=True)
    wing(c,key,-311.659,-365.877,15.69,27.92,h=7.246,oculus=True)
    for a,b,h in ((-303.814,-286.47,7.353),(-286.47,-271.123,7.093),(-271.123,-254.38,7.34)):
        wing(c,key,(a+b)*.5,-372.556,b-a,14.193,h=h,covered=b<-262,side=b>-262)
    wing(c,key,-300.899,-360.509,6.61,10.288,h=4.12,n=1)
    gallery(c,key)
    boundary(c,key,c.part(key,"backwall"),c.part(key,"backwall_trim",1),
             -322.556,-284.455,-328.857,3.945,2.089)
    moon(c,key)
    path(c,s,key)
    south_gate(c)
    key=c.group("salon","艺术沙龙",ref="w473604010 · VR 2-15_f",xy=(-206.581,-370.209))
    wing(c,key,SALON_X+12.038,SALON_Y,24.076,12.577,h=7.591,salon=True)
    from arts_yard import salon
    salon(c,key)
    key=c.group("kiln","陶艺工作室",ref="w593198423",xy=(-349,-367))
    wing(c,key,-346.61,-373.54,29.759,12.413)
    wing(c,key,-355.72,-361.339,11.585,12.02)
    wing(c,key,-349.94,-356.58,15.019,11.263)
    key=c.group("power","配电附房",ref="w593198424",xy=(-349,-336))
    wing(c,key,-349.0,-336.348,37.04,20.217,h=4.21,n=1,flat=True)
