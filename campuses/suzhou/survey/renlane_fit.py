"""Probe the finished lane, connecting pavements, lights and trunks.

F observations have no cadastral status. OSM-derived alignments used for
comparison © OpenStreetMap contributors, ODbL 1.0. See NOTICE.txt.
"""
import argparse
from math import cos,sin
from pathlib import Path
import json
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model
from check import apply,tri
from ren import THETA
from ren_frame import site
from ren_lane import WIDTH,STRIP
from seventeen import footprint

# Centre between pale edges, projected into the horizontal plane z=.044.
# Local y=70..140 m, step 5 m. Missing and occluded pairs left blank.
OBS={
    'A':[None,59.82,55.743,51.994,48.663,45.532,42.47,39.72,37.17,None,32.214,29.144,25.22,20.115,None],
    'B':[62.946,58.72,54.783,51.094,47.843,44.752,41.77,39.08,36.49,None,31.654,28.704,24.94,20.235,14.111],
    'E':[None,None,54.943,51.134,47.703,44.492,41.37,38.54,35.87,None,30.854,27.904,24.18,19.475,None],
    'C':[None,60.14,56.083,52.334,49.023,None,42.91,40.22,37.65,None,32.834,29.724,26.04,21.095,14.611],
    'D':[None,None,53.503,49.714,None,43.632,40.69,37.96,35.47,33.076,30.554,27.464,23.64,18.775,None]}
# Simplified line in the former mesh, at most .29 m simplification.
PREVIOUS=[(85.47,20.),(82.40,28.09),(79.43,39.22),(77.86,62.03),
          (75.93,70.06),(72.31,79.59),(64.81,89.39),(53.42,99.44),
          (45.63,108.88),(41.46,117.73),(31.80,135.58),(22.68,144.19),(13.40,150.)]


def coords(points):
    a=cos(THETA)
    b=sin(THETA)
    return (points-[*site(0.,0.),0.])@np.array([[a,-b,0.],[b,a,0.],[0.,0.,1.]])


def stats(x):
    x=np.asarray(x)
    return dict(n=len(x),rms_m=round(float(np.mean(x*x)**.5),4),
                max_m=round(float(max(abs(x))),4),median_m=round(float(np.median(x)),4))


def run(model):
    data,read=read_model(model)
    records=data['meta']['ren_lane']
    keys={p['key']:p for p in data['parts']}
    mats=[m[0] for m in data['materials']]
    def triangles(key,*kinds):
        v,f,m,pose=read(keys[key])
        assert len(pose)==1
        q=coords(apply(v,pose[0]))
        if kinds:f=f[np.isin(m,[mats.index(k) for k in kinds])]
        return q[tri(f)]
    def cap(k,*names):
        points=triangles(k,*names)
        sel=(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])[:,2]>1.e-8)
        return sh.union_all(sh.polygons(points[sel,:,:2]))
    drive=cap('link_east_loop','asphalt')
    road=drive.union(cap('link_east_loop','cloud','step'))
    paved=cap('ren_paths','step')
    zone=sh.box(-7.,17.,95.,152.)
    asphalt=road.intersection(zone)
    assert abs(paved.area-records['area_m2'])<.018
    gaps=[float(body.distance(road)) for body in footprint()]
    assert min(gaps)>1.99,gaps
    # Derive the cross sections from actual asphalt and kerb polygons.
    # The station normals are used only to direct the probes.
    nodes=np.array(records['nodes'])
    line=sh.LineString(nodes[:,:2])
    widths=[];combined=[]
    for a,b,c in zip(nodes[9:53],nodes[10:54],nodes[11:55]):
        mid=b[:2]
        assert abs(b[2]-WIDTH)<.001
        t=(c-a)[:2]
        n=t[::-1]*[-1.,1.]/np.linalg.norm(t)
        ray=sh.LineString([mid-5.19*n,mid+5.19*n])
        widths.append(ray.intersection(drive).length)
        combined.append(ray.intersection(road).length)
    assert np.max(np.abs(np.subtract(widths,WIDTH)))<.003
    assert np.max(np.abs(np.subtract(combined,WIDTH+2*STRIP)))<.003
    # Adjacent crossings include the sections through the garden. Sample
    # all four boundaries in both directions in the actual walk engine.
    contact=road.intersection(paved)
    assert sum(p.area>.10 for p in sh.get_parts(contact))==4,contact.area
    rows={};all_old=[];all_new=[]
    for frame,values in OBS.items():
        old=[];current=[]
        for j,x in enumerate(values):
            if x is None:continue
            pt=sh.Point(x,70.+5*j)
            old.append(pt.distance(sh.LineString(PREVIOUS)))
            current.append(pt.distance(line))
        rows[frame]={'previous':stats(old),'new':stats(current)}
        all_old.extend(old);all_new.extend(current)
    assert stats(all_new)['rms_m']<1.
    results={}
    for kind in ('leaf_','light'):
        roots=[]
        for key,part in keys.items():
            if not (key.startswith(kind) if kind=='leaf_' else key==kind):continue
            loc=coords(read(part)[3][:,:3])
            roots.extend(loc[sh.contains_xy(zone,*loc[:,:2].T)])
        if not roots:continue
        measures=sh.distance(sh.points(np.array(roots)[:,:2]),paved.union(asphalt))
        results[kind]=dict(nearby=len(roots),on_pavement=int(sum(measures<.001)),
                           min_m=round(float(min(measures)),4))
        if min(measures)<.13:
            print(kind,'conflicts',np.array(roots)[measures<.13].round(3))
        assert min(measures)>.13,results[kind]
    out=dict(summary=records,previous=stats(all_old),new=stats(all_new),frames=rows,
             probes=len(widths),width_m=np.round([min(widths),max(widths)],5).tolist(),
             overall_m=np.round([min(combined),max(combined)],5).tolist(),
             setbacks_m=np.round(gaps,4).tolist(),plants=results,joins_m2=round(contact.area,3))
    print('lane',out['previous'],out['new'],out['width_m'],results)
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    args=ap.parse_args()
    result=run(args.model)
    with args.report.open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
