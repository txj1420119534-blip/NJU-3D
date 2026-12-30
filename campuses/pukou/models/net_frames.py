"""Replaceable net, mesh and courtside furniture. Dimensions in metres."""
from math import ceil,cos,hypot,pi,sin
import net_site as q


def fittings(c):
    post=c.part(q.KEY,"tennis")
    strings=c.part(q.KEY,"cords",1)
    def top(x):
        return .914+.156*(x/6.399)**2
    # Hockey-stick hand crank, collars and net tension strap.
    for sign in (-1,1):
        x=sign*6.399
        post.cyl(x,0.,.002,.112,.024,"nets_clamp",12)
        post.cyl(x,0.,.024,.051,1.082,"nets_post",12)
        post.cyl(x,0.,1.106,.056,.021,"nets_clamp",12)
        for z in (.097,.946,1.067):post.cyl(x,0,z,.054,.021,"silver",10)
        for j in range(4):
            a=pi*.5*(j+.5)
            post.cyl(x+.081*cos(a),.081*sin(a),.024,.011,.013,"iron",6)
    post.tube((6.428,0.,.746),(6.543,0.,.746),.035,"rail")
    post.tube((6.546,0.,.746),(6.551,-.028,.592),.019,"chrome")
    post.tube((6.534,-.028,.592),(6.683,-.028,.592),.022,"ink")
    post.box(0.,0.,.4585,.051,.031,.911,"nets_tape")
    # Net and white tape follow the same piecewise parabolic top.
    for k in range(16):
        l,r=(k-8)*.794,(k-7)*.794
        p,v=top(l),top(r)
        faces=[(0,1,2,3),(7,6,5,4),(3,2,6,7),(4,5,1,0)]
        post.add([(l,y,p-.061) if j==0 else (r,y,v-.061) if j==1 else
                  (r,y,v) if j==2 else (l,y,p)
                  for y in (-.009,.009) for j in range(4)],faces,"nets_tape")
        for z in range(18):
            t=z/18.
            strings.tube((l,0.,.028+(p-.083)*t),(r,0.,.028+(v-.083)*t),
                         .00285 if z else .006,"nets_cable",4)
    for k in range(-135,136):
        x=k*.047
        strings.tube((x,.002,.028),(x,.002,top(x)-.059),.00268,"nets_cable",4)
    for x in q.TENNIS:
        for part in (post,strings):c.instance(part,*q.world(x,q.NET,q.LEVEL),q.ANGLE)
        c.obstacle(q.KEY,*q.world(x+.054,q.NET),13.256,.167,q.LEVEL,1.135,q.ANGLE)
    v=c.part(q.KEY,"sockets")
    net=c.part(q.KEY,"training")
    for sign in (-1,1):
        x=5.315*sign
        v.cyl(x,0.,.004,.115,.036,"nets_clamp",14)
        v.cyl(x,0.,.039,.063,.594,"steel_sheet",12)
        v.cyl(x,0.,.62,.051,1.944,"white",12)
        for z in (1.29,1.62,2.241,2.406,2.543):
            v.cyl(x,0.,z,.057,.046,"rig_grey",10)
        v.cyl(x,0.,2.584,.051,.018,"steel_sheet",10)
        for h in (1.379,2.338):
            net.tube((x,0.,h+.069),(4.864*sign,0.,h),.007,"white",6)
        for k in range(9):
            net.cyl(4.541*sign,0.,1.391+.196*k,.01,.196,"rim_red" if k%2 else "white",6)
    for z in range(11):net.box(0.,0.,1.358+.1*z,9.739,.007,.006,"nets_cable")
    for j in range(-49,50):net.box(j*.099,0.,1.858,.006,.006,1.02,"nets_cable")
    net.box(0.,0.,2.338,9.74,.019,.072,"nets_tape")
    net.box(0.,0.,1.379,9.74,.016,.057,"nets_tape")
    for i,x in enumerate(q.PADS):
        c.instance(v,*q.world(x,q.VOLLEY,q.LEVEL),q.ANGLE)
        for side in (-1,1):
            c.obstacle(q.KEY,*q.world(x+side*5.315,q.VOLLEY),.168,.168,q.LEVEL,2.606,q.ANGLE)
        if i in q.STRUNG:
            c.instance(net,*q.world(x,q.VOLLEY,q.LEVEL),q.ANGLE)
            c.obstacle(q.KEY,*q.world(x,q.VOLLEY),10.575,.109,q.LEVEL+1.339,1.065,q.ANGLE)


def chain(panel,w,h,pitch):
    # Sparse diamond proxy. Each strand has an actual section and
    # terminates at a perimeter rail. No alpha texture or hidden pane.
    for slope in (-1.,1.):
        count=round((w+h)/pitch)
        for j in range(count):
            k=(j+.5)*(w+h)/count
            l=max(0.,k-h)
            r=min(w,k)
            y=.0027*slope
            def point(x):
                return (x if slope>0 else w-x,y,.109+k-x)
            panel.tube(point(l),point(r),.00282,"nets_wire",3)


