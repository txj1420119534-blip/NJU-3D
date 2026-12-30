"""Provisional street levels and tie points west of the teaching wings.

The map and 2-07 show one continuous road beside both undercrofts.
Use plaza-set cardinal directions, u north and v west, and campus heights.
See notes/xingzhi.md. No absolute heights are known on this part of campus.
"""
import numpy as np
import plaza as p

SIDE=79.353
WIDTH=7.862
CENTRE=SIDE+WIDTH/2
LIP=.073
NORTH=p.Z+p.YARD_DECK
SOUTH=p.Z+p.UNDERPASS.z2
BASE=p.Z+p.GROUND
# Rise toward the southern portico and fall toward the north court.
# The two through passages behind the statue must still be connected.
STA=[-134.,-88.,-66.,-54.,-44.,-29.,-21.573,-8.96,8.928,19.272,22.,
      37.,45.,57.,68.,80.,94.,103.,111.,124.,156.,184.,223.]
ROAD=[-1.99,-1.95,-2.067,-1.97,-1.527,-.291,SOUTH,SOUTH,
      NORTH,NORTH,NORTH-.206,NORTH-1.587,NORTH-2.331,BASE+.039,
      BASE,BASE,BASE+.007,BASE+.247,-2.762,-2.179,-1.462,-1.007,-.811]

# The northern road brushes the parking row. Its far western end and
# the tangent to Central Avenue stay at the old control points.
NORTH_ROAD=[(-242.,-160.),(-232.412,-159.838),(-220.823,-158.241),
            (-207.115,-155.517),(-201.46,-154.827),(-196.093,-154.814),
            (-171.19,-155.549),(-166.84,-155.772),(-135.231,-158.33),
            (-91.336,-160.915),(-47.604,-162.229),(0.,-163.),(118.,-165.)]


def lane():
    return [(-185.,-393.),(-184.,-328.562),(-183.49,-322.52),
            (-182.703,-317.703),(-181.345,-313.851),
            (-179.064,-310.644),(-174.779,-306.952),(-171.721,-303.667),
            (-170.202,-300.361),(-169.641,-297.422),
            p.world(-28.,CENTRE),p.world(98.516,CENTRE),
            (-166.637,-162.588),(-165.532,-159.873),(-163.516,-157.82),
            (-159.138,-155.412),(-156.79,-153.977),(-155.482,-151.821),
            (-154.976,-149.381),(-154.53,-142.159),(-154.087,-137.729),
            (-153.842,-134.183),(-153.842,-130.46),(-154.194,-116.824),
            (-155.981,-94.766),(-158.091,-70.842),(-161.,-45.)]


def smooth(x):
    u=np.clip(x,0.,1.)
    return u*u*(3.-2.*u)


def grade(s):
    x,y=s.xx,s.yy
    u,v=p.local(x,y)
    # Maintain the crossfall on the service road instead of letting
    # the forest slope continue over it. Keep the crest of the ridge.
    pts=np.array(lane())
    mid=np.interp(y,pts[:,1],pts[:,0])
    dx=x-mid
    z=np.interp(u,STA,ROAD)-LIP+.004*dx
    # Descend from the north undercroft to the low court. Inside the
    # angle of the two wings the side footpath meets level slabs.
    # The fine grid has one more row on which to grade the approach.
    # Do not move the first support point underneath the asphalt.
    end=79.112 if s.step==4 else 75.269
    taper=smooth((u-27.5)/5.7)*np.clip((end-v)/(end-67.118),0.,1.)
    z=z+(BASE-.089-z)*taper
    west=smooth((47.+dx)/28.)
    east=smooth((21.-dx)/9.)
    blend=west*east*smooth((u+68.)/8.)*smooth((224.-u)/8.)
    s.zz+=blend*(z-s.zz)
    # Narrow low area beside the north wall. The roof is already
    # shifted east here. This avoids burying the ground floor at the tip.
    q=smooth((u-28.)/6.)*smooth((105.-u)/6.)*smooth((v-23.)/18.)*smooth((66.48-v)/3.)
    s.zz+=q*(BASE-.099-s.zz)
    # A small cut under the slab at the foot of the west slope
    # prevents a grass sliver surfacing between the two pieces.
    cut=smooth((u-28.)/5.)*smooth((54.-u)/7.)*smooth((69.7-v)/2.44)*smooth((v-54.)/6.)
    s.zz-=cut*np.maximum(0.,s.zz-(BASE-.059))
    # Keep earth behind the retaining walls, below the raised flight
    # and below both through-passages. Include the coarse preview's rim.
    top=NORTH-.141
    guard=smooth((u+26.)/5.)*smooth((21.-u)/6.)*smooth((v-46.)/10.)*smooth((73.9-v)/4.)
    s.zz-=guard*np.maximum(0.,s.zz-top)
    # East-west street diagonal across the ends of the two lanes.
    stations=np.array(NORTH_ROAD)
    ny=np.interp(x,stations[:,0],stations[:,1])
    t=y-ny
    target=np.interp(x,[-242.,-235.,-220.,-212.,-206.,-199.8,-194.31,-188.83,-183.,-177.85,-172.37,
                       -166.84,-138.,-124.,-106.,-94.,-78.],
                     [1.691,.985,-.711,-1.658,-2.108,-2.264,-2.381,-2.481,-2.584,-2.694,-2.747,
                      -2.714,-2.838,-2.764,-2.463,-2.26,-2.14])
    influence=smooth((x+245.)/13.)*smooth((-82.-x)/15.)*smooth((21.-abs(t))/11.)
    # Blend to the longitudinal fall on each leg of the intersection.
    s.zz+=influence*(target-.091+.007*t-s.zz)
    import lion_site
    lion_site.grade(s,smooth)
    import gallery_site
    gallery_site.grade(s,smooth)


# Roadside parking, centre positions only. Empty spaces are intentional.
FIRST=-199.801477
PITCH=5.486395
DEPTH=2.226
BAY_SLOPE=-.02381


def bay(t,d):
    # Parallel to the edge of the street. Positive d towards the lawn.
    return FIRST+PITCH*t-.003739*d,-150.390633+BAY_SLOPE*PITCH*t+d
