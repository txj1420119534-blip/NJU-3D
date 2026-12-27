"""Build and check a private copy of the Xianlin vector and terrain controls."""
import argparse
from pathlib import Path
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapely as sh
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import control
import terrain
import vectors


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(data, grid, district, horizon):
    raw = json.loads((HERE/'xianlin.geojson').read_text(encoding='utf8'))
    base = json.loads((HERE.parent/'du_xia_01/metric/library-lake.geojson').read_text(encoding='utf8'))
    ids = {int(f['id'][1:]):f for f in raw['features']}
    for feature in base['features']:
        key = feature['properties']['id']
        require(shape(ids[key]['geometry']).equals(shape(feature['geometry'])), ('Du Xia datum changed',key))
    require(data['source_sha256'] == grid['mask_sha256'], 'Terrain mask has changed')
    for layer in (grid, horizon, district):
        for key in ('origin_id','origin','crs'):
            require(layer[key] == data[key], ('Datum mismatch', key))
    for layer in (grid,horizon):
        require(terrain.height(layer,0.,0.) == 0., 'Terrain datum mismatch')
    items, outer = data['items'], district['items'] + district['extensions']
    by_id = {q['id']:shape(q['geometry']) for q in items+outer}
    require(len(by_id)==len(items)+len(outer), 'Duplicate vector ID')
    near = terrain.sample(grid)
    far = terrain.sample(horizon)
    for group, z in ((items,near),(outer,far)):
        for q in group:
            key = q['id']
            g = by_id[key]
            require(g.is_valid and not g.is_empty, ('Invalid',key))
            if g.geom_type=='Polygon':
                require(g.exterior.is_ccw and not any(h.is_ccw for h in g.interiors), ('Winding',key))
            require(all(math.isfinite(z(*xy)) for xy in sh.get_coordinates(g)), ('Terrain gap',key))
    for q in district['extensions']:
        old = sh.union_all([by_id[r['id']] for r in items
                            if r['id'].split('.')[0] == q['extension_of']])
        new = by_id[q['id']]
        require(old.distance(new)<1e-5 and old.intersection(new).length<1e-5, ('Road seam',q['id']))
    def group(kind):
        return [by_id[q['id']] for q in items if q['kind']==kind]
    building = group('building')
    area = sum(g.area for g in building)
    overlap = area-sh.union_all(building).area
    require(overlap<.2, 'Review overlapping building polygons')
    water = group('water')
    require(abs(sum(g.area for g in water)-sh.union_all(water).area)<1e-4, 'Duplicate water surface')
    reference = next(q for q in items if q['kind']=='reference')
    old = by_id[reference['id']]
    require(old.difference(by_id[reference['covered_by']]).area<1., 'Stale reference suppression')
    roads = group('road')+group('bridge')+group('tunnel')
    network = sh.union_all(roads)
    require(all(g.distance(network)<.01 for g in group('gate')), 'Check gate-to-road connection')
    return dict(counts=data['counts'], campus_area_m2=round(group('boundary')[0].area,2),
                building_holes=sum(len(g.interiors) for g in building),
                building_union_m2=round(area-overlap,2), slivers_m2=round(overlap,4),
                water_union_m2=round(sh.union_all(water).area,2),
                district_counts=district['counts'], extensions=len(district['extensions']))


