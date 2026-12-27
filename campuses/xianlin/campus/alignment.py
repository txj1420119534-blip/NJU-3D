"""A reversible library placement offset, separated from the model and OSM frame.

Angles use survey-grid north. Keep all architectural local coordinates and
the original stand-alone .blend intact. The counter-transform is XY - delta.
Apply once, at the point a library or one of its cameras joins the site.
"""
from copy import deepcopy
from math import radians, sin, cos


# Local plan east/north. Width and orientation were checked separately.
YAW = 9.88
STEP = (-2.0, 7.0)
R = radians(YAW)
DX = STEP[0]*cos(R)-STEP[1]*sin(R)
DY = STEP[0]*sin(R)+STEP[1]*cos(R)
OFFSET = (DX,DY,0.)


def relocate(value):
    """Map a point or ragged sequence of points. Preserve Z, lens and time."""
    if isinstance(value,dict):
        return {k:relocate(v) for k,v in value.items()}
    if not isinstance(value,(tuple,list)):
        raise TypeError('Expected list of 2D or 3D points')
    if value and isinstance(value[0],(float,int)):
        if len(value) not in (2,3):
            raise ValueError(value)
        return [value[0]+DX,value[1]+DY,*value[2:]]
    return [relocate(v) for v in value]


def camera(src):
    out = dict(src)
    for a in ('eye','aim'):
        out[a] = relocate(out[a])
    return out


def metadata(src):
    """Placement-only copy, preserving the coordinates used for map checks."""
    if 'display_shift_m' in src:
        raise ValueError('Du Xia placement applied twice')
    dst = deepcopy(src)
    if abs(dst['projected_azimuth_deg']-YAW)>.001:
        raise ValueError('Library orientation changed. Recompute shore controls')
    for k in ['plaque','deck_outline','2f_all_rings','entrance','paths_at_floor','east_model']:
        if k in dst:
            dst[k] = relocate(dst[k])
    if 'cameras' in dst:
        dst['cameras'] = {k:camera(v) for k,v in dst['cameras'].items()}
    dst['display_shift_m'] = list(OFFSET)
    return dst


def resize_plan(geometries):
    from shapely.affinity import translate
    for key in ('r14737621',):
        geometries[key] = translate(geometries[key],xoff=DX,yoff=DY)

    # Keep the service road tied to the west passage and walk to the
    # middle east door. The lane and entrance points are independent data.
    from shapely import LineString
    from mesh import xy
    frame = (DX,DY,YAW)
    for key,x,y in [('w608727929',-54.,41.),('w1107356757',62.8,23.58)]:
        path = list(geometries[key].coords)
        if key=='w1107356757':
            path[0] = xy(frame,66.,y)
        else:
            path.insert(-1,xy(frame,-74.,y))
        path[-1] = xy(frame,x,y)
        geometries[key] = LineString(path)
