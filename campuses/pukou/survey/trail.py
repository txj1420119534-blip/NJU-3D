"""Three west approaches to Bamboo Hill in the Hall 15 street frame.

The common frames follow rear, dining and yun. Grade, width and continuation
under tree cover are estimates. See trail_fit for the observations and priors.
Rows store the centre on the walking surface, then the vector to the left
edge. The same sections generate geometry, navigation and camera heights.
"""
from math import sin,cos,radians,hypot
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator

import dining as d
import rear

KEY="hillPaths"
SOUTH=(88.5491231,-62.227652,1.7565851,3.0875237,1.7854462,
       .5388029,.5388029,.5388029,.1342886,.1342886,.1342886,0.)
NORTH=(72.2824383,164.8988598,1.4653093,-3.360083,1.527114,
       .5122155,.6006217,.4615209,.1985356,.1952886,.1945136,-1.573164)
FLIGHTS={"South":(19,SOUTH),"North":(27,NORTH)}
# First eleven stations of the middle path. The forward-facing camera
# sees a flare at the road, an S and the start of the upper traverse.
BEND=[
    (67.53,46.311377,.338577,3.803015),(69.95,46.454419,.34193,2.620966),
    (72.54,46.508103,.354744,2.007745),(75.67,46.503846,.424726,1.970193),
    (78.11,46.596201,.575542,1.927168),(81.04,46.948314,.865622,1.917134),
    (84.14,47.739953,1.321978,1.97082),(87.01,48.812094,1.799744,1.967368),
    (90.89,50.167428,2.355512,1.971159),(94.4,50.585999,2.883348,1.977294),
    (98.01,50.516082,3.39011,1.957398)]
# The remainder is interpolated towards the bend on the 2024 map.
TIE=[(101.52,51.086,3.866,1.951),(106.4,53.572,4.408,1.934),
     (111.53,56.307,4.692,1.943),(115.42,57.117,4.86,1.958),
     (119.657,57.228,4.978,1.961),(124.151,57.063,5.028,2.071)]
# Openings on the west kerb of Xishan Rd. Partial visual control only.
MOUTHS=[(123.19,-61.378,2.32),(123.28,57.08,2.224)]
# Stone stops, centres estimated independently on 2-12 and 2-17.
STOPS=[(68.387,45.523),(68.555,47.157)]
# Heights in the unobstructed start of 2-11 are shared by both branches.
LOW=rear.GRADE[18]
SLATE=[(65.926,-63.778,LOW,2.53),(66.633,-63.722,LOW,2.282),
       (69.732,-63.621,LOW,2.234),(72.42,-63.561,LOW+.012,2.302),
       (74.47,-63.397,LOW+.086,2.445),(77.29,-63.126,.5992,2.511),
       (80.63,-62.791,.941,2.387),(85.241,-62.434,1.382,2.314),
       (SOUTH[0],SOUTH[1],SOUTH[2],SOUTH[4]+.568)]
# Nosing of the north path has no raised cap. First 1.4 m widens to the drive.
START=[(68.45,165.226,rear.GRADE[21],3.095),(68.763,165.14,.862,2.754),
       (69.35,165.034,.947,1.966),(69.934,164.966,1.047,1.687),
       (71.528,164.942,1.332,1.548),(71.951,164.919,1.446,1.531),
       (*NORTH[:3],NORTH[4])]


def vector(x,y,z,w,angle=0.):
    return (x,y,z,-sin(angle)*w*.5,cos(angle)*w*.5)


