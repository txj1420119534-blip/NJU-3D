"""Calibrated frames around the planted island. See notes/verge.md."""


def windows():
    import aster as a
    from crown import GARDEN
    from forecourt import VANTAGE
    local=(*VANTAGE[:4],2.207,VANTAGE[5])
    return {
        "VergeWide":("421451","photo1280",a.DRONE,2304,384,400,1700,885),
        "VergeEast":("421451","photo1280",a.DRONE,4032,3020,963,709,897),
        "VergePatch":("1-08","f",a.AVENUE,8448,5697,4397,845,1224),
        "VergeStars":("1-08","f",a.AVENUE,4224,2324,2208,1260,1105),
        "VergePier":("1-08","f",a.AVENUE,4224,1301,2272,999,1028),
        "VergeWest":("421451","photo1280",a.DRONE,4032,920,1105,770,1149),
        # C uses a camera fitted to 1-07_l in P19. Its input angles
        # already point to the left, so render its front sensor.
        "VergeNear":("1-07_l","f",a.EAST,4224,1544,3097,1268,1112),
        "VergeSide":("1-07","l",GARDEN,4224,1544,3097,1268,1112),
        "VergeLawn":("1-03","f",a.LAWN,1840,835,749,959,468),
        "VergeBack":("1-18","b",local,1396,0,393,1396,651),
        "VergeTurn":("model","f",(11.07,79.14,-1.892,45.06,-5.4,0.),1280,0,280,1280,720),
        "VergeHill":("model","f",(20.52,66.16,-1.892,17.,-1.81,0.),1280,0,280,1280,720),
        "VergeDown":("model","f",(26.31,35.64,-.958,191.2,-5.2,0.),1280,0,280,1280,720),
        "VergeCedar":("model","f",(-8.31,69.662,-1.893,11.83,3.2,0.),1280,0,280,1280,720),
        "VergeBay":("model","f",(-11.97,67.913,-1.893,33.24,3.7,0.),1280,0,280,1280,720),
        "VergeCars":("model","f",(-10.03,42.71,-1.18,183.6,-3.1,0.),1280,0,280,1280,720),
        "VergeJoint":("model","f",(24.05,91.82,31.,-17.8,-48.61,0.),1536,0,342,1536,864),
    }


# Road and apron controls after resection on the P72 relief, see
# star_lane_fit.py. Do not silently re-fit on every terrain resolution.
KEY="starVerge"
GARDEN="starTrees"
WEST="中央大道西侧道"
EAST="中央大道东侧道"
LEFT="花带西步道"
RIGHT="花带东步道"
LINK="东北通道"
SPUR=((-161.,-44.),(-136.,-41.4),(-107.,-36.),(-35.,-36.),(-17.43,-35.611))
WIDTH=6.794
PLAZA=-83.28
EAST_Z=.072
WEST_Z=.071
WALK_Z=.083
CROSS=(-19.09,25.42,-38.018,-32.562)
BRICK=.124
TAPER=1.548
TAPER_END=.012


def level(x,y,terrain,east_arm,returning):
    west,east,south,north=CROSS
    if south<=y<=north:
        return terrain+(BRICK if west<=x<=east else east_arm)
    if returning:
        if y>=south-TAPER:
            return terrain+WEST_Z+.002+.044*(y-south+TAPER)/(TAPER+TAPER_END)
        return terrain+(WEST_Z if y> -81.4 else WALK_Z)
    return terrain+(EAST_Z if y>=-81.8 else WALK_Z)


def joint(y):
    return 27.671+.411464*(y+55.)


def parking(y):
    # The extrapolated line would hit the flower path near its south
    # end. Two additional 1-08_f ticks lie west of that extrapolation.
    if y< -95.245:return -8.901-.06555*(y+95.245)
    if y< -84.874:return -8.846-.005303*(y+84.874)
    return -9.766-.046296*(y+65.)


