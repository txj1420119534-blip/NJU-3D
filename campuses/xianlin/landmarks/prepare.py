"""Select exact projected OSM rings and triangulate floor plates for Xianlin 01."""
import argparse
import json
from math import atan2, pi
from pathlib import Path

import shapely as sh
from shapely.geometry import shape, box, mapping
from shapely.affinity import rotate, translate


# One parent collection shares a ground plane. The first id fixes the anchor.
BUILDINGS = {
    'pan': ('潘忠来楼', 'r2531870'),
    'changzhou': ('常州楼', 'r13112951'),
    'zhu': ('朱共山楼', 'r2524611'),
    'kunshan': ('昆山楼', 'r2524612'),
    'gym': ('方肇周体育馆', '99814425 187971155 187971157 448965349'),
    'teach1': ('公共教学楼一区', 'r2531860 672579643 672579644 189263726'),
    'teach2': ('公共教学楼二区', 'r2531861 1518270556'),
    'res01': ('学生宿舍1幢', '187958206 1584012235 1584012236 1584012237 1584012238'),
    'res02': ('学生宿舍2幢', '194504441 194504449 194504462 194504466'),
    'res03': ('学生宿舍3幢', '187958205 187958207 187958210 187958214'),
    'res04': ('学生宿舍4幢', '194504443 194504448 194504456 194504464'),
    'res05': ('学生宿舍5幢', '187958204 187958209 187958211 187958215'),
    'res06': ('学生宿舍6幢', '99814409'),
    'res07': ('学生宿舍7幢', '99814436'),
    'res08': ('学生宿舍8幢', '99814424'),
    'res09': ('学生宿舍9幢', '99814408'),
    'res10': ('学生宿舍10幢', '99814402'),
    'res11': ('学生宿舍11幢', '99814420'),
    'dining': ('学生第四、五、六餐厅', '99814434'),
    'south': ('逸夫楼、左涤江楼与国际学院组团', '187964910 187964911 187964913 187964919 187964920 187964921'),
    'admin': ('扬州楼与行政附楼', '187478946 188107449 188107450'),
    'office': ('行政南楼', '187478948'),
    'pool': ('游泳馆', '187956616'),
    'sports2': ('第二体育场附属体育馆', '350505116'),
    'res12': ('学生公寓12幢', 'r2534286'),
    'res13': ('学生公寓13幢', 'r19169870'),
    'res14': ('学生公寓14幢', 'r19169869'),
    'res15': ('学生公寓15幢', '188132828'),
    'res16': ('学生公寓16幢', '350505120'),
    'res17': ('学生公寓17幢', '350505123'),
    'res18': ('学生公寓18幢', '350505118'),
    'res19': ('学生公寓19幢', '350505122'),
    'res20': ('学生公寓20幢', '350505121'),
    'res21': ('学生公寓21幢', '350505119'),
    'res22': ('学生公寓22幢', 'r5229064'),
    'res23': ('学生公寓23幢', 'r5229063'),
    'res24': ('学生公寓24幢', 'r5229065'),
    'res25': ('学生公寓25幢', '448907846'),
    'res26_27': ('学生公寓26、27幢', 'r14736891'),
    'dining89': ('学生第八、九及民族餐厅', '99814405'),
    'dining10': ('学生第十餐厅与教工餐厅', '188130723'),
    'dining11': ('学生第十一、十二餐厅与学生生活服务中心', '350505117'),
    'conference': ('星云楼与南大国际会议中心', '350502475 388029846'),
}
STANDS = {
    'weihua': ('炜华田径场西看台', 'w118862373', 'w99661837'),
    'track2': ('第二运动场设施', 'w350505109', 'w609155597'),
}


def oriented(poly):
    box = poly.minimum_rotated_rectangle
    p, q = list(box.exterior.coords)[:2]
    angle = atan2(q[1]-p[1], q[0]-p[0])
    angle = (angle+pi/4) % (pi/2)-pi/4
    return list(box.centroid.coords[0]), angle


def plate(row):
    poly = sh.orient_polygons(shape(row['geometry']))
    if not poly.is_valid or poly.geom_type != 'Polygon':
        raise ValueError(row['id'])
    rings = [list(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
    triangles = sh.constrained_delaunay_triangles(poly).geoms
    error = abs(sum(t.area for t in triangles)-poly.area)
    if error > 1e-5:
        raise ValueError((row['id'], error))
    pos = {}
    def vertex(p):
        return pos.setdefault(p, len(pos))
    loops = [[vertex(p) for p in ring] for ring in rings]
    faces = [[vertex(p) for p in list(sh.orient_polygons(t).exterior.coords)[:-1]] for t in triangles]
    center, yaw = oriented(poly)
    return dict(id=row['id'], tags=row['tags'], vertices=list(pos), loops=loops,
                faces=faces, area_m2=poly.area, anchor=center, yaw=yaw)


def prepare(data):
    if data['crs'] != 'EPSG:32650' or data['origin_id'] != 'n1985941955':
        raise ValueError('Expected the Du Xia reference')
    records = {row['id']: row for row in data['items']}
    groups = []
    selected = {}
    for key, (name, raw) in BUILDINGS.items():
        ids = [i if i[0] == 'r' else 'w'+i for i in raw.split()]
        for code in ids:
            if code in selected or records[code]['kind'] != 'building':
                raise ValueError(code)
            selected[code] = plate(records[code])
        first = selected[ids[0]]
        # Split raised wings without changing the mapped ground footprint.
        if key in ('changzhou', 'kunshan'):
            obj = records[ids[0]]
            poly = shape(obj['geometry'])
            def clip(x0, y0, x1, y1):
                local = rotate(box(x0, y0, x1, y1), first['yaw'], (0, 0), use_radians=True)
                section = poly.intersection(translate(local, *first['anchor']))
                return plate({**obj, 'geometry': mapping(section)})
            if key == 'kunshan':
                # East of the two connected western faces, both near X=-17.6.
                first['step'] = clip(-17.56, -27, 75, 49)
            else:
                first['wings'] = [clip(-28.84, 17.38, 48, 47),
                                  clip(-21.05, -48, 29.38, -17.34)]
        groups.append(dict(key=key, collection='xl_hero_'+key, name=name, ids=ids,
                           level_ids=ids, anchor=first['anchor'], yaw=first['yaw']))
    for key, (name, field, site) in STANDS.items():
        center, yaw = oriented(shape(records[field]['geometry']))
        groups.append(dict(key=key, collection='xl_hero_'+key, name=name, ids=[],
                           level_ids=[site, field], anchor=center, yaw=yaw))
    entries = {}
    for row in records.values():
        if row['kind'] != 'entry' or row['geometry']['type'] != 'Point':
            continue
        point = shape(row['geometry'])
        for code in selected:
            if point.distance(shape(records[code]['geometry']).boundary) < .3:
                entries.setdefault(code, []).append(dict(id=row['id'], xy=list(point.coords[0]),
                                                        name=row['tags'].get('name')))
    index = {k: data[k] for k in ('crs', 'origin', 'origin_id', 'attribution', 'license', 'source_sha256')}
    index.update(groups=groups, planes='metres, world XY, Z=0 local finished ground')
    return dict(index=index, buildings=selected, entries=entries)


def write(path, obj):
    with path.open('x') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('vectors', type=Path)
    parser.add_argument('result', type=Path)
    parser.add_argument('index', type=Path)
    a = parser.parse_args()
    result = prepare(json.loads(a.vectors.read_text()))
    write(a.result, result)
    write(a.index, result['index'])
    print('Ground planes', len(result['index']['groups']), 'footprints', len(result['buildings']))
