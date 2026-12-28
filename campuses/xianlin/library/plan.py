"""GFA candidates and a common setting-out drawing for both Python runtimes."""
from math import sin, cos, radians
from pathlib import Path
import json
import sys

# All authored XY are architectural axes, all installed XY are grid axes.
AZ = radians(9.88)
LEVEL = (0., 4.8, 9.3, 13.8, 18.3, 23.35)
BASE = (-69., -18.9, 62.8, 78.8)
# Internal switchback stairs. Southwest corners, landing faces -Y.
STAIRS = ((-33.5,-7.5), (18.7,-7.5), (-53.,69.), (22.,35.4))
WEST = (-58.65,-49.25)
NORTH = (58.35,68.15)
EAST = ((8.,1.9,4.05), (23.58,2.4,4.05), (46.8,4.35,8.54))
HOLD = (53.55,-19.5,18.73)
WELLS = ((-49.4,53.6,-35.3,63.9),(-32.6,53.6,-10.4,63.9),(-49.,9.5,-33.,24.8))
BEDS=[(-.62,16.55,.85,0),(-8.,23.6,.62,1),(.8,29.,1.26,2),
      (-5.82,38.3,1.19,1),(-16.5,34.21,.79,0),(5.91,42.8,1.02,2),
      (9.38,51.4,.82,0),(-32.1,39.1,.68,1)]


ROUTE = {
    'south': [(-4.75,-43,0),(-4.75,-37.25,0),(-4.75,-31.7,1.583),(-4.75,-30.15,1.583),
              (-4.75,-24.6,3.167),(-4.75,-23.05,3.167),(-4.75,-17.5,4.75),
              (-4.75,-10.48,4.8),(-4.75,-4,4.8),(-4.75,5.55,4.8),
              # The 2009 displays span the old y=8 check line. Keep the
              # same entrance and counter, walking down the clear aisle.
              (8.,6.,4.8),(19.,6.96,4.8),(31.,6.96,4.8),(38.,6.96,4.8),(44.,8.,4.8)],
    'lake': [(67.,23.58,0),(62.8,23.58,0),(57.,23.58,0),(47.,23.58,0)],
    'lake_north': [(66.,46.8,0),(62.8,46.8,0),(54.,46.8,0)],
    'lake_south': [(66.,8.,0),(62.8,8.,0),(54.,8.,0)],
    'exhibition': [(-20.,-23.,0),(-20.,-12.,0),(-20.,-1.,0),(-15.,4.6,0),
                   (-4.75,4.6,0),(-4.75,16.,0)],
    'west': [(-75.,41.,0),(-65.,41.,0),(-54.,41.,0),(-41.,39.3,0),(-26.,36.,0)],
    'bridge': [(-54.,27.,9.3),(-54.,40.,9.3),(-54.,49.,9.3)],
    'north': [(5.,63.,9.3),(19.,63.,9.3),(33.,63.,9.3)]}


def suites(i):
    # Inferred office / discussion / media bays. The general zones follow
    # the five published plans. No partition is a surveyed centreline.
    if i in (0,4):
        for k in range(6):
            yield (-43.3+k*7.71,67.,7.71,10.63)
        for k in range(4):
            yield (35.6+k*6.45,67.4,6.45,10.22)
    if i in (1,2,3):
        for k in range(5):
            yield (-68.13,52.3+4.28*k,6.72,4.28)
        for k in range(4):
            yield (-68.13,-14.4+4.28*k,6.72,4.28)
    if i==4:
        for k in range(4):
            yield (-68.14,4.+6.8*k,9.44,6.8)
    if i==0:
        for k in range(3):
            yield (44.33,12.51+k*9.13+(3.03 if k else 0),17.12,9.13)
        yield (-62.56,-16.87,23.03,13.68)


def xyz(x,y,z=0):
    return [round(x*cos(AZ)-y*sin(AZ),6),round(x*sin(AZ)+y*cos(AZ),6),round(z,6)]


def curve(start, *parts):
    points = [start]
    for n, c1, c2, end in parts:
        a = points[-1]
        for i in range(1,n+1):
            u = i/n
            v = 1-u
            points.append(tuple(round(v**3*a[j]+3*v*v*u*c1[j]+3*v*u*u*c2[j]+u**3*end[j],6)
                                for j in (0,1)))
    return points


A = curve((-69,50.3),(24,(-47.,43.),(-33.,40.45),(-23.,40.45)),(32,(-2.5,40.45),(8.,47.),(12.85,78.8)))
B = curve((-69,34.85),(23,(-55.,36.5),(-37.,34.5),(-28.,31.3)),(21,(-13.,26.),(-9.4,19.),(-9.4,10.)))
C = curve((3.75,10.),(22,(3.35,18.),(5.83,33.),(10.7,45.1)),(24,(15.,55.7),(24.,69.8),(31.5,78.8)))
CS = curve((7.85,0.),(110,(20.,-14.6),(35.,-18.9),(47.65,-18.9)),(36,(52.,-18.9),(58.,-18.9),(62.8,-18.9)))


