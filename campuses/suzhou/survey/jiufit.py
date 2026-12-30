"""Check the built faces of #59 against the multi-date confluence index."""
from pathlib import Path
import sys
import json
import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,mapxy
from check import tri,apply,shaft
from jiu import reaches,series,PROFILE
from jiu_spectral import compare
from terrain import water_shapes
from canalfit import surface


def window(u,v,a,b):
    return sh.Polygon([mapxy(*p) for p in [(u,v),(u,b),(a,b),(a,v)]])


def transverse(water):
    result=[]
    for v in np.arange(614.,791.,2.):
        section=sh.LineString([mapxy(1180.,v),mapxy(1370.,v)])
        hits=section.intersection(water)
        parts=[g for g in sh.get_parts(hits) if g.length>.035]
        result.append([int(v),len(parts),round(hits.length,3)])
    return dict(lines=len(result),multiple=sum(s[1]>1 for s in result),
                dry=sum(not s[1] for s in result),median_east_west_m=
                round(float(np.median([q[2] for q in result])),3))


def heights(key,read,ref):
    v,f,_,t=read(key)
    raw=apply(v,t[0])[tri(f)]
    x=raw[:,1,:2]-raw[:,0,:2]
    y=raw[:,2,:2]-raw[:,0,:2]
    area=x[:,0]*y[:,1]-x[:,1]*y[:,0]
    assert np.min(area)>-.00015,area.min()
    top=shaft(raw[area>.0001],(-200.,-690.,800.,250.))
    dz=[]
    for i,reach in enumerate(reaches(ref)):
        _,P,V,_=series(reach,i)
        for k in range(0,len(P)-1,3):
            a,b=P[k:k+2]
            u,w=V[k:k+2]
            # Probe each of the four bands inside an actual triangle.
            for (p,h,_),(q,z,_) in zip(PROFILE,PROFILE[1:]):
                x,y=((a+u*p)+(b+w*p)+(b+w*q))/3.
                values=top(x,y)
                assert len(values)==1,(x,y,values)
                dz.append(abs(float(values[0])-(2*h+z)/3.))
    assert max(dz)<.001
    return dict(count=len(dz),max_mm=round(1000*max(dz),5))


def run(model):
    meta,read=read_model(model)
    index={p['key']:p for p in meta['parts']}
    record=meta['meta']['jiu']
    bounds=window(944,337,1451,809)
    old=water_shapes(legacy=True)['river']
    ref=water_shapes()['river']
    actual=surface(meta,read,'river',['water'],bounds)
    bank=surface(meta,read,'jiu_banks',['earth','moss','fern','hill'],bounds)
    grade=surface(meta,read,'ground',['moss'],bounds)
    new=compare(actual)
    before=compare(old)
    for row in ('early','late'):
        assert new[row]['iou']>.90 and new[row]['iou']>before[row]['iou']
    cross=transverse(actual)
    assert cross['dry']==cross['multiple']==0
    quality=heights(index['jiu_banks'],read,ref)
    # Measure the actual projected triangles. The fixed precision grid is
    # one tenth millimetre: pairs of boundaries need a small area tolerance.
    touch={label:round(g.area,5) for label,g in [
        ('turf_on_bank',grade.intersection(bank)),('bank_on_water',bank.intersection(actual)),
        ('water_on_turf',actual.intersection(grade)),('reference_error',actual.symmetric_difference(
            ref.intersection(bounds)))]}
    assert max(touch.values())<.35,touch
    paving={}
    for k in ('link_east_loop','link_lower'):
        g=surface(meta,read,k,['asphalt','step','walk','stone','line'],bounds)
        assert g.area>130,(k,g.area)
        paving[k]=dict(water_m=round(g.distance(actual),4),slope_m=round(g.distance(bank),4),
                       on_bank_m2=round(g.intersection(bank).area,5))
    wet={}
    for p in meta['parts']:
        if not p['key'].startswith(('leaf_','shrub_','person_','light','bench','bike')):continue
        xy=read(p)[-1][:,:2]
        overlap=sh.contains_xy(actual,*xy.T)
        if overlap.any():wet[p['key']]=xy[overlap].round(3).tolist()
    output=dict(earlier=before,current=new,old_sections=transverse(old),sections=cross,
                slope=quality,overlap_m2=touch,paving=paving,wet=wet,**record)
    print(json.dumps({k:v for k,v in output.items() if k!='paths'}),flush=True)
    assert not wet,wet
    assert min(p['slope_m'] for p in paving.values())>.4
    return output


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    args=ap.parse_args()
    result=run(args.model)
    with args.report.open('x') as fp:json.dump(result,fp,ensure_ascii=False,indent=2)