@lru_cache(None)
def stairs(key):
    """Leading edges at foot and at each nosing, followed by a top section."""
    n,values=FLIGHTS[key]
    x,y,z,yaw,w,p1,p2,p3,r1,r2,r3,turn=values
    anchors=[0.,.52,1.]
    row=[vector(x,y,z,w,radians(yaw))]
    for i in range(1,n+1):
        a=i/n
        step=np.interp(a,anchors,[p1,p2,p3])
        h=np.interp(a,anchors,[r1,r2,r3])
        phi=radians(yaw+turn*a*a)
        if i==1:
            # Match the bottom edge to the first stone.
            row[0]=vector(x,y,z,w,phi)
        else:
            x+=step*cos(phi)
            y+=step*sin(phi)
        z+=h
        row.append(vector(x,y,z,w,phi))
    row.append(vector(x+step*cos(phi),y+step*sin(phi),z,w,phi))
    return np.asarray(row)


def approach(data,*,round_bends=False):
    """Cross sections of a curved, variable-width apron."""
    x,y,z,w=np.asarray(data).T
    curve=(CubicSpline if round_bends else PchipInterpolator)(x,np.c_[y,z,w])
    u=np.concatenate([np.linspace(a,b,max(1,int((b-a)/.241)),endpoint=False)
                      for a,b in zip(x,x[1:])]+[x[-1:]])
    v,h,width=curve(u).T
    slope=curve(u,1)[:,0] if round_bends else np.zeros(len(u))
    if round_bends:
        # Square off both ends against the straight kerb.
        slope*=np.clip(np.minimum(u-x[0],x[-1]-u)*1.64,0.,1.)
    dy=.5*width/np.sqrt(1.+slope*slope)
    return np.c_[u,v,h,-dy*slope,dy]


def meet(rows,edge,w,at_end=True):
    """Adjust the last two sections before the first stone."""
    j=-1 if at_end else 0
    dx,dy=edge[3:]
    rows[j]=(*edge[:3],*(np.array([dx,dy])*(w*.5/hypot(dx,dy))))
    for k in (1,2):
        i=j-k if at_end else k
        rows[i,3:5]+=rows[j,3:5]*np.array([1.-k/3.,0.])


def turn():
    # Both sides adhere to the 2-11 left image through the first half.
    # The outer edge tapers into the main stone path in the front image.
    data=[(65.942,-56.154,3.084),(70.884,-58.354,3.064),
          (73.964,-59.724,3.051),(75.331,-60.351,2.97),
          (76.75,-61.083,2.782),(78.11,-61.78,2.119),
          (79.44,-62.571,1.487),(80.17,-62.802,.92)]
    a=np.asarray(SLATE)
    z=PchipInterpolator(a[:,0],a[:,2])
    return approach([(x,y,float(z(x)),w) for x,y,w in data])


def align(rows):
    # At the south junction make a common seam. Bed and first stone
    # edge on the main walk own the join. Keep a short buried lip.
    x=rows[:,0]
    base=approach(SLATE)
    border=np.interp(x,base[:,0],base[:,1]+base[:,4])
    left=rows[:,1]+rows[:,4]
    right=rows[:,1]-rows[:,4]
    last=np.nonzero(left>border+.03)[0][-1]
    left=left[:last+1]
    right=np.maximum(right[:last+1],np.minimum(left-.04,border[:last+1]-.068))
    clipped=rows[:last+1].copy()
    clipped[:,1]=(left+right)*.5
    clipped[:,4]=(left-right)*.5
    return clipped


def summit(key):
    x,y,z=stairs(key)[-1,:3]
    if key=="South":
        # Behind the bamboo canopy. Follow the eastbound link on the
        # guide, not the previous six metre vehicle lane across the hill.
        data=[(x,y,z,2.353),(100.2,-61.634,4.309,2.248),(102.533,-61.521,4.198,2.21),
              (106.441,-61.165,3.622,2.174),(111.748,-60.901,2.543,2.147),
              (118.113,-61.239,1.154,2.131),(124.264,-61.389,.186,2.286)]
    else:
        data=[(x,y,z,NORTH[4]),(87.614,163.841,z+.012,1.711),
              (88.341,163.771,z+.06,1.758),(90.219,163.714,z+.174,1.874),
              (91.393,163.685,z+.197,1.967)]
    return approach(data)


