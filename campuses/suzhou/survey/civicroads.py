"""Check the generated road and architectural meshes in the west precinct.

Route alignments © OpenStreetMap contributors, ODbL 1.0. See NOTICE.txt.
In plan, use the triangle footprints of the mesh, not the exclusion zones
used to distribute foliage. Compare actual kerbs and road surface vertices.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import Scene, rotate
from terrain import Terrain
from transport import Network
from plants import Park
import office


def xy(m):
    x,y,z,a,s=m.transforms[0]
    v=np.array(m.xyz).reshape(-1,3).astype(float)
    X,Y=rotate(v[:,0]*s,v[:,1]*s,a)
    return np.column_stack((X+x,Y+y))


def shape(m):
    p=xy(m)[np.array(m.faces).reshape(-1,4)]
    tri=p[:,[[0,1,2],[0,2,3]]].reshape(-1,3,2)
    # Vertical copings have no area in plan.
    faces=sh.polygons(tri)
    faces=faces[sh.area(faces)>1e-9]
    return sh.union_all(sh.set_precision(faces,.0001))


def junction(parts,point,links):
    hits=[]
    for key in links:
        p=parts[key] if key in parts else parts['link_'+key]
        h=np.array(p.xyz).reshape(-1,3)[:,2].astype(float)+p.transforms[0][2]
        v=np.column_stack((xy(p),h))
        error=np.linalg.norm(v[:,:2]-point,axis=1)
        # A closed road prism has top and bottom vertices at the same XY.
        matched=v[error<=error.min()+.00001]
        hits.append(matched[np.argmax(matched[:,2])])
    error=max(np.linalg.norm(q[:2]-point) for q in hits)
    step=float(np.ptp(np.array(hits)[:,2]))
    return dict(links=links,gap_m=round(float(error),6),surface_difference_m=round(step,6))


def test():
    s=Scene()
    park=Park(s)
    office.build(s,park)
    t=Terrain()
    net=Network(s,t,park)
    net.roads()
    parts={p.key:p for p in s.parts}
    lines={k:line for k,line,*_ in net.routes}
    from transport import observed
    nodes=[junction(parts,lines['admin'].coords[0],['admin','west_avenue']),
           junction(parts,observed(1596831415)[24],['office_rise','west_loop'])]
    streets=['admin','west_avenue','west_loop']
    bodies=['administration','office_west','office_east','office_court',
            'office_roof','office_tower','office_wall','office_porch','office_access']
    roads={k:shape(parts['link_'+k]) for k in streets}
    items=[]
    for k in bodies:
        body=shape(parts[k])
        assert not body.is_empty and body.is_valid
        value,key=min((road.distance(body),name) for name,road in roads.items())
        items.append(dict(key=k,nearest_kerb=key,clear_m=round(value,3),
                          water_m=round(t.all_water.distance(body),3)))
    return dict(junctions=nodes,parts=items)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    data=test()
    with ap.parse_args().output.open('x') as fp:
        json.dump(data,fp,indent=2)
        fp.write('\n')
    for n in data['junctions']:
        print(n)
        assert n['gap_m']<.001 and n['surface_difference_m']<.01
    for p in data['parts']:
        print(p)
        assert p['clear_m']>.05 and p['water_m']>.05
