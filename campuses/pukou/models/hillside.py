"""Centennial garden's local relief, slate trail, and stone staircase pair."""
from math import sin,cos,pi,hypot,atan2
from random import Random
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from shapely.geometry import LineString

import hill as h
import verge
import century as t
import twin_roof


def grade(s,level):
    # The original global plateau had a single height across three
    # grades. Retain continuous joins at the gate, dorms and arts edge.
    x,y=s.xx,s.yy
    q=np.clip((x+384.)/67.,0.,1.)
    west=np.interp(y,[-312.,-286.,-265.,-239.,-199.,-170.],[.11,.63,1.921,3.334,4.02,4.24])
    east=np.interp(y,[-319.,-300.,-280.,-264.,-236.,-206.,-169.],
                   [-.11,1.8,3.1,4.26,5.46,6.92,7.244])
    level(-394,-299,-301,-190,west+(east-west)*q,18.)
    # Street profile deduced from 2-09 / 2_d / 2-08. Near the lawn it
    # runs above the mown grass, falling gently toward Kongzi Road.
    z=np.interp(y,[-317.,-298.,-278.,-245.,-214.,-195.9,-175.,-135.],
               [-.382,1.023,3.43,5.77,6.751,7.201,7.08,4.217])
    axis=np.interp(y,[-322.,-297.,-277.,-257.,-231.,-204.,-180.,-137.],
                   [-273.,-276.,-282.,-291.49,-308.72,-330.782,-350.5,-371.76])
    # Exclude the southernmost campus row and nearby eastern ridge.
    def smooth(f):
        p=np.clip(f,0,1)
        return p*p*(3.-2.*p)
    q=smooth((18.22-abs(x-axis))/12.18)*smooth((y+320.)/7.)*smooth((-125.-y)/16.)
    s.zz+=q*(z-s.zz)
    # Base plane below the relief. Trim the detailed paths independently,
    # so changing the large campus DEM spacing does not remove the steps.
    pad=6.927+np.clip(x+313.35,-3.4,29.9)*.0195
    level(-318,-277,-225,-191,pad,9.1)
    around=(x>-392.)&(x<-252.)&(y<-130.)&(y>-323.)
    along,left=verge.distances(x[around],y[around])
    join=smooth((along+46.)/17.)*smooth((159.-along)/8.)
    amp=join*smooth((13.821-abs(left))/7.088)
    s.zz[around]+=amp*(verge.level(along)-verge.HEIGHT-s.zz[around])
    level(-317.17,-310.29,-201.487,-195.146,6.931,3.14)
    level(-294.244,-287.457,-198.38,-193.27,7.256,4.614)
    h.ridge.grade(s,level)


def ground_grid(s,x,y):
    a=(x-s.X[0])/s.step
    b=(y-s.Y[0])/s.step
    i,j=np.floor(a).astype(int),np.floor(b).astype(int)
    u,v=a-i,b-j
    q=s.zz
    return (q[j,i]*(1-np.maximum(u,v))+np.maximum(u-v,0.)*q[j,i+1]+
            np.maximum(v-u,0.)*q[j+1,i]+np.minimum(u,v)*q[j+1,i+1])


