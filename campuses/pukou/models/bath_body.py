"""The two parapets, clerestories, front doors and side service court at VR 3-09."""
from math import pi,cos,sin,tau
from random import Random
import bath as b
import bath_roof
from details import sign
from masonry import condenser

W,E,S,N,H=b.W,b.E,b.S,b.N,b.H
LO=4.79
CORE=E-1.243
LINK=.201
HI=H-.685


def returns(p,left,right,bottom,top,voids,deep=LINK):
    """Wall with solid reveals. Keep window openings editable without booleans."""
    cuts=sorted({left,right,*[x for u,v,_,_ in voids for x in (u,v)]})
    if cuts[0]!=left or cuts[-1]!=right:raise ValueError("Wall edge")
    for x0,x1 in zip(cuts,cuts[1:]):
        low=bottom
        for u,v,lo,hi in sorted(voids,key=lambda q:q[2]):
            if u<=x0 and x1<=v:
                if low>lo:raise ValueError("Overlapping openings")
                if lo>low:p.block(x0,x1,0.,deep,low,lo,"bath_render")
                low=hi
        if low<top:p.block(x0,x1,0.,deep,low,top,"bath_render")


def light(p,u,z,width=1.84,h=1.294,n=3,near=.123,awning=True,mat="smoke"):
    p.box(u,near,z,width,.039,h,"rail")
    step=(width-.08)/n
    for j in range(n):
        x=u+step*(j-(n-1)*.5)
        p.box(x,near-.026,z,step-.043,.022,h-.093,mat)
    p.box(u,.067,z-h*.5,width+.126,.327,.062,"cool")
    if awning:
        p.box(u,-.103,z+h*.5+.054,width+.118,.36,.079,"stone")
        p.box(u,-.269,z+h*.5+.006,width+.123,.059,.14,"sandstone")
        for d in (-1,1):
            x=u+d*width*.432
            p.tube((x,0.,z+h*.5-.213),(x,-.238,z+h*.5+.022),.031,"cool",5)


