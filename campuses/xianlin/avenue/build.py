"""NJU Xianlin entrance avenue, red pedestrian lanes and kerbside detail."""
from collections import Counter
import gc
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent),str(HERE.parent/'campus')]
from ground import SOUTH, Site, parser, write
from cartography import load
from drape import Skin
from mesh import Mesh, xy
import road
import shade
import traffic
import walk


def audit(folder):
    loaded = {}
    counts = Counter()
    triangles = 0
    points = Counter()
    for meta in sorted(folder.glob('*.json')):
        info = json.loads(meta.read_text())
        key = info['name']
        points.update(info.get('points',{}))
        if not info.get('materials'):
            continue
        with np.load(meta.with_suffix('.npz'), allow_pickle=False) as src:
            t, xyz = src['f'], src['v']
            a,b,c = xyz[t.T]
            area = np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
            if not np.isfinite(xyz).all() or area.min()<=0.:
                raise ValueError('Invalid geometry '+key)
            loaded[key] = int(len(t))
            triangles += len(t)
            counts['stored_collapses'] += info.get('collapsed_at_storage',0)
    if triangles>700000 or sum(points.values())>15000:
        raise ValueError('Check avenue detail budget')
    return dict(triangles=triangles,by_asset=loaded,instances=sum(points.values()),
                plants_and_props=dict(points),**counts)


def views(site):
    def on_walk(side, y, off, z):
        x, v = xy(SOUTH, walk.column(side,y)+off, y)
        return [x,v,walk.top(site,x,v)+z]
    rows = [('JinDaWalk',-1, 54.41,.64,1.79, 37.71,-.419,1.124,37.),
            ('ZhongDaEntry',1, 30.18,-.41,1.72, 46.62,.315,1.13,39.),
            ('ZhongDaWalk',1, 156.52,-.64,1.76, 174.42,.523,1.16,43.),
            ('JinDaCourt',-1,242.62,-.173,1.82,224.21,-.511,1.046,40.)]
    return {name: dict(eye=on_walk(s,y0,d0,z0),aim=on_walk(s,y1,d1,z1),
                       lens=lens,aspect=16/9,mood='day')
            for name,s,y0,d0,z0,y1,d1,z1,lens in rows}


def build(opt):
    opt.output.mkdir(exist_ok=False,parents=True)
    dst = opt.output/'models'
    site = Site(opt.vectors,opt.library,opt.landmarks,opt.base)
    ground = load(opt.base)
    asphalt = Skin(opt.surface,{'asphalt','avenue'})
    traffic_info = traffic.build(site,ground['main'],asphalt,opt.output)
    write(opt.output/'traffic.json',traffic_info)
    print('Traffic',traffic_info,flush=True)
    road.gate(site,asphalt,Skin(opt.surface,{'lawn'}),dst)
    road.kerbs(site,asphalt,dst)
    hardware = Mesh()
    walk.arrivals(hardware,Skin(opt.surface,{'paving','asphalt'}))
    hardware.save(dst,'LibraryKerbside','AvenueWalk')
    trees,poles = shade.vicinity(opt.groves,opt.streets)
    paths,bays = walk.walks(site,ground,trees,poles,dst)
    print('Walks and bays',len(paths),len(bays),flush=True)
    wash = shade.limewash(opt.groves,opt.nursery,dst)
    shade.plant(site,ground,asphalt,Skin(opt.surface,{'grass'}),trees,poles,paths+bays,dst)
    del asphalt
    gc.collect()
    write(opt.output/'pedestrians.json',dict(
        frame='EPSG:32650 relative to OSM n1985941955. Metres. Local polygons, not WGS84.',
        walk=[list(p.exterior.coords) for p in paths],
        avoid=[list(p.exterior.coords) for p in bays]))
    info = audit(dst)
    info.update(limewashed=wash,walk_area_m2=sum(p.area for p in paths),
                parking_area_m2=sum(p.area for p in bays))
    write(opt.output/'cameras.json',views(site))
    write(opt.output/'avenue.json',info)
    print('Avenue',info,flush=True)


if __name__ == '__main__':
    cli = parser(__doc__)
    for key in ('surface','groves','streets','nursery','output'):
        cli.add_argument(key,type=Path)
    build(cli.parse_args())
