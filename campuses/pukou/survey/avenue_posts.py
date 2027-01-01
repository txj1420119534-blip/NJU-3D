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
    (-15.287,-319.446,.069,1.018,True),
    (-15.926,-348.67,.043,1.049,True),
    (-16.336,-371.374,.039,.958,False),
    (16.131,-282.191,3.214,1.002,False),
    (16.013,-301.815,2.495,.978,False),
    (16.115,-318.103,3.785,1.003,False),
    (15.64,-336.731,3.129,.985,True),
    (15.838,-366.411,3.176,1.032,False),
)
LAMP_BEDS=("stairs","north","corner","west","west","west","bow","east","east","east","east")
# Yuhui coordinates on the edge of the slope. First tube at the
# planted edge, second arm toward the open apron.
BENT=(102.78,-11.74)
RAIL=(106.386,113.584,-10.186)
UP_BIN=(104.075,-10.046)
BINS=((-12.01,-256.937,0.),(-15.58,-303.734,-1.046),
      (-15.802,-317.153,1.189))
# The eastern slope, isolated mature stems and curved hedge return
# along the western parallel bays. Crown heights are approximate.
UPPER_W=((-9.6,-241.174,10.471),(-9.221,-235.681,9.877),(-9.33,-231.69,9.789),
         (-8.47,-222.382,11.146),(-8.739,-217.429,10.781),(-8.74,-211.15,10.118))
UPPER_E=((17.188,-250.53,7.83),(17.454,-244.461,8.82),(17.537,-239.863,8.342))
SOUTH_E=((16.185,-286.58,10.04),(16.611,-291.45,10.74),(16.312,-296.48,10.39),
         (16.391,-306.31,11.082),(16.508,-309.14,9.518),(16.442,-313.519,10.798),
         (16.486,-322.816,10.798),(16.359,-327.23,10.978),
         (16.23,-341.256,10.921),(16.191,-346.84,9.638),
         (16.36,-352.482,10.257),(16.291,-358.553,10.44),(16.602,-362.04,8.474),
         (16.172,-370.604,10.62),(16.191,-376.716,9.933))
SOUTH_W=((-15.915,-325.448,8.57),(-15.887,-331.261,9.794),
         (-16.118,-337.602,9.412),(-15.788,-343.897,9.523),
         (-16.13,-353.017,9.747),(-16.029,-359.207,10.52),(-16.203,-366.852,9.673),
         (-16.128,-375.733,9.53))
CORNER=((-18.556,-301.316,8.983),(-14.693,-300.321,5.714))
BOW= ((19.411,-281.332,10.446),(22.213,-280.423,10.051))

# Lines inside the planting pockets, not the paving edges themselves.
# Breaks face the footpaths. The west edge also turns around a corner.
HEDGES=(
    ("west",((-15.842,-378.531),(-15.473,-363.2),(-14.807,-336.132))),
    ("west",((-14.681,-331.837),(-14.496,-323.853),(-14.586,-320.212),
             (-15.55,-318.664),(-16.225,-318.421))),
    ("east",((15.567,-378.893),(15.473,-370.413),(15.471,-335.903))),
    ("east",((15.481,-329.614),(15.359,-297.325),(15.517,-284.85))),
    ("corner",((-20.574,-304.218),(-17.981,-303.48),(-16.035,-302.674),
               (-14.811,-301.612),(-14.164,-300.171))),
    ("north",((-11.812,-249.992),(-10.331,-249.78),(-8.925,-249.414),
              (-7.753,-248.535),(-7.051,-247.374),(-6.822,-245.914),
              (-6.474,-219.07),(-6.396,-209.36),(-7.257,-204.327))),
    ("bow",((15.597,-282.591),(15.811,-281.521),(16.477,-280.936))),
)
