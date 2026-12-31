"""West light court, coordinates on 960 by 540 camera gates (hill_poses).

TIP is the junction of the cross rail with the ascending run. EDGE is
its far end at the teaching wing. FLAP follows the upper left corner
of the open top light. In the post observations the first integer is
the index of the first visible post. Subsequent entries are u readings
at the top of the double posts. Rail upper edges use v = h - slope*u.
"""

TIP=[(4,395,328),(10,366,335.6),(13,344,341),(16,317,346.6),(18,292,352),(20,259,360),(22,215,368),(23,185,374),(24,157,381),(25,117,389),(26,60,404)]
EDGE=[(4,338,328),(10,294,335.6),(13,262,341),(16,219,346.6),(18,189,351),(20,141,358),(22,76,367),(23,35,373),(24,1,380)]
FLAP=[(4,379,311),(10,355,311),(13,334,311),(16,313,312),(18,298,311),(20,281,311),(22,259,311),(23,246,311),(24,234,312),(25,219,312),(26,199,312),(29,127,315)]

# Approximate centre of the bright top edge, obtained from the image
# gradients and checked manually. Short segments are extrapolated.
LINE={18:(426.5,.261),21:(430.,.278),25:(420.3,.263),29:(418.1,.261),
      32:(423.4,.282),39:(426.,.287),52:(439.5,.315),58:(447.,.325),
      63:(455.2,.342),69:(465.1,.359),74:(474.,.374)}

PRIMARY={
 21:(0,260,312,350,378,402,418),
 29:(1,98,230,306,350,389,412,430),
 39:(3,177,280,343,383,410,430),
 52:(4,153,279,346,387,416),
 63:(5,161,291,356,398,425),
 74:(6,183,308,370,408,431)}
ADDITIONAL={
 18:(0,306,341,368,393,413,428),
 25:(0,143,247,308,351,383,408,426),
 32:(2,100,235,313,367,395,417,432),
 58:(4,35,231,321,372,406,430),
 69:(6,243,333,385,418)}
