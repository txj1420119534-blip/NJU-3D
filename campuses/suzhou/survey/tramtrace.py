"""Extract selected public OSM geometry from the local Suzhou download.

ODbL 1.0 © OpenStreetMap contributors. See NOTICE.txt. Do not retain
author names, account numbers or changeset comments in the public slice.
"""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from pyproj import Transformer

HERE=Path(__file__).resolve().parent
NODES=[13592799618,11266918127,11266931271,11266931279,7457815131,7457815132]
WAYS=[566662578,566662591,24451029,97414915,1035501509,
      1216030141,1216030143,1216030147,1216030149,1216030154,1216030155,
      1216030156,1216030157,1596831407,1596831408,1596831409]
URL='https://api.openstreetmap.org/api/0.6/map?bbox=120.366,31.344,120.392,31.363'


def extract(src):
    osm=ET.parse(src)
    frame=json.loads((HERE/'fit.json').read_text())
    x0,y0=frame['E0'],frame['N0']
    grid=Transformer.from_crs(4326,32651,always_xy=True)
    def project(n):
        x,y=grid.transform(float(n.get('lon')),float(n.get('lat')))
        return [round(x-x0,3),round(y-y0,3)]
    xy={n.get('id'):project(n) for n in osm.findall('node')}
    def record(e):
        t={q.get('k'):q.get('v') for q in e.findall('tag')}
        points=[xy[e.get('id')]] if e.tag=='node' else [xy[d.get('ref')] for d in e.findall('nd')]
        return dict(version=int(e.get('version')),date=e.get('timestamp')[:10],p=points,
                    tags={k:t[k] for k in ('railway','highway','name','gauge','electrified') if k in t})
    def parts(tag,ids):
        d={e.get('id'):e for e in osm.findall(tag)}
        return {str(i):record(d[str(i)]) for i in ids}
    return dict(source=URL,license='© OpenStreetMap contributors · ODbL 1.0',
                epsg=32651,origin=[x0,y0],nodes=parts('node',NODES),ways=parts('way',WAYS))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    with args.out.open('x') as f:
        json.dump(extract(args.source),f,ensure_ascii=False,separators=(',',':'))
        f.write('\n')
