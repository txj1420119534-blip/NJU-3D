"""The high deciduous row south of Jinling Avenue and its lower understory.

Chainages in the internal avenue frame. Heights are the apparent envelope of
overlapping crowns, not measurements of individual trees or an inventory.
"""
import shapely as sh

import lanshan

KEY="northWood"
POLE="lanDetails"
SPAN=-5.74
ROW=[(.63,26.51),(7.59,27.09),(12.96,28.38),(19.10,26.13),(25.22,24.62),
     (29.98,23.15),(34.94,27.06),(39.88,25.94),(43.55,26.39),(48.74,23.86),
     (54.62,24.61),(59.65,27.07),(65.93,24.70),(69.50,25.54),(73.95,27.14),
     (80.82,28.38),(85.98,26.66),(89.95,26.22),(95.06,25.40),(99.28,23.95),
     (103.76,23.42),(108.75,24.88),(112.96,22.22)]
SIGN=(-191.218178,377.06012,10.309962)
# Width and height obtained by fixing Y to the 5-view solution. Re-centre
# the resulting panel at that solution to avoid moving the entire street.
PANEL=(3.96,3.01)
BRACKET=2.90


def high(fitted=False):
    axis=sh.LineString(lanshan.LANE).offset_curve(SPAN)
    out=[(*axis.interpolate(d).coords[0],z) for d,z in ROW]
    if not fitted:
        # The westernmost buttress was 0.36 m into the flared paving.
        x,y,z=out[0]
        out[0]=(x+.247,y-.756,z)
    return out


def corner():
    # Continuous shade on both photographs at the opening of Xishan
    # Road. Leave the bare triangular lawn to the north of the gym
    # and a gap at the narrow mouth visible on 3_f.
    groups=[
        ("high",[(-359.31,289.816,15.85),(-359.075,296.192,18.17),
                 (-358.65,303.677,16.46),(-357.772,314.638,18.235),
                 (-353.95,300.755,15.138),(-352.68,310.957,17.521),
                 (-347.696,305.512,18.755),(-348.487,315.829,18.033),
                 (-371.881,293.7,16.46),(-372.322,306.452,15.65)]),
        ("young",[(-359.184,310.32,6.03),(-351.536,316.469,6.182),
                   (-355.776,290.982,6.773),(-360.331,292.717,5.881),
                   (-359.699,306.993,6.341),(-369.825,299.678,5.835)]),
        ("broad",[(-352.22,289.231,8.235),(-348.606,293.91,8.82),(-352.145,294.561,11.77),
                 (-355.67,295.931,9.86),(-355.321,307.91,9.82),
                 (-348.113,300.91,12.35),(-353.91,314.564,9.11),(-348.025,310.987,8.235),
                 (-345.938,317.985,9.841),(-348.356,320.639,9.437),
                 (-370.014,290.386,8.217),(-374.91,296.88,10.39),(-372.95,301.167,10.117),
                 (-369.755,310.514,8.957),(-375.238,307.628,9.23),
                 (-376.367,289.599,7.932),(-380.714,291.51,9.47),(-384.23,291.322,8.686)]),
        ("privet",[(-357.846,288.87,2.192),(-354.012,288.704,2.077),(-348.989,289.136,2.333),
                 (-355.921,302.503,3.616),(-351.463,305.474,2.655),(-356.306,312.196,2.811),
                 (-375.972,293.863,2.649),(-378.432,298.201,2.72),(-376.488,302.426,2.66)]),
        ("broad",[(-344.334,292.158,9.452),(-340.115,296.222,10.17),
                  (-344.012,298.791,7.269),(-337.686,302.819,8.141)]),
        ("high",[(-344.072,306.097,17.562),(-339.283,310.281,17.843)]),
        ("privet",[(-345.549,288.846,2.889),(-342.267,290.849,2.46),
                   (-340.466,293.103,2.116),(-338.179,295.481,2.663),
                   (-335.614,297.684,2.226),(-332.878,300.116,2.992)])]
    for kind,pts in groups:
        for x,y,h in pts:yield kind,x,y,h


def replace(x,y):
    # Allow the generic outer trees again past the research precinct.
    return ((-344.7<x<-205. and 293.<y<355.8) or
            (-228.3<x<-178. and 217.<y<334.) or
            (-387.<x<-344. and 287.1<y<320.))