def shell(c):
    p=c.part(b.KEY,"body")
    f=c.part(b.KEY,"fenestration",1)
    u,v,z,top=b.BARBER
    # The main high bar and a one-storey western block. Keep the
    # bath closed behind paired doors. There is no inferred wet room.
    p.block(W+LINK,CORE,S+LINK,N-LINK,LO,HI,"bath_render")
    western=b.BACK
    p.block(western+LINK,W,S+.216,N,LO,b.LOW-.685,"bath_render")
    across=b.LOW-.685
    outer=S+.216
    # East-facing shop recess, paired sets of doors and high windows.
    main=[(b.A,b.DOOR-b.POST,b.SILL,b.LINTEL),(b.DOOR+b.POST,b.B,b.SILL,b.LINTEL)]
    clerestory=[(q-(.681 if i==0 else .912),q+(.681 if i==0 else .912),12.74,14.076)
                for i,q in enumerate(b.LIGHTS)]
    vents=[(-88.228,-86.596,8.505,9.284),(-79.118,-78.041,8.422,9.324),
           (-77.098,-75.521,8.393,9.247)]
    hatch=(*b.HATCH,6.028,8.863)
    with p.at(E,0.,0.,pi/2),f.at(E,0.,0.,pi/2):
        returns(p,S,N,LO,HI,[*clerestory,*vents,*main,hatch,b.BARBER],E-CORE)
        for j,(l,r,h0,h1) in enumerate(clerestory):
            light(p,(l+r)/2,(h1+h0)/2,r-l,h1-h0,mat=("pane1","pane3","smoke","ash1")[j%4])
        for l,r,h0,h1 in vents:
            light(p,(l+r)/2,(h1+h0)/2,r-l,h1-h0,2,awning=False,mat="pane1")
        # Plaster control joints and the gable ends of the old dormitory-facing bays.
        for height in (7.133,9.469,11.817,14.403):
            runs=[(S,b.HATCH[0]),(b.HATCH[1],b.A),(b.B,u),(v,N)] if height<8. else (
                  [(S,b.A),(b.B,u),(v,N)] if height<11. else [(S,N)])
            for left,right in runs:f.wall((left+right)*.5,-.006,height,right-left,.019,"sandstone")
        for y in (S+2.83,N-2.918):
            p.box(y,-.052,13.391,.205,.116,5.594,"pale")
    # West and the two end walls. Clerestories correspond to the rows
    # visible on 2-17. Individual fenestration and vents remain estimates.
    for x,side,y0,y1,centres,a0,a1 in [
            (W,-1,S+LINK,N-LINK,b.LIGHTS[1:],12.688,14.012),
            (western,-1,outer,N,[-90.4,-83.641,-76.94,-72.056],8.599,9.944)]:
        with p.at(x,0.,0.,-pi/2):
            w=.833 if x==W else .871
            returns(p,-y1,-y0,LO,HI if x==W else across,[(-y-w,-y+w,a0,a1) for y in centres])
            for k,y in enumerate(centres):
                light(p,-y,(a0+a1)*.5,2*w,a1-a0,3,.141,False,("pane3","ash2","pane1")[k%3])
    for side,y in ((1,S),(-1,N)):
        with p.at(0.,y,0.,0. if side==1 else pi):
            slots=[(m-.855,m+.855,12.768,14.062) for m in (-406.713,-402.531,-398.732)]
            cut=[(min(q*side,r*side),max(q*side,r*side),l,h) for q,r,l,h in slots]
            lo,hi=sorted([W*side,CORE*side])
            returns(p,lo,hi,LO,HI,cut)
            for a,d,m,t in cut:
                light(p,(a+d)*.5,(m+t)/2.,d-a,t-m,near=.144,awning=False,mat="pane3")
    c.obstacle(b.KEY,(W+E)/2.,(N+S)/2.,E-W,N-S,LO,H-LO)
    c.obstacle(b.KEY,(western+W)/2.,(N+outer)/2.,W-western,N-outer,LO,b.LOW-LO)

def stair(c,s):
    from shapely import box,LineString
    from ribbons import cover
    p=c.part(b.KEY,"stairs")
    # The pavement continues to the shop and the bath doors but does
    # not turn the rear yard into a public street.
    entrance=box(E-.29,S-.433,b.X,-68.36)
    lane=LineString(b.TRACE).buffer(b.WIDTH*.5-.035)
    x0,x1,y0,y1=b.PITCH
    flat=box(E,y0,x0,y1)
    incline=box(x0,y0,x1,y1)
    apron=entrance.difference(lane).difference(flat.union(incline))
    cover(s,s.paths,apron,"concrete",b.APRON)
    p.block(E,x0,y0,y1,LO,b.LANDING,"concrete")
    def ramp(xy,z):
        return b.LANDING+(z-b.LANDING)*(xy[:,0]-x0)/(x1-x0)
    cover(s,s.paths,incline,"concrete",b.APRON,adjust=ramp)
    for which in b.STEPS:
        for a,d,y,h,level in b.steps(which,s.z):
            p.block(a,d,y,h,LO,level,"cool")
            p.box(d-.004,(y+h)*.5,level-.021,.039,h-y+.012,.042,"plaza")
            p.box(d-.047,(y+h)*.5,level,.023,h-y-.159,.003,"rail")
    # Keep the flanks closed in navigation, leave the treads open.
    for name,(a,d,_,land,n,t) in b.STEPS.items():
        depth=land+(n-1)*t
        for y in (a,d):c.obstacle(b.KEY,E+depth*.5,y,depth,.051,LO,2.01)


