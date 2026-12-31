"""The Jinling Avenue approach outside Hall 15. Local metres, see kiosk_fit.

Board tuples give centre, yaw of the local -Y normal, post count,
between-post pitch and heights of case sill, case head, light and cap.
The ground is not surveyed. Tree spacing behind the nearest row is inferred.
"""
from math import pi
import dining as d
import service_green as lawn
from east_grid import WEST,EAST

BOARDS=(
    (-44.17249,-.43798,pi/2,2,4.12,.791,2.868,3.16,3.88),
    (-10.758,50.126,0.,3,3.125,.577,1.922,2.278,2.938),
    (-13.18,-53.451,pi,3,2.948,.598,2.082,2.418,3.029))
LAMPS=((-22.829478,14.855047),(-22.870808,-24.943428))
STEM,HEAD,ARM=4.8681,5.389471,.956577
# Each photograph resolves the corner nearer the dining steps.
# Keep the other end of the bed clear for the transversal service lane.
# x0, x1, y0, y1, corner radius, direction in from the mouth
ISLANDS=((-22.431,-14.729,22.861,42.541,2.18,1),
         (-22.419,-14.675,-47.201,-28.872,2.02,-1))
SOD=((-48.52,WEST,-53.737,lawn.SOUTH_LIMIT),(-47.455,WEST,lawn.NORTH_LIMIT,-19.104),
     (-48.52,WEST,-12.693,6.317),(-48.52,WEST,8.386,49.781),
     (EAST,-7.276,49.299,51.722),(EAST,-9.309,-58.801,-52.44))
# Model clearance allowance on the conifers by the utility lane, in
# unscaled prototype metres. Not a claim about pruning on the site.
HIGH_BRANCHES=(2,5,10)
LIMB_LIFT=2.16
UPRIGHT=(3,4)
# Root centre, conifer (1) or broadleaf (0), per-instance scale.
ROW=(
    (-44.088,-50.43,0,.89),(-41.54,-44.538,0,.854),(-46.52,-41.63,1,.816),
    (-46.719,-33.782,0,.924),(-46.268,-30.526,0,.866),(-46.672,-26.878,1,.73),
    (-45.399,-24.726,0,.923),(-43.551,-20.544,0,.858),
    (-45.711,-12.032,0,.979),(-42.841,-10.773,0,.946),
    (-46.717,-7.52,1,.88),(-44.364,-3.512,0,1.069),
    (-45.393,3.031,0,1.109),(-41.391,4.55,0,.881),
    (-44.419,10.672,1,.964),(-42.015,14.114,0,.906),(-46.827,17.328,1,.934),
    (-42.717,20.208,0,.94),(-45.736,24.779,1,.976),(-42.1,26.261,0,.898),
    (-46.79,30.29,1,.998),(-42.178,32.664,0,.934),(-46.38,36.017,1,.907),
    (-42.977,37.943,0,.859),(-42.418,43.46,0,.987),(-46.923,44.787,1,1.013),
    (-43.514,48.165,0,.954),
    (-19.757,26.746,0,.847),(-18.517,31.67,0,.922),(-19.846,35.728,0,.929),
    (-19.581,40.534,0,.953),(-19.748,-32.844,0,.824),(-18.321,-37.43,0,.916),
    (-19.659,-41.989,0,.909),(-19.533,-45.48,0,.847))


def windows():
    e=d.meal_camera(d.EYE)
    u=d.meal_camera(d.AIR)
    V={"PointNotice":("2-03","b",e,1068,0,206,1068,542),
       "PointKiosk":("2-03","b",e,3548,1330,1417,1044,743),
       "PointRowN":("2-03","l",e,1120,0,214,1120,493),
       "PointRowS":("2-03","r",e,1120,0,214,1120,493),
       "PointAisle":("2-06","d",u,1090,0,0,998,1090),
       "PointLamps":("2-06","d",u,4500,2358,1092,860,542),
       "PointTwin":("2-06","b",u,2550,692,1810,718,591),
       "PointVerge":("2-06","f",u,1220,0,548,1220,672),
       "PointSouth":("2-06","b",u,1220,0,584,1220,636)}
    return V
