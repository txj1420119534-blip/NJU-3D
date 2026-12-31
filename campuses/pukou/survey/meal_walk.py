"""Public-facing walks around the dining hall, in meal coordinates.

Stop short of the glazed doors. The service space beyond each and the
bottom of the ramp well have no surveyed layout or public connection.
"""
import dining as d
import refectory_east as g
import ridge_steps


def from_lane(x,y):
    return x-d.DX,y-d.DY


# Meet TrailBend and TrailCircuit in the younger frame without moving
# those paths. Both directions pass under the arch and its two columns.
THROUGH=[from_lane(63.364,46.373),(58.749,46.124),(58.932,39.715),
         (58.298,32.469),(57.979,28.586),(57.428,26.44),(56.162,24.964),
         (54.553,23.956),(53.438,23.108),(52.986,22.085),(52.938,20.553),
         (52.919,16.032),(52.933,11.103),(52.922,8.005),(52.946,3.681),
         (52.931,-2.66),(52.922,-7.367),(52.935,-9.511),(52.956,-12.973),
         (53.241,-14.177),(54.252,-14.901),(55.841,-15.351),(57.968,-15.994),
         from_lane(65.104,-19.64)]
# Close the longer loop through the actual space between two stone posts.
# It passes both broad flights at grade without entering the cut below.
RING=[(-14.203,.497),(-14.388,11.477),(-14.953,22.539),(-15.118,31.157),
      (-14.998,33.791),(-14.278,35.74),(-12.484,37.135),(-10.234,37.78),
      (-8.499,37.851),(-6.644,37.861),(-4.21,37.861),(1.872,37.885),
      (8.247,37.715),(17.357,37.673),(23.328,37.711),(27.577,37.973),
      (31.367,38.554),(35.542,39.527),(37.624,40.791),(39.05,42.898),(39.911,44.165),
      (40.24,46.083),(41.38,47.511),(43.786,48.519),(48.808,48.991),
      (54.248,48.738),(57.673,47.731),(59.366,45.639),(59.813,42.346),
      (59.531,33.675),(59.481,22.972),(59.328,9.674),(59.217,-4.916),
      (59.036,-16.18),(58.944,-26.112),(58.646,-31.821),(58.116,-34.411),
      (56.641,-36.133),(53.967,-37.007),(46.711,-37.268),(37.356,-37.327),
      (27.991,-37.368),(18.214,-37.269),(5.028,-37.123),(-6.324,-37.067),
      (-10.071,-36.819),(-12.588,-35.829),(-14.319,-34.43),(-15.041,-31.461),
      (-14.908,-25.204),(-14.43,-11.862),(-14.203,.497)]
WALKS=[
    ("SupplyThrough","第十五食堂 · 19 幢路口经坡道穿过东廊下南梯",1.043,THROUGH),
    ("SupplyReturn","第十五食堂 · 从竹林西侧登廊梯下北坡",.973,THROUGH[::-1]),
    ("SupplyCorner","第十五食堂 · 东南角上楼至门外",.845,[
        (59.371,-34.719),(58.984,-32.675),(58.608,-30.67),(58.267,-29.023),
        (57.704,-28.14),(56.721,-27.631),(55.793,-27.547),
        (54.472,-27.531),(53.166,-27.52),(52.579,-27.497)]),
    ("SupplyNiche","第十五食堂 · 北侧窄梯上行左转",.863,[
        (57.944,25.685),(56.814,27.825),(55.498,30.104),(54.211,30.946),
        (52.271,30.985),(50.886,30.851),(49.522,30.62),(47.959,30.514),
        (46.314,30.558),(45.454,30.521),(45.094,30.185)]),
    ("SupplyCafe","第十五食堂 · 北面雨篷下的门外平台",1.013,[
        (24.197,49.229),(22.036,47.117),(19.155,44.824),(17.042,41.54),
        (16.28,37.87),(16.156,35.236),(16.202,32.897),(16.197,30.219)]),
    ("SupplyTruck","第十五食堂 · 南院宽阶上行",.987,[
        (25.821,-37.446),(31.864,-37.324),(35.211,-37.231),(37.528,-36.993),
        (38.986,-36.407),(39.725,-35.538),(39.9,-34.306),(39.872,-32.29),
        (39.858,-30.219)]),
    ("SupplyCurve","北院 · 弯墙外沿回到公寓东路",.967,[
        (53.614,35.774),(53.131,36.847),(52.863,38.01),(52.792,39.514),
        (52.897,41.382),(53.328,43.64),(54.471,45.899),(56.183,47.234),
        (58.21,48.441),from_lane(65.608,46.51)]),
    ("SupplyLoop","餐厅绕行 · 从金陵大道经公寓东路环行一周",1.237,RING)]
KEYS={row[0] for row in WALKS}
LANDINGS=("SupplyNiche","SupplyCafe","SupplyTruck","SupplyCorner")


def level(yard,x,y,base):
    z=g.service_height(x,y)
    if z is not None:return z
    z=d.height(x,y)
    if z is None and yard is not None:z=ridge_steps.surface(yard,x,y)
    return base if z is None else z


def gaze(key,x,y,z,u,v,h,distance,blend):
    a,b=d.meal_local(x,y)
    def at(q,left,north,level):
        dx,dy,dz=d.meal_world(left,north,level)
        return u+(dx-u)*q,v+(dy-v)*q,h+(dz-h)*q
    if key=="SupplyThrough":
        h+=1.426*blend(b,28.,40.)
        h-=.787*blend(b,-2.,-7.4)*blend(b,-14.,-11.)
    elif key=="SupplyReturn":
        h+=1.018*blend(a,53.5,57.5)*blend(b,-9.,-15.)
        h-=.553*blend(b,4.,10.)*blend(b,23.,19.)
    elif key in LANDINGS:
        if key=="SupplyNiche":
            return at(blend(a,48.3,45.622),44.98,28.037,g.LAND+1.62)
        # The tangent extends through a closed opening. Keep the view
        # on the door and pulls as the walker slows on the landing.
        if key=="SupplyTruck":
            return at(blend(b,-35.4,-31.431),39.827,-28.522,g.TRUCK[-1]+1.56)
        if key=="SupplyCafe":
            return at(blend(b,35.13,31.024),16.554,28.327,g.CAFE[-1]+1.473)
        return at(blend(a,55.921,53.081),51.174,-27.398,g.SOUTH[-1]+1.498)
    elif key=="SupplyCurve":
        return at(.664*blend(distance,0.,2.517)*blend(distance,9.13,4.926),
                  47.936,38.552,-.04)
    elif key=="SupplyLoop":
        # Pause the view on the two canopies and on the red return.
        if b>29. and 1.<a<29.:
            return at(.46*blend(a,2.,11.)*blend(a,26.,18.),18.74,30.827,6.739)
        if a>57. and -22.<b<35.:
            return at(.374*blend(b,33.,17.)*blend(b,-21.,-1.),53.102,-6.947,8.227)
        if b<-35. and 21.<a<54.:
            return at(.48*blend(a,53.,44.)*blend(a,24.,36.),38.327,-30.121,6.651)
        if a<-12. and abs(b)<24.:
            return at(.438*blend(abs(b),23.,11.),-5.933,b+4.317,6.739)
    return u,v,h