def relief(c,s,key):
    # Positive local increment relative to the campus's own triangular
    # mesh. It tapers into that mesh and never overrides a road surface.
    p=c.part(key,"rise")
    spacing=.375
    X=np.arange(-330.,-268.,spacing)
    Y=np.arange(-248.,-190.,spacing)
    x,y=np.meshgrid(X,Y)
    earth=ground_grid(s,x,y)
    controls=[]
    guard=[]
    for kind,(width,_) in h.TRACKS.items():
        pts=h.interpolate(kind,.091)
        controls.extend(pts[::15])
        guard.extend([(*v,width*.5) for v in pts])
    for f in h.FLIGHTS:
        for j,(a,b) in enumerate(zip(h.edge(f),h.edge(f)[1:])):
            z=f[2]+j*f[4]
            controls.append((*h.point(f,a),z+.017))
            guard.extend([(*h.point(f,v),z-.058,f[6]) for v in np.linspace(a,b-.007,6)])
    controls.extend([
        (-319.,-215.,7.35),(-318.,-206.,7.168),(-307.,-204.,8.181),
        (-301.,-203.,7.83),(-288.,-202.,7.452),(-284.,-201.,7.65),
        (-314.,-212.,8.682),(-311.,-216.,9.439),(-308.,-220.,9.63),
        (-303.,-218.,10.857),(-297.,-216.,11.378),(-294.,-217.,11.413),
        (-297.,-220.,11.142),(-293.,-222.,11.172),(-289.,-222.,11.072),
        (-290.,-217.,11.306),(-285.,-215.,11.122),(-286.,-211.,10.561),
        (-285.,-207.,9.012),(-282.,-229.,10.786),(-280.,-216.,10.91),
        (-295.,-227.,11.171),(-300.,-231.,8.725),(-303.,-226.,9.612),
        (-307.,-234.,7.434),(-298.,-239.,7.883),(-288.,-235.,9.018),
        # The 2012 photo places both the foot of the pedestal and
        # the observer on a near-level shelf south of the southeast roof.
        (-293.62,-225.66,11.205),(-294.75,-225.31,11.244),
        (-292.51,-225.46,11.214),(-291.87,-228.75,11.184),
        (-290.28,-230.97,11.026),(-288.47,-226.44,11.194)])
    anchors=np.array(controls)
    rbf=RBFInterpolator(anchors[:,:2],anchors[:,2],smoothing=.73)
    z=rbf(np.c_[x.ravel(),y.ravel()]).reshape(x.shape)-.125
    for u,v in t.ring():
        guard.append((*t.place(u,v),t.DECK-.464,1.05))
    guard=np.array(guard)
    gap,nearest=cKDTree(guard[:,:2]).query(np.c_[x.ravel(),y.ravel()])
    gap=gap.reshape(x.shape)
    nearest=nearest.reshape(x.shape)
    maximum=guard[nearest,2]-.114+np.maximum(gap-guard[nearest,3]-.191,0)*.649
    z=np.minimum(z,maximum)
    def blend(t):
        v=np.clip(t,0.,1.)
        return v*v*(3-2*v)
    # Keep away from the curved road on the west and the northern path.
    along,left=verge.distances(x,y)
    n=-199.773+.22*(x+313.7)
    weight=blend((n-y-2.025)/3.756)*blend((left-3.849)/4.476)
    weight*=blend((-269-x)/11.)*blend((y+247.)/13.)*blend((x+329.)/10.)
    height=earth+(np.maximum(z-earth,.0)+.061)*weight-.059
    # Buttressed wall. Fill the land immediately behind its coping. The
    # exposed face stays free of grass. The shelf blends back to the RBF.
    join=blend((along-verge.START+.17)/1.543)*blend((verge.END+.17-along)/1.543)
    fringe=blend((left-3.973)/.788)
    shoulder=verge.crest(along)-.077+.276*np.maximum(left-4.701,0.)
    w=join*fringe*blend((10.743-left)/5.26)
    height+=w*(shoulder-height)
    flat=blend((along-verge.LOW)/2.31)*blend((verge.START+.047-along)/.619)
    flat*=blend((left-3.878)/.689)*blend((8.594-left)/3.617)
    height+=flat*(7.29+.252*np.maximum(0.,left-4.612)-height)
    mask=(height-earth)>.0007
    # Omit entirely buried cells. Underlap the boundary for a clean seam.
    cells=mask[1:,1:]|mask[:-1,:-1]|mask[1:,:-1]|mask[:-1,1:]
    indices=np.flatnonzero(cells)
    a,b=np.unravel_index(indices,cells.shape)
    q=a*len(X)+b
    # First three entries preserve the same diagonal as the campus DEM.
    poly=np.stack((q,q+1,q+len(X)+1,q+len(X)),axis=1)
    used,order=np.unique(poly.ravel(),return_inverse=True)
    p.add(np.c_[x.ravel()[used],y.ravel()[used],height.ravel()[used]].tolist(),
          order.reshape(-1,4).tolist(),"turf2")
    # Heights are used by the free-walk surface, never as a ray-test oracle.
    s.hill_grid=dict(x=float(X[0]),y=float(Y[0]),step=spacing,w=len(X),h=len(Y),
                     dz=np.rint(np.maximum(height-earth,0.)*1000).astype(int).ravel().tolist())
    s.hill_surface=(X,Y,height,earth)