def centre():
    a=approach(BEND,round_bends=True)
    b=approach(BEND[-2:]+TIE,round_bends=True)
    return np.r_[a,b[b[:,0]>a[-1,0]+.001]]


def profiles():
    lower=approach(SLATE)
    upper=approach(START)
    # The carriageway curves away to the west. Splay the leading
    # section to overlap its rim by at least 0.12 m at both corners.
    upper[0,0]=68.221
    upper[0,3]=-.318
    s=stairs("South")
    n=stairs("North")
    e=summit("South")
    hill=summit("North")
    meet(lower,s[0],SOUTH[4]+.568)
    meet(upper,n[0],NORTH[4])
    meet(e,s[-1],SOUTH[4]+.568,False)
    meet(hill,n[-1],NORTH[4],False)
    return dict(Flag=lower,Fork=align(turn()),Exit=e,Bend=centre(),Flare=upper,Crest=hill)


def grade(s):
    """Seat the two stairs and leave the existing cross roads undisturbed.

    Heights are millimetre-scale *model* targets in the local street datum.
    The DEM has only 4/8 m nodes. The path itself uses analytic sections.
    """
    x,y=d.local(s.xx,s.yy)
    mask=(x>=64.)&(x<=130.)&(y>=-84.)&(y<=188.)
    x=x[mask]
    y=y[mask]
    old=s.zz[mask]-d.Z
    deck=profiles()
    def ease(u):
        t=np.clip(u,0.,1.)
        return t*t*(3.-2.*t)
    for a,b,c in (("Flag","South","Exit"),("Flare","North","Crest"),("Bend",None,None)):
        data=deck[a]
        if b:
            run=stairs(b)
            data=np.concatenate((data,run[1:-1],deck[c]))
        axis=np.interp(x,data[:,0],data[:,1])
        h=np.interp(x,data[:,0],data[:,2])
        # The coarse grid may cut diagonally across the foot of a flight.
        # Leave a deeper bed below the risers and their shoulders.
        if b:
            p,q=run[0,0],run[-1,0]
            on=ease((x-p+4.2)/4.35)*ease((q+4.15-x)/4.34)
            h-=on*(.153+.048*(s.step==8))
        if b=="North":
            # Ease back to the ridge. Its path now runs over the crest,
            # instead of slicing across the upper half of the flight.
            weight=ease((x-68.126)/2.32)*ease((102.34-x)/10.83)
            weight*=ease((18.62-abs(y-axis))/9.21)
            # Only one coarse vertex lies below the first seven steps
            # on the 8 m grid. Leave it low. The shoulder is a separate
            # surface that follows the individual steps up from the foot.
            if s.step==8:
                h=np.where(x<76.,np.minimum(h,.936),h-.057)
            else:
                h=np.where(x<72.,np.minimum(h,.871),h-.039)
        else:
            weight=ease((x-65.92)/4.18)*ease((124.373-x)/5.233)
            h-=ease((x-73.84)/5.)*ease((122.62-x)/7.687)*(.036 if s.step==4 else .106)
            weight*=ease((20.41-abs(y-axis))/11.13)
        old+=weight*(h-.089-old)
    s.zz[mask]=old+d.Z


def adjust(s,data):
    """Blend to the *actual* crest or Xishan Road mesh under the last stones."""
    for key in ("Crest","Bend","Exit"):
        rows=data[key]
        x,y,z,u,v=rows.T
        a,b={"Crest":(87.48,89.51),"Bend":(117.499,123.362),"Exit":(117.734,122.523)}[key]
        factor=np.clip((x-a)/(b-a),0.,1.)
        factor=factor*factor*(3.-2.*factor)
        top=np.array([s.z(*d.world(p,q))-d.Z for p,q in zip(x,y)])
        z+=factor*(top+(.137 if key=="Crest" else .106)-z)


