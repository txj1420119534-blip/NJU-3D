"""Ming Lake. Editable shoreline and profile in the campus metre frame."""
import numpy as np
from shapely.geometry import Point, Polygon, box, LineString
from shapely import unary_union
from stations import ENTRY

# Photo resection in minghu_fit.py. Negative of Y for the camera convention.
FLIGHT=(-89.773361,350.263701,6.312633,2.339618,.603221,-.163369)
LEVEL=-6.12
LANDING=-4.31
DECKS=((-139.291319,-334.392233,6.962626),(-128.355066,-335.968956,5.213066))
LAMP=((-82.1,-323.09),(-46.97,-323.14))
# Last two on the near leg seen on 1-10_r only.
PALM=((-60.52,-339.47),(-60.92,-333.57),(-62.30,-331.61),(-63.34,-329.67),
      (-65.06,-332.06),(-67.96,-332.31),(-69.51,-330.49),(-64.37,-339.39),(-66.66,-338.91))
# Stone divider follows the local survey with the old map as a weak prior.
# It is not a public path. The concealed eastern end is estimated from
# 1-11_b plus the 2024 plan, not the elevations of floating leaves.
RIDGE=((-131.65,-335.31),(-131.83,-341.20),(-131.87,-346.05),(-132.48,-350.66),
       (-132.77,-354.98),(-132.39,-359.41),(-132.33,-362.53))
NORTH=((-131.12,-336.217),(-126.807,-335.392),(-121.13,-334.878),
       (-118.46,-333.485),(-112.57,-332.499),(-106.04,-332.219),
       (-101.429,-333.091),(-97.417,-334.737),(-92.156,-335.681),
       (-87.886,-336.672),(-82.121,-337.731),(-77.29,-338.622),
       (-70.882,-339.49),(-65.842,-340.08),(-61.77,-340.38),
       (-56.67,-340.03),(-52.77,-338.891),(-48.15,-336.964),(-44.28,-334.646),
       (-40.219,-333.044),(-36.491,-332.871),(-33.715,-333.414),(-29.466,-335.509))
TAIL=((-25.57,-339.875),(-23.698,-343.217),(-23.26,-346.395),(-23.67,-349.053),
      (-25.96,-355.703),(-28.892,-360.567),(-29.818,-364.335),(-28.81,-368.88),
      (-29.085,-371.226),(-30.84,-373.746),(-34.385,-375.298),(-39.515,-375.941),
      (-46.841,-375.404),(-58.16,-375.328),(-63.886,-374.082),(-69.35,-372.941),
      (-78.439,-370.987),(-86.962,-370.872),(-95.458,-372.036),(-100.89,-372.481),
      (-105.083,-371.606),(-111.678,-369.062),(-117.85,-366.281),
      (-123.327,-364.37),(-131.736,-362.722))
WEST=((-132.175,-336.813),(-137.583,-336.328),(-144.417,-335.878),
      (-150.202,-336.374),(-153.822,-337.734),(-156.132,-340.611),
      (-157.471,-347.533),(-158.02,-353.411),(-157.714,-357.797),
      (-155.266,-360.244),(-152.139,-361.548),(-145.43,-362.01),(-133.02,-362.933))


def fair(points,n=2):
    a=np.array(points)
    for _ in range(n):
        b=np.roll(a,-1,axis=0)
        a=np.stack((.75*a+.25*b,.25*a+.75*b),axis=1).reshape(-1,2)
    return a


MAIN=Polygon(fair([*NORTH,*TAIL,*[(a+.54,b) for a,b in RIDGE[-2:0:-1]]]))
LOTUS=Polygon(fair([*WEST,*[(a-.547,b) for a,b in RIDGE[-2:0:-1]]]))
WATERS=(MAIN,LOTUS)
SHORE=unary_union(WATERS)
if not SHORE.is_valid or MAIN.distance(LOTUS)<.63:raise ValueError("Check west arm")
DISCS=[Point(x,y).buffer(r,quad_segs=44) for x,y,r in DECKS]
# Paved apron when coming south from Kongzi Road.
APRON=Polygon([(-149.72,-319.31),(-126.96,-318.11),(-126.038,-330.47),
               (-128.24,-332.27),(-131.9,-333.626),(-141.006,-333.207),
               (-146.092,-330.832),(-149.01,-328.554)])
