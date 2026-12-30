"""West basketball terrace, exercise square and the access from block 11.

P34. The local datums follow the cross-sightings in banks_fit. Heights
blend north to the registered parking apron and east to the running track.
All remain estimates. Positions refer to the avenue before grid rotation.
"""
from math import radians,cos,sin
import vault
import lanshan
import west_runoff

# Kerb-to-kerb. The paint on the asphalt sits 94 mm inside both edges.
WIDTH=5.145
LINE=[(-487.31,131.392),(-468.413,129.282),(-454.729,126.995),
      (-439.196,124.334),(-432.316,123.169),(-428.112,122.567),
      (-424.177,121.945),(-421.012,121.497),(-417.116,120.941),
      (-414.416,120.498),(-411.721,120.016),
      (-400.753,118.372),(-393.184,117.074),(-386.074,111.291),(-380.,100.)]
COURT=3.821
TREAD=3.806
PAD=(-401.624,146.534,33.706,27.766,radians(-.527))
# Limit the slope to the north walkway. A shared underlay follows
# every curb and deck on the ring, including the narrow corner triangles.
GROUND=3.655
PARK=vault.ANCHOR[2]-.074

# 3-03 front and right constrain the two kerbs past the garden island.
# The bend by the service gate and the road north of the gym are inferred.
LANE=4.352
LINK=(-365.993,131.487)
KNOT=(-365.723,164.282)
INLET=(-365.723,210.339)
OUTLET=(-364.382,278.507)
RING=[(-380.,100.),(-385.45,110.259),(-380.296,120.802),(-374.23,130.537),LINK,
      (-365.751,144.762),KNOT,INLET,(-365.64,226.),OUTLET,
      *lanshan.WALK]


def drop(y):
    return (GROUND-PARK)*max(0.,min(1.,(200.-y)/40.))