def riser_rows(key):
    """Short symmetric foot transitions over each physical riser."""
    rows=stairs(key)
    out=[]
    for i,r in enumerate(rows[1:-1],1):
        dx,dy=r[3:]
        w=hypot(dx,dy)
        for k in (-1,1):
            out.append([r[0]+k*.162*dy/w,r[1]-k*.162*dx/w,rows[i-(k<0),2],dx,dy])
    out.extend(rows[-1:])
    return np.array(out)


def guide(data):
    # Join the approach to the first riser without a gap in the guide.
    surfaces={}
    earth={}
    for name,start,end in (("South","Flag","Exit"),("North","Flare","Crest")):
        run=riser_rows(name)
        x=run[0,0]
        rows=data[start]
        surfaces[name]=np.r_[rows[rows[:,0]<x-.064],run,data[end][1:]]
        # Continuous supporting grade, close to the bottom of each riser.
        stone=stairs(name)
        slope=stone[1:].copy()
        slope[:,2]=stone[:-1,2]
        if name=="South":slope[:,3:]*=1.+.568/SOUTH[4]
        earth[name]=np.r_[rows[:-1],slope,data[end][1:]]
    for key in ("Bend","Fork"):surfaces[key]=data[key]
    earth["Bend"]=data["Bend"]
    def bank(rows):
        return np.c_[rows[:,:3],np.hypot(*rows[:,3:].T)].round(6).tolist()
    return dict(origin=[d.X,d.Y,d.Z,d.ANGLE],stops=STOPS,
                banks={k:bank(a) for k,a in earth.items()},
                slabs={k:a.round(6).tolist() for k,a in surfaces.items()})


def shoulder(q,y,ground):
    """Exposed leaf mould and soil under a raised walk, local metres."""
    x,v,z,w=q
    outside=max(0.,abs(y-v)-w+.052)
    fill=z-.063-ground
    run=max(1.16,1.44+1.785*fill)
    alpha=max(0.,1.-outside/run)
    return ground-.024+(fill+.024)*alpha


def station(rows,x,y,pad=.0):
    """Station from the intersection of a ray with consecutive sections."""
    j=max(0,np.searchsorted(rows[:,0],x-.95)-1)
    for a,b in zip(rows[j:],rows[j+1:]):
        if a[0]>x+.95:break
        s=(x-a[0])*a[4]-(y-a[1])*a[3]
        t=(b[0]-x)*b[4]-(b[1]-y)*b[3]
        if s<-.000002 or t<-.000002 or s+t<1.e-7:continue
        q=a+(b-a)*s/(s+t)
        if hypot(x-q[0],y-q[1])>hypot(*q[3:])+pad:continue
        return float(q[2])
    return None


def prepare(guide):
    if not guide:return None
    return {k:np.asarray(q) for k,q in guide["slabs"].items()}


def level(slabs,x,y,base):
    u,v=d.local(x,y)
    keys=("South","Fork") if v<0 else ("North",) if v>121. else ("Bend",)
    for k in keys:
        h=station(slabs[k],u,v,.014)
        if h is not None:return d.Z+h
    return base+.091


def corridors(s):
    import shapely as sh
    data=profiles()
    adjust(s,data)
    s.hill_paths=data
    s.c.hill_guide=guide(data)
    for k,rows in s.c.hill_guide["slabs"].items():
        pts=[d.world(*pt[:2]) for pt in rows]
        line=sh.LineString(pts)
        n={"South":"竹山小路一","Bend":"竹山小路二","North":"竹山小路三","Fork":"卵石岔路"}[k]
        w={"South":2.29,"Bend":1.981,"North":1.539,"Fork":2.8}[k]
        s.c.lanes.append(dict(name=n,width=w,points=pts,rear_seed=(0.,[])))
        s.routes.append(line)


def verge(x,y):
    """Keep the three closest bamboo clusters off the east end of the S."""
    u,v=d.local(x,y)
    if 112.<u<120. and 52.<v<62.:
        bend=centre()
        axis=np.interp(u,bend[:,0],bend[:,1])
        if abs(v-axis)<3.756:return d.world(u,axis+(3.756 if v>axis else -3.756))
    return x,y


