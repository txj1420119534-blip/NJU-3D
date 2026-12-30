"""Indicative loop mapped between Siyuan S and Dormitory 8.
The line of green posts comes from X. The 2024 guide supplies topology.
"""
from functools import lru_cache
from math import cos,radians,sin

import numpy as np
import shapely as sh

import eight_lane as a
import student_paths as e
from verge import spline

# Centre and radius remain schematic. These measurements are local only.
X,Y,R=-356.417,82.337,5.641
WIDTH=1.547
# Direct observations in X. See eight_fit.FIELD and HEAD. Do not snap the wire to
# the guide's circular symbol or carry the fence through the walk.
GREEN=[(-347.68,72.33),(-352.98,72.72),(-357.91,73.02),
       (-362.95,73.36),(-367.85,73.65),(-372.79,73.93)]


def at(theta):
    return X+R*cos(radians(theta)),Y+R*sin(radians(theta))


LEFT=[(-374.628,99.31),(-374.137,96.365),(-373.433,93.691),
      (-372.613,90.937),(-371.441,87.632),(-369.701,84.186),
      (-367.192,81.222),(-364.149,79.201),(-361.992,78.663),at(227.)]
RIGHT=[at(19.),(-349.836,84.412),(-348.619,84.247),
       (-345.623,83.049),(-342.129,81.041),(-337.593,77.653),
       (-333.183,73.942),(-329.761,70.227),(-327.247,66.123),(-326.162,62.435)]


@lru_cache(maxsize=1)
def plans():
    circle=sh.Point(X,Y).buffer(R,quad_segs=24).exterior
    paths=[spline(LEFT,.31),circle,spline(RIGHT,.31)]
    road=e.patches()[0]
    shape=sh.union_all([p.buffer(WIDTH*.5) for p in paths])
    shape=shape.buffer(.622).buffer(-.622).simplify(.009)
    area=shape.difference(a.outline()).difference(road)
    if isinstance(area,sh.Polygon) and area.is_valid and len(area.interiors)==1:
        return paths,area,shape
    raise ValueError("Broken field loop")


def route():
    return [LEFT[0],*LEFT[2:-1],at(227.),*[at(t) for t in np.linspace(244.,367.,9)],
            (X+5.669,Y+1.272),(-350.351,84.014),*RIGHT[1:]]


def walks():
    yield "BankEightLoop","八舍 · 从思源南绕小环路到蓝棚",1.157,route()
    yield "BankEightRing","八舍 · 小环路一圈",1.218,[at(v) for v in range(195,556,12)]