def fences(c):
    frame=c.part(q.KEY,"frames")
    trim=c.part(q.KEY,"straps",1)
    library={}
    posts=set()
    def post(u,v,h):
        key=round(u,5),round(v,5),h
        if key in posts:return
        posts.add(key)
        frame.cyl(u,v,.003,.093,.064,"nets_clamp",9)
        frame.cyl(u,v,.064,.051,h-.038,"nets_post",9)
        frame.frustum(u,v,h+.024,.066,.036,.039,"nets_clamp",9)
        for t in (.634,2.19,h-.207):
            trim.cyl(u,v,t,.059,.041,"nets_clamp",8)
    def span(l,r,y,rot=False,h=4.13):
        def pos(x):
            return (y,x) if rot else (x,y)
        t=pi*.5 if rot else 0.
        n=max(1,round((r-l)/3.046))
        length=(r-l)/n
        u,v=pos(l)
        with frame.at(u,v,0.,t),trim.at(u,v,0.,t):
            for z in (.109,h):
                frame.tube((0.,0.,z),(r-l,0.,z),.0328,"nets_post",7)
            if r-l>6.77:
                trim.tube((0.,0.,2.214),(r-l,0.,2.214),.014,"nets_post",5)
            trim.tube((.017,0.,h-.16),(min(length-.03,.726),0.,h-.897),.021,"nets_post",5)
            trim.tube((r-l-.017,0.,h-.16),(r-l-min(length-.03,.726),0.,h-.897),.021,"nets_post",5)
        # Round the module signature, never the run or the pole locations.
        signature=round(length,4),h
        if signature not in library:
            part=c.part(q.KEY,"mesh"+str(len(library)),1)
            chain(part,length,h-.109,.211)
            library[signature]=part
        for i in range(n+1):
            u,v=pos(l+i*length)
            post(u,v,h)
            if i<n:c.instance(library[signature],*q.world(u,v,q.LEVEL),q.ANGLE+t)
        c.obstacle(q.KEY,*q.world(*pos(.5*(l+r))),r-l+.086,.117,q.LEVEL,h+.09,q.ANGLE+t)
    with frame.at(q.X,q.Y,q.LEVEL,q.ANGLE),trim.at(q.X,q.Y,q.LEVEL,q.ANGLE):
        for i,x in enumerate(q.FENCE):
            span(q.WALL if x in q.WALLS else 0.,q.BACK,x,True)
            if i>=len(q.GATES):continue
            a,b=q.GATES[i]-.5*q.OPEN,q.GATES[i]+.5*q.OPEN
            span(x,a,0.)
            span(b,q.FENCE[i+1],0.)
            frame.box(q.GATES[i],0.,4.13,q.OPEN,.067,.066,"nets_post")
            for j in (-1,1):
                k=q.GATES[i]+j*(.5*q.OPEN+.15)
                for z in (.273,1.869):trim.box(k,0.,z,.374,.122,.076,"nets_clamp")
        for i,x in enumerate(q.DIVIDE):
            span(q.BASE,q.APR-.113,x,True,3.446)
            if i>0:span(q.DIVIDE[i-1],x,q.BASE,False,3.446)
        # 3-11 shows a full grey-white practice wall beyond the baseline.
        x0,x1=q.FENCE[0],q.FENCE[-1]
        mid=.5*(x0+x1)
        depth=x1-x0+.256
        frame.box(mid,q.ROW,2.077,depth,.274,4.148,"nets_render")
        frame.box(mid,q.ROW-.143,1.073,depth,.025,2.141,"nets_skirt")
        frame.box(mid,q.ROW,4.182,depth+.094,.356,.099,"edge")
        c.obstacle(q.KEY,*q.world(mid,q.ROW),depth,.359,q.LEVEL,4.222,q.ANGLE)
        for j in range(37):
            x=x0+(x1-x0)*j/36
            trim.box(x,q.ROW+.236,1.857,.249,.231,4.52,"wall")
            trim.box(x,q.ROW-.154,2.053,.017,.009,4.10,"nets_clamp")


