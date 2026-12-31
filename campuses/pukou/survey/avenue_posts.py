"""Positions on both sides of Central Avenue read from the VR faces.

The tall blue heads, small bent arm and twin bins are separate objects.
Their shape and heights are estimates. Small labels are not transcribed.
Axes below are east/north in working metres unless otherwise indicated.
"""
GREEN="avenueGarden"
HARD="avenuePosts"
PARKED="avenueParking"

# X, Y, arm direction, multiplier, side fins. Estimated top of the
# straight head above its socket is 7.23 m. The lamp pair seen from
# 1-14_l has a particularly uncertain range. See post_observe.
LAMPS=(
    (-14.026,-259.796,.055,1.,True),
    (-8.33,-245.75,.115,1.008,True),
    (-15.774,-302.316,.21,.984,True),
    (-16.332,-320.33,.02,1.018,True),
    (-15.926,-348.67,.043,1.049,True),
    (-16.336,-371.374,.039,.958,False),
    (16.131,-282.191,3.214,1.002,False),
    (15.821,-308.37,3.197,.971,True),
    (15.64,-336.731,3.129,.985,True),
    (15.838,-366.411,3.176,1.032,False),
)
LAMP_BEDS=("stairs","north","corner","west","west","west","bow","east","east","east")
# Yuhui coordinates on the edge of the slope. First tube at the
# planted edge, second arm toward the open apron.
BENT=(102.78,-11.74)
RAIL=(106.386,113.584,-10.186)
UP_BIN=(104.075,-10.046)
BINS=((-12.01,-256.937,0.),(-15.58,-303.734,-1.046),
      (-15.802,-317.153,1.189))
# The eastern slope, isolated mature stems and curved hedge return
# along the western parallel bays. Crown heights are approximate.
UPPER_W=((-9.6,-241.174,10.471),(-9.221,-235.681,9.877),(-9.949,-230.553,9.789),
         (-8.47,-224.272,11.146),(-8.739,-217.429,10.781),(-8.74,-211.15,10.118))
UPPER_E=((17.188,-250.53,7.83),(17.454,-244.461,8.82),(17.537,-239.863,8.342))
