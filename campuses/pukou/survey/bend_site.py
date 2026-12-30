"""Provisional east bend of Yuying Road. See bend_fit.py and notes/bend.md."""
from math import pi,cos,sin
import numpy as np

KEY="bendScreen"
X,Y,Z=-225.417027,-154.353390,-1.298334
YAW=.11019974
ANGLE=pi*.5-YAW
WIDTH,HEIGHT,FOOT,OFFSET=7.468412,4.149286,1.801669,.3330565

# East edge clears the -224 m terrain column for both triangulations.
CX,CY=-223.432,-162.141
DT,DZ,N,STAIR_WIDTH,LAND=.331,.141,7,3.886,2.184
CZ=-1.789
HOLD=(N-1)*DT
TOP=HOLD+LAND
AZ=pi+.2319
CO,SI=cos(AZ),sin(AZ)


def stair(t,d):
    return CX+CO*t-SI*d,CY+SI*t+CO*d


def local(x,y):
    return (x-CX)*CO+(y-CY)*SI,-(x-CX)*SI+(y-CY)*CO


# Exact matching ends for the two pieces of asphalt. Keep the first
# and last short segments straight for the flat caps of each ribbon.
WEST=[(-272.478,-136.974),(-268.315,-138.685),(-263.594,-140.092),
      (-258.66,-141.318),(-253.574,-142.18),(-251.038,-142.391)]
TURN=[(-248.43,-142.391),(-245.29,-142.391),(-237.104,-142.283),
      (-231.44,-142.119),(-227.334,-142.433),(-224.11,-143.392),
      (-221.897,-144.888),(-219.466,-147.571),(-216.622,-150.268),
      (-212.75,-152.577),(-209.865,-153.78),(-206.31,-154.546),
      (-202.61,-154.852),(-199.897,-154.921),(-196.093,-154.814)]
# In the aerial the white line continues to the west of the six bays.
WHITE=[(-216.091,-145.964),(-214.827,-146.572),(-212.909,-147.405),
       (-210.627,-148.348),(-208.743,-149.027),(-206.771,-149.572),
       (-205.245,-149.882),(-203.508,-150.047),(-202.047,-150.187),
       (-199.801477,-150.390633)]
EXIT=[(-252.428,-158.87),(-251.358,-156.46),(-250.998,-154.131),
      (-251.282,-151.362),(-251.746,-148.58),(-251.944,-146.262)]
ELBOW=[(-251.98,-144.398),(-251.928,-142.785)]
NORTH=[-278.71,-275.73,-270.,-265.,-260.,-254.,-248.43,-241.,-235.,-229.,-225.,
       -218.,-212.,-206.,-201.,-195.]
LEVEL=[4.09,4.016,3.763,3.37,2.778,2.137,1.466,.648,-.047,-.764,-1.208,-1.698,
       -1.985,-2.133,-2.249,-2.352]


def xy(u,v):
    return X+sin(YAW)*u-cos(YAW)*v,Y+cos(YAW)*u+sin(YAW)*v


def turnout():
    import shapely as sh
    return sh.Polygon([xy(4.156,-.091),(-224.11,-147.62),(-217.581,-146.941),
          (-202.231,-153.91),(-206.647,-165.566),(-211.438,-166.342),
          (-219.174,-166.974),(-222.588,-166.617),
          stair(.119,STAIR_WIDTH*.5+.113),stair(.119,-STAIR_WIDTH*.5-.132),
          (-224.839,-159.453),xy(-4.193,-.1)])


def landing():
    return [CX,CY,CZ,CO,SI,STAIR_WIDTH,DT,DZ,N,TOP]


def level(x,y,base):
    t,d=local(x,y)
    if 0.<=t<=TOP and abs(d)<=STAIR_WIDTH/2:
        return CZ+min(N,1+int(t/DT))*DZ
    return base+.024


def visit():
    path=[(-10.9,-.614),(-4.717,-.624),(-.67,-.623),(2.644,-.643),
          (3.053,-.516),(3.297,-.216),(3.274,.267),(3.017,.533),
          (2.612,.588),(-.644,.604),(-4.812,.621),(-8.872,.63)]
    return ("TwinLanding","育英路 · 林边短梯折返（推定）",.887,[stair(*p) for p in path])