def glazed(p,centre,d,w,z,top,mat="pane1",trim="chrome"):
    height=top-z
    p.box(centre,d,z+height*.5,w,.039,height,"metal")
    for u in (-1,1):
        mid=centre+u*w*.25
        half=w*.5
        p.box(mid,d-.033,z+height*.5,half-.068,.043,height-.114,mat)
        p.box(mid,d-.058,z+.129,half-.027,.013,.148,trim)
        p.box(mid,d-.052,z+height*.5+.097,half-.09,.009,.046,"chrome")
        x=centre+u*.118
        p.cyl(x,d-.158,z+.693,.021,.824,trim,10)
        for k in (.73,1.47):p.tube((x,d-.16,z+k),(x,d-.017,z+k),.016,trim)


def entrance(c,s):
    p=c.part(b.KEY,"bath_doors")
    f=c.part(b.KEY,"signage",1)
    lo=b.SILL
    with p.at(E,0.,0.,pi/2),f.at(E,0.,0.,pi/2):
        for j,centre in enumerate(((b.A+b.DOOR-b.POST)/2.,(b.B+b.DOOR+b.POST)/2.)):
            w=b.DOOR-b.A-b.POST
            glazed(p,centre,.152,w,lo,lo+2.383)
            p.box(centre,.145,lo+2.761,w,.056,.752,"pane2")
            for k in (-1,0,1):
                p.box(centre+k*(w-.053)*.5,.109,lo+2.761,.053,.038,.747,"chrome")
            p.box(centre,.09,lo+2.386,w,.065,.064,"metal")
            p.wall(centre,.103,lo+2.773,.375,.262,"porcelain")
            for i in (0,1):
                f.wall(centre+(i-.5)*.78,.086,lo+1.742,.239,.332,"paper")
            f.wall(centre+.724,.085,lo+1.743,.306,.366,"bath_card")
        # Pale blue valance as in the aerial view, without reproducing
        # tariff sheets, phone numbers, operator names or opening hours.
        width=b.B-b.A
        h=b.BANNER-b.LINTEL
        z=b.LINTEL+h*.5
        p.box(b.DOOR,-.068,z,width,.14,h,"metal")
        p.wall(b.DOOR,-.141,z,width-.074,h-.072,"bath_card")
        sign(f,"浴 室",b.DOOR,-.153,z+.209,.523,"pearl",spacing=1.107,thick=.018)
        for k in (-1,1):
            f.box(b.DOOR+k*1.721,-.153,z-.588,1.827,.015,.039,"cloth")
            f.box(b.DOOR+k*2.203,-.153,z+.553,.634,.015,.037,"teal")
        v,t=b.HATCH
        p.box((v+t)/2.,.234,7.446,t-v,.095,2.834,"pane0")
        glazed(p,(v+t)/2.,.145,t-v,6.028,8.478,"pane2")
        p.box((v+t)/2.,-.795,8.995,t-v+.495,1.601,.105,"stone")
        for x in (v,t):
            f.tube((x,-1.413,9.),(x,-.07,9.764),.031,"iron",6)
        f.box(t+.425,-.082,7.671,.507,.174,.798,"brass")
        f.wall(t+.425,-.172,7.706,.455,.661,"gold")
        with f.at(b.B+.856,-.062,6.084):
            condenser(f)
        # Broad wall-mounted bulletin near the shop.
        p.box(-75.976,-.053,7.407,2.553,.119,1.624,"metal")
        p.wall(-75.976,-.118,7.407,2.426,1.514,"teal")
        for k in range(6):
            f.wall(-75.934,-.131,7.937-.21*k,1.391 if k==0 else 1.989,.066 if k==0 else .038,"porcelain")