def clear(x,y):
    """Prevent the older generic nursery from growing through a stone path."""
    if not -555.6<x<-494.33 or not -222.2<y<46.:return False
    u,v=d.local(x,y)
    if not 65.9<u<122.34:return False
    return (-71.18<v<-50.83 or 40.27<v<65.794 or
            u<97.1 and 157.03<v<174.3 or 81.<u<95.16 and 138.<v<186.)


def windows():
    from yun import stations
    def crop(station,side,n,x,y,w,h,s):
        edge,x0,y0,x1,y1=(round(k*s) for k in (n,x,y,x+w,y+h))
        pose=stations()[2] if station=="2-17" else d.campus(rear.EYE[station])
        return station,side,pose,edge,x0,y0,x1-x0,y1-y0
    return {
        "HillSlate":crop("2-11","f",5120,1848,2181,978,704,.79),
        "HillAngle":crop("2-11","f",2560,0,0,2560,2560,.35),
        "HillLeft":crop("2-11","l",2560,0,0,2560,2560,.35),
        "HillTrees":crop("2-11","r",2560,0,0,2560,2560,.35),
        "HillApron":crop("2-11","b",2560,0,0,2560,2560,.38),
        "HillBend":crop("2-12","f",5120,801,2194,968,771,.80),
        "HillRiver":crop("2-12","f",2560,0,0,2560,2560,.36),
        "HillPole":crop("2-12","l",2560,0,0,2560,2560,.36),
        "HillFace":crop("3-10","f",2560,0,0,2560,2560,.36),
        "HillStep":crop("3-10","f",5120,2191,1854,752,1230,1.08),
        "HillCorner":crop("3-10","l",2560,0,0,2560,2560,.36),
        "HillClinic":crop("3-10","b",2560,0,0,2560,2560,.36),
        "HillAboveS":crop("2-17","d",8704,2560,2048,2560,2560,.33),
        "HillAboveN":crop("2-17","d",8704,4096,5632,2560,2560,.33)}


def way(points):
    return [(a,b) for a,b,*_ in points]


ASCENT=[(63.956,-63.78),*way(SLATE),*way(stairs("South")[4:-1:4]),
        *way(summit("South")[::10]),(124.264,-61.389),(126.462,-61.412)]
FORK=[(64.15,-55.381),(65.942,-56.154),(70.884,-58.354),
      (73.964,-59.724),(75.331,-60.351),(76.75,-61.083),
      (78.476,-61.91),(79.744,-62.524),(80.63,-62.791),(83.279,-62.684),
      (85.241,-62.434),(87.738,-62.280)]
STREAM=[(63.364,46.373),*way(BEND+TIE),(127.257,57.041)]
STAIR=[(66.313,165.315),*way(START),*way(stairs("North")[4:-1:4]),
       *way(summit("North")[:-3:5]),(90.172,163.714)]
# Close the circuit on the straight reach, midway between the two turns.
RING=[(65.104,-19.64),(64.92,-35.87),(64.318,-49.28),(64.036,-58.114),
      (63.99,-60.952),(64.134,-62.168),(64.548,-63.016),(65.127,-63.55),
      *ASCENT[1:-2],(123.966,-61.376),(124.739,-61.179),(125.431,-60.739),
      (125.829,-59.996),(125.966,-58.941),(126.067,-35.4),(126.27,1.46),
      (126.62,29.98),(127.04,46.46),(127.132,53.75),(127.041,55.059),
      (126.761,55.791),(126.234,56.404),(125.301,56.888),*STREAM[-2:0:-1],
      (66.741,46.132),(66.11,45.686),(65.724,44.957),(65.587,43.955),
      (65.446,26.012),(65.296,6.024),(65.104,-19.64)]
