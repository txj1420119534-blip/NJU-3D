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


def replace(x,y):
    # Allow the generic outer trees again past the research precinct.
    return ((-344.7<x<-205. and 293.<y<355.8) or
            (-228.3<x<-178. and 217.<y<334.))
