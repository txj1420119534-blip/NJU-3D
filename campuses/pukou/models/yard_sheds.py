"""Lower court shelters. Each store and sheet can move independently."""
from math import ceil,pi,hypot,atan2
import numpy as np
import shapely as sh

import court_roofs as f
import gables as g
from dormcourt import light


def box_on_ground(s,p,u,v,w,d,top,material):
    z=s.z(*p.pos(u,v)[:2])
    p.block(u-w/2,u+w/2,v-d/2,v+d/2,z-.163,top,material)


def store(c,s,tag,i,x0,x1,y0,y1,z):
    p=c.part(f.KEY,tag)
    q=c.part(f.KEY,tag+"_frame",1)
    dx=x1-x0
    dy=y1-y0
    mid=(x0+x1)*.5
    ym=(y0+y1)*.5
    with p.at(*g.world(i,mid,ym),0.,g.ANGLE),q.at(*g.world(i,mid,ym),0.,g.ANGLE):
        X,Y=dx/2.,dy/2.
        w,d=dx-.296,dy-.296
        heights=[s.z(*p.pos(x,y)[:2]) for y in (-Y,0,Y) for x in (-X,0,X)]
        bottom=min(heights)-.336
        door=max(heights)+.071
        face=z-.315
        p.block(-w/2,w/2,-d/2,d/2,bottom,door+.104,"bluebrick2")
        p.block(-w/2,w/2,-d/2,d/2,door+.104,face,"tile_cream")
        p.block(-X,X,-Y,Y,face,z-.213,"stone")
        p.block(-X+.12,X-.12,-Y+.12,Y-.12,z-.213,z-.198,"canopy_slip")
        for side in (-1.,1.):
            p.box(0.,side*(Y-.052),z-.105,dx,.105,.214,"slate")
            p.box(side*(X-.052),0.,z-.105,.105,dy-.21,.214,"slate")
            q.box(0.,side*(Y-.051),z+.019,dx+.056,.141,.04,"canopy_oxide")
            q.box(side*(X-.051),0.,z+.019,.141,dy-.18,.04,"canopy_oxide")
        # Two visible windows on the street face of the east cabin at 2.
        with q.at(0.,d/2+.009,0.,pi):
            if dx>4.4:
                for u in (-.224*w,.224*w):
                    light(q,u,0,face-.986,min(1.438,w*.252),1.078,2,3,.254)
            elif tag!="c1east":light(q,0.,0.,face-.937,w*.521,.919,2,2,.212)
        if tag in ("c1","c6"):
            with q.at(-w/2-.007,0.,0.,-pi/2):
                light(q,-.137,0.,face-1.062,1.253,1.177,2,1,.298)
        # Door and louvre are conjectural. Keep the building closed.
        h=min(2.151,face-door-.162)
        if h<1.828:raise ValueError(("Shed height",tag,h))
        if tag in ("c1","c2","c3","c6"):
            x=-w*.245 if w>4. else .047
            q.box(x,-d/2-.04,door+h/2,1.113,.091,h,"teal")
            for n in (-1.,1.):
                q.box(x+n*.522,-d/2-.098,door+h/2,.055,.068,h+.042,"iron")
            q.box(x,-d/2-.098,door+h,1.113,.068,.072,"iron")
            for j in range(9):q.box(x,-d/2-.093,door+h-.236-.049*j,.819,.039,.018,"gunmetal")
            q.box(x+.376,-d/2-.126,door+.996,.042,.077,.209,"brushed")
            if dx>4.:light(q,w*.212,-d/2-.007,face-.935,min(1.672,w*.271),1.041,2,2,.199)
        elif tag=="c1east":
            light(q,0.,-d/2-.007,face-.919,1.6,.91,3,0,.17)
        # Concealed roof outlet, brackets to the masonry and an angled
        # shoe near ground level. One return is visible on the east wall.
        x=w/2-.136
        for side in ((1.,-1.) if tag in ("c3side","c6") else (1.,)):
            yy=side*(d/2+.059)
            base=s.z(*p.pos(x,yy)[:2])-.123
            q.cyl(x,yy,base+.383,.041,face-base-.371,"metal",9)
            q.tube((x,yy,base+.396),(x,yy+side*.147,base+.209),.041,"metal",9)
            for t in (base+.58,face-1.286,face-.231):
                q.cyl(x,yy,t,.052,.042,"slate",9)
                q.box(x,side*(d/2+.028),t+.023,.129,.078,.047,"rail")
            q.box(x,yy+side*.193,base+.106,.19,.329,.154,"stone")
        if tag in ("c3side","c6"):
            with q.at(w/2+.012,.08,0.,pi/2):
                q.box(0.,0.,face-.614,.742,.054,.461,"bluebrick4")
                for j in range(7):
                    q.box(0.,-.047,face-.449-j*.057,.662,.082,.02,"brushed")
                q.box(0.,-.03,face-.372,.842,.138,.021,"rail")
        c.obstacle(f.KEY,*g.world(i,mid,ym),w+.136,d+.164,bottom,z-bottom,g.ANGLE)
        s.reserve.append(sh.Point(g.world(i,mid,ym)).buffer(hypot(X,Y)+.41))


