"""Ancillary roofs read from the lower court, station 3-12.

X and Y are offsets from the leftmost south eave (gables.py).
Z is absolute local elevation along the rim, before flashing.
These structures have no confirmed use or official name.
"""

KEY="court_sheds"
# id, block, U left/right, V south/north, level
ROOMS=[
    ("c1",1,13.47,16.57,18.91,23.089,5.587),
    ("c1east",1,16.57,19.86,19.651,23.089,5.346),
    ("c2",2,29.314,36.474,13.848,17.34,5.348),
    ("c3",3,12.407,18.456,20.306,23.177,5.198),
    ("c3side",3,18.456,20.436,19.415,21.471,5.095),
    ("c6",6,42.073,47.155,19.289,22.39,5.787),
]

# Corner posts can be outside the sheet line. The short beam extensions
# put both feet on solid ground, away from pavement and stair approaches.
# tag -> roof geometry, material, support rectangle (u0,u1,v0,v1)
SHEDS=[
    ("s1",1,12.556,16.716,14.218,18.858,5.177,"blue",(12.662,16.352,14.416,18.958)),
    ("s1west",1,8.548,13.183,19.156,20.834,4.696,"tin",(8.667,13.136,19.286,20.707)),
    ("s2",2,23.022,29.127,13.585,17.448,5.072,"blue",(23.331,28.987,14.069,17.283)),
    ("s2rear",2,29.744,32.548,11.322,13.613,4.768,"tin",(30.,32.388,11.103,13.84)),
    ("s3",3,14.679,17.364,15.362,18.821,5.011,"blue",(14.478,17.534,14.283,18.693)),
    ("s3west",3,8.268,12.181,18.827,22.697,4.947,"tin",(8.681,12.091,18.912,22.422)),
    ("s3side",3,6.481,8.462,17.865,20.248,4.787,"blue",(6.648,8.05,18.71,20.015)),
]

# A pale metal frame on the strip of grass between blocks 2 and 3.
# The parallel return is offset by just over one metre on the photo.
BARS=[((1.296,27.72),(7.154,27.64),(7.154,28.799),(12.402,28.68),(16.959,28.59)),
      ((18.138,27.538),(21.638,27.47),(23.082,27.457)),
      ((14.339,17.59),(18.739,17.561),(22.893,17.798))]


def rim(z,v,lo,hi):
    """Low mono-pitch toward the south. Provisional drainage."""
    return z+.031*(v-(lo+hi)/2.)