def bed(s,x,y):
    if not hasattr(s,"hill_surface"):return s.z(x,y)
    X,Y,Z,_=s.hill_surface
    if not (X[0]<=x<X[-1] and Y[0]<=y<Y[-1]):return s.z(x,y)
    a=(x-X[0])/(X[1]-X[0])
    b=(y-Y[0])/(Y[1]-Y[0])
    i,j=int(a),int(b)
    u,v=a-i,b-j
    return max(s.z(x,y),float(Z[j,i]*(1-max(u,v))+max(0.,u-v)*Z[j,i+1]+
                       max(0.,v-u)*Z[j+1,i]+min(u,v)*Z[j+1,i+1]))


def steps(c,s,key):
    rng=Random(1204)
    p=c.part(key,"steps")
    d=c.part(key,"joints",1)
    rock=c.part(key,"border",1)
    for i,f in enumerate(h.FLIGHTS):
        x,y,z,a,rise,steps,width=f
        with p.at(x,y,z,-a),d.at(x,y,z,-a),rock.at(x,y,z,-a):
            prev=0.
            for j,depth in enumerate(steps):
                top=rise*(j+1)
                mat="stair" if i==2 else ("flag_grey","flag_light","flag0","granite")[rng.randrange(4)]
                w=width+(0. if i==2 else rng.uniform(-.027,.047))
                base=-.249 if i==2 else top-.718
                p.block(-w,w,prev,prev+depth,base,top,mat)
                if i!=2:
                    seam=rng.uniform(-.572,.556)
                    d.top(seam,prev+depth*.5,top+.0018,.007,depth,"joint")
                    d.box(seam,prev-.001,top-rise*.5,.007,.004,rise,"joint")
                    d.box(0,prev-.002,top-.017,w*2+.009,.029,.032,"stone")
                    if j%2==1:
                        for side in (-1,1):
                            rock.oval(side*(width+.316),prev+.118,top-.148,rng.uniform(.218,.338),
                                     depth*rng.uniform(.98,1.88),rng.uniform(.284,.594),
                                     rng.choice(("schist","gneiss","sandstone","foundation")),
                                     8,4,rng,.19)
                else:
                    d.box(0,prev-.003,top-.016,w*2+.014,.032,.033,"pavilion_sill")
                prev+=depth
    for f in (h.WEST,h.EAST):
        s.free(*h.point(f,sum(f[5])*.5),2.64,sum(f[5])+.4,-f[3])


def flagstone(c,s,key):
    p=c.part(key,"trail")
    q=c.part(key,"slate",1)
    rng=Random(1905)
    for label,(width,_) in h.TRACKS.items():
        pts,right=h.ribbon(label)
        n=len(pts)
        outer=width*.5
        verts=[]
        for j,((x,y,z),(u,v)) in enumerate(zip(pts,right)):
            a,b=outer+rng.uniform(0,.068),outer+rng.uniform(0,.068)
            if j in (0,n-1):a=b=outer
            for side,level in [(-a,z),(b,z),(-a,z-.554),(b,z-.554)]:
                verts.append((x+side*u,y+side*v,level))
        faces=[]
        for j in range(n-1):
            k=4*j
            faces.extend([(k,k+1,k+5,k+4),(k+2,k+6,k+7,k+3),
                          (k,k+4,k+6,k+2),(k+1,k+3,k+7,k+5)])
        k=4*(n-1)
        faces.extend([(0,2,3,1),(k,k+1,k+3,k+2)])
        p.add(verts,faces,"flag_dusk")
        # Irregular flagstones on the smooth grade. Stagger transverse joints.
        for j in range(n-1):
            u,v=pts[j],pts[j+1]
            w0,w1=right[j],right[j+1]
            def at(f,r):
                a=u*(1-f)+v*f
                dx,dy=w0*(1-f)+w1*f
                return a[0]+r*dx,a[1]+r*dy,a[2]+.006
            if j==0:prior=np.linspace(-outer,outer,6)
            row=np.linspace(-outer,outer,6)
            row[1:-1]+=rng.uniform(-.093,.093)*np.array([1,-1,1,-1])
            for col in range(5):
                a,b=prior[col:col+2];aa,bb=row[col:col+2]
                q.panel([at(.039,a+.012),at(.032,b-.013),at(.958,bb-.014),
                         at(.969,aa+.01)],rng.choice(("flag_grey","flag_hint","flag0","flag1","flag_light")))
            prior=row
        line=LineString(pts[:,:2])
        s.reserve.append(line.buffer(1.815))
    # A gently banked three-way landing with exact common edges. The
    # previous flat cylinder projected 14 cm above the east branch.
    edge=h.junction()
    count=len(edge)+1
    verts=np.vstack([h.JOIN,edge])
    faces=[]
    for j in range(1,count):
        k=1+j%(count-1)
        faces.extend([(0,j,k),(count,k+count,j+count),(j,j+count,k+count,k)])
        u,v=verts[j]-h.JOIN,verts[k]-h.JOIN
        if u[0]*v[1]-u[1]*v[0]<=0:raise ValueError("Inverted hillside junction")
        n=max(1,round(np.linalg.norm(u-v)/.327))
        for i in range(n):
            a=u+(v-u)*(i+.031)/n
            b=u+(v-u)*(i+.969)/n
            for row in range(6):
                r,t=(row+.047)/6,(row+.953)/6
                q.panel(np.array(h.JOIN)+[0,0,.005]+np.stack([r*a,t*a,t*b,r*b]),
                        rng.choice(("flag_grey","flag_hint","flag0","flag1","flag_light")))
    p.add(np.vstack([verts,verts-[0,0,.554]]).tolist(),faces,"flag_dusk")
    s.free(*h.JOIN[:2],4.14,4.14)
    x,y=h.STEPS_IN
    p.cyl(x,y,h.PORCH[2]-.708,1.246,.705,"flag_grey",36)
    s.free(x,y,3.,3.)