def sw(z):
    x = -25.55-8.85*z/23.95
    return curve((x,-18.9),(66,(x+8.2,-15.2),(-13.45,-9.2),(-11.,0.)))


def plate(z, deck, film=False, visitors=False):
    import shapely as sh
    w = sw(z)
    wings = [sh.Polygon([(-69,78.8),*A]),
             sh.Polygon([(-69,-18.9),*w,(-9.4,10),*reversed(B[:-1])]),
             sh.Polygon([*CS,(62.8,78.8),*reversed(C),(7.85,0)])]
    links=[(WEST[0],30,WEST[1],53),(4,NORTH[0],29,NORTH[1])]
    # The 5F plan and the simultaneous view of both roof ends show open
    # sky over the southern link. Keep its lower roof on deck 4.
    if not visitors or deck!=5:
        links.append((-12,0,10,10))
    p = sh.union_all(wings + [sh.box(*q) for q in links])
    if deck==0:
        p = p.union(sh.box(-16,-20,1.1,0.05)).union(sh.box(-21.5,-14.87,9.,1.))
        # No slab across the open ground-level route beneath the west bridge.
        p = p.difference(sh.box(-58.66,35.9,-49.24,44.05))
    if deck==1:
        p = p.union(sh.box(-18.4,-10.5,8.,0.1))
    if deck in (2,3,4):
        p = p.union(sh.box(-11.2,-.275 if visitors and deck==2 else -4,5.75,.2))
    if deck==2 and film:
        # Align the two-storey lending hall with the column grid of both plans.
        # The outside ground envelope and second floor are unchanged.
        p = p.difference(sh.box(3.61,8.8,43.95,30.4))
    elif deck==2:
        p = p.difference(sh.box(-9.39,.04,42.0,9.98)).difference(sh.box(3.64,8.75,42,21.86))
    if deck>3:
        p = p.difference(sh.box(52.4,10.,63,34.))
    if deck==5:
        for q in WELLS:
            p = p.difference(sh.box(*q))
    if deck in (1,2,3,4):
        for x,y in STAIRS:
            p = p.difference(sh.box(x,y,x+4.5,y+6.24))
    return sh.orient_polygons(sh.simplify(p,.00005))


STEPS = [(-18.9,-37.25),(32.5,-37.25),(26,-33),(21.,-27),(18.,-21),
         (15.,-15.5),(14.8,-8.),(4.,-4.),(-15.,-4.),(-21.5,-11.),(-18.3,-17.5)]
CAMERAS = {
    'terrace': [(-3.5,19.75,1.64),(6.,32.76,7.32),20.],
    'reading': [(-39.8,49.4,10.88),(-40.9,61.7,10.47),28.],
    'upper': [(13.5,-.88,10.91),(29.9,12.58,6.067),23.6],
    'under': [(-23.8,-23.8,1.61),(-18.7,-8.4,2.18),25.],
    'counter': [(-3.8,3.96,6.49),(21.1,10.65,8.52),22.5],
    'return': [(30.,12.31,6.48),(13.,7.3,7.85),21.5],
    'loft': [(5.2,2.35,11.13),(25.,12.44,6.38),23.6],
    'desk': [(16.2,7.63,6.49),(29.2,15.47,7.09),25.],
    'books': [(-40.1,48.,10.92),(-36.2,62.,10.62),28.],
    'canyon': [(-37.,38.2,1.72),(-8.,35.1,10),18.],
    'lakefront': [(96.13,-54.65,1.58),(56.,.41,4.25),25.],
    'south': [(3.41,-153.77,1.745),(-1.385,-54.,12.48),30.4],
    'approach': [(-6.,-57.,1.69),(-2.2,-8.,10.2),19.6],
    'entrance': [(-4.75,-26.3,4.48),(-4.75,-4.,8.8),21.]}


