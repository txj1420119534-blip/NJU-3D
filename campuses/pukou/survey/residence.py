"""Dormitory groups 16–24 in the measured dining grid, metres.

Frozen at the precision needed to reproduce image registration. Positions
are estimates. The western pair 23/24 and eastern pair 20/21 have their
own entrance control. Transfer the shift from adjacent wing centrelines
to the less visible courts. Caller supplies the common dining transform.
"""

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


def wing(i):
    return *ROWS[i],WEST if i>=22 else LENGTH,DEPTH


def portal(i):
    """Centre x,y, street direction, riser count, rise, foot z and roof
    height above the landing. Index by the southern of the two wings."""
    if i not in PAIRS:raise ValueError(i)
    if i<22:
        x=E[0]+ROWS[i][0]-ROWS[20][0]
        y=E[1]+.5*(ROWS[i][1]+ROWS[i+1][1]-ROWS[20][1]-ROWS[21][1])
        return x,y,-1,6,RISE_E,GRADE_E,CAP_E
    return W[0],W[1]+ROWS[i][1]-ROWS[23][1],1,9,RISE_W,GRADE_W,CAP_W

# Distinct two-part dormitory beyond the last western court. The red gable
# is taller on the glazed side, with a lowered ridge over the north rooms.
END25=(-61.197665,187.209426,65.150708,17.561497,20.820393,
       23.382451,2.845351,.765068,.893836,-.068837)
