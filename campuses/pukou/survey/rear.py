"""Eastern stair towers of residences 16–21, in Hall 15's street grid.

Geometry and three ground stations estimated from public panorama views.
The common landing datum and the heights of the long wings stay fixed.
Only 18 has an observed full flight. See rear_fit for the measurements.
"""
import dining as d
import residence as r

FL=r.GRADE_E+6*r.RISE_E
# Projection, half width of 18. Toe, pitch, clear and cheek thickness.
# Cheek heights at foot and landing. Door, lintel and band parameters.
# Per view (X, -Y, Z, yaw, pitch, roll, lateral offset, outside level).
# Separate returns of 19 and 21. Door stone height.
Q=(3.0858546,6.8552037,3.3481712,0.298239,2.5862067,0.2597826,0.6696442,0.5997024,
   1.670007,2.6770275,1.2740801,2.6544816,0.7193228,2.9090259,-0.1639475,
   72.0754254,63.1549903,1.9079286,89.7582198,1.16498,0.1562637,-1.1412446,0.3149343,
   62.224603,-42.1657013,1.8141612,97.9784711,0.1229113,-0.3232368,-0.3296196,0.339486,
   64.5679324,-165.6374287,2.506323,94.5617771,0.3010861,-0.3011146,-0.7814411,0.8541175,
   2.790722,7.1146521,3.1163981,6.7387796,0.1042826)
(_,_,DEPTH,GO,CLEAR,CAP,LOW,HIGH,DOOR,HEAD,BROW,SPAN,THICK,HOOD,BAND)=Q[:15]
EYE={"2-11":Q[15:21],"2-12":Q[23:29],"3-10":Q[31:37]}
THRESH=Q[43]
STAIRS={16:9,17:9,18:8,19:8,20:6,21:5}
SHIFT={18:Q[21],19:Q[29],21:Q[37]}
GRADE={16:.0289,17:.137,18:Q[22],19:Q[30],20:(Q[30]+Q[38])*.5,21:Q[38]}


def size(i):
    if i not in STAIRS:raise ValueError(i)
    if i>=19:return Q[39:41] if i==19 else Q[41:43]
    return Q[:2]


def face(i):
    x,y,h,_,_,length,_=r.wing(i)
    return x+length+size(i)[0],y+SHIFT.get(i,0.),h


def flight(i):
    n=STAIRS[i]
    return n,(FL-GRADE[i])/n,DEPTH-(n-1)*GO


def windows():
    """VR virtual sensor windows. All distances are in output pixels."""
    from bamboo_register import windows as upper,VIEWS
    def crop(station,side,n,x,y,w,h,s):
        edge,x0,y0,x1,y1=(round(k*s) for k in (n,x,y,x+w,y+h))
        return station,side,d.campus(EYE[station]),edge,x0,y0,x1-x0,y1-y0
    cases={"ReturnDoor":crop("2-11","b",5120,530,1845,1277,1094,.65),
           "ReturnHouse":crop("2-11","b",5120,0,0,5120,5120,.19),
           "ReturnPorch":crop("2-11","b",5120,780,610,1205,2104,.54),
           "ReturnNorth":crop("2-12","l",2560,0,0,2560,2560,.36),
           "ReturnWest":crop("2-12","b",2560,0,0,2560,2560,.36),
           "ReturnBay":crop("2-12","r",2560,0,0,2560,2560,.36),
           "ReturnSouth":crop("3-10","r",2560,0,0,2560,2560,.36),
           "ReturnFoot":crop("3-10","b",2560,0,0,2560,2560,.36)}
    return {**cases,**upper(.8,{k:VIEWS[k] for k in ("g18","g19","lower")},prefix="Return")}