def build(c,s):
    key=c.group("hill","百年纪念亭 · 两面石阶与山径","prop",
                "NJU VR 2-08 / 2-09 / 2-04 / 2_d",(-302.,-211.))
    relief(c,s,key)
    twin_roof.build(c,s)
    steps(c,s,key)
    flagstone(c,s,key)
    s.free(-302,-214,41.5,29.34)


def cameras(c):
    cam=c.camera
    cam("Temple","百年纪念亭 · 路口",(-337.089,-195.885,8.8),(-298,-228,13.44),43.)
    cam("HillsideHigh","坡地两阶",(-307.555,-127.622,51.558),(-296,-209,10.3),58.)
    cam("HillsideWest","百年纪念亭 · 西坡",(-311.571,-211.533,11.037),(-295.68,-219.8,14.31),33.5)
    cam("HillsideSteps","西侧石阶",(-314.419,-197.451,8.685),(-311.651,-207.047,9.771),23.)
    cam("HillsideStepsEast","东侧石阶",(-289.71,-198.846,9.117),(-290.36,-208.714,10.313),21.)
    cam("HillsidePath","弯道回望",(-301.329,-212.932,12.434),(-313.6,-206.91,9.234),27.)
    cam("HillsidePortal","转角入口",(-292.883,-213.986,13.068),(-294.511,-219.527,13.286),20.4)
    cam("HillsideSeat","东南亭 · 回望西北亭",(*t.place(2.464,-2.504),t.DECK+1.609),
        (*t.place(-.722,.692),t.DECK+1.743),18.)
    cam("HillsideRoof","双顶天沟",(-304.14,-228.63,23.367),(-294.291,-221.099,16.537),30.)
    cam("HillsideSoffit","梁底与坐栏",(*t.place(-.526,.554),t.DECK+1.526),
        (*t.place(2.77,-2.805),t.BEAM+.809),17.)
    cam("HillsideSouth","南望路旁",(-299.982,-234.88,12.582),(-294.71,-220.7,14.942),35.)
    cam("HillsideNorth","北看入口",(-295.864,-204.3,10.215),(-294.444,-220.31,14.225),34.)
    cam("HillsideEast","东侧隐面",(-282.177,-220.621,13.15),(-294.33,-220.68,14.779),31.)
    for side,dx,dy in (("South",0,-1),("North",0,1),("West",-1,0),("East",1,0)):
        x,y=t.place(t.B*.5,-t.B*.5)
        cam("Hillside"+side+"Ortho","百年亭 · "+dict(South="南",North="北",West="西",East="东")[side]+"面",
             (x+dx*29,y+dy*29,14.816),(x,y,14.816),ortho=16.674)
