"""Freeze only geometry and non-personal classification for the distant views.

Source OSM map 120.344,31.325,120.415,31.385 and the same GLO-30
tile as extract.py. Use a fresh output folder, never edit the source scans.
"""
from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET
from collections import Counter
import numpy as np
import rasterio
from pyproj import Transformer
from scipy.ndimage import gaussian_filter, map_coordinates
import shapely as sh

BASE=Path(__file__).resolve().parent
FIT=json.loads((BASE/'fit.json').read_text())
E0,N0=FIT['E0'],FIT['N0']


def ways(source):
    t=Transformer.from_crs(4326,32651,always_xy=True)
    osm=ET.parse(source)
    nodes={q.get('id'):t.transform(q.get('lon'),q.get('lat')) for q in osm.findall('node')}
    bounds=sh.box(-3450,-3300,3380,3350)
    out=[]
    for w in osm.findall('way'):
        tags={q.get('k'):q.get('v') for q in w.findall('tag')}
        points=[(x-E0,y-N0) for x,y in (nodes[d.get('ref')] for d in w.findall('nd'))]
        area=False
        if tags.get('highway') in ('primary','secondary','tertiary','trunk','primary_link'):
            cat='highway'
        elif tags.get('railway')=='tram':cat='railway'
        elif tags.get('waterway') in ('river','canal','stream','ditch'):cat='waterway'
        elif tags.get('landuse') in ('residential','industrial','commercial','retail','farmland'):
            cat='landuse';area=True
        elif tags.get('building'):cat='building';area=True
        elif tags.get('natural')=='water':cat='natural';area=True
        else:continue
        if area and (len(points)<4 or points[-1]!=points[0]):continue
        p=sh.Polygon(points).buffer(0) if area else sh.LineString(points)
        if not p.is_valid or p.is_empty:continue
        clip=p.intersection(bounds).simplify(.95 if area else 1.3)
        for g in sh.get_parts(clip):
            if g.geom_type not in ('Polygon','LineString'):continue
            if area and g.area<50:continue
            if not area and g.length<2:continue
            q=list(g.exterior.coords)[:-1] if area else list(g.coords)
            rec=dict(id=int(w.get('id')),rev=int(w.get('version')),type=cat,kind=tags[cat],
                     p=[[round(x,2),round(y,2)] for x,y in q])
            if tags.get('building:levels','').isdigit():rec['levels']=int(tags['building:levels'])
            out.append(rec)
    return out


def terrain(source):
    t=Transformer.from_crs(32651,4326,always_xy=True)
    x=np.arange(-1400,1901,35.)
    y=np.arange(-3150,-685,35.)
    X,Y=np.meshgrid(x,y)
    lon,lat=t.transform(X+E0,Y+N0)
    with rasterio.open(source) as ds:
        col,row=(~ds.transform)*(lon,lat)
        z=map_coordinates(ds.read(1),[row-.5,col-.5],order=1)
    h=gaussian_filter(z,.79)-6
    return dict(origin=[int(x[0]),int(y[0])],step=35,z=h.round(2).astype(float).round(2).tolist())


def main(a):
    a.target.mkdir(parents=True,exist_ok=False)
    records=ways(a.source/'outskirts.osm')
    for k,v in [('city',dict(license='© OpenStreetMap contributors · ODbL 1.0',ways=records)),
                ('south',terrain(a.source/'glo.tif'))]:
        (a.target/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n')
    print(dict(Counter(w['type'] for w in records)))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('target',type=Path)
    main(p.parse_args())
