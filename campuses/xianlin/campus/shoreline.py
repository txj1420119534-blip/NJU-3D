"""Photographic edge estimates in grid north. Raw survey geometry stays intact."""
from math import sin, cos, radians

import shapely as sh


def xuehai(g):
    """Locally widen the pool beneath the boat by the low landing.

    NJU VR 5-03 F, 5-05 B. The intersection places the hull across the
    mapped straight bank, possibly mapped at the upper edge of the steps.
    First and last endpoints are evaluated on the unmodified bank.
    """
    angle = radians(17.7)
    c,s = cos(angle),sin(angle)

    def xy(u,v):
        return (-641+c*u-s*v,573+s*u+c*v)

    def west(v):
        section = sh.LineString([xy(0.,v),xy(18.,v)])
        w = section.intersection(g)
        if w.geom_type!='LineString' or w.is_empty or w.length>12.:
            raise ValueError('Changed OSM bank at Xiangxuehai')
        return w.coords[0]

    patch = sh.Polygon([west(-42),xy(10.925,-46.),xy(8.7,-51.),xy(7.8,-53.),
                        xy(7.1,-56.),xy(7.2,-61.),xy(7.72,-66.),west(-72.),
                        xy(16.,-72.),xy(16.,-42.)])
    revised = g.union(patch)
    if not (revised.geom_type=='Polygon' and revised.is_valid
            and 50.<revised.area-g.area<110. and revised.contains(sh.Point(xy(11.,-56.58)))):
        raise ValueError('Boat placement / shore fit')
    return revised


def update(geometry):
    """Apply to the independent in-memory display layer only."""
    geometry['w99814416'] = xuehai(geometry['w99814416'])
