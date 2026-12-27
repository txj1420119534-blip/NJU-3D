"""Optional offline re-extraction from four untouched OpenStreetMap XML windows.

Only public building outlines, dated anonymous object ids and architectural tags
survive. Keep the originals private. The bundled far.json makes network optional.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
from shapely.geometry import shape

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'survey'))
import vectors

ROOT='https://api.openstreetmap.org/api/0.6/map?bbox='
EXTENTS={
    'se':'118.9560,32.0860,118.9890,32.1190',
    'nw':'118.9230,32.1190,118.9560,32.1520',
    'ne':'118.9560,32.1190,118.9890,32.1520',
    'sw':'118.9230,32.0860,118.9560,32.1190',
}
DROP={'no','roof','construction','gatehouse','train_station','transportation','ruins','hut','shed'}


def read(directory):
    nodes,ways,rels,sources={},{},{},[]
    for region,bounds in EXTENTS.items():
        file=directory/(region+'.osm')
        tree=ET.parse(file).getroot()
        ext=[float(tree.find('bounds').get(k)) for k in ('minlon','minlat','maxlon','maxlat')]
        if ext!=list(map(float,bounds.split(','))):
            raise ValueError('Check the source extent for '+region)
        sources.append(dict(source=ROOT+bounds,sha256=sha256(file.read_bytes()).hexdigest()))
        for n in tree:
            if n.tag=='node':
                nodes[n.get('id')]=(float(n.get('lon')),float(n.get('lat')))
            elif n.tag in ('way','relation'):
                (ways if n.tag=='way' else rels)[n.get('id')]=n
    return nodes,ways,rels,sources


def buildings(directory):
    nodes,ways,rels,sources=read(directory)
    core=vectors.project(json.loads((HERE.parent/'survey/xianlin.geojson').read_text(encoding='utf8')))
    near=json.loads((HERE.parent/'survey/context/vectors.json').read_text(encoding='utf8'))
    known=core['items']+near['items']
    prior={q['id'].split('.')[0] for q in known}
    fence=next(shape(i['geometry']) for i in known if i['id']=='w89910837')
    covered=sh.union_all([fence.buffer(3)]+[shape(k['geometry']) for k in near['items'] if
                       k['kind'] in ('building','water')])
    sh.prepare(covered)
    x0,y0=core['origin']
    def coords(w):
        pairs=np.array([nodes[n.get('ref')] for n in w.findall('nd')])
        x,y=vectors.PROJECTION.transform(*pairs.T)
        return np.round(np.stack((x-x0,y-y0),axis=1),2)
    def polygon(way):
        points=coords(way)
        if len(points)<4 or not np.all(points[0]==points[-1]):
            return sh.Polygon()
        g=sh.Polygon(points)
        return g if g.is_valid else sh.Polygon()
    def tags(obj):
        return {n.get('k'):n.get('v') for n in obj.findall('tag')}
    def cut(g):
        if g.geom_type!='Polygon' or not g.is_valid or g.is_empty or g.area<255:
            return True
        if g.distance(fence)>2880 or g.area>38000:
            return True
        if covered.intersects(g) and covered.intersection(g).area>.01:
            return True
        return False
    excluded=set()
    candidates=[]
    # Process relations before their outer rings. Retain complete, closed courts.
    for obj in [*rels.values(),*ways.values()]:
        tag=tags(obj)
        code=obj.tag[0]+obj.get('id')
        if not tag.get('building') or tag['building'] in DROP or code in excluded:
            continue
        if obj.tag=='relation':
            if tag.get('type')!='multipolygon':
                continue
            members=[(m.get('ref'),m.get('role')) for m in obj.findall('member') if m.get('type')=='way']
            excluded.update('w'+k for k,_ in members)
            if code in prior or any(k not in ways for k,_ in members):
                continue
            def part(role):
                return sh.union_all([polygon(ways[k]) for k,r in members if r==role])
            g=part('outer').difference(part('inner'))
        elif code not in prior:
            g=polygon(obj)
        else:
            continue
        if cut(g):
            continue
        keep={k:tag[k] for k in ('building','height','building:levels') if k in tag}
        candidates.append((code,g,keep,obj.get('timestamp')[:10]))
    candidates.sort(key=lambda x:(not bool(x[2].get('height') or x[2].get('building:levels')),x[0]))
    # Some footprints overlap attributes imported as several versions. Select
    # the first complete outline and drop a later conflict rather than cropping.
    shapes=[g for _,g,_,_ in candidates]
    tree=sh.STRtree(shapes)
    accepted=set()
    rows=[]
    for i,(code,g,tag,date) in enumerate(candidates):
        if any(j in accepted and g.intersection(shapes[j]).area>.0001 for j in tree.query(g)):
            continue
        accepted.add(i)
        simple=g.simplify(.55,preserve_topology=True)
        if g.covers(simple.convex_hull) or (not covered.intersects(simple)
                and all(i==j or not simple.intersects(shapes[j]) for j in tree.query(simple))):
            g=simple
        g=sh.orient_polygons(g)
        rings=[list(loop.coords)[:-1] for loop in (g.exterior,*g.interiors)]
        rows.append(dict(id=code,date=date,tags=tag,rings=rings))
    print(len(rows),Counter(i['tags']['building'] for i in rows))
    return dict(attribution=vectors.CREDIT,license=vectors.LICENSE,source=sources,
                crs=core['crs'],origin=core['origin'],origin_id=core['origin_id'],
                date='2026-12-27',items=rows)


if __name__=='__main__':
    directory,output=map(Path,sys.argv[1:])
    data=buildings(directory)
    rows=data.pop('items')
    with output.open('x',encoding='utf8') as f:
        f.write(json.dumps(data,ensure_ascii=False,indent=1)[:-2]+',\n "items": [\n')
        f.write(',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in rows))
        f.write('\n]}\n')