def sheet(p,x0,x1,y0,y1,z,skin):
    """Folded long ribs on a sloping, closed sheet with a drip edge."""
    def height(y):return f.rim(z,y,y0,y1)
    def block(a,b,top,bottom,label):
        xy=[(a,y0),(b,y0),(b,y1),(a,y1)]
        p.add([(x,y,height(y)+h) for h in (bottom,top) for x,y in xy],
              [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],label)
    n=ceil((x1-x0)/(.816 if skin=="blue" else .487))
    u=np.linspace(x0,x1,n+1)
    for i,(left,right) in enumerate(zip(u,u[1:])):
        tint="canopy_tin" if skin=="tin" else "canopy_weathered" if i%4==0 else "canopy_cyan"
        block(left+.003,right-.003,0.,-.034,tint)
    for x in u:block(x-.014,x+.014,.025,-.046,"canopy_rib")
    if skin=="tin":
        for a,b in zip(u,u[1:]):
            for x in np.linspace(a,b,6)[1:-1]:block(x-.009,x+.009,.013,-.002,"chrome")
    for y in (y0,y1):
        p.box((x0+x1)*.5,y,height(y)-.039,x1-x0+.067,.057,.109,"canopy_rib")


def roof(c,s,tag,i,x0,x1,y0,y1,z,skin,posts):
    p=c.part(f.KEY,tag)
    q=c.part(f.KEY,tag+"_truss",1)
    a,b,lo,hi=posts
    with p.at(*g.world(i,0.,0.),0.,g.ANGLE),q.at(*g.world(i,0.,0.),0.,g.ANGLE):
        sheet(p,x0,x1,y0,y1,z,skin)
        def top(y):return f.rim(z,y,y0,y1)-.114
        def elbow(v):
            return v==lo and y0-lo>.32
        for v in (lo,hi):
            outboard=elbow(v)
            width=b-a+.137
            anchor=y0+.13 if outboard else v
            p.box((a+b)*.5,anchor,top(anchor)-.111,width,.096,.143,"gunmetal")
            for u in (a,b):
                x,y,_=p.pos(u,v)
                base=s.z(x,y)
                box_on_ground(s,p,u,v,.239,.239,base+.137,"cap_cold")
                q.box(u,v,base+.141,.193,.193,.033,"slate")
                for xx in (-.07,.07):
                    for yy in (-.07,.07):q.cyl(u+xx,v+yy,base+.149,.013,.027,"iron",6)
                cap=top(v)-(.403 if outboard else .169)
                p.block(u-.053,u+.053,v-.053,v+.053,base+.138,cap,"cap_warm")
                if outboard:
                    # Brace the offset eave with two inclined arms. The
                    # continuous beam stays under the edge of the roof.
                    q.tube((u,v,cap-.057),(u,anchor,top(anchor)-.094),.078,"rail",8)
                    q.tube((u,v,cap-.369),(u,anchor-.1,top(anchor)-.154),.033,"brushed",8)
                    q.box(u,v,cap-.052,.138,.141,.132,"rail")
                else:
                    dy=.363 if v==lo else -.363
                    q.tube((u,v,top(v)-.528),(u,v+dy,top(v+dy)-.094),.027,"brushed",8)
                dx=(.401 if u==a else -.401)
                q.tube((u,v,cap-.317),(u+dx,anchor,top(anchor)-.153),.033,"brushed",8)
                c.obstacle(f.KEY,x,y,.237,.237,base-.154,top(v)-base+.158,g.ANGLE)
        # A continuous purlin under each end and on the sheet centreline.
        for u in (a,(a+b)*.5,b):
            m=(y0 if elbow(lo) else min(y0,lo))-.014
            n=max(y1,hi)+.014
            q.tube((u,m,top(m)+.016),(u,n,top(n)+.016),.075,"rail",8)
        for v in np.linspace(y0+.115,y1-.115,ceil((y1-y0)/1.27)+1):
            left=min(x0,a)-.018
            right=max(x1,b)+.018
            q.box((left+right)*.5,v,top(v)+.044,right-left,.044,.079,"metal")
    s.reserve.append(sh.Point(g.world(i,(x0+x1)/2.,(y0+y1)/2.)).buffer(hypot(x1-x0,y1-y0)/2.+.46))