def plot(data, grid, check, report, path):
    """Use free map geometry only. Orange segments are the 2022 check residuals at 1:1."""
    canvas = Image.new('RGB', (1730,2080), '#f8f8f3')
    draw = ImageDraw.Draw(canvas)
    def pos(p):
        return (round(910+p[0]*.92),round(1355-p[1]*.92))
    def font(size):
        try:
            return ImageFont.truetype('DejaVuSans.ttf',size)
        except OSError:
            return ImageFont.load_default(size=size)
    def note(x,y,txt,size=20,colour='#30454e'):
        draw.text((x,y),txt,font=font(size),fill=colour)
    def ring(xy):
        return [pos(t) for t in xy]
    groups = {}
    for q in data['items']:
        groups.setdefault(q['kind'],{})[q['id']] = q
    by_id = {q['id']:shape(q['geometry']) for q in data['items']}
    frame = next(iter(groups['boundary']))
    land = by_id[frame]
    # Relative relief, sampled at each 20 m node.
    tint = Image.new('RGB',canvas.size,'#f8f8f3')
    paint = ImageDraw.Draw(tint)
    for j,row in enumerate(grid['z']):
        for i,z in enumerate(row):
            x,y = grid['x0']+i*grid['step'], grid['y0']+j*grid['step']
            a = min(1., max(0., (z+4)/65.))
            fill = tuple(round(v+(w-v)*a) for v,w in zip((242,237,221),(135,173,133)))
            paint.rectangle([pos((x-10,y+10)),pos((x+10,y-10))],fill=fill)
    mask = Image.new('L',canvas.size,0)
    ImageDraw.Draw(mask).polygon(ring(land.exterior.coords),fill=255)
    canvas.paste(tint,(0,0),mask)
    for kind,fill in [('plaza','#e3d7b8'),('construction','#e1bb95'),
                      ('stadium','#dfcebd'),('track','#b98566'),('pitch','#87b68e'),
                      ('water','#6bb6ce'),('building','#365662')]:
        for key in groups[kind]:
            poly = by_id[key]
            draw.polygon(ring(poly.exterior.coords),fill=fill)
            for hole in poly.interiors:
                draw.polygon(ring(hole.coords),fill='#f4ecdc')
    for kind,colour in [('road','#99988e'),('bridge','#463d42'),('tunnel','#a68269')]:
        for key,q in groups[kind].items():
            small = q['tags'].get('highway') in ('path','footway','steps','pedestrian','cycleway')
            draw.line(ring(by_id[key].coords),fill=colour,width=1 if small else 4)
    draw.line(ring(land.exterior.coords),fill='#577461',width=2)
    for q in check['readings']:
        x,y = by_id[q['id']].centroid.coords[0]
        dx,dy = q['projected_minus_osm_m']
        colour = '#0c855c' if q['fit'] else '#cd5723'
        u,v = pos((x,y))
        draw.line([(u,v),pos((x+dx,y+dy))],fill=colour,width=4)
        draw.ellipse((u-5,v-5,u+5,v+5),fill=colour,outline='white')
    for key in groups['gate']:
        x,y = pos(by_id[key].coords[0])
        draw.rectangle((x-4,y-4,x+4,y+4),fill='#8c2c70')
    note(54,38,'NJU   /   XIANLIN',40)
    note(56,93,'01     CAMPUS CONTROL     /     UTM 50N',20)
    x=1290
    for y,title,value in [(155,'CAMPUS',f"{report['campus_area_m2']/1e6:.3f} km²"),
                          (300,'FOOTPRINTS',f"{report['counts']['building']} polygons"),
                          (445,'INTERIOR RINGS',str(report['building_holes']))]:
        note(x,y,title,18); note(x,y+29,value,34)
    note(x,610,'2022 CAMPUS GUIDE',22)
    for y,label,colour in [(667,'fit','#0c855c'),(777,'holdout','#cd5723')]:
        vals = check[label]
        note(x,y,f"{vals['count']} {label} points",22,colour)
        note(x,y+33,f"RMS    {vals['rms_m']:.2f} m",22)
    note(x,885,'Residuals at true scale',19)
    note(x,926,'Dots mark OSM centroids.',17)
    note(x,951,'These checks describe diagram',17)
    note(x,976,'agreement, not survey accuracy.',17)
    note(x,1045,'Gate nodes',19,'#8c2c70')
    note(x,1079,'Construction areas',19,'#a16c40')
    note(70,1588,'GRID N    ↑',19)
    draw.line([pos((-870,-330)),pos((-670,-330))],fill='#30454e',width=4)
    note(100,1667,'200 m',19)
    note(54,1941,'Map data © OpenStreetMap contributors   /   openstreetmap.org/copyright   /   ODbL 1.0',17)
    credit = grid['notice'].split('\n\n')
    for i,paragraph in enumerate((credit[2],credit[3])):
        note(54,1971+i*34,paragraph,14)
    with path.open('xb') as f:
        canvas.save(f,format='PNG')


def build(dest, original=None):
    dest.mkdir(parents=True,exist_ok=False)
    data = vectors.build(dest)
    grid = terrain.load()
    district = json.loads((HERE/'context/vectors.json').read_text(encoding='utf8'))
    horizon = terrain.load(HERE/'context/horizon.json')
    report = validate(data,grid,district,horizon)
    check = control.compare(data,original)
    for file in ('elevation.json','NOTICE.txt'):
        with (dest/file).open('xb') as f:
            f.write((HERE/file).read_bytes())
    vectors.write(dest/'report.json',report)
    vectors.write(dest/'checks.json',check)
    plot(data,grid,check,report,dest/'control.png')
    print(report, check['holdout'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dest',type=Path)
    cli.add_argument('--verify-map',type=Path)
    args = cli.parse_args()
    build(args.dest,args.verify_map)