def views(c):
    x=(W+E)/2.
    y=(S+b.SERVICE[1]+8.43)/2.
    z=11.83
    for token,lab,i,j in (("East","东",1,0),("West","西",-1,0),("North","北",0,1),("South","南",0,-1)):
        c.camera("Bath"+token+"Ortho",b.TITLE+" · "+lab,(x+65*i,y+65*j,z),(x,y,z),34,41.48 if i else 30.609)
    c.camera("BathUp","生活巷 · 临街",(-391.24,-76.088,7.184),(E,b.DOOR,7.87),21)
    c.camera("BathQueue","生活巷 · 入口",(-389.32,b.DOOR-.42,7.37),(E,b.DOOR,8.545),20)
    c.camera("BathCounter","生活巷 · 近看",(-391.36,-69.412,7.183),(E,-72.602,7.649),22)
    c.camera("BathAerial","生活巷 · 整体",(-369.94,-107.08,27.549),(-404.84,-80.318,8.472),37)


def build(c,s):
    c.group(b.KEY,b.TITLE,"bld","VR 3-09 / 3-12 / 2-17 / 3-13",(0.5*(W+E),0.5*(N+S)),"photographic estimate")
    shell(c)
    bath_roof.build(c)
    stair(c,s)
    entrance(c,s)
    salon(c)
    court(c,s)
    wiring(c,s)
    ageing(c)
    queue(c,s)
    views(c)
    c.bath=b.metadata(s)

def barber_pole(p,x,y,gilt):
    # Cylinders have real caps and two thin, raised, helical ribbons.
    z=6.831
    h=1.738
    for head in (z,z+h):
        p.cyl(x,y,head-.066,.163,.123,"iron" if not gilt else "brass",12)
        p.cyl(x,y,head-.032,.166,.049,"chrome",16)
        p.cyl(x,y,head+.061,.136,.041,"chrome",12)
        p.tube((x,y,head),(x,-.009,head),.038,"iron",7)
    p.cyl(x,y,z+.056,.125,h-.109,"gold" if gilt else "barber_dark",19)
    for j in (0,1):
        def point(k,d):
            angle=pi*j+k/80*tau*2.047+d
            return x+.129*cos(angle),y+.129*sin(angle),z+.072+k/80*(h-.143)
        for k in range(80):
            # The angular derivative crossed with the vertical points out.
            mat="brass" if gilt else ("barber" if k%3 else "cloth")
            p.panel([point(k,0.),point(k,.738),point(k+1,.738),point(k+1,0.)],mat)
            p.panel([point(k,.737),point(k,.984),point(k+1,.984),point(k+1,.737)],
                    "rust" if gilt else "barber")


def salon(c):
    p=c.part(b.KEY,"barber")
    trim=c.part(b.KEY,"shopfitting",1)
    u,v,z,top=b.BARBER
    y=(u+v)*.5
    width=v-u
    d=E-CORE-.155
    with p.at(E,0.,0.,pi/2),trim.at(E,0.,0.,pi/2):
        # Actual recessed doorway, side tile returns and plank ceiling.
        p.box(y,d/2.,z,width,d+.027,.037,"slate")
        p.box(y,d/2.,top,width,d+.057,.049,"stone")
        glazed(p,y,d,width-.119,z,top-.54,"green_glass","chrome")
        p.box(y,d+.014,top-.263,width,.113,.528,"ink")
        p.wall(y,d-.048,top-.263,width-.066,.463,"pane1")
        for j,x in enumerate((u,v)):
            with trim.at(x,0. if not j else d,0.,pi*.5 if not j else -pi*.5):
                trim.box(.5*d,-.017,z+.098,d,.068,.191,"iron")
                for k in range(4):
                    for a in range(10):
                        trim.wall((k+.5)*d/4.,-.011,z+.19+(top-z-.19)*(a+.5)/10.,
                                  d/4.-.003,(top-z-.19)/10.-.003,"black" if (k+a+j)%2 else "pearl")
        p.box(y-.26,-.137,9.581,width+.519,.289,.841,"ink")
        p.wall(y-.26,-.285,9.581,width+.426,.763,"pane0")
        sign(trim,"理 发",y-.53,-.316,9.591,.542,"cloth",thick=.049,spacing=1.44,serif=True)
        for row in range(2):
            trim.wall(y+.857,-.291,9.452+.19*row,.371,.073,"azalea")
        for k in range(5):trim.box(y,(k+.12)*.226,top-.041,width,.048,.035,"metal")
        for x in (u-.381,v+.194):
            barber_pole(trim,x,-.194,True)
            barber_pole(trim,x,-.539,False)
            trim.box(x,-.052,7.676,.091,.114,2.216,"iron")
        for k in range(3):
            trim.cyl(y+(k-1)*.829,.218,top-.069,.115,.049,"paper",10)