def grade(s):
    """Tie the level courts to the separate pitch and gym controls."""
    import numpy as np
    x,y=s.xx,s.yy
    def fade(q):
        t=np.clip(q,0.,1.)
        return t*t*(3.-2.*t)
    # The upper two rows extend west only in the northernmost bay.
    # Do not move the edge behind the established concrete tennis courts.
    z=s.zz
    mix=fade((x+501.)/17.)*fade((-x-424.)/8.)*fade((y-124.)/12.)*fade((280.-y)/8.)
    z+=mix*(GROUND-z)
    # Bring the court surface up to the white strip. Interpolate to
    # the lower street on the west, retaining the old loop junction.
    k=(x>=-504.)&(x<=-424.)&(y>=112.)&(y<=144.)
    a,b=x[k],y[k]
    target=np.interp(a,[-494.,-482.,-468.,-451.,-438.,-431.,-425.],
                     [4.587,4.58,4.306,3.904,3.603,3.558,GROUND])
    mix=fade((a+503.)/12.)*fade((b-114.)/6.)*fade((139.-b)/7.)
    # The western kerb remains on a continuous road approaching the hill.
    mix=np.maximum(mix,fade((a+503.)/12.)*fade((b-115.)/5.)*fade((-a-480.)/6.)*fade((144.-b)/8.))
    z[k]+=mix*(target-z[k])
    # Cut below the retaining wall at the south edge. The bed behind
    # it will be backfilled locally up to the visible concrete lip.
    edge=(y==136.)&(x>=-472.)&(x<=-444.)
    # At 8 m the diagonal through the cut also touches the road,
    # over three metres back. Preserve enough soil under the approach.
    z[edge]=np.minimum(z[edge],3.404+min(.109,max(0.,.02725*(s.step-4))))
    # Continue the western slope under the last white trunk. The
    # 8 m diagonal reaches the roadway before the cut at the wall.
    shoulder=(x==-472.)&(y==136.)
    z[shoulder]+=min(.182,max(0.,.0455*(s.step-4)))
    z[(x==-480.)&(y==136.)]=4.264
    # East of 11, the back street and the exercise mat are close in
    # height. Limit the change southwards to the west and east ring.
    k=(x>=-432.)&(x<=-336.)&(y>=64.)&(y<=304.)
    a,b=x[k],y[k]
    north=GROUND-(GROUND-PARK)*np.clip((b-160.)/40.,0.,1.)*fade((a+432.)/8.)
    edges=fade((a+432.)/8.)*fade((b-88.)/24.)
    # The east lane passes behind 8, well away from the covered entry
    # at the lower end of the wing. Blend from its southern fork.
    ring=(a>=-392.)&(a<=-376.)
    edges[ring]=1.
    north[ring]=np.minimum(north[ring],np.interp(b[ring],[64.,72.,88.,104.],
                                                 [2.02,2.319,3.196,GROUND]))
    # The southern approach falls gently along its diagonal. Retain
    # only a narrower planted bank beside the outside running lanes.
    high=np.clip((b-128.)/16.,0.,1.)
    edges*=(1.-high)*np.clip((-a-340.)/28.,0.,1.)+high*np.clip((-a-344.)/16.,0.,1.)
    # Stay on the same plane under the full garden island. Its planted
    # corner and the walls share a constant descent to the parking apron.
    edges[(a<=-360.)&(b>=144.)]=1.
    # Keep the three crossings and the grass on the same datum as
    # the upper promenade. Taper to the old natural bank below it.
    east=(a<=-352.)&(b>=128.)&(b<=288.)
    edges[east]=1.
    # Close the small depression between the two interpolants, just
    # behind the court corner. Leave the actual retaining wall alone.
    edges[(a<=-424.)&(a>-432.)&(b>=136.)]=1.
    edges*=fade((304.-b)/16.)
    z[k]+=edges*(north-z[k])
    # The white lines continue to the southeast under the trees.
    # Let the ramp descend gradually around the south turn. Anchor
    # the south pitches on their own level and keep clear of lane 8.
    k=(x>=-384.)&(x<=-320.)&(y>=72.)&(y<=128.)
    a,b=x[k],y[k]
    along=np.interp(a,[-384.,-376.,-368.,-360.,-352.,-344.,-336.,-328.,-320.],
                    [3.653,3.475,2.826,2.073,1.282,.545,-.121,-.629,-.821])
    blend=fade((b-75.)/15.)*fade((128.-b)/16.)*fade((a+384.)/8.)
    z[k]+=blend*(along-z[k])
    # Match the terrain immediately under the north return. The street
    # below uses its own paved surface, clear of the swept triangle.
    k=(x>=-432.)&(x<=-420.)&(y>=88.)&(y<=120.)
    a,b=x[k],y[k]
    h=np.interp(b,[88.,96.,104.,112.,120.],[3.473,3.461,3.387,3.426,3.558])
    side=np.clip((a+432.)/6.,0.,1.)
    z[k]+=side*(h-z[k])
    z[(x==-432.)&(y>=96.)&(y<=116.)]=3.846
    z[(x==-428.)&(y>=112.)&(y<=116.)]=3.472
    z[(x==-436.)&(y==116.)]=4.437
    if getattr(s.c,"stadium",False):
        # Cut just inside the stands. Preserve the entire lawn, upper
        # path and bends. The 8 m grid also needs the buried shoulder from ovalfield.
        foot=(x>=-348.)&(x<=-328.)&(y>=128.)&(y<=296.)
        z[foot]=np.minimum(z[foot],-.82)
        lanshan.grade(s)
        west_runoff.grade(s)


def local(x,y):
    u,v,_,_,a=PAD
    return (x-u)*cos(a)+(y-v)*sin(a),(y-v)*cos(a)-(x-u)*sin(a)


def world(u,v):
    x,y,_,_,a=PAD
    return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)


def rows():
    """West to east, split at the open cross passage in 3-11_d."""
    angle=radians(-.848)
    for y,x in ((151.191,-457.263),(183.579,-456.788)):
        for j in range(2):yield x+j*16.632,y-.245*j,angle
    for y,x,n in ((221.382,-458.463,2),(254.324,-475.927,3)):
        for j in range(n):yield x+j*18.114,y-.32*j,radians(-1.012)

# Half-open court rectangles (x west, x east, y south, y north). A
# shared deck runs across the pedestrian gap between the middle bays.
YARD=((-465.818,-431.273,134.717,200.387),
      (-467.543,-430.294,200.387,271.135),
      (west_runoff.WEST,-467.543,*west_runoff.END))


def within(x,y):
    return any(a<=x<=b and c<=y<=d for a,b,c,d in YARD)
