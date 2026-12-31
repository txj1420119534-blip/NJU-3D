"""Dormitory groups 16–24 in the measured dining grid, metres.

Frozen at the precision needed to reproduce image registration. Positions
are estimates. The western pair 23/24 and eastern pair 20/21 have their
own entrance control. Transfer the shift from adjacent wing centrelines
to the less visible courts. Caller supplies the common dining transform.
"""

from math import atan2,hypot,radians
import dining
import east_grid

DRONE=(-40.255079,-128.866318,13.25516,-7.60404,-.088723,-.316498)
GRADE=(-36.218711,-128.479416,1.346781,-124.30771,.738579,.842703)
WINTER=(-34.861199,312.488824,86.039004,-23.14651,-.042394,-.417381)

# Street-facing corner x, centre y, eave z, direction into building, crown z.
ROWS={
    16:(-1.889186,-150.123254,19.427104,1,23.467253),
    17:(-1.889186,-107.341070,19.427104,1,23.467253),
    18:(-1.889186,-64.558885,19.536991,1,23.577139),
    19:(-1.899832,63.135817,20.084949,1,24.353500),
    20:(-1.899832,106.544279,21.482305,1,25.750856),
    21:(-1.899832,149.952741,21.482305,1,25.750856),
    22:(-71.011461,62.611345,22.088753,-1,26.293786),
    23:(-71.011461,106.278419,21.967808,-1,26.172841),
    24:(-70.461132,149.945492,21.967808,-1,26.172841)
}
LENGTH,WEST,DEPTH=52.197475,54.720258,18.385710
TIP,RADIUS=8.420854,1.927548
PAIRS=(16,17,19,20,22,23)
W,E=(-69.166974,128.207502),(-2.947651,128.152019)
CANOPY,POSTS,GLASS=6.847825,5.666254,4.537945
SPREAD,WIDE=19.001797,56.647385
HEAD,GO,RISE_W,RISE_E=7.944467,.307081,.179485,.172929
CAP_W,CAP_E,LIP=4.205806,4.196346,1.129754
DOOR,ARC,GRADE_W,GRADE_E=.930036,34.288654,.583214,.512616


def survey_wing(i):
    return *ROWS[i],WEST if i>=22 else LENGTH,DEPTH


def wing(i):
    return east_grid.wing(survey_wing,i)


def survey_portal(i):
    """Centre x,y, street direction, riser count, rise, foot z and roof
    height above the landing. Index by the southern of the two wings."""
    if i not in PAIRS:raise ValueError(i)
    if i<22:
        x=E[0]+ROWS[i][0]-ROWS[20][0]
        y=E[1]+.5*(ROWS[i][1]+ROWS[i+1][1]-ROWS[20][1]-ROWS[21][1])
        return x,y,-1,6,RISE_E,GRADE_E,CAP_E
    return W[0],W[1]+ROWS[i][1]-ROWS[23][1],1,9,RISE_W,GRADE_W,CAP_W


def house_portal(i):
    x,y,*tail=survey_portal(i)
    x+=wing(i)[0]-ROWS[i][0]
    y+=.5*sum(wing(j)[1]-ROWS[j][1] for j in (i,i+1))
    return x,y,*tail


def portal(i):
    x,y,*tail=house_portal(i)
    if i in (20,23):
        s=1 if i==20 else -1
        x+=s*east_grid.PAIR[0]
        y+=s*east_grid.PAIR[1]
    return x,y,*tail

# Distinct two-part dormitory beyond the last western court. The red gable
# is taller on the glazed side, with a lowered ridge over the north rooms.
END25=(-61.197665,187.209426,65.150708,17.561497,20.820393,
       23.382451,2.845351,.765068,.893836,-.068837)


# Portal x points out towards the street. Local positive y is to the
# viewer's right when looking into the doors. Tie the ramp to the outside
# drainage channel, not to the inner edge of a parking line.
THETA=radians(ARC)
VERGE_W,VERGE_E=east_grid.WEST,east_grid.EAST
BACK=-7.35
APRON=10.893
HALF=10.875
WALK=1.156
SIDE=6.721
GARDEN=7.976
SPLAY=7.043


def ends(i):
    """Window wall distances to either side of the round entrance."""
    _,y,s,*_=portal(i)
    return {side:abs(y-wing(i+(side==s))[1])-.5*DEPTH for side in (-1,1)}


def centre(i,u,v,h=None):
    x,y,s,*_=portal(i)
    a,b=x+s*u,y+s*v
    return (a,b) if h is None else (a,b,h)


def verge_plot(index,side):
    """Terminate the avenue lawns before the actual sloping slabs."""
    i=(16 if side>0 else 19)+index
    lo=portal(i-1)[1]+HALF+.16 if i-1 in PAIRS else wing(i)[1]-9.79
    hi=portal(i)[1]-HALF-.16 if i in PAIRS else wing(i)[1]+9.79
    return max(lo,-162.32),hi


def verge_depth(index,side):
    """Provide a gap between the kerb and the curved stair tower."""
    i=(16 if side>0 else 19)+index
    front=wing(i)[0]-side*TIP
    edge=VERGE_E if side>0 else VERGE_W
    return min(15.513,(front-edge)*side-1.042)


def layout(i,placement=portal):
    x,y,s,n,rise,level,cap=placement(i)
    w,e=(-44.15,-28.18) if placement is survey_portal else (VERGE_W,VERGE_E)
    edge=(w-x if s>0 else x-e)
    toe=HEAD+(n-1)*GO
    return [i,x,y,s,n,rise,level,edge,toe,level+n*rise]


ENTRIES=[layout(i) for i in PAIRS]
META=[dining.X,dining.Y,dining.Z,dining.ANGLE,HEAD,GO,THETA,BACK,APRON,HALF,
      SIDE,GARDEN,SPLAY,ENTRIES,[VERGE_W,VERGE_E],
      [[i,-ends(i)[-1]-.40,ends(i)[1]+.40,portal(i)[-1]-LIP+.019,
        GLASS**2+DOOR**2] for i in PAIRS]]


def walk(u,v,entry):
    i,x,y,s,n,rise,level,edge,toe,top=entry
    a,b=(u-x)*s,abs(v-y)
    if b>HALF or a<BACK or a>edge:return None
    if a<=0.:return top
    if a>APRON:return level*(edge-a)/(edge-APRON)
    rho=hypot(a,b)
    if atan2(b,a)<=THETA:
        return top-rise*min(n,max(0.,.5+(rho-HEAD)/GO))
    if rho<=SPLAY:return top
    return level


def height(x,y):
    u,v=dining.local(x,y)
    for row in ENTRIES:
        z=walk(u,v,row)
        if z is not None:return z+dining.Z
    if VERGE_W<=u<=VERGE_E and -162.5<=v<=173.5:return dining.Z
    return None
