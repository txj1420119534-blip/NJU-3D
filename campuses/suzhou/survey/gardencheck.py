"""Independently read water surfaces, terrain cuts and sloping bridge decks."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model,mapxy
from check import tri,apply
from gardens import cut
from garden_frame import DECK,LEVEL,BED,W_ARCH,E_ARCH
from tech_frame import CENTER
from civic import xyz


def run(model):
    data,read=read_model(model)
    parts={p['key']:p for p in data['parts']}
    materials=[m[0] for m in data['materials']]
    def surface(key,*names):
        v,f,m,t=read(parts[key])
        assert len(t)==1
        if names:f=f[np.isin(m,[materials.index(s) for s in names])]
        return apply(v,t[0])[tri(f)]
    def extent(q):
        return [float(q[:,:,2].min()),float(q[:,:,2].max())]
    ground=surface('ground')[:,:,:2]
    with (HERE/'places.csv').open(encoding='utf8') as f:
        reader=csv.reader(f)
        next(reader)
        pins={int(q[0]):mapxy(float(q[3]),float(q[4])) for q in reader}
    assert list(pins)==list(range(1,60))
    result={}
    for side,idx,route in (('east',54,E_ARCH),('west',55,W_ARCH)):
        key=side+'_garden'
        pond=cut(side)
        a=surface(key,'water')
        b=surface(key,'earth')
        water=sh.union_all(sh.polygons(a[:,:,:2]))
        bed=sh.union_all(sh.polygons(b[:,:,:2]))
        x,y,X,Y=pond.bounds
        near=((ground.max(1)>[x,y])&(ground.min(1)<[X,Y])).all(1)
        dry=sh.intersection(sh.polygons(ground[near]),water.buffer(-.01))
        deck=surface(key+'_bridge','stone','step')
        n=np.cross(deck[:,1]-deck[:,0],deck[:,2]-deck[:,0])
        top=n[:,2]>1e-7
        slope=np.linalg.norm(n[top,:2],axis=1)/n[top,2]
        strips=sh.polygons(deck[top,:,:2])
        skin=sh.union_all(strips)
        line=sh.LineString([xyz(CENTER,*p,0.)[:2] for p in route])
        path=line.buffer(1.25,cap_style='flat',join_style='mitre')
        result[side]=dict(number=idx,map_to_water_m=sh.distance(sh.Point(pins[idx]),water),
            water_m2=water.area,outline_error_m2=water.symmetric_difference(pond).area,
            bed_error_m2=water.symmetric_difference(bed).area,terrain_inside_m2=sh.area(dry).sum(),
            water_z=extent(a),bed_z=extent(b),deck_z=extent(deck[top]),
            deck_m2=skin.area,double_m2=float(sh.area(strips).sum()-skin.area),
            uncovered_m2=path.difference(skin).area,length_m=line.length,
            span_m=line.intersection(water).length,max_gradient=float(slope.max()))
    return result


def validate(report):
    assert set(report)=={'east','west'}
    for side,r in report.items():
        assert r['map_to_water_m']<8
        assert r['water_m2']>400 and r['outline_error_m2']<.02
        assert r['bed_error_m2']<.01 and r['terrain_inside_m2']<.001
        for field,level in [('bed_z',BED),('water_z',LEVEL)]:
            assert np.allclose(r[field],level,atol=1.e-5)
        assert abs(r['deck_z'][0]-DECK-.004)<1.e-5
        assert r['deck_z'][1]<.333 and r['span_m']>3.
        assert abs(r['deck_m2']/r['length_m']-2.55)<.001
        assert r['uncovered_m2']<.01 and r['double_m2']<.001
        assert r['max_gradient']<1/12


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('report',type=Path)
    parser.add_argument('--strict',action='store_true')
    args=parser.parse_args()
    report=run(args.model)
    with args.report.open('x') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write('\n')
    if args.strict:validate(report)