def grade(s,smooth):
    """Subgrade along the bend and below the isolated coping."""
    import gallery_site as gallery
    import shapely as sh
    x,y=s.xx,s.yy
    previous=s.zz.copy()
    pts=np.asarray([(-279.657,-133.32),(-276.481,-134.561),*WEST,*TURN])
    rise=np.interp(x,NORTH,LEVEL)
    dy=y-np.interp(x,*pts.T)
    taper=smooth((26.4-abs(dy))/12.) if s.step==8 else smooth((21.4-abs(dy))/10.85)
    mask=smooth((x+279.)/9.)*smooth((-195.-x)/12.)*taper
    # Preserve the known stairway exit. Blend the extension into the road.
    cut=smooth((x+246.)/5.93)
    bypass=smooth((y+158.)/8.)
    mask*=cut+(1.-cut)*bypass
    s.zz+=mask*(rise-.096+.0036*dy-s.zz)
    # Approach the dark screen up a slight ramp. Tie into the level row
    # near the gallery, preserving a little clearance under the plinth.
    u=(x-X)*sin(YAW)+(y-Y)*cos(YAW)
    v=-(x-X)*cos(YAW)+(y-Y)*sin(YAW)
    pad=smooth((10.25-abs(u))/5.)*smooth((10.1-abs(v))/6.)
    z=Z-.413-.014*u-.012*np.minimum(v,0.)
    s.zz+=pad*(z-s.zz)
    # Follow the old stone walk at the southern end. Limit the descent
    # to the carriageway in the two terrain meshes.
    approach=np.interp(y,[-165.,-160.,-156.,-152.,-148.,-146.],
                         [2.665,2.667,2.422,2.151,1.886,1.788])
    a=smooth((x+262.)/6.)*smooth((-242.-x)/6.)
    a*=smooth((y+164.)/4.)*smooth((-144.4-y)/4.4)
    s.zz+=a*(approach-s.zz)
    # Do not carry the slope of the hill, the plinth or the path
    # sideways over the last 4 m of the asphalt.
    skirt=10.68+.62*smooth((x+246.)/6.) if s.step==4 else 10.392+2.663*smooth((-225.-x)/6.)*smooth((x+257.)/16.)
    band=4.4-.5*smooth((x+246.)/6.) if s.step==4 else 3.9
    rim=smooth((x+272.)/6.)*smooth((-202.-x)/9.)*smooth((dy+skirt)/band)*smooth((12.-dy)/4.)
    s.zz+=rim*(rise-.096+.0036*dy-s.zz)
    # Keep the screen coping visible on the coarse grid too.
    if s.step==8:
        s.zz-=.186*smooth((x+238.)/6.)*smooth((-216.-x)/8.)*smooth((y+169.)/9.)*smooth((-145.-y)/7.)
    else:
        # Match crossfall onto the east half of the northern trail.
        shoulder=smooth((x+252.)/4.)*smooth((-240.-x)/8.)
        s.zz-=shoulder*np.interp(y,[-160.,-156.,-152.,-148.],[0.,.173,.309,0.])
    # A short exposed flight to the south. Form enough subgrade for the
    # terrace but keep the apex below each stone cap at both step sizes.
    t,d=local(x,y)
    mask=smooth((15.-abs(d-.646))/6.)*smooth((t+11.2)/4.3)*smooth((15.-t)/6.2)
    mask*=smooth((-154.-y)/6.)
    z=CZ-.097+.313*np.maximum(0.,t-3.596)
    s.zz+=mask*(z-s.zz)
    # Keep subgrade under the gallery and a graded cut around the north
    # footpath. Do not blend their surveyed or fitted levels back into
    # the road shoulders, including the diagonals on the 8 m grid.
    u,v=gallery.local(x,y)
    # The gallery ends at x = -210.56. Restore its last shared column at
    # -216, but keep -220 and -224 on the level short-stair forecourt.
    keep=smooth((u+8.)/4.)*smooth((x+220.)/4.)*smooth((v+10.)/5.)*smooth((17.-v)/7.)
    use=(x>-260.)&(x<-188.)&(y>-156.)&(y<-105.)
    rd=sh.distance(sh.LineString([*WEST,*TURN]),sh.points(x[use],y[use]))
    margin,blend=(8.77,2.449) if s.step==4 else (11.03,1.768)
    keep[use]=(smooth((rd-margin)/blend)*smooth((y[use]+146.)/8.)*
               smooth((x[use]+258.)/14.)*smooth((-188.-x[use])/7.))
    s.zz+=keep*(previous-s.zz)


def walk():
    import twin
    # Cross the previously disconnected arc past the two columns. The
    # view lingers briefly on the steps at Shuangtingyuan before turning.
    trail=[(-169.513,-154.683),(-172.242,-155.72)]
    trail+=list(reversed([p for p in twin.course() if -281.44<=p[0]<=-176.]))
    trail+=[(-285.546,-130.254),(-289.172,-128.369),(-291.826,-126.903),
            (-294.986,-125.352),(-298.586,-123.554),(-302.173,-122.647)]
    return ("TwinBend","育英路 · 从世纪雄狮到双亭园（中段推定）",1.417,trail)


def gaze(x,y,z,u,v,h,d,blend):
    face=.759*blend(d,12.,31.)*blend(d,58.,48.)
    u+=face*(X-u)
    v+=face*(Y-v)
    h+=face*(Z+3.611-h)
    w=.661*blend(x,-277.,-288.)*blend(x,-300.,-294.)
    return u+w*(-298.91-u),v+w*(-138.5-v),h+w*(6.86-h)


def look(x,y,z,d,blend):
    # Do not focus on the terrain rising behind the hedge or look straight
    # through the turn. Aim down before the first step in both directions.
    az=AZ+pi*blend(d,12.,16.4)
    tilt=.46+.647*blend(d,1.,7.)*blend(d,12.,9.)
    tilt+=.637*blend(d,10.1,12.4)
    tilt+=2.334*blend(d,13.7,15.52)*blend(d,20.71,16.74)
    tilt-=.931*blend(d,20.,25.)
    return x+3.53*cos(az),y+3.53*sin(az),z-tilt
