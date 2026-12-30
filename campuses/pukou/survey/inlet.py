"""VR 3-03 and 3_d. Street edges, west running stand and three inlets.

All in the avenue frame. Infer the covered west tangent, the precise
radius of each return, the northern continuation and the tie to block 8.
The footway at the top of the steps uses the same datum as the garden.
"""

import banks

# The white paint bends away from the north side of the asphalt.
# The shorter eastern lip is partly hidden by trees.
FORK=((-393.184,119.684),(-392.211,119.645),(-391.39,119.693),
      (-390.381,119.811),(-389.334,120.081),(-388.322,120.493),
      (-387.189,120.957),(-386.156,121.43),(-385.312,121.997),
      (-384.514,122.671),(-383.895,123.278),(-383.227,124.094),
      (-381.228,126.852),(-378.811,130.559),(-376.811,133.841))
INNER=((-370.438,129.647),(-372.635,126.416),(-374.544,123.21),
       (-376.621,120.09),(-376.905,119.15),(-376.84,118.32),
       (-376.477,116.164),(-375.25,112.188))
WEST=((-378.94,137.994),(-379.03,147.212),(-379.326,155.428),
      (-379.619,159.014))
CRIMP=((-381.474,161.365),(-382.648,162.907),(-384.762,165.251),
       (-387.443,167.532),(-390.056,170.018),(-393.62,174.14),
       (-397.835,179.054),(-402.821,185.358),(-407.744,191.334),
       (-413.34,197.941),(-418.9,204.799))
# A lane between the white trunks and the sparse trees in the lawn.
DIAGONAL=((-381.071,165.912),(-385.869,169.737),(-387.562,171.623),
          (-392.662,177.565),(-397.85,183.721),(-402.948,189.947),
          (-408.019,196.176),(-414.577,204.267))
SERVICE=((-376.091,132.336),(-370.438,130.137),(-365.129,130.113),(-354.27,130.049))
DOWN=((-382.672,109.343),(-375.398,108.041),(-368.614,105.44),
      (-359.621,102.16),(-351.46,99.722),(-345.371,97.804),
      (-338.346,97.147),(-329.781,97.933),(-320.863,99.79))
WIDTH=7.581
# Footway facing the pitch. The curb on its west side is the
# datum in 3_d. The width is less certain than that edge.
SOUTH,NORTH=129.812,286.374
# The west wall projects over the unadjusted sidewalk. Bend around
# the room, retaining the observed straight behind both seating runs.
DIVERT=(193.282,197.932,221.361,228.294,3.869)
# Width is normal to the path. A constant X-width clips the two bends.
# Expand the slab around the fixed control axis, including both mitres.
MARGINS=[(191.641,.009),(192.274,.514),(199.014,.514),(199.89,.009),
         (219.56,.009),(220.394,.278),(229.308,.278),(229.902,.028),
         (235.116,.028),(235.545,.009)]
# West edge moves east between the end of the return and the first
# measured white trunk. Keep the last seating riser stationary.
TAPER=(229.748,235.006,.646376)
WAY=3.148
RIM=-363.547
AISLES=((147.327,3.047),(165.182,2.876),(183.217,2.856))
LIFT=.088
CURB=.214
BED=.174
UP=.149


def west(y):
    a,b,c,d,w=DIVERT
    turn=max(0.,min((y-a)/(b-a),1.,(d-y)/(d-c)))
    return -354.683+.0128*(y-165.)-w*turn


def extra(y):
    for (a,x),(b,w) in zip(MARGINS,MARGINS[1:]):
        if a<=y<=b:return x+(w-x)*(y-a)/(b-a)
    return .009


def narrow(y):
    a,b,d=TAPER
    return d*max(0.,min(1.,(y-a)/(b-a)))


def start(y):
    return west(y)+narrow(y)-extra(y)


def centre(y):
    return west(y)+(WAY+narrow(y))*.5


def east(y):
    return west(y)+WAY+extra(y)


def rim(y):
    return RIM+.0077*min(0.,y-banks.KNOT[1])


def cuts(a,b):
    return sorted({a,b,*[t for t in [*DIVERT[:4],*TAPER[:2],*[k for k,_ in MARGINS]] if a<t<b]})


def border(a,b):
    return [(start(y),y) for y in cuts(a,b)]+[(east(y),y) for y in cuts(a,b)[::-1]]


def top(y):
    return banks.PARK+banks.drop(y)+LIFT


def datum():
    return [west(SOUTH),west(NORTH),SOUTH,NORTH,WAY,160.,200.,top(160.),top(200.),*DIVERT,MARGINS,TAPER]


def walks():
    # From the transverse crossing by the exercise mat onto the top
    # terrace, through two other openings, returning to the south gate.
    x=west(AISLES[1][0])+WAY*.49
    track=[(-383.548,137.285),(-381.122,137.339),(-378.685,137.307),
           (-375.621,137.386),(-373.434,137.862),(-372.116,139.272),
           (-370.087,143.107),(-368.223,145.731),(-366.451,146.858),
           (-364.673,147.233),(-363.228,147.368),(-360.342,147.432),
           (-356.348,147.411),(-354.792,147.528),(-353.716,148.012),
           (x-.184,149.082),(x-.041,152.327),(x,163.62),(x+.152,169.529),
           (x+.191,179.388),(x+.113,181.521),(x-.162,182.575),
           (x-.976,183.056),(x-2.241,183.243),(-361.853,183.216),
           (-364.264,183.113),(-365.187,182.698),(-365.734,181.927),
           (-365.891,180.679),(-365.889,168.432),(-365.776,167.046),
           (-365.171,165.724),(-363.917,165.117),(-361.856,164.948),
           (-358.438,164.997),(-355.964,165.018),(-354.676,164.81),
           (-353.729,164.048),(x-.291,162.773),(x-.151,160.555),
           (x-.235,150.66),(x-.369,140.109),(x-.437,134.551),
           (x-.821,132.632),(x-1.52,131.873),(x-2.755,131.495),
           (-362.51,131.53),(-368.057,131.547),(-371.123,131.376),
           (-373.135,130.742),(-374.843,129.407),(-380.242,121.311),
           (-382.994,118.622),(-386.799,117.28),(-392.945,117.369),
           (-398.186,118.201),(-401.62,118.853)]
    yield "BankVerge","器材区 · 三道横路与看台上沿",1.49,track
    yield "BankSlope","宿舍北路 · 沿田径场南坡向东",1.411,[
        (-414.51,120.491),(-408.611,119.705),(-402.142,118.806),
        (-396.837,118.01),(-393.93,117.52),(-391.795,116.816),
        (-390.122,115.11),(-388.028,112.457),(-385.547,110.432),
        *DOWN,(-310.22,101.43),(-299.618,101.631),(-290.046,101.626)]


def cameras(c):
    c.camera("BankInlets","西看台 · 甬道与三个入口",(-343.829,114.67,26.518),
             (-368.746,157.728,3.347),39)
    c.camera("BankCorner","操场路 · 白边路口",(-394.081,103.456,17.041),
             (-383.367,122.728,3.63),35)
    c.camera("BankLamp","路灯下的横路",(-367.922,164.79,5.315),
             (-354.728,165.881,4.368),23)
    c.camera("BankVeranda","看台向南",(-352.671,180.637,5.18),
             (-357.186,152.384,3.074),28)
