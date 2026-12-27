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
    lizhao(geometry)


LAKE = 'w608727939'
CANAL = 'w99814416.2'
ARC = 'w1518652371'
WALK = 'w1518652372'
WALL_X = 71.29
WALL_Y = -39.10
RETURN_X = 49.44
BOARD_Z = -1.50
AXIS = (0., 0., 9.88)


def lizhao(geometry):
    """Western wall and return derived in the site frame, not a second library offset.

    Leave the raw nodes unmodified. In particular keep the two overlapping canal
    nodes coincident. Otherwise the bank generator builds a dam across this join.
    """
    from mesh import xy
    lake, canal = geometry[LAKE], geometry[CANAL]
    edge = list(lake.exterior.coords)
    cut = list(canal.exterior.coords)
    if (len(edge)!=23 or edge[4]!=cut[2] or edge[5]!=cut[1]
            or sh.Point(edge[2]).distance(sh.Point(xy(AXIS,71.1,-39.9)))>.35):
        raise ValueError('Re-estimate lake junction for this map revision')
    edge[0] = edge[-1] = xy(AXIS,WALL_X,69.01)
    edge[1] = xy(AXIS,WALL_X,48.41)
    edge[2] = xy(AXIS,WALL_X,WALL_Y)
    edge[3] = xy(AXIS,RETURN_X,WALL_Y)
    edge[4] = cut[2] = xy(AXIS,RETURN_X,-51.16)
    arrival = [xy(AXIS,WALL_X+1.235,47.81),*geometry[ARC].coords[1:]]
    geometry[ARC] = sh.LineString(arrival)
    geometry[LAKE],geometry[CANAL] = sh.Polygon(edge),sh.Polygon(cut)
    a,b = geometry[LAKE],geometry[CANAL]
    if (not a.is_valid or not b.is_valid or a.intersection(b).area>1.e-5
            or a.boundary.intersection(b.boundary).length<10.9):
        raise ValueError('Canal and lake do not share a wet edge')


def timber_z(g,d):
    """Springing ramp to the paths and rising bank along the south gallery."""
    import numpy as np
    pts = np.asarray(g.coords)
    s = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    # #16 winter bridge and #18 corner spur are the low section.
    return np.interp(d,[0.,s[2],s[10],s[12],s[-1]-53.,s[-1]-18.,s[-1]-3.,s[-1]],
                     [-.274,BOARD_Z,BOARD_Z,-1.058,-.936,-.433,.049,.061])


def grade_walk(site,fixed,burn,grid):
    """Regrade only the local banks. Never lower a carriageway, plaza or library pad."""
    import numpy as np
    # No displacement to the hard western edge above the low viewing walk.
    lake = site.geo[LAKE]
    wall = sh.LineString(list(lake.exterior.coords)[:5])
    hard = burn([(wall.buffer(3.2),1)],dtype='uint8')
    fixed[hard==1] = -.029
    # Use world stations on a single longitudinal profile shared with the boards.
    g = site.geo[WALK]
    ymin,xmin = grid[1],grid[0]
    x,y = np.meshgrid(np.arange(20,166),np.arange(-77,102))
    p = sh.points(x,y)
    dist = sh.distance(g,p)
    s = sh.line_locate_point(g,p)
    h = timber_z(g,s)
    land = fixed[y-ymin,x-xmin]
    east = x*cos(radians(AXIS[2]))+y*sin(radians(AXIS[2]))
    north = -x*sin(radians(AXIS[2]))+y*cos(radians(AXIS[2]))
    margin = (dist<2.46)&(east>30.42)
    # Aim for a close grass verge, avoiding floating above grass and buried decking.
    low = h-.193
    land[margin] = low[margin]
    along = (east>105.)&(north> -54.)&(north<55.)&(dist<7.98)&~margin
    rock = sh.distance(lake.boundary,p)<1.83
    land[along&rock] = np.maximum(-1.701,low)[along&rock]
    # In shot 023 the lake is visible through, not only over, the four
    # rails along this low boardwalk. The default quay would rise almost
    # a metre above the boards. Keep the library bridge abutment intact.
    apron = (east>52.5)&(east<122.)&(north< -57.7)&(north> -67.)&(dist<6.9)
    taper = np.clip(np.minimum(east-52.5,122.-east)*.31,0.,1.)
    shore = apron&rock&~margin
    land[shore] = (low*taper+np.maximum(land,-.06)*(1.-taper))[shore]
    fixed[y-ymin,x-xmin] = land