def grade(s):
    """Delay the east bank until beyond the running surface.

    Use the local axis as the grade reference. Taper the correction
    across the bank. It does not determine an absolute height.
    """
    import numpy as np
    def smooth(v):
        t=np.clip(v,0.,1.)
        return t*t*(3.-2.*t)
    x,y=s.X[None,:],s.Y[:,None]
    from_axis=s.zz[:,np.argmin(abs(s.X-14.))][:,None]
    outer=(x-joint(y)-3.674)
    reach=smooth((x-19.)/8.)*smooth((s.step+10.-outer)/9.)
    feather=smooth((y+75.)/10.)*smooth((-31.-y)/8.)
    s.zz+=(from_axis-s.zz)*reach*feather


# Across the top, join the existing east arm of the hall crossing.
# The joint is lost in the worn concrete before reaching the plaza.
CURVE=((15.01,-162.),(17.13,-140.),(17.11,-125.),(16.97,-96.),
       (16.23,-84.),(16.19,-81.06),(16.752,-78.294),(17.975,-75.864),
       (19.966,-73.017),*((joint(y),y) for y in (-70.08,-67.,-62.,-55.,-45.,-38.,-35.52)))
BACK=((-14.1,-162.),(-10.22,-140.),(-10.52,-125.),(-12.10,-96.),
      (-12.129,-84.),(-12.4,-72.),(-12.819,-62.),(-13.147,-55.),
      (-13.58,-46.),(-14.019,-38.14),(-14.06,-35.52))
FLOWERS=((11.46,-149.),(13.37,-140.),(13.09,-125.),(12.18,-96.),
         (11.547,-86.),(11.459,PLAZA))
OPPOSITE=((-4.13,-149.),(-3.27,-140.),(-4.05,-125.),(-6.1,-96.),
          (-6.19,-84.),(-6.192,PLAZA))
PROFILES={WEST:(10.1,BACK),EAST:(WIDTH,CURVE),LEFT:(1.86,OPPOSITE),RIGHT:(1.86,FLOWERS)}
# The patch nearest the camera stops just short of the centre joint.
# The extent of the far one is uncertain under the canopy.
REPAIRS=(((20.174,-68.012),(joint(-68.883)-.024,-68.883),
          (joint(-66.972)-.024,-66.972),(20.993,-66.125)),
         ((joint(-48.82)+.026,-48.82),(33.026,-50.55),
          (34.217,-47.709),(joint(-45.148)+.026,-45.148)))
GRATE=(32.084,-48.481)
LIGHTS=((19.717,-63.024,3.674),(20.701,-38.829,3.667),(-5.762,-39.451,3.656))
POST=(38.19,-41.13)


def seed(s,name,coords,width):
    """Keep the sampling exclusions for other districts reproducible."""
    from shapely import LineString
    s.reserve.append(LineString(coords).buffer(width*.5+1.15))
    s.c.lanes.append(dict(name=name,width=width,points=coords))
    s.routes.append(LineString(PROFILES[name][1]))


def finish(c):
    seen=set()
    for row in c.lanes:
        name=row["name"]
        if name==LINK:row.update(points=SPUR)
        if name in PROFILES:
            if name in seen:raise ValueError(name)
            seen.add(name)
            w,points=PROFILES[name]
            row.update(width=w,points=points)
    if seen!=PROFILES.keys():raise ValueError(seen)


def replace(group,x,y):
    if group in {"grove","copse","garden","lighting"}:
        return ((-7.<x<15.7 and -96.<y< -37.06) or
                (15.7<=x<=40. and -84.2<y< -37.06) or
                (group=="garden" and 20.53<x<23. and -101.7<y<=-84.2))
    return group=="cars" and -16.<x<19. and -89.<y< -39.