def interfaces(basis):
    p=basis['slabs'][1]
    out=dict(root='XL_Library',lights='XL_Library_Lamps',views='XL_Library_Views',sun='XL_Library_Sun',
                axes='EPSG:32650 - OSM 1985941955. metres, +Z up. identity link',
                projected_azimuth_deg=9.88, plaque=xyz(*HOLD),
                deck_outline=[xyz(*p)[:2] for p in STEPS],
                entrance={'south':xyz(-4.75,-10.48,4.8),'lower_west':xyz(-20,-14.75,0),
                          'east':[xyz(62.8,y,0) for y,w,h in EAST],
                          'west_passage':xyz(-54.,41.,0)},
                outward_east=xyz(1,0),outward_south=xyz(0,-1),
                paths_at_floor={k:[xyz(*p) for p in points] for k,points in ROUTE.items()},
                cameras={k:dict(eye=xyz(*a),aim=xyz(*b),lens=l,sensor=36)
                         for k,(a,b,l) in CAMERAS.items()})
    out['2f_all_rings']=[[xyz(*p['points'][i])[:2] for i in loop] for loop in p['loops']]
    for k,v in basis['fit'].items():
        out['cameras'][k]=dict(eye=xyz(*v['eye']),aim=xyz(*v['aim']),sensor=36,
                               roll_rad=v['roll'],lens=v['lens'],size=v['size'])
        if 'shift_x' in v:
            out['cameras'][k].update(shift_x=v['shift_x'],shift_y=v['shift_y'])
    if basis.get('dense'):
        out['dusk_lights']='XL_Library_Dusk'
        out["cameras"]["gates"]=dict(eye=xyz(-4.68,-7.98,6.28),aim=xyz(-5.81,-1.19,5.74),lens=26.,sensor=36)
        out["cameras"]["folios"]=dict(eye=xyz(-40.38,46.9,10.59),aim=xyz(-38.72,51.9,10.45),lens=33.,sensor=36)
        out["cameras"]["circulation"]=dict(eye=xyz(17.26,11.88,6.34),aim=xyz(23.6,15.10,6.08),lens=34.,sensor=36)
    if basis.get('visitors'):
        # Preserve the optical centres relative to the building whenever
        # the site applies a new library registration.
        for name,eye,aim,lens,aspect in [
            ('glass',(.941,-8.988,6.204),(-.421,-9.072,6.139),36.,17/4),
            ('shield',(.6944,-9.8746,6.1782),(-.421,-9.612,6.134),223.6,845/617),
        ]:
            out['cameras'][name]=dict(eye=xyz(*eye),aim=xyz(*aim),lens=lens,
                                      sensor=36.,aspect=aspect,mood='day',ev=1.31)
    if basis.get('film'):
        from observation import feature_cameras
        extra=feature_cameras()
        if basis['fit'].keys() & extra.keys():
            raise ValueError('Photo controls duplicate another camera')
        out['cameras'].update(extra)
    out['photo_checks']=basis['fit']
    return out


def dump(old, target, dense=False, film=False, visitors=False):
    import shapely as sh
    data = json.loads(old.read_text())
    if data['crs']!='EPSG:32650' or data['marks'][0]!=[0.,0.] or data['levels']!=[4.75,9.3,18.3]:
        raise ValueError('Check datum')
    points = data['building']['points']
    shell = [[points[i] for i in loop] for loop in data['building']['loops']]
    osm = sh.Polygon(shell[0],shell[1:])
    def patch(p):
        if not p.is_valid or p.geom_type!='Polygon':
            raise ValueError(sh.is_valid_reason(p))
        pts = {}
        def idx(r):
            return [pts.setdefault(x,len(pts)) for x in list(r.coords)[:-1]]
        loops = [idx(r) for r in [p.exterior,*p.interiors]]
        triangles = sh.constrained_delaunay_triangles(p)
        faces = [idx(sh.orient_polygons(q).exterior) for q in triangles.geoms]
        if abs(sum(q.area for q in triangles.geoms)-p.area)>.00001:
            raise ValueError('Triangulation')
        return dict(points=list(pts),loops=loops,faces=faces,area=p.area)
    plates = [plate(z,i,film,visitors) for i,z in enumerate(LEVEL)]
    from layout import lot
    from calibrate import fit
    furniture = [lot(i,p,film,visitors) for i,p in enumerate(plates[:-1])]
    print([len(k) for k in furniture])
    court = max((sh.Polygon(ring) for ring in plates[1].interiors),key=lambda p:p.area)
    for x,y,r,key in BEDS:
        if not court.contains(sh.Point(x,y).buffer(r+.615)):
            raise ValueError(('Garden vs curtain',x,y))
    check = sh.affinity.rotate(plates[1],AZ,origin=(0,0),use_radians=True)
    metrics = dict(slab_areas_m2=[round(p.area,3) for p in plates],
                   map_vs_2f_iou=check.intersection(osm).area/check.union(osm).area,
                   east_osm=data['marks'][1],
                   east_model=xyz(62.8,23.58))
    print(metrics)
    with target.open('x') as f:
        json.dump(dict(meta={k:data[k] for k in ('attribution','license','crs','source_sha256','temporary_xy_origin')},
                       metrics=metrics,fit=fit(dense,film,visitors),dense=dense,
                       **(dict(film=True) if film else {}),**(dict(visitors=True) if visitors else {}),
                       court=patch(sh.orient_polygons(court)),furniture=furniture,slabs=[patch(p) for p in plates]),f,indent=1)


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('src',type=Path)
    parser.add_argument('target',type=Path)
    parser.add_argument('--dense',action='store_true')
    parser.add_argument('--film',action='store_true')
    parser.add_argument('--visitors',action='store_true',help='Further register the vestibule and public reading spaces')
    opts=parser.parse_args()
    dump(opts.src,opts.target,opts.dense or opts.film or opts.visitors,opts.film or opts.visitors,opts.visitors)