WALKS=[
    ("TrailSlate","竹山西坡 · 从 18 幢上南梯到西山路",.993,ASCENT),
    ("TrailReturn","竹山南梯 · 回望 18 幢后门",.958,ASCENT[::-1]),
    ("TrailFork","竹山西坡 · 从卵石岔口走到南梯前",1.109,FORK),
    ("TrailBend","19 幢对面 · 穿过石球沿曲径上行",1.151,STREAM),
    ("TrailRiver","西山路 · 弯道下行至公寓东路",1.131,STREAM[::-1]),
    ("TrailNorth","21 幢北 · 穿过竹林登北梯",.758,STAIR),
    ("TrailDown","北梯下行 · 从山脊石径到北弯",.754,STAIR[::-1]),
    ("TrailCircuit","竹山南环 · 公寓东路、南梯、西山路与曲径",1.152,RING)]
KEYS={row[0] for row in WALKS}


def gaze(key,x,y,z,u,v,h,s,blend):
    # Ease the gaze down when approaching the first edge from above.
    a,b=d.local(x,y)
    if key=="TrailDown":
        h-=.83-.208*blend(a,73.,68.)
    elif key=="TrailReturn":
        h-=.553+.416*blend(a,86.,90.)*blend(a,106.,100.)
    elif key=="TrailCircuit":
        h-=.501+.165*blend(b,28.,46.)-.17*blend(a,122.,126.)
    elif key=="TrailFork":
        h-=.728-.471*blend(a,78.,86.)
    elif key=="TrailNorth":
        h-=.52+.293*blend(a,83.,87.)
    else:h-=.623
    return u,v,h


def cameras(c):
    for key,title,eye,aim,lens in (
        ("Lower","18 幢对面 · 南梯与石径", (72.075,-63.155,1.908),(89.,-62.87,2.123),20.),
        ("Join","南梯 · 由卵石岔口望石径",(68.831,-57.476,1.955),(78.902,-62.284,1.525),20.27),
        ("Flight","南梯 · 从坡脚向上",(84.914,-62.51,2.985),(93.298,-61.817,3.402),25.46),
        ("Lookout","南梯 · 从顶级向下望公寓",(99.033,-61.665,5.967),(81.63,-62.767,.349),21.3),
        ("Exit","南梯 · 往西山路的下坡，走向推定",(108.502,-61.077,4.898),(120.04,-61.25,1.833),20.97),
        ("Flag","石板路 · 回望 18 幢后门",(76.052,-63.259,2.161),(58.511,-68.437,2.662),19.58),
        ("Bend","19 幢对面 · 双石球和弯道",(62.225,42.166,1.814),(76.993,46.681,1.538),21.24),
        ("Stone","穿过两枚石球",(65.038,46.345,1.985),(72.464,46.476,.845),18.296),
        ("Middle","竹林曲径 · 卵石路面",(77.832,46.551,2.221),(91.87,50.237,3.375),26.55),
        ("West","竹林曲径 · 回望 19 幢",(87.852,49.114,3.614),(65.,45.356,1.57),22.243),
        ("North","21 幢北侧 · 竹林石阶",(64.568,165.637,2.506),(77.257,164.613,2.931),21.78),
        ("Wall","北梯 · 入口收窄处",(70.48,164.955,2.799),(80.379,164.403,4.361),22.65),
        ("Rise","北梯 · 在第十级回望北弯",(77.601,164.564,5.089),(68.327,165.122,1.933),19.569),
        ("Top","北梯 · 从山脊下望",(87.425,163.863,8.417),(70.25,165.45,1.012),20.43),
        ("Overview","竹山西坡 · 从北梯望南梯",(86.76,218.34,75.85),(92.813,68.52,7.173),27.239),
        ("Air","竹山西坡 · 从公寓区鸟瞰竹林",(-67.661,53.971,122.639),(99.34,47.011,3.039),22.17)):
        c.camera("Trail"+key,title,d.world(*eye),d.world(*aim),lens)
