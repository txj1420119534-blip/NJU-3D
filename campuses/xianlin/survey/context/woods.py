"""Uncropped mountain woodland beyond the campus fence, supplied as an optional mask."""
from pathlib import Path
import json
import sys
from xml.etree import ElementTree as ET

import shapely as sh
from shapely.geometry import mapping, shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from extract import BOX, BUFFER, SOURCE, vectors


def mask(path):
    main = vectors.project(json.loads((HERE.parent/'xianlin.geojson').read_text(encoding='utf8')))
    boundary = next(shape(o['geometry']) for o in main['items'] if o['kind']=='boundary')
    region = boundary.buffer(BUFFER).difference(boundary)
    root = ET.parse(path).getroot()
    bbox = root.find('bounds')
    if [float(bbox.get(k)) for k in ('minlon','minlat','maxlon','maxlat')] != list(map(float, BOX.split(','))):
        raise ValueError('Use the district source extent')
    nodes = {n.get('id'): (float(n.get('lon')),float(n.get('lat'))) for n in root.findall('node')}
    x0,y0 = main['origin']
    def xy(nd):
        x,y = vectors.PROJECTION.transform(*nodes[nd.get('ref')])
        return x-x0,y-y0
    items = []
    for way in root.findall('way'):
        tags = vectors.tags(way)
        if tags.get('natural')!='wood' and tags.get('landuse')!='forest':
            continue
        pts = [xy(nd) for nd in way.findall('nd')]
        if len(pts)<4 or pts[0]!=pts[-1]:
            continue
        polygon = sh.Polygon(pts).intersection(region)
        parts = sorted(sh.get_parts(polygon),key=lambda g:-g.area)
        for j,part in enumerate(parts,1):
            if part.geom_type!='Polygon' or part.area<100:
                continue
            key = 'w'+way.get('id')
            items.append(dict(id=f'outer-{key}-{j}', source_id=key, kind='green',
                              tags={k:v for k,v in tags.items() if k in ('natural','landuse')},
                              date=way.get('timestamp')[:10],geometry=mapping(sh.orient_polygons(part))))
    polygons = [shape(q['geometry']) for q in items]
    combined = sh.union_all(polygons)
    if abs(sum(g.area for g in polygons)-combined.area)>.5 or combined.intersection(boundary).area>.01:
        raise ValueError('Review overlapping wood polygons')
    return dict(source=SOURCE,attribution=vectors.CREDIT,license=vectors.LICENSE,
                crs=main['crs'],origin=main['origin'],origin_id=main['origin_id'],
                radius_m=BUFFER,area_m2=round(combined.area,2),items=items)


if __name__=='__main__':
    src, dest = map(Path,sys.argv[1:])
    data = mask(src)
    vectors.write(dest,data)
    print(len(data['items']), data['area_m2'])