def court(c,s):
    """Secondary blocks in deep shadow, with a closed service gate."""
    p=c.part(b.KEY,"court")
    q=c.part(b.KEY,"north_tools",1)
    w,e,n,u,h=b.AUX
    x,y,apex=b.SERVICE
    back=x-3.284
    p.block(w,e,u,n,LO,h-.363,"bath_render")
    p.block(back,x,N,y,LO,apex-.412,"bath_render")
    # Short link hidden behind corrugated flashing.
    p.block(w+.223,e-.12,N,u,LO,8.943,"stone")
    for a,bx,v,j,top,mat in ((w,e,u,n,h,"tar"),(back,x,N,y,apex,"charcoal_felt")):
        p.block(a+.047,bx-.047,v+.047,j-.047,top-.446,top-.281,mat)
        for l in (a+.081,bx-.081):
            p.box(l,(v+j)/2.,top-.217,.162,j-v,.434,"stone")
        for l in (v+.082,j-.082):
            p.box((a+bx)/2.,l,top-.213,bx-a-.296,.164,.426,"stone")
        c.obstacle(b.KEY,(a+bx)/2.,(v+j)/2.,bx-a,j-v,LO,top-LO)
    for k in range(24):
        q.box(w+.222+k*(e-w-.336)/24.,(u+N)/2.,8.945,.139,u-N+.124,.061,"metal")
    with q.at(e,0.,0.,pi/2):
        q.box((u+n)/2.,-.129,h-.662,n-u+.508,.413,.096,"sandstone")
        q.box((u+n)/2.,-.298,h-.712,n-u+.393,.081,.073,"sand")
        with q.at(u+.964,-.046,8.011):condenser(q)
        glazed(q,u+2.186,-.241,1.031,5.754,8.021,"stone","rail")
        light(q,u+3.624,7.386,1.111,.785,2,-.101,False,"pane3")
    with q.at(w,0.,0.,-pi/2):
        for i in (-u-1.113,-n+1.44):
            light(q,i,7.129,1.189,1.052,2,-.109,False,"pane3")
        with q.at(-u-2.982,-.034,5.883):condenser(q)
    # The approach is visually open on one side in the panorama.
    g=y+1.667
    height=5.742
    p.block(x-.197,x+.209,g-.17,g+.17,LO,8.082,"sandstone")
    p.block(x-.238,x+.247,g-.211,g+.21,8.059,8.195,"stone")
    p.block(e,x,N,g,LO,height-.026,"plaza")
    p.block(e,x+.078,g,g+6.744,LO,5.667,"stone")
    p.block(x-.182,x+.089,g+.123,g+6.715,LO,6.649,"retaining_sand")
    p.block(x-.22,x+.115,g+.169,g+6.757,6.647,6.718,"cool")
    for k in range(32):
        v=g+.124+(6.645/31.)*k
        q.box(x-.044,v,7.144,.031,.034,.88,"rust")
    for z in (6.771,7.556):q.box(x-.044,g+3.47,z,.044,6.748,.053,"rust")
    # Black grille with a small arched crown and a covered side bay.
    for k in range(10):
        v=y+.093+k*.149
        shape=.166*sin(k*pi/9)
        q.box(x-.161,v,height+.902+.5*shape,.047,.033,1.798+shape,"iron")
    for z in (5.795,6.539,7.351):
        q.box(x-.163,y+.755,z,.062,1.398,.05,"rust")
    for k in range(10):
        def head(i):
            return (x-.161,y+.061+i*.138,height+1.83+.159*sin(i*pi/10))
        q.tube(head(k),head(k+1),.031,"iron",6)
    q.box(x-1.499,g+1.797,7.813,2.243,3.716,.116,"bronze")
    for j in range(19):q.box(x-1.481,g+.014+j*.199,7.873,2.321,.148,.114,"slate")
    for xx in (x-.552,x-2.311):
        for yy in (g+.192,g+3.119):q.box(xx,yy,6.74,.088,.076,2.207,"iron")
    for i in range(3):
        q.cyl(x-1.296,g+.709+i*.755,5.671,.286,.947,"rust",10)
        q.cyl(x-1.296,g+.709+i*.755,6.611,.305,.076,"iron",10)
    c.obstacle(b.KEY,x-.173,(y+g+6.792)*.5,.71,g+6.792-y,LO,3.447)
    c.obstacle(b.KEY,(w+e)*.5,(N+u)*.5,e-w,u-N,LO,4.277)
    # Concrete service apron with a continuous planar descent to the street.
    import shapely as sh
    import numpy as np
    from ribbons import cover
    patch=sh.Polygon([(x-.076,y-.053),(x-1.919,y-.053),(x-1.919,N-.022),
                      (E+.47,N-.022),(E+.873,y-.058),
                      (b.X-1.686,y+.065),(b.X-1.686,g+.503),(x-.076,g+.036)])
    def descend(xy,z):
        a=np.clip((xy[:,0]-x-.3)/4.32,0.,1.)
        return (1.-a)*height+a*z
    cover(s,s.paths,patch,"concrete",b.APRON,adjust=descend)

