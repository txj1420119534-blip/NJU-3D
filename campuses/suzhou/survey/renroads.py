"""Independent plan and grade checks on the current generated north precinct.

Alignment data © OpenStreetMap contributors, ODbL 1.0. See NOTICE.txt.
Study-court paving and the two continuous connecting galleries are intended
to meet or cross the public routes. Buildings, net enclosure and canopies
at the cycle stands must retain clear space alongside these routes.
"""
import argparse
from pathlib import Path
import sys
import json
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import Scene, rect
from ren_frame import site
from terrain import Terrain
from transport import Network
from plants import Park
import housing
import nanyong
import sport


def test():
    s=Scene()
    park=Park(s)
    housing.northern(s,park)
    sport.ren_court(s,park)
    nanyong.entry(s,park)
    t=Terrain()
    net=Network(s,t,park)
    # Keep the building footprints separate from the planting exclusion
    # strips that roads() adds to Scene.coverage.
    bodies=list(s.coverage)
    net.roads()
    roads={}
    surfaces={}
    for key,line,width,kind,_,_ in net.routes:
        allowance={'drive':1.57,'main':2.4}.get(kind,.31)
        if key in ('east_inner','east_wood'):allowance=.178
        roads[key]=(line,width/2+allowance)
        if key=='east_loop' and hasattr(net,'ren'):
            # Use both measured outer kerb lines through the variable-width
            # section. Preserve the full design envelope on both extensions.
            from shapely.ops import substring
            a,b,actual,_=net.ren
            points=s.meta['ren_lane']['nodes']
            u,v=(line.project(sh.Point(site(*p[:2]))) for p in (points[0],points[-1]))
            assert 0<u<v<line.length
            surfaces[key]=sh.union_all([actual,*[l.buffer(width/2+allowance)
                for l in (substring(line,0.,u),substring(line,v,line.length))]])
    branch=['west_loop','east_inner','east_loop']
    join=roads['west_loop'][0].coords[0]
    junction=[]
    for k in branch:
        m=next(p for p in s.parts if p.key=='link_'+k)
        v=np.array(m.xyz).reshape(-1,3).astype(float)
        junction.append(v[np.argmin(np.linalg.norm(v[:,:2]-join,axis=1))])
    gap=max(np.linalg.norm(pt[:2]-join) for pt in junction)
    assert gap<.001
    dz=float(np.ptp(np.array(junction)[:,2]))
    assert dz<.01
    out=dict(shared_node=branch,join_gap_m=round(float(gap),6),
             join_surface_delta_m=round(dz,6),bodies=[],routes=[])
    for key,p in bodies:
        if key in ('ren_yard','yuanhe_gallery'):continue
        # The first eight entries of yong_edges are direct footpath connections.
        if key=='yong_edges' and len(p)==4:
            A,B,C,D=np.array(p)
            if abs(np.linalg.norm(B-A)-11.94)>.001:continue
        poly=sh.Polygon(p)
        assert poly.is_valid
        d,name=min((surfaces[k].distance(poly) if k in surfaces else line.distance(poly)-margin,k)
                   for k,(line,margin) in roads.items())
        w=poly.distance(t.all_water)
        out['bodies'].append(dict(key=key,nearest=name,gap_m=round(d,3),water_m=round(w,3)))
    bounds=sh.Polygon([site(*p) for p in rect(-21.5,52.,299.,240.)])
    for key in ['west_loop','east_inner','east_loop','upper','upper2','upper3','east_wood']:
        line,radius=roads[key]
        part=line.intersection(bounds)
        assert part.length>0
        surface=part.buffer(radius)
        if key in surfaces:surface=surface.intersection(surfaces[key])
        c=part.intersection(t.hill).length
        z=[t.ground(*part.interpolate(x).coords[0])
           for x in np.linspace(0,part.length,1+int(part.length/.79))]
        out['routes'].append(dict(key=key,length_m=round(part.length,2),
           distance_to_water_m=round(surface.distance(t.all_water),3),
           overlap_water_m2=round(surface.intersection(t.all_water).area,3),
           hill_axis_m=round(c,3),lowest_m=round(min(z),3),highest_m=round(max(z),3)))
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    data=test()
    with args.output.open('x') as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print('Nearest per envelope')
    for b in data['bodies']:
        print(b['key'],b['nearest'],b['gap_m'],b['water_m'])
    for r in data['routes']:
        print(r['key'],r['distance_to_water_m'],r['overlap_water_m2'],
              r['hill_axis_m'],r['lowest_m'],r['highest_m'])
    assert len([b for b in data['bodies'] if b['key'].startswith('dorm_')])==9
    assert min(b['gap_m'] for b in data['bodies'])>1.
    assert all(r['overlap_water_m2']==0 for r in data['routes'])