def bucket(p,x,k):
    # Two-sided shell curving from the front lip to the top of a
    # slotted seatback. Alignment local -Y. No alpha for the rear slot.
    profile=[(-.213,.407,.188),(-.194,.456,.215),(-.142,.474,.223),
             (.125,.446,.214),(.173,.456,.211),(.216,.512,.207),
             (.231,.694,.222),(.247,.783,.219),(.256,.842,.214),(.247,.874,.174)]
    cols=(-1.,-.857,-.569,-.311,0.,.311,.569,.857,1.)
    v=[]
    for sign in (-1.,1.):
        for i,(y,z,w) in enumerate(profile):
            for t in cols:
                dy=.012*sign if i>=5 else .003*sign
                dz=0 if i>=5 else -.012*sign
                v.append((x+t*w,y+dy-.045*t*t*min(1,i*.2),z+dz+.039*t*t*min(1.,(9-i)*.324)))
    faces=[]
    n=len(cols)
    offset=len(profile)*n
    for i in range(len(profile)-1):
        for j in range(n-1):
            if i==7 and j in (3,4):continue
            a=n*i+j
            faces.append((a,a+1,a+n+1,a+n))
    # Close both shell edges and the handhold cut out of the back.
    wall={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            if (b,a) in wall:del wall[b,a]
            else:wall[a,b]=1
    end=[tuple(o+offset for o in f[::-1]) for f in faces]
    edge=[(b,a,a+offset,b+offset) for a,b in wall]
    p.add(v,faces+end+edge,"seat_ochre" if k==0 else "seat_lemon")


def sideline(c):
    bench=c.part(q.KEY,"bench")
    for j in (-1,0,1):
        bucket(bench,j*.502,j)
        for x in (-.125,.125):
            bench.box(j*.502+x,-.015,.393,.058,.334,.098,"nets_clamp")
            bench.cyl(j*.502+x,.081,.451,.012,.016,"chrome_edge",6)
    bench.box(0.,0.,.342,1.438,.086,.106,"iron")
    for k in (-1,1):
        x=k*.596
        bench.box(x,.031,.049,.102,.479,.068,"nets_clamp")
        bench.box(x,0.,.189,.069,.089,.284,"nets_post")
        for y in (-.166,.224):
            bench.cyl(x,y,.002,.057,.045,"iron",8)
            bench.cyl(x,y,.076,.021,.024,"rail",6)
    # Particularly clear alongside the third and fifth nets.
    for x,y,face in [(-80.593,17.63,1),(-57.05,20.417,1),(-37.603,21.316,1),
                     (-20.718,17.479,-1),(-1.699,22.086,-1),(18.332,19.918,-1),
                     (39.317,20.66,-1)]:
        # Keep the two seats flanking the demonstration wall clear of
        # the BankRally route on the other side of the partition.
        c.instance(bench,*q.world(x,y,q.LEVEL),q.ANGLE+face*pi*.5)
        c.obstacle(q.KEY,*q.world(x,y),.585,1.536,q.LEVEL,.898,q.ANGLE)
    gear=c.part(q.KEY,"bins")
    gear.frustum(0.,0.,0.,.231,.285,.757,"lanshan_blue",14)
    for z,r,h in ((.026,.245,.058),(.676,.298,.042),(.749,.31,.053)):
        gear.cyl(0.,0.,z,r,h,"steel_sheet",14)
    gear.cyl(0.,0.,.8,.254,.016,"ink",16)
    for x,y in [(-80.97,8.221),(-57.521,2.961),(39.721,2.037)]:
        c.instance(gear,*q.world(x,y,q.LEVEL),q.ANGLE)
        c.obstacle(q.KEY,*q.world(x,y),.599,.599,q.LEVEL,.817,q.ANGLE)


def paint(c):
    """Worn turquoise and ochre patches suggested by the panoramas.

    Newly drawn abstract strokes only. No copied lettering or images.
    """
    from random import Random
    paint=c.part(q.KEY,"mural",1)
    r=Random(882368)
    def sweep(y,w,z,j):
        # Draw a broad fragmented lower sweep and shorter strokes running
        # across the middle. Breaks retain some of the exposed render.
        palette=["mural_grey","mural_blue","mural_lime","mural_teal","mural_pale","mural_sun"]
        for i in range(9):
            m=r.uniform(.15,.47)*w
            x0=(.5*w-m)*r.uniform(-1,1)
            th=r.uniform(.045,.189)
            origin=z+r.uniform(-.275,.428)
            slope=r.uniform(-.337,.337)
            noise=r.uniform(.063,.29)
            def pt(t):
                return (x0+t*m,origin+slope*t+noise*sin(4.71*t+.99*i)+.028*r.random())
            line=[pt(a/22-1) for a in range(45)]
            for k,((x,h),(u,g)) in enumerate(zip(line,line[1:])):
                if r.random()>.89:continue
                d=y-.00093*i
                wide=th*(.26+.74*sin(pi*(k+.5)/44))*r.uniform(.76,1.038)
                paint.panel([(x,d,h-wide),(u,d,g-wide),(u,d,g+wide),(x,d,h+wide)],
                            palette[(j+i)%len(palette)])
        for i in range(17):
            x=r.uniform(-.4,.4)*w
            h=z+r.uniform(-.49,.62)
            d=y-.0094-.00046*i
            wid=r.uniform(.04,.167)
            paint.panel([(x,d,h-wid),(x+wid*r.uniform(1.,2.),d,h),
                         (x,d,h+wid*r.uniform(1.,2.)),(x-wid,d,h+.015)],
                         r.choice(palette))
    with paint.at(q.X,q.Y,q.LEVEL,q.ANGLE):
        for x in q.WALLS:
            for side in (-1,1):
                for i in range(4):
                    with paint.at(x,(i+.5)*.25*q.WALL,0.,side*pi*.5):
                        sweep(-.169,4.37,1.663,i+1)
        for i,x in enumerate((-21.,-14.39,-8.11,3.623,11.89,17.863)):
            with paint.at(x,q.ROW,0.,0.):
                sweep(-.161,5.38 if i<3 else 4.79,.942,i)