# Eye controls reach the eastern brick path, then bend onto the
# flared concrete corner and keep the turfed triangle intact.
SWEEP=(
    (12.18,-96.),(11.756,-90.32),(11.542,-86.04),(11.84,-83.891),
    (13.268,-82.238),(15.692,-80.292),(17.036,-78.146),(18.262,-75.462),
    (19.624,-72.487),(20.772,-69.528),(21.71,-66.629),
    *((joint(y)-2.027,y) for y in (-62.511,-56.,-49.,-43.062)),
    (32.162,-39.726),(32.636,-37.977),(32.041,-36.714),
    (30.548,-35.96),(27.188,-35.676),(20.543,-35.612),(15.616,-35.609),
    (12.379,-35.337),(9.98,-34.15),
)
RETURN=(
    (9.98,-34.15),(6.391,-35.159),(.444,-35.522),
    (-6.141,-35.538),(-9.196,-35.859),(-11.073,-36.838),
    (-12.016,-38.68),(-12.251,-42.215),(-12.172,-48.982),
    (-11.808,-55.219),(-11.576,-61.61),(-11.391,-66.794),(-11.231,-72.726),
    (-11.105,-76.116),(-10.556,-78.611),(-9.148,-80.106),
    (-7.728,-81.284),(-6.867,-82.381),(-6.294,-84.365),(-6.206,-87.152),
    (-6.1,-96.),(-5.39,-106.49),(-4.607,-117.77),(-4.05,-125.),
)


def look(motion,s,fps,returning):
    """Ease the glance across the plinth in plan and elevation.

    Keep an angular margin both above the crown and below the nearest
    point of the circular paving. Use the same framing in the 24 fps
    walking film and the web guide. All distances are along the walk.
    """
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    import aster as star
    def window(start,stop):
        t=np.clip((s-start)/(stop-start),0.,1.)
        return t*t*(3.-2.*t)
    def blend(current,target,t):
        a=target-current
        return current+t*np.arctan2(np.sin(a),np.cos(a))
    eye=motion[:,:3]
    x,y,z=eye.T
    a,b,h=(motion[:,3:6]-eye).T
    yaw=np.unwrap(np.arctan2(a,b))
    pitch=np.arctan2(h,np.hypot(a,b))
    zoom=motion[:,6].copy()
    if returning:
        face=window(26.,46.)*window(79.,62.)
        # Glance back across the lawn as the return leaves the plaza.
        lawn=1.-window(1.7,13.6)
        yaw=blend(yaw,np.arctan2(1.12-x,-73.-y),lawn)
        pitch=pitch*(1.-lawn)+lawn*.081
    else:
        face=window(310.,336.)*window(390.7,374.3)
        # Pass the first light, look up the diagonal, then turn with
        # the transverse path. Delay the facade view until the crossing.
        hall=window(412.,426.)*window(468.,452.)
        yaw=blend(yaw,np.arctan2(6.32-x,np.maximum(.55,-y)),hall)
        front=np.arctan2(5.12-z,np.hypot(6.32-x,y))
        pitch+=hall*(front-pitch)
        zoom-=3.41*hall
    r=np.hypot(star.X-x,star.Y-y)
    high=np.arctan2(star.Z+star.TIP-z,r)
    low=np.arctan2(star.Z-z,np.maximum(.1,r-star.RADIUS))
    centre=.5*(high+low)
    focal=8.13/np.maximum(.15,np.tan(.5*(high-low)))
    heading=np.arctan2(star.X-x,star.Y-y)
    if returning:
        heading=np.maximum(heading,np.deg2rad(79.))
    else:
        heading=np.maximum(heading,np.deg2rad(-91.5))
    yaw=blend(yaw,heading,face)
    pitch+=face*(centre-pitch)
    zoom+=face*(np.clip(focal,12.67,20.26)-zoom)
    # A fixed horizontal ray length avoids faster interpolation when
    # the gaze narrows around a sharp turn.
    def ease(a,seconds):
        return gaussian_filter1d(a,fps*seconds,mode="nearest")
    take=1. if returning else window(299.,309.)*window(473.,464.)
    yaw+=take*(ease(yaw,.859)-yaw)
    pitch+=take*(ease(pitch,.556)-pitch)
    zoom+=take*(ease(zoom,1.121)-zoom)
    ray=np.c_[np.sin(yaw),np.cos(yaw),np.tan(pitch)]
    length=np.hypot(a,b)
    length+=take*(5.26-length)
    if returning:
        motion[:,3:6]=eye+length[:,None]*ray
    else:
        active=take>0.
        motion[active,3:6]=eye[active]+length[active,None]*ray[active]
    motion[:,6]=zoom
