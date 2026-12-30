"""Avenue-frame locations estimated from VR 3-11, 3 and 3-03.

Only the first set and the most visible edges have individual ties.
Interpolate gaps in the rows. Tree heights, canopy types, ages and the
number of hidden trees are working hypotheses, independent of species.
"""

KEY="courtshade"
# Across the bottom of 3-11_b, east to west. These are the bases of
# the trunks, not the displaced centres of their projected crowns.
SOUTH=[
    (-430.141,136.396,"plane",1.106),
    (-430.319,134.424,"sapling",.711),
    (-438.098,127.801,"plane",.991),
    (-442.446,128.538,"plane",1.126),
    (-454.739,131.062,"sapling",.741),
    (-466.637,133.759,"sapling",.718),
    (-475.977,133.229,"plane",1.16)]
# Down face of 3-11. First three pits on the middle walk have trunks.
EAST=[(-430.13,141.91),(-430.01,146.58),(-429.93,156.64),
      (-430.03,161.84),(-430.21,170.71),(-430.15,181.23),(-429.91,186.73)]
WEST=[(-467.63,195.7),(-468.04,189.),(-468.12,178.),(-468.26,167.),(-468.19,159.)]
# Front of 3-11. U is cropped to the last 640 rows before resizing.
NORTH=[(-469.97,215.78),(-470.026,220.671),(-469.861,235.998)]
LAMPS=[(-469.832,208.146),(-469.744,232.688)]
HEIGHT=9.99


def court(pits):
    yield from SOUTH
    for i,(x,y) in enumerate(EAST):yield x,y,"plane",1.+(.074,-.068,.184)[i%3]
    for i,(x,y) in enumerate(WEST):yield x,y,"shade",(.753,.647,1.037,.804,.612)[i]
    for i,(x,y) in enumerate(NORTH):yield x,y,"plane",(.984,1.104,.913)[i]
    for i,(x,y) in enumerate(pits[:3]):yield x,y,"pit",(.93,1.12,1.03)[i]
    for i,(x,y) in enumerate(((-468.27,139.71),(-468.49,146.483),(-427.787,209.847),
                               (-427.33,216.227),(-429.132,227.408),(-429.071,237.334),
                               (-428.981,244.826),(-428.621,256.346),(-428.884,265.993))):
        yield x,y,"plane",1.061+(.122,-.024,-.151)[i%3]
    # Evergreen fringe behind the pale trunks. Gaps for a foot crossing,
    # the two sets of steps and the bend from the court to the gym.
    for i,y in enumerate((138.344,150.72,155.09,164.114,173.92,182.73,187.9,193.663,
                          197.788,212.712,221.278,226.788,232.644,243.416,254.218,262.6)):
        yield (-426.157 if y<216 else -424.704)+(.423,-.184,.0)[i%3],y,"shade",(.712,.883,.781)[i%3]
    for i,(x,y) in enumerate(LAMPS):yield x,y,"lamp",1.

    # Same terrace and five measured root centres west of the ninth court.
    # Append after the original kit so random turns and all old plantings
    # keep their identities, including the three occupied pits.
    import west_runoff as w
    for (x,y),size in zip(w.BASES,w.SIZES):yield x,y,"plane",size
    yield *w.LIGHT,"lamp",w.HEIGHT/HEIGHT
    yield *w.OTHER,"plane",1.137
    for x,y,h,_,_ in w.BELOW:yield x,y,"sapling" if h<.81 else "plane",h
    for x,y,h in [(-489.144,264.285,.964),(-489.113,269.112,1.107),
                  (-492.624,229.576,.783),(-495.714,224.583,.816),
                  (-499.837,229.178,.726),(-500.493,223.286,.806),
                  (-499.712,235.492,.899),(-495.789,237.417,.962),
                  (-499.616,243.256,.78),(-501.084,247.439,.79),
                  (-496.676,249.294,.849),(-497.619,259.812,1.186),
                  (-500.21,252.786,.939),(-504.811,241.31,.883)]:
        yield x,y,"sapling" if h<.84 else "plane",h


def replace(x,y):
    return (-475.<=x<=-420. and 125.7<=y<=272.) or (-505.<=x< -475. and 225.<=y<=273.)
