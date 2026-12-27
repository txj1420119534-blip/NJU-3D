"""Group the humanities and adjacent faculties by campus pad without changing map rings."""
import json
from pathlib import Path
import sys
import shapely as sh
from shapely.affinity import rotate, translate
from shapely.geometry import shape
from math import atan2,pi

GROUPS = (
    ('archive','南京大学档案馆','1-03','w99814421'),
    ('network','信息化建设管理服务中心','7-09','w99814411'),
    ('foreign','侨裕楼 · 外国语学院','7-01','w187956613'),
    ('society','社会学院','7-05','w187956617 w1389329106 w1389329107 w1389329108'),
    ('letters','文学院','7-06','r2531767'),
    ('journalism','新闻传播学院','7-07','r11985813'),
    ('philosophy','哲学系','7-08','r2531766'),
    ('government','政府管理学院','7-10','r2531768 r2531768.2'),
    ('astronomy','天文与空间科学学院','7-11','w448907847 w471432390'),
    ('history','历史学院','7-12','w358289931 w448907844'),
    ('management','信息管理学院','7-18','w369860111'),
    ('kuang','匡亚明学院','7-19','w369860110'))



def roof_planes(p):
    """Project the eaves and triangulate a shallow four-sided pitch, including courtyards."""
    eaves=sh.orient_polygons(p.buffer(.68,join_style='mitre',mitre_limit=2))
    ridge=sh.orient_polygons(eaves.buffer(-6.4,join_style='mitre',mitre_limit=2))
    if eaves.geom_type!='Polygon' or ridge.is_empty:
        raise ValueError('Review eave setback')
    points={}
    def vertex(xy,z):
        return points.setdefault((*xy,z),len(points))
    faces=[]
    for patch in (eaves.difference(ridge),ridge):
        for t in sh.constrained_delaunay_triangles(patch).geoms:
            face=[]
            for xy in list(sh.orient_polygons(t).exterior.coords)[:-1]:
                z=0. if eaves.boundary.distance(sh.Point(*xy))<1e-5 else 2.82
                face.append(vertex(xy,z))
            faces.append(face)
    for t in sh.constrained_delaunay_triangles(eaves).geoms:
        faces.append([vertex(xy,-.17) for xy in list(sh.orient_polygons(t).exterior.coords)[:-1]][::-1])
    for ring in (eaves.exterior,*eaves.interiors):
        for a,b in zip(ring.coords,list(ring.coords)[1:]):
            faces.append([vertex(a,-.17),vertex(b,-.17),vertex(b,0.),vertex(a,0.)])
    ridges=[]
    for poly in sh.get_parts(ridge):
        for ring in (poly.exterior,*poly.interiors):
            ridges.extend(zip(ring.coords,list(ring.coords)[1:]))
    return dict(vertices=list(points),faces=faces,ridges=ridges)


def prepare(source,out,index):
    data=json.loads(source.read_text())
    if data['crs']!='EPSG:32650' or data['origin_id']!='n1985941955':
        raise ValueError('Expected the Du Xia origin')
    records={r['id']:r for r in data['items']}
    report={k:data[k] for k in ('crs','origin','origin_id','attribution','license','source_sha256')}
    groups=[]
    bodies={}
    for key,name,view,ids in GROUPS:
        ids=ids.split()
        for code in ids:
            row=records[code]
            if code in bodies or row['kind']!='building':
                raise ValueError(code)
            poly=sh.orient_polygons(shape(row['geometry']))
            if not poly.is_valid or poly.geom_type!='Polygon':
                raise ValueError(code)
            if code==ids[0]:
                box=poly.minimum_rotated_rectangle
                anchor=list(box.centroid.coords[0])
                p,q=list(box.exterior.coords)[:2]
                yaw=(atan2(q[1]-p[1],q[0]-p[0])+pi/4)%(pi/2)-pi/4
                groups.append(dict(key=key,name=name,collection='xl_hum_'+key,ids=ids,level_ids=ids,
                                   anchor=anchor,yaw=yaw,vr='xl-'+view))
            pt=rotate(translate(poly,-anchor[0],-anchor[1]),-yaw,(0,0),use_radians=True)
            pts={}
            def indices(ring):
                return [pts.setdefault(x,len(pts)) for x in list(ring.coords)[:-1]]
            loops=[indices(r) for r in (pt.exterior,*pt.interiors)]
            tris=sh.constrained_delaunay_triangles(pt).geoms
            faces=[indices(sh.orient_polygons(t).exterior) for t in tris]
            if abs(sum(t.area for t in tris)-poly.area)>.0001:
                raise ValueError('Area '+code)
            bodies[code]=dict(key=key,tag=row['tags'],vertices=list(pts),faces=faces,loops=loops,
                              area=poly.area,bounds=pt.bounds)
            if key in ('letters','foreign','philosophy','history','society','government','management','kuang') and (code==ids[0] or code in ('r2531768.2','w1389329108')):
                bodies[code]['roof']=roof_planes(pt)
            adjacent=[shape(records[r]['geometry']) for r in ids if r!=code]
            shared=[]
            for loop in loops:
                coords=list(pts)
                for a,b in zip(loop,loop[1:]+loop[:1]):
                    x,y=coords[a],coords[b]
                    # Local edge endpoints mapped back to a segment in world space.
                    line=translate(rotate(sh.LineString([x,y]),yaw,(0,0),use_radians=True),*anchor)
                    if any(other.buffer(.01).covers(line) for other in adjacent):
                        shared.append(a)
            bodies[code]['shared']=shared
            center=pt.representative_point()
            bodies[code]['plant']=[*center.coords[0],center.distance(pt.boundary)]
    report.update(groups=groups,planes='metres, world XY, Z=0 local finished ground')
    for dest,doc in ((out,dict(report=report,bodies=bodies)),(index,report)):
        with dest.open('x') as stream:
            json.dump(doc,stream,ensure_ascii=False,indent=1)
            stream.write('\n')


if __name__=='__main__':
    prepare(*map(Path,sys.argv[1:]))
