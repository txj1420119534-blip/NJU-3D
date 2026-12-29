"""Edge of campus, neighbouring streets and skyline. GIS Python only.

The distributed map subset and derivatives are separate databases under ODbL
1.0. © OpenStreetMap contributors https://www.openstreetmap.org/copyright
Boundaries of context must not create duplicate buildings on the main site.
"""
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import Counter
import json
import math
import sys
import argparse
import numpy as np
import shapely as sh
from pyproj import Transformer
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from survey import COPYRIGHT, BOUNDARY

URL='https://api.openstreetmap.org/api/0.6/map?bbox=118.762,32.046,118.787,32.069'
ALLOW={'building','building:levels','building:part','height','min_height','highway',
       'building:min_level','width','layer','tunnel','lanes','construction'}
STREETS=dict(motorway=12,trunk=11,primary=10,secondary=9,tertiary=8,primary_link=6.2,
    secondary_link=5.1,tertiary_link=4.8,residential=6.6,unclassified=6.1,service=3.97,
    living_street=4.7,footway=2.21,pedestrian=4.22,cycleway=2.21,track=2.4,path=1.7,steps=2.24)
ZIFENG=21635107


def extract(src,dest):
    doc=ET.parse(src)
    v={n.get('id'):(float(n.get('lon')),float(n.get('lat'))) for n in doc.iter('node')}
    def points(o):
        return [v[q.get('ref')] for q in o.findall('nd')]
    inside=sh.Polygon(points(doc.find(f"way[@id='{BOUNDARY}']")))
    indices={e.get('ref'):e.get('role') for e in doc.find(f"relation[@id='{ZIFENG}']").findall('member')}
    items=[]
    for item in doc.iter('way'):
        row={a.get('k'):a.get('v') for a in item.iter('tag') if a.get('k') in ALLOW}
        key=item.get('id')
        if indices.get(key)=='outline':continue
        if 'building' in row or 'building:part' in row:
            if row.get('building') in ('construction','no') or 'construction' in row:continue
            pts=points(item)
            if len(pts)<4 or pts[0]!=pts[-1]:continue
            p=sh.Polygon(pts)
            if not p.is_valid or inside.covers(p.representative_point()):continue
            if indices.get(key)=='part':row['assembly']=ZIFENG
        elif row.get('highway') in STREETS:
            if row.get('tunnel') in ('yes','building_passage') or row.get('layer','').startswith('-'):continue
            p=sh.LineString(points(item)).difference(inside)
            if p.is_empty or p.length<.000004:continue
        else:continue
        items.append(dict(type='Feature',id=int(key),properties=row,geometry=sh.geometry.mapping(p)))
    with dest.open('x') as f:
        f.write('{"type":"FeatureCollection","attribution":"'+COPYRIGHT+'","source":"'+URL+'",\n"features":[\n')
        f.write(',\n'.join(json.dumps(q,ensure_ascii=False,separators=(',',':')) for q in sorted(items,key=lambda e:e['id'])))
        f.write('\n]}\n')
    print('Roads and buildings',len(items))


def decimal(t,key):
    if key not in t:return None
    try:return float(t[key].split(';')[0].strip(' m'))
    except ValueError:return None


def heights(tags,p,idx):
    """Sources: metres, floor count times nominal height or a use-based prior."""
    floors=decimal(tags,'building:levels')
    ground=decimal(tags,'min_height') or (decimal(tags,'building:min_level') or 0)*3.3
    top=decimal(tags,'height')
    if top:return 'm',ground,top
    use=tags.get('building')
    pitch=3.21 if use in ('apartments','dormitory','residential') else 3.733
    if floors:return 'floors',ground,max(ground+pitch,floors*pitch+.736)
    if use=='house' or p.area<116:n=2
    elif use in ('apartments','dormitory','residential','university','school'):n=5+idx%3
    elif use in ('commercial','office','hotel'):n=8+idx%8
    else:n=(2+idx%3 if p.area<255 else 4+idx%4)
    return 'type',ground,n*pitch+.743


def boundaries(surface):
    vertices=np.array(surface['vertices'])
    counts=Counter(tuple(sorted([i,j])) for f in surface['faces'] for i,j in zip(f,f[1:]+f[:1]))
    rim=vertices[[e for e,n in counts.items() if n==1]]
    lines=sh.get_parts(sh.line_merge(sh.multilinestrings(rim)))
    outer=max(lines,key=lambda p:p.length)
    if not sh.is_closed(outer):raise ValueError('Open campus edge')
    pts=np.array(outer.coords[:-1])
    return pts,sh.Polygon(pts[:,:2])