def rails(c,s):
    p=c.part(f.KEY,"yard_frame")
    with p.at(*g.world(2,0.,0.),0.,g.ANGLE):
        for j,line in enumerate(f.BARS):
            for u,v in line:
                x,y,_=p.pos(u,v)
                ground=s.z(x,y)
                box_on_ground(s,p,u,v,.176,.176,ground+.087,"stone")
                p.cyl(u,v,ground+.063,.045,3.896-ground,"brushed",8)
                p.cyl(u,v,3.791,.055,.107,"cap_warm",8)
                c.obstacle(f.KEY,x,y,.162,.162,ground-.1,4.012-ground,g.ANGLE)
            for (a,b),(x,y) in zip(line,line[1:]):
                p.tube((a,b,3.881),(x,y,3.881),.037,"brushed",9)
                if j==2:
                    for z in (2.31,2.914,3.562):p.tube((a,b,z),(x,y,z),.018,"rail",8)
                else:
                    p.tube((a,b,3.751),(x,y,3.751),.009,"gunmetal",6)
                c.obstacle(f.KEY,*g.world(2,(x+a)*.5,(y+b)*.5),hypot(x-a,y-b),.087,
                           min(s.z(*g.world(2,a,b)),s.z(*g.world(2,x,y)))-.13,2.46,
                           g.ANGLE+atan2(y-b,x-a))
            s.reserve.append(sh.LineString([g.world(2,*uv) for uv in line]).buffer(.571))


def cables(c):
    p=c.part(f.KEY,"wire",1)
    with p.at(*g.world(1,0.,0.),0.,g.ANGLE):
        for i,u in enumerate((13.275,16.341)):
            start=np.array([u,8.559,g.plinth(1)+4.06])
            end=np.array([13.611+i*2.72,18.927,5.704])
            p.cyl(end[0],end[1],5.531,.03,.216,"rail",8)
            def wire(t):
                a=start+(end-start)*t
                a[0]+=(.34 if i else -.37)*4.*t*(1.-t)
                a[2]-=.405*4.*t*(1.-t)
                return a
            for t in range(14):p.tube(wire(t/14),wire((t+1)/14),.012,"dark",6)


def build(c,s):
    c.group(f.KEY,"一至三舍、六舍 · 院内低房与连棚","bld","VR 3-12_d, 2-17_b",(-275.,-55.))
    for row in f.ROOMS:store(c,s,*row)
    for row in f.SHEDS:roof(c,s,*row)
    rails(c,s)
    cables(c)
    for name,i,u,v,h,x,y,z,lens in (
        ("GableBlue",1,5.441,17.929,1.752,14.32,16.738,4.197,19.),
        ("GableGutter",1,18.465,17.165,1.753,12.465,19.864,4.211,18.),
        ("GableStand",2,18.429,21.618,1.754,29.52,16.104,3.693,22.),
        ("GableRacks",2,19.211,26.241,1.704,8.61,29.613,4.311,17.),
        ("GableApron",2,26.219,18.032,1.739,26.213,8.27,3.878,19.),
        ("GableSheet",3,25.717,15.849,1.752,13.662,18.814,4.153,20.),
        ("GableSpan",3,12.825,16.726,1.753,17.189,16.608,4.229,18.),
        ("GableHut",6,54.418,27.436,1.752,44.335,21.411,4.459,23.),
        ("GableAwning",3,14.196,27.148,24.987,14.875,15.996,2.556,33.92)):
        xy=g.world(i,u,v)
        c.camera(name,str(i)+" 舍 · 院落附房与棚架",(*xy,s.z(*xy)+h),(*g.world(i,x,y),z),lens)
