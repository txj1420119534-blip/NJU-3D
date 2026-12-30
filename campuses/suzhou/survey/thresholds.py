"""Measure the four public entrances and their blocking surfaces in 3D."""
import argparse
from math import sin,cos
from pathlib import Path
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model
from check import apply,tri,shaft


def axis(pose):
    x,y,z,a,k=map(float,pose)
    assert k==1.
    return np.array([x,y,z]),np.array([[cos(a),-sin(a),0.],[sin(a),cos(a),0.],[0.,0.,1.]])


def probe(keys,read,entry,door,bodies):
    origin,rotation=axis(read(keys[entry])[3][0])
    # Carry the neighbouring walls, ground-floor slabs and piers back to
    # the doorway frame with +Y pointing inside the room.
    rows=[]
    for k in (entry,*bodies):
        v,f,_,poses=read(keys[k])
        assert len(poses)==1
        pts=(apply(v,poses[0])-origin)@rotation
        rows.append(pts[tri(f)])
    t=np.concatenate(rows)
    ground=shaft(t,(-2.,-1.,2.,2.))
    width=shaft(t[:,:,[1,2,0]],(-.5,0.,.42,2.5))
    depth=shaft(t[:,:,[0,2,1]],(-2.,0.,2.,2.5))
    widths=[];heights=[];contacts=[]
    for z in (.303,.723,1.119,1.376,1.687,2.139):
        for eps in (-.013,.013):
            sides=width(door+eps,z)
            assert len(sides) and min(sides)<0<max(sides)
            widths.append(min(sides[sides>0])-max(sides[sides<0]))
    for dx in np.linspace(-.821,.821,7):
        for h in (door-.061,door+.011,door+.093):
            levels=ground(dx,h)
            heights.append(min(levels[levels>1.])-max(levels[levels<1.]))
        for z in (.813,1.29,1.643):
            faces=depth(dx,z)
            y=faces[(faces>door-.92)&(faces<4.57)]
            if z<1.:contacts.append(min(y)-door)
            assert np.all(y>door+2.73),(entry,dx,z,y)
    def span(v):return np.round([min(v),max(v)],4).tolist()
    assert 1.91<min(widths)<2.38
    assert 2.41<min(heights)<2.76
    assert 2.96<min(contacts)<=max(contacts)<3.67
    return dict(width_m=span(widths),height_m=span(heights),
                counter_depth_m=span(contacts),samples=[len(widths),len(heights),len(contacts)])


def run(model):
    data,read=read_model(model)
    keys={p['key']:p for p in data['parts']}
    result={entry:probe(keys,read,entry,door,bodies) for entry,door,bodies in [
        ('east_service',-.191,['dorm_24_c']),
        ('yong_post',-.191,['dorm_24_a']),
        ('ren_goods_south',0.,['ren_street']),
        ('ren_goods_north',0.,['ren_street'])]}
    for key,row in result.items():print(key,row)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('report',type=Path)
    args=parser.parse_args()
    out=run(args.model)
    with args.report.open('x') as f:
        json.dump(out,f,indent=2)
        f.write('\n')
