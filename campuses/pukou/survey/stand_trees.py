"""Xishan Road, northern end of west stand, in avenue metres.

Twenty-four pale trunks in 3-12, six points on the edge of the walk.
See stand_tree_check for projection, end correction and the lane taper.
"""
import inlet as q

Z=3.43886
VISIBLE=(
    (-353.8071,235.1492),(-353.5689,244.6917),(-353.6209,248.6809),
    (-353.5291,253.1789),(-353.4023,266.6991),(-353.3596,271.9041),
    (-353.2065,273.0065),(-353.2214,278.5661),(-353.0952,281.7046),
    (-357.2085,237.0467),(-356.3411,236.4623),(-355.4527,246.3876),
    (-355.599,248.9489),(-355.5123,254.7279),(-355.4142,264.1463),
    (-355.3664,271.2273),(-355.0786,274.9632),(-354.6942,278.6513),
    (-361.1502,237.2996),(-361.1105,241.4357),(-361.0855,250.0302),
    (-361.0139,254.5247),(-360.9714,258.7128),(-361.2543,264.5063))
# Dark or partly hidden stems. The full foliage in 3-05 and bare
# branches in 3-12 represent seasonal and possibly temporal differences.
INFERRED=(
    (-353.705,239.867),(-353.49,257.781),(-353.532,262.631),
    (-355.887,242.136),(-355.65,259.362),(-354.945,282.821),
    (-361.077,245.822),(-361.137,269.421),(-360.839,274.279),
    (-360.914,280.896),(-358.575,241.797),(-358.54,251.057),
    (-358.622,261.317),(-358.48,270.337),(-357.814,279.462))
# The notice board is fitted to B by its four top and lower corners.
# Its sign faces the gym entrance rather than the smaller upper passage.
BOARD_START=203.971
BOARD_END=214.071
CAP=5.554
SILL=4.386
OFFSET=.681
BAY=(-363.831,202.731,216.041,Z-.006)
LAWN=(-361.827,234.108,284.058,Z)
SIDES=(BAY,LAWN)


# In the guide, a short transverse lane closes the gap to Xishan Rd.
# The tree canopy hides its exact outline. Follow the right edge of
# the swept 4.352 m lane to keep the tarmac and the bridge disjoint.
RET=(284.143,286.321)


def road_edge(y):
    import banks
    x0,y0=banks.OUTLET
    x1,y1=banks.lanshan.WALK[0]
    t=(x1-x0)/(y1-y0)
    return x0+t*(y-y0)+.5*banks.LANE*(1.+t*t)**.5


def tie(s):
    # Bind both walk height functions to the same ground sample at
    # each end of the kerb opening. The lower surface is not horizontal.
    return [[y,road_edge(y),s.z(road_edge(y),y)+.089,q.start(y),Z] for y in RET]


def top(edge,x,y):
    a,b=edge
    if not a[0]<=y<=b[0]:return None
    t=(y-a[0])/(b[0]-a[0])
    u,h,v,z=(lo+t*(hi-lo) for lo,hi in zip(a[1:],b[1:]))
    if u<=x<=v:return h+(x-u)*(z-h)/(v-u)
    return None


def board(y):
    return q.west(y)-OFFSET,y


def trees():
    for i,(x,y) in enumerate(VISIBLE):
        k="twig" if i in (6,10,12) else "trunk"
        h=(1.279,1.132,1.205,1.01,1.316)[i%5]
        if k=="twig":h=.975
        yield x,y,k,h,"terrace"
    for i,(x,y) in enumerate(INFERRED):
        k="trunk" if i in (0,1,6) else "green"
        yield x,y,k,(1.093,1.202,1.373,1.179)[i%4],"terrace"


def walks():
    # From the gym, past the board and its four cycle bays, to the
    # north flight. The whole length of the new taper is included.
    def side(y):return q.centre(y),y
    yield "BankAisles","西山路 · 布告栏、白干树列至北端",1.426,[
        (-366.047,210.465),(-364.173,210.458),(-363.082,210.785),
        (-362.836,211.553),(-362.612,213.422),(-362.186,214.806),
        (-361.302,215.316),(-359.902,215.387),(-358.397,215.36),
        (-357.044,215.714),(-356.412,216.517),
        *[side(y) for y in (217.922,219.821,220.442,221.01,221.73,223.107,
                             225.93,227.4,228.32,229.644,232.42,234.371,
                             236.384,241.24,247.4,252.382,257.331,262.511,
                             267.012,272.123,277.61,281.985)]]
    z=(RET[0]+RET[1])*.5
    yield "BankReconnect","西看台 · 从北端回西山路",1.34,[
        *[side(y) for y in (269.242,274.043,278.31,281.47,282.643,283.65)],
        (-351.409,284.359),(-351.761,284.84),(-352.482,285.135),
        (-353.397,z),(-355.964,z),(-358.128,z),(-360.037,z),(-361.77,z),
        (-362.947,285.357),(-363.517,285.647),(-363.968,286.212),
        (-364.094,287.385),(-364.11,289.446),(-363.991,295.336),(-363.843,302.443)]