DECK=unary_union(DISCS)
TRAIL=((-124.967,-332.671),(-121.46,-331.843),(-116.267,-330.22),
       (-110.849,-328.83),(-106.337,-328.549),(-101.92,-328.933),(-97.32,-330.23),
       (-92.59,-331.868),(-88.075,-332.984),(-83.34,-334.172),(-77.95,-335.273),
       (-71.914,-336.024),(-66.828,-336.733),(-62.611,-337.062),(-57.828,-336.934),
       (-54.262,-336.366),(-49.126,-334.629),(-44.603,-332.566),
       (-40.138,-331.13),(-35.189,-330.635),(-29.874,-330.69),
       (-24.864,-331.378),(-19.355,-333.055),(-14.949,-334.219))
TRACK=LineString(TRAIL)
TRACK_W=1.376
RAMBLE=((-168.89,-369.11),(-165.48,-364.779),(-162.095,-358.148),
        (-161.134,-351.846),(-162.37,-344.95),(-161.307,-337.634),
        (-159.27,-333.003),(-154.916,-329.548),(-149.261,-326.32))
BACK=LineString(RAMBLE)
SEED_CROSS=((-183.49,-322.52),(-149.81,-319.109),(-117.91,-317.312),
       (-89.78,-316.712),(-53.267,-316.987),(-27.689,-318.221),
       (-4.03,-320.908),(114.,-325.))
# 1-14 front and left, 1 back. The lane ends in a T rather than
# running through the trees east of Central Avenue. Keep the western
# part fixed and ease the approach between the two beds. The old
# reservation above keeps the distant nursery's spacing unchanged.
CROSS=(*SEED_CROSS[:4],(-62.76,-313.57),(-38.688,-311.41),
       (-23.806,-310.145),(-.71,-309.443))
LIMITS=(-172.,-383.,-18.,-322.425)
PATCH=box(*LIMITS)
EDGE=SHORE.buffer(.325,quad_segs=1)


def curve(a,b,v):
    u=np.clip((v-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)


def profile(x,y):
    # Measured cross-fall at the lamps and palms. A shallow platform on
    # the northwest, a lower paved towpath to the east and a free shore.
    north=-3.752-.398*curve(-319.,-324.9,y)-.942*curve(-322.7,-340.1,y)
    natural=north-.094*curve(-335.,-347.,y)+.194*curve(-364.,-381.,y)
    west=curve(-159.,-147.,x)*curve(-111.,-124.,x)
    flat=-3.823-.561*curve(-319.,-329.1,y)-.806*curve(-336.4,-342.814,y)
    z=natural+(flat-natural)*west
    axis=-3.55-1.60*np.clip((-y-279.)/89.,0.,1.)
    z=z+(axis-z)*curve(-39.,-15.2,x)
    # Bring only the last two metres of grass down to the road formation.
    # No water, walkway or deck control lies on this strip.
    return z+(ENTRY-z)*curve(-380.44,-382.58,y)*curve(-176.,-153.,x)


def plaza(x,y):
    return LANDING+.489*curve(-330.,-319.4,y)


def height(x,y):
    p=Point(x,y)
    if DECK.covers(p):return LANDING
    if APRON.covers(p):return float(plaza(x,y))
    if TRACK.distance(p)<TRACK_W*.5+.041 or BACK.distance(p)<.795:
        return float(profile(x,y))+.046
    if PATCH.covers(p):return float(profile(x,y))
    return None


def ring(shape):
    return [list(q) for q in shape.exterior.coords[:-1]]


META=dict(deck=DECKS,apron=ring(APRON),z=LANDING,track=TRAIL,width=TRACK_W,back=RAMBLE,
          lakes=[ring(q) for q in WATERS],bounds=LIMITS,level=LEVEL)
