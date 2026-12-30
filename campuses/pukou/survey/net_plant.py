"""Courtside tree centres in the net_games axes, inferred from the tour.

Tree-base readings in small overlapping crops of the school panoramas.
Z indexed before downsampling at 8448; S 8704; G 8448. Heights and the
placement of obscured stems are estimates of current model appearance.
"""
KEY='netsWood'


# Index in the row, observed image point (smaller rendered survey crop).
Z={0:(184.,248.),1:(297.,237.),2:(402.,231.),3:(517.,224.),
   4:(612.,224.),5:(679.,211.),6:(726.,216.),7:(822.,202.),
   8:(873.,206.),9:(1091.,187.),10:(1145.,175.),11:(1245.,176.)}
S={4:(795.,186.),5:(853.,182.),6:(906.,180.),7:(1003.,173.),
   9:(1245.,164.),10:(1298.,159.),11:(1382.,156.),12:(1429.,154.),13:(1477.,149.)}
G={4:(303.,317.),5:(437.,302.),6:(546.,296.)}
# Common setback of the roots from the wire. Correct x only at the
# level of the planting envelope, leaving a step-free central path.
PITS=[-69.891,-60.541,-50.836,-40.377,-30.626,-25.278,-20.473,-11.608,
      -7.084,13.095,18.822,27.873,32.977,38.785]
Y=-.711
HALF=.456
EDGE=.066
H=[17.427,19.38,16.133,17.712,15.984,13.437,16.292,
   12.097,10.566,14.227,13.183,12.487,11.667,14.624]

# Estimate the root flare height from the lower strip of pale bark.
# The planter outline and slab layers are conjectural.
BARK=2.262
RIM=.079