def skirt(pts):
    """Match border exactly. Decay across a 110 m transition to a broad falloff."""
    tree=cKDTree(pts[:,:2])
    def height(p):
        dist,idx=tree.query(p,6)
        w=1/(.00001+dist**2)
        m=(np.sum(pts[idx,2]*w,axis=1)/np.sum(w,axis=1))
        a=np.exp(-dist[:,0]/98.)
        baseline=np.clip(-5.8+.0074*np.asarray(p)[:,1],-15.,-3.)
        return (1-a)*baseline+a*m
    return height


def elevations(q):
    return [[round(x,3),round(y,3)] for x,y in q.exterior.coords[:-1]]


def split(geom):
    for p in sh.get_parts(geom):
        if p.geom_type=='GeometryCollection':yield from split(p)
        if p.geom_type=='Polygon' and p.area>.018:yield p


def mesh(geometry,height):
    """Use the same intersection coordinates at material breaks and plot edges."""
    chains=[]
    for p in split(geometry):
        tri=sh.get_parts(sh.constrained_delaunay_triangles(sh.segmentize(p,41.)))
        if len(tri):
            a=sh.get_coordinates(tri).reshape(-1,4,2)[:,:3,:]
            chains.append(a)
    xy=np.vstack(chains)
    a,b,c=xy.transpose(1,0,2)
    normal=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
    xy[normal<0]=xy[normal<0,::-1,:]
    xy=xy[abs(normal)>1.e-5]
    v,inv=np.unique(xy.reshape(-1,2).round(5),axis=0,return_inverse=True)
    return {'vertices':np.c_[v,height(v)].round(5).tolist(),'faces':inv.reshape(-1,3).tolist()}


def prepare(base,geo,dest):
    raw=json.loads(base.read_text())
    pts,campus=boundaries(raw['surface'])
    height=skirt(pts)
    trans=Transformer.from_crs(4326,32650,always_xy=True).transform
    origin=np.array(raw['report']['origin'])
    bounds=sh.box(-1410,-1730,1180,1080)
    parts=[];buildings=[];roads=[]
    for item in json.loads(geo.read_text())['features']:
        t=item['properties']
        key=item['id']
        p=sh.transform(sh.geometry.shape(item['geometry']),trans,interleaved=False)
        p=sh.transform(p,lambda q:q-origin)
        if not p.intersects(bounds):continue
        if 'highway' in t and p.geom_type!='Polygon':
            width=decimal(t,'width')
            if not width:
                n=decimal(t,'lanes')
                width=(n*3.23+.28 if n else STREETS[t['highway']])
            g=p.simplify(.192).buffer(min(23,max(1.4,width))*.5,quad_segs=3)
            roads.append(g)
            continue
        if campus.distance(p)<.85 or p.area<5.:continue
        if 'building:part' in t:parts.append((key,p,t))
        else:buildings.append((key,p,t))
    piece=sh.union_all([p for i,p,t in parts])
    out=[]
    for key,p,t in parts+buildings:
        if 'building:part' not in t and piece.intersection(p).area>.374*p.area:continue
        tag,z0,z1=heights(t,p,key)
        if z1<=z0:raise ValueError(key)
        p=sh.orient_polygons(p.simplify(.137))
        out.append(dict(id=key,source=tag,z=[round(z0,3),round(z1,3)],group=t.get('assembly'),
                        area=round(p.area,1),ring=elevations(p)))
    datum=height(np.array([np.mean(b['ring'],axis=0) for b in out]))
    tower=next(b for b in out if b['group']==ZIFENG and b['z'][0]==0)
    base_t=round(float(datum[out.index(tower)]),4)
    for b,z in zip(out,datum):
        b['ground']=base_t if b['group']==ZIFENG else round(float(z),4)
    if sum(b['group']==ZIFENG for b in out)!=15:raise ValueError('Incomplete tower')
    streets=sh.union_all(roads,grid_size=.038).simplify(.073)
    site=bounds.difference(campus)
    paved=site.intersection(streets)
    land=site.difference(streets)
    meshes=[mesh(q,height) for q in (paved,land)]
    report=dict(attribution=COPYRIGHT,ways=len(out),methods=dict(Counter(b['source'] for b in out)),
                near_site=round(min(campus.distance(sh.Polygon(b['ring'])) for b in out),3),
                street_polygons=len(roads),pavement_area=round(paved.area,1),
                exterior_area=round(site.area,1),seams=len(pts),
                ground_faces=[len(m['faces']) for m in meshes])
    with dest.open('x') as f:
        json.dump(dict(report=report,towers=out,apron=meshes),f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        f.write('\n')
    print(report)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('metric',type=Path)
    ap.add_argument('result',type=Path)
    ap.add_argument('--geo',type=Path,default=HERE/'neighbours.geojson')
    ap.add_argument('--xml',type=Path)
    a=ap.parse_args()
    if a.xml:extract(a.xml,a.geo)
    prepare(a.metric,a.geo,a.result)