def wiring(c,s):
    p=c.part(b.KEY,"downpipes",1)
    for x,wall,start,end in [(E,pi*.5,S,N),(W,-pi*.5,-N,-S),
                             (b.BACK,-pi*.5,-N,-S-.216)]:
        with p.at(x,0.,0.,wall):
            for u in ((start+.314,start+5.449,end-4.334,end-.391) if x==E else
                      (start+.269,end-.261)):
                top=(b.LOW if x==b.BACK else H)-.507
                low=s.z(x,u if x==E else -u)+.036
                p.cyl(u,-.091,low,.066,top-low,"cool",8)
                for k in range(1,round((top-low)/1.36)):
                    z=low+k*1.311
                    if z>top:break
                    p.cyl(u,-.091,z,.08,.054,"stone",10)
                    p.box(u,-.036,z,.205,.071,.031,"rail")
                p.tube((u,-.089,top),(u,.244,top),.064,"metal",8)
    with p.at(E,0.,0.,pi/2):
        # Curved conduit, thin secondary leads and a utility connection.
        for k,(x0,x1,h0,h1,sag) in enumerate([
                (S,-85.77,9.701,9.664,.218),(-79.721,-73.93,9.606,9.874,.599),
                (-79.721,-73.93,9.58,9.739,.424),(-70.644,N,9.811,9.443,.086)]):
            def line(i):
                t=i/18
                return x0+(x1-x0)*t,-.113-k*.019,h0+(h1-h0)*t-4*t*(1-t)*sag
            for i in range(18):p.tube(line(i),line(i+1),.016 if k%2==0 else .01,"iron",5)
        for x,z,top in ((-79.51,6.484,9.641),(-73.77,6.803,9.573),(-70.315,6.479,12.026)):
            p.box(x,-.054,z,.141,.129,.294,"metal")
            p.tube((x,-.08,z),(x,-.074,top),.019,"slate",6)
    x,y,_=b.SERVICE
    with p.at(x,0.,0.,pi/2):
        for j in range(3):
            p.wall((N+y)/2.,-.008,7.101+1.692*j,y-N,.019,"wet_bay")
        p.tube((N,-.014,8.745),(y,-.016,5.815),.018,"iron",5)
        p.tube((N,-.022,9.985),(y,-.024,8.96),.013,"rail",5)
        p.tube((y-.946,-.022,11.24),(y-.947,-.029,5.82),.014,"metal",5)


