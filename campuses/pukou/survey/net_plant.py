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

# Dark crown band between the volleyball fence and the avenue. The Z photo
# only constrains the envelope, in particular where two crowns overlap.
DARK=[(22,313),(85,304),(123,315),(170,313),(213,307),(271,298),(314,298),
      (477,269),(551,296),(612,274),(648,290),(711,281),(770,262),(819,284),
      (856,259),(935,267),(975,276),(1018,283),(1060,302),(1092,280),
      (1165,238),(1234,273),(1295,255),(1328,273)]
# Second crop of S. Fine positions are canopy centres and may refer
# to different tips across seasons. Weakest match at index 8.
OTHER={8:(134,165),9:(247,63),11:(362,83),14:(655,41),15:(775,88),
       17:(871,83),19:(1007,93),20:(1147,32)}
NORTH_ROW=-32.36
POINTS=[(-60.73,10.37),(-55.99,10.74),(-53.13,9.58),(-49.56,9.45),(-46.29,9.69),
        (-41.84,10.08),(-38.54,9.81),(-25.85,11.25),(-20.03,8.47),(-15.19,9.97),
        (-12.33,8.36),(-7.28,8.73),(-2.51,9.99),(1.45,7.76),(4.48,9.7),
        (10.94,8.48),(14.24,7.43),(17.8,6.53),(21.28,4.57),(23.96,6.29),
        (30.12,9.52),(35.94,5.95),(41.15,7.14),(43.97,5.3)]

# Conical trees on the near side of S. Use a common curb offset, then
# adjust the roots to the local slope and the play surfaces.
FIR=[(504,197),(573,217),(666,136),(766,135),(902,99),(961,116),
     (1025,150),(1147,127),(1241,94)]
SOUTH_ROW=-51.965
CROWNS=[(-7.28,7.85),(-4.48,6.92),(-.66,9.92),(3.5,9.77),(9.26,10.95),
        (11.79,10.15),(14.56,8.66),(19.93,9.35),(24.14,10.51)]

# Shadowed east and west ends. Bed dimensions, species and hidden trunks
# are provisional. Some leafless stems at the west end are occluded in Z.
BOX=(44.996,48.921,-21.28,-4.812)
EAST=[(45.575,-22.51,16.977),(46.395,-18.89,18.849),(46.72,-13.11,14.786),
      (46.53,-8.571,16.881),(45.853,3.461,17.658),(45.96,10.181,19.08),
      (46.296,17.89,16.246),(45.651,23.656,18.354),(46.2,31.14,14.962),
      (46.008,36.53,18.399)]
