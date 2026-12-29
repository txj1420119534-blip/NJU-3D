"""Schematic ground plan and annotated camera positions for the booklet.

Roads merge the terrain material groups and the street meshes of the
validated film export. Retain holes, north/east axes, and building IDs.
This schematic is not intended for navigation or engineering use.
"""
from collections import defaultdict
from pathlib import Path
import argparse,csv,sys,json
import numpy as np
from shapely import Polygon,polygons,union_all,make_valid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from travelling6 import digest


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def areas(g):
    if g.geom_type=='Polygon':
        if g.area>1:yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms:yield from areas(part)


def raw_shapes(g):
    def compact(points):
        return np.round(np.asarray(points)[:-1,:2],2).tolist()
    shapes=[]
    for p in areas(g):
        shapes.append([compact(p.exterior.coords),*[compact(h.coords) for h in p.interiors
                         if Polygon(h).area>1.5]])
    return shapes


def streets(s,g):
    surface=g['surface']
    vertices=np.asarray(surface['vertices'])[:,:2]
    triangles=vertices[np.asarray(surface['faces'])]
    slot=np.asarray(surface['index'])
    groups=defaultdict(list)
    for i,tag in enumerate(surface['materials']):
        if tag in ('asphalt','walk','parking','lawn','pond'):
            groups['walk' if tag=='parking' else tag].append(triangles[slot==i])
    names={'surface_asphalt':'asphalt','surface_service':'walk','surface_apron':'walk',
           'surface_strip':'lawn','surface_crossing':'walk'}
    for i,part in enumerate(s.parts):
        tag=part['name'].removeprefix('gulou_way_')
        if tag not in names:continue
        p,t,_=s.geo[i]
        for instance in s.users[i]:
            m=s.instances[instance]
            xy=p@m[:2,:3].T+m[:2,3]
            groups[names[tag]].append(xy[t])
    result={}
    for tag,arrays in groups.items():
        t=np.concatenate(arrays)
        a,b,c=t.transpose(1,0,2)
        u,v=b-a,c-a
        keep=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])>.001
        footprint=union_all(polygons(t[keep]),grid_size=.01)
        clean=make_valid(footprint.simplify(.205))
        result[tag]=raw_shapes(clean)
    return result


def assemble(work,take,output):
    if output.exists():raise FileExistsError(output)
    e=read(take/'edit.json')
    ts=read(take/'sweep.json')
    table=take/'camera.txt'
    if ts['failures'] or digest(work/'survey.geo')!=ts['geometry_sha256'] or digest(table)!=e['hash']:
        raise ValueError('Source revisions')
    with Path(__file__).with_name('catalogue.csv').open(encoding='utf8') as stream:
        entries={int(r['osm_way']):r for r in csv.DictReader(stream)}
    frames=np.loadtxt(table)
    if frames.shape!=(e['frames'],16):raise ValueError('Exposure table')
    g=read(work/'metric.json')
    assets=[]
    for item in g['buildings']:
        id=item['id']
        ring=Polygon(item['ring'])
        pt=ring.representative_point()
        label=item['label'] or str(id)
        # The eleven linked landmark buildings have separate study records.
        # Only the other 120 footprint IDs belong to the facade catalogue.
        tier='linked' if item['asset'] else entries[id]['tier']
        assets.append(dict(id=id,name=label,hero=item['asset'],tier=tier,
            xy=[round(pt.x,2),round(pt.y,2)],ring=np.round(np.asarray(item['ring']),2).tolist()))
    if (len({a['id'] for a in assets})!=131 or len(entries)!=120 or
            {a['id'] for a in assets if not a['hero']}!=set(entries)):
        raise ValueError('Catalogue')
    data=dict(attribution=g['report']['attribution'],edition=e['hash'],scene=ts['geometry_sha256'],
        origin=g['report']['origin'],epsg=g['report']['epsg'],area=g['report']['area_m2'],
        outline=np.asarray(g['border']).round(2).tolist(),areas=streets(Stage(work),g),
        sports=[row[3] for row in g['sports']],buildings=assets,shots=e['shots'],
        cameras=frames[:,:6].round(4).tolist())
    with output.open('x',encoding='utf8') as fd:
        json.dump(data,fd,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    print('Plan',len(assets),'buildings',len(frames),'frames',
          {k:len(v) for k,v in data['areas'].items()},output.stat().st_size,digest(output))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('work','take','output'):p.add_argument(k,type=Path)
    opt=p.parse_args()
    assemble(opt.work,opt.take,opt.output)
