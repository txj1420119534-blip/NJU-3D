"""Read back both road edges, track, courts and actual Zhi facade projections."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np
import shapely as sh
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model
from check import tri,apply
from tech_frame import CENTER
from civic import xyz


def run(model):
    data,read=read_model(model)
    parts={p['key']:p for p in data['parts']}
    mats=[m[0] for m in data['materials']]
    def faces(key,*materials):
        v,f,m,t=read(parts[key])
        assert len(t)==1
        if materials:f=f[np.isin(m,[mats.index(s) for s in materials])]
        return apply(v,t[0])[tri(f)]
    def area(a):
        v=a[:,1,:2]-a[:,0,:2]
        w=a[:,2,:2]-a[:,0,:2]
        keep=np.abs(v[:,0]*w[:,1]-v[:,1]*w[:,0])>1.e-8
        return sh.union_all(sh.polygons(a[keep,:,:2]),grid_size=.0005)
    def hull(key,material):
        a=faces(key,material)[:,:,:2]
        return sh.convex_hull(sh.multipoints(a.reshape(-1,2)))
    drive=area(faces('link_east_loop','asphalt'))
    kerbs=area(faces('link_east_loop','step','asphalt'))
    walk=area(faces('link_lower','walk','stone','step'))
    track=hull('east_field','lane_blue')
    court=hull('east_basketball','blue')
    street=sh.Polygon([xyz(CENTER,x,y,0.)[:2] for x,y in
                       [(-124.,115.),(-13.,115.),(-13.,222.),(-124.,222.)]])
    kerbs=kerbs.intersection(street)
    drive=drive.intersection(street)
    def info(p):
        return dict(asphalt_m=drive.distance(p),shoulder_m=kerbs.distance(p),
                    lane_m=walk.distance(p),road_overlap_m2=p.intersection(kerbs).area,
                    lane_overlap_m2=p.intersection(walk).area)
    result={'track':info(track),'court':info(court)}
    for c in 'abc':
        tower=faces('dorm_22_'+c)
        # The entry step meets the pavement intentionally.
        result[c]=info(area(tower[tower[:,:,2].min(axis=1)>3.41]))
    for key in ('zhi_cap','zhi_west_cap','zhi_pillars','zhi_eaves'):
        result[key]=info(area(faces(key)))
    result['walk']=info(walk)
    for k in ('lane_m','lane_overlap_m2'):del result['walk'][k]
    return result


def validate(d):
    for name,q in d.items():
        assert q['asphalt_m']>.45 and q['shoulder_m']>.075,(name,q)
        if name!='walk':assert q['lane_m']>.093,(name,q)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('model',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--strict',action='store_true')
    args=p.parse_args()
    d=run(args.model)
    with args.output.open('x') as f:
        json.dump(d,f,indent=2)
        f.write('\n')
    if args.strict:validate(d)
