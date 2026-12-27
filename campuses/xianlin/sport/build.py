"""Generate one projected athletic surface per facility. No lights, stands or landscaping."""
from math import atan2, degrees
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.affinity import rotate, translate

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'campus')]
from ground import Site, parser
from mesh import Mesh
from playgrounds import bank
from track import stadium


ARENAS = {
    'w99661837': ('r2553425', 'w118862373', False),
    'w609155597': ('w350505109', 'w609155596', True),
}
SURFACES = {
    'w99661839': ('south_hoops', 'court', '12 basketball'),
    'w118862383': ('south_nets', 'court', '5 volleyball'),
    'w99814419': ('tennis', 'court_red', '8 tennis'),
    'w118862429': ('dome', 'tint_b98b61', '4 indoor basketball'),
    'w99814429': ('archive_east', 'court', '3 basketball'),
    'w99814430': ('archive_west', 'court', '3 basketball'),
    'w448870031': ('north_nets', 'court', '6 volleyball'),
    'w448870034': ('north_small', 'turf', '1 small soccer'),
    'w448870036': ('north_hoops', 'court_blue', '4 basketball'),
    'w448870038': ('sand', 'sand', '3 removable beach volleyball nets'),
    'w961829934': ('badminton', 'court_dark', '2 badminton'),
    'w961829937': ('activity', 'rub_797e78', 'unmarked hard court'),
}


def frame(geometry):
    rect = geometry.minimum_rotated_rectangle
    a, b = list(rect.exterior.coords)[:2]
    theta = (degrees(atan2(b[1]-a[1], b[0]-a[0]))+45) % 90-45
    return (*rect.centroid.coords[0], theta)


def local(geometry, pose):
    x, y, angle = pose
    return rotate(translate(geometry, -x, -y), -angle, (0, 0))


def check(mesh, scope):
    v, triangles, _, _ = mesh.arrays()
    a, b, c = triangles.T
    ar = np.linalg.norm(np.cross(v[b]-v[a], v[c]-v[a]), axis=1)*.5
    if not np.all(np.isfinite(ar) & (ar > 0)):
        raise ValueError(('Invalid triangle area', mesh.frame))
    # Adjacent facets of each closed part share an edge, with opposite winding.
    edges = np.vstack([triangles[:, pair] for pair in ((0, 1), (1, 2), (2, 0))])
    x, y = edges.astype(np.int64).T
    keys = np.minimum(x, y)*len(v)+np.maximum(x, y)
    _, inverse, counts = np.unique(keys, return_inverse=True, return_counts=True)
    balance = np.bincount(inverse.ravel(), weights=np.where(x < y, 1, -1))
    if np.any(counts != 2) or np.any(balance):
        raise ValueError(('Unpaired edge on sports equipment or surface', mesh.frame))
    # The attachment envelopes must remain on their own terrain pads.
    mask = scope.buffer(.001)
    sh.prepare(mask)
    if not sh.contains_xy(mask, v[:, 0], v[:, 1]).all():
        raise ValueError(('Overhanging field', mesh.frame))
    return {'min_triangle': float(ar.min()), 'vertices': len(v), 'triangles': len(triangles)}


def build(site, dst):
    ids = set(site.keys('pitch', 'track', 'stadium'))
    expected = set(ARENAS) | set(SURFACES) | {key for row in ARENAS.values() for key in row[:2]}
    if ids != expected:
        raise ValueError(('Review changed sports data', sorted(ids ^ expected)))
    result = {}
    for key in [*ARENAS, *SURFACES]:
        z = site.level[key]
        if key in ARENAS:
            loop, pitch, north = ARENAS[key]
            pose = frame(site.geo[loop])
            scope = [key, loop, pitch]
            outline = sh.union_all([site.geo[i] for i in scope])
            pad = local(outline, pose)
            m = Mesh(pose, z)
            name = 'second' if north else 'weihua'
            if any(abs(z-site.level[i]) > .001 for i in scope):
                raise ValueError(('The track and grass must share a plane', key))
            colour = 'rub_5d8f80' if north else 'rub_53886e'
            m.horizontal(colour, pad, -.015, bottom=-.097)
            stadium(m, north)
            note = '400 m running track and football pitch'
        else:
            outline = site.geo[key]
            pose = frame(outline)
            scope = [key]
            pad = local(site.geo[key], pose)
            m = Mesh(pose, z)
            name, colour, note = SURFACES[key]
            m.horizontal(colour, pad, 0., bottom=-.094)
            bank(m, key)
        name = 'athletics_'+name
        report = check(m, outline)
        text = note+' | '+', '.join(scope)+' | © OpenStreetMap contributors, ODbL 1.0'
        m.save(dst, name, 'Athletics', note=text)
        result[name] = dict(report, ids=scope, frame=pose, z=z)
        print(name, key, 'triangles', report['triangles'], flush=True)
    return result


if __name__ == '__main__':
    import json
    p = parser(__doc__)
    p.add_argument('dst', type=Path)
    opt = p.parse_args()
    result = build(Site(opt.vectors, opt.library, opt.landmarks, opt.base), opt.dst)
    print('Contacts', json.dumps(result))
