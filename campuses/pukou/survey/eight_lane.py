"""Northern access to Dormitory 8. Local metres before the common rotation.

X shows the road, retaining wall, two windows, side of the shed and the
line of railings. Interior landings and step arrangements are inferred.
"""
import numpy as np
import shapely as sh
import gables as g
import student_entries as e

LANE=4.184729
GATE=-335.298
PORCH=.766
Z=(5.811,2.637,-.264)
# Step station is the first descending nosing. Use a full resting
# platform between the two parts of the long western flight.
FIRST=-357.54
TOP=55.563
LOW=54.112
GROUND=TOP+10*.321
UPPER=LOW+6*.317
RETURN=-331.442
WIDE=2.006
REACH=FIRST+17*.321+1.316


def line_y(x):
    return 62.962076-.03924888*(x+337.)


def path():
    return sh.LineString([(x,line_y(x)) for x in (-386.33,-293.29)])


def outline():
    return path().buffer(.5*LANE,cap_style="flat")


def ends():
    import lixing,student_paths
    return sh.LineString(lixing.RING).buffer(3.65),student_paths.patches()[0]


def pavement():
    west,east=ends()
    return outline().difference(west.union(east)),west,east


def datum(x):
    return np.interp(x,[-386.,-375.,-359.,-344.,-337.38,-327.002,-316.,-304.,-298.,-292.],
                     [2.129,2.007,1.581,1.054,PORCH,PORCH,-.074,-.559,-.659,-.669])


def grade(s):
    # At X the side of the hill ends in a retaining wall. Cut below the
    # three structural decks. Preserve both through streets at tie-in.
    x,y=np.meshgrid(s.X,s.Y)
    zone=(x>=-376.)&(x<=-304.)&(y>=56.)&(y<=68.)
    z=s.zz
    h=datum(x)
    z[zone]=np.minimum(z[zone],h[zone]-.184)
    east=(x>=-336.)&(x<=-312.)&(y>=48.)&(y<=56.)
    z[east]=np.minimum(z[east],-.411)
    # A low patch under the upper west stair cannot rise through a tread.
    toe=(x>=-352.)&(x<=-336.)&(y==52.)
    z[toe]=np.minimum(z[toe],2.516)
    # Keep a smooth verge on the opposite side of the parking strip.
    try_pad=zone&(y>56.)
    z[try_pad]=h[try_pad]-.184
    # X shows one continuous grass shoulder between the short posts
    # and the next street. Interpolate only the unmeasured interior
    # between the two constrained rows. Leave both road datums intact.
    if s.step in (4,8):
        i=np.flatnonzero(s.Y==64.)[0]
        j=np.flatnonzero(s.Y==88.)[0]
        t=(y-64.)/24.
        ramp=t*t*(3.-2.*t)
        slope=z[i]+ramp*(z[j]-z[i])
        mask=(x>=-376.)&(x<-312.)&(y>64.)&(y<88.)
        z[mask]=slope[mask]
    if s.step==8:
        # The outside track of the ring just touches this western DEM
        # cell. Split the cut between its two rows below the plinth.
        z[(x==-376.)&(y==48.)]=3.482
        z[(x==-376.)&(y==56.)]=2.526


def platforms():
    p=sh.box(-373.683,53.313,FIRST,56.792)
    q=sh.Polygon([(REACH,53.061),(-333.928,53.061),(-333.928,TOP),
                  (-336.657,TOP),(-336.657,56.447),(REACH,56.447)])
    r=sh.box(-332.803,50.925,-312.469,LOW)
    station=sh.Polygon([(-336.805,GROUND),(-332.647,GROUND),
                        (-332.647,UPPER),(-330.174,UPPER),(-330.174,58.569),
                        (-327.552,58.569),(-327.552,62.481),(-336.805,62.481)])
    return p,q,r,station.difference(outline())


def stairs():
    # x, y, walking direction, first level, last level, pitch sequence
    return [(FIRST,55.224,1.,0.,Z[0],Z[1],[.321]*8+[1.316]+[.321]*9),
            (GATE,TOP,0.,1.,Z[1],PORCH,[.321]*10),
            (RETURN,UPPER,0.,-1.,PORCH,Z[2],[.317]*6)]


def entrance(j,k):
    a=lambda v:g.place(8,j,e.MIDS[k],v)
    x,y=a(e.FOOT)
    route=[(GATE,line_y(GATE)+1.287),(GATE,61.729),(GATE,60.469),(GATE,59.819)]
    if j==2:
        route.extend([(-335.092,59.571),(-334.411,59.519),(-332.581,59.492),
                      (-331.811,59.223),(RETURN,58.523),(RETURN,56.77),(RETURN,55.058),
                      (RETURN,53.601),(-331.227,52.987),(-330.489,52.719),(x-1.503,52.618),
                      (x-.484,y+1.143)])
    else:
        route.extend([(GATE,59.488),(GATE,58.171),(GATE,56.212),(GATE,55.153),
                      (-335.464,54.721),(-336.007,54.463)])
        if j==0:
            route.extend([(-339.772,54.635),(-345.093,54.983),(-349.879,55.224),
                          (-352.773,55.224),(-356.235,55.224),(FIRST-.548,55.224)])
            if k==0:route.extend([(-362.784,55.312),(-367.747,55.327)])
        elif k==0:
            route.extend([(-339.155,54.759),(-344.286,54.996)])
        if x<route[-1][0]-1.466:route.append((x+1.283,y+1.546))
        route.append((x+.459,y+1.193))
    route.extend([a(v) for v in (12.093,11.682,10.674,9.363,8.004,7.083,6.646)])
    return route


def walks():
    # Keep the last stretch under each open landing, away from the door.
    def stop(j,k):
        return entrance(j,k)[:-4]+[g.place(8,j,e.MIDS[k],9.644)]
    yield "BankEightClimb","八舍 · 穿中门登上两段高坡",.99,stop(0,0)
    yield "BankEightBack","八舍 · 由西侧台地经长梯下行",.92,stop(0,1)[::-1]
    yield "BankEightEast","八舍 · 下到东翼门廊",1.067,stop(2,1)
    # Keep the walk on the clear half of the lane by the cycle parking.
    route=[(x,line_y(x)+np.interp(x,[-373.,-363.,-344.,-338.],[0.,.331,.331,0.]))
           for x in (-385.991,-382.88,-373.,-363.,-352.314,-344.,-338.,-332.145,
                                    -317.234,-302.708,-297.511,-293.473)]
    import eight_field
    yield from eight_field.walks()
    yield "BankEightLane","八舍 · 沿挡墙从宿舍环道到思源南路",1.332,route


def planted(x,y):
    """X shows grass on the post side and a bank south of the road.

    Suppress generated rows on the terrace; the stock trees originate
    at ground level, several metres below the raised bed.
    """
    if not -378.96<x<-309.417:return False
    shoulder=line_y(x)
    return 49.374<y<shoulder-1.25 or (-377.8<x<-331.43 and shoulder<y<72.764)