def ageing(c):
    # Geometric stains drawn from a fixed seed. The outline of each
    # mark is invented. Leave windows and signs clear.
    p=c.part(b.KEY,"render_weathering",2)
    rand=Random(492031)
    def fall(x,z,w,h,d,mat):
        p.panel([(x-w*.5,-d,z),(x-w*.28,-d,z-h*.21),
                 (x+w*.074,-d,z-h),(x+w*.46,-d,z-h*.33),(x+w*.5,-d,z)],mat)
    for x,angle,start in [(E,pi/2,S),(W,-pi/2,-N)]:
        with p.at(x,0.,0.,angle):
            for k in range(79):
                u=start+.105+(N-S-.21)*k/79.
                h=rand.uniform(.26,1.557)
                fall(u,HI-.004,rand.uniform(.11,.53),h,.004+(k%3)*.002,
                     "bath_runoff" if k%4 else "under_eave")
                if k%4==0:fall(u-.048,HI-.003,.086,h*1.143,.012,"under_eave")
            for k in range(7):
                v=(b.LIGHTS[k]+b.LIGHTS[k+1])*.5*(1 if x==E else -1)
                for j in range(11):
                    top=rand.uniform(14.911,15.926)
                    fall(v+rand.uniform(-.293,.284),top,rand.uniform(.041,.163),
                         rand.uniform(.874,top-11.619),.005+j*.00052,
                         "under_eave" if j%4==1 else "bath_runoff")
            for j,y in enumerate(b.LIGHTS):
                for k in range(9):
                    fall((y if x==E else -y)+rand.uniform(-.756,.756),
                         12.679,rand.uniform(.03,.133),rand.uniform(.063,.866),
                         .003+k*.00061,"bath_runoff")
            if x==E:
                for k in range(27):
                    u=rand.uniform(-79.67,-74.829)
                    fall(u,11.807,rand.uniform(.041,.167),rand.uniform(.091,.591),
                         .009+k*.00027,"worn_cream")

def queue(c,s):
    p=c.part(b.KEY,"queue",1)
    base=E+2.048
    top=[]
    for i in range(5):
        x=base+.059*sin(i)
        y=-91.773+1.265*i
        z=s.z(x,y)+b.APRON
        p.cyl(x,y,z-.012,.161,.052,"metal",12)
        p.cyl(x,y,z+.041,.033,.939,"chrome",9)
        p.cyl(x,y,z+.894,.056,.103,"rail",10)
        p.cyl(x,y,z+.991,.063,.022,"chrome",10)
        c.obstacle(b.KEY,x,y,.317,.319,z-.023,1.027)
        top.append((x,y,z+.932))
    for a,d in zip(top,top[1:]):
        def line(i):
            t=i/12
            return a[0]*(1-t)+d[0]*t,a[1]*(1-t)+d[1]*t,a[2]*(1-t)+d[2]*t-.305*t*(1-t)
        for i in range(12):p.tube(line(i),line(i+1),.021,"red",6)
    c.obstacle(b.KEY,base,-89.243,.141,5.067,6.49,.228)
    # Rain outlet along the lower west wing and two shallow, dark louvres.
    x=b.BACK
    for y in (-91.814,-84.274):
        with p.at(x,y,0.,-pi/2):
            p.box(0.,-.041,6.987,1.008,.093,.573,"iron")
            for i in range(8):
                p.box(0.,-.095,6.752+i*.068,.983,.069,.034,"slate")
    with p.at(x,(N+S)/2.,0.,-pi/2):
        p.box(0.,-.029,6.011,N-S-.461,.06,.698,"wet_bay")
        p.box(0.,-.066,6.362,N-S-.461,.106,.041,"stone")
    p.box((W+E)/2.,S-.044,6.065,E-W-.237,.088,.611,"sandstone")
