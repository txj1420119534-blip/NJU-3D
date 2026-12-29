"""A31/A32 section fitting, column read-back and car-park clearance tests.

X is the short axis and d=-y the long one. Checks apply to model geometry.
The two sections do not describe the full footprint, bay plan or entrances.
"""
from pathlib import Path
import sys
import argparse
import json

import numpy as np
import shapely as sh

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
sys.path.insert(0,str(BASE.parent/'campus'))
from sections import NS_ORIGIN,NS_MPP,EW_MPP
from geometry import read_model,AXIS
from check import apply,shaft,tri
import garage_frame as g
import report as hall

LANDMARKS=[(164,-52.96),(190,-49.25),(476,-13.25),(724,18.2),(884,42.),(1029,59.7)]
ACROSS=[261.5,328,400,464,555,607.5,657,704,745,813,882,952]
ALONG=[37.5,94,149.5,202,256,324,364,403,471,525,577,632,684,738]


def rms(x):return round(float(np.mean(x*x)**.5),5)


def fit():
    u,x=np.array(LANDMARKS).T
    p=np.polyfit(u,x,1)
    omit=[]
    for i,v in enumerate(u):
        q=np.polyfit(np.delete(u,i),np.delete(x,i),1)
        omit.append(np.polyval(q,v))
    across=np.polyval(p,ACROSS)
    along=(np.array(ALONG)-NS_ORIGIN[0])*NS_MPP
    levels=np.array([(265-313)*EW_MPP,(199-237)*NS_MPP])
    assert abs(levels.mean()-g.LEVEL)<.00001
    return dict(ew_x_per_u=p.tolist(),ew_rms_m=rms(np.polyval(p,u)-x),
                ew_leave_one_rms_m=rms(omit-x),bounds_x_m=np.polyval(p,[236,1021]).round(4).tolist(),
                sections_Z_m=levels.round(5).tolist(),mean_Z_m=round(float(levels.mean()),6),
                columns_ew_x_m=across.round(4).tolist(),columns_ns_d_m=along.round(4).tolist())


def run(model):
    data,get=read_model(model)
    result=fit()
    parts={p['key']:p for p in data['parts']}
    c,s=np.cos(AXIS),np.sin(AXIS)
    to_d=np.array([[c,s,0.],[s,-c,0.],[0.,0.,1.]])
    def placements(key):
        v,_,_,poses=get(parts[key])
        for pose in poses:
            yield apply(v,pose)@to_d
    columns=list(placements('garage_column'))
    pts=np.array([(a.max(0)+a.min(0))*.5 for a in columns])
    # A few supports shift around the accessible link. Use the nearest
    # physical support to test whether each drawn station is preserved.
    for k,label in enumerate(('columns_ew_x_m','columns_ns_d_m')):
        residual=np.min(np.abs(pts[:,k,None]-result[label]),axis=0)
        result[label+'_grid_max']=round(float(residual.max()),5)
    static=['garage_shell','garage_beams','garage_ramps','garage_guards','garage_light',
            'garage_mark','garage_stripe','garage_mep','garage_stop','report_service','report_entry',
            'hall_floor','well_soffit']
    surfaces=[]
    for key in static:
        v,f,_,poses=get(parts[key])
        assert len(poses)==1 and abs(poses[0,3]-AXIS)<.00001
        surfaces.append(v[tri(f)].astype(float))
    vertical=shaft(np.concatenate(surfaces),(g.WEST,-g.SOUTH-2,g.EAST,-g.NORTH))
    tops=[]
    errors=[]
    def below(x,d,h):
        col=vertical(x,-d)
        contact=col[abs(col-h)<.016]
        if not len(contact):
            errors.append(('unsupported',x,d,h))
            return
        upper=col[col>contact[-1]+.021]
        if not len(upper):
            errors.append(('open ceiling',x,d,h))
            return
        net=upper[0]-contact[-1]
        if net<2.1:errors.append(('insufficient height',x,d,net))
        tops.append((net,x,d))
    for h in (-.714,0,.714):
        for t in np.linspace(0.,1.,127):
            below(g.START+(g.END-g.START)*t,g.WALK+h,g.LEVEL+(-4.91-g.LEVEL)*t)
        for t in np.linspace(0.,1.,171):
            below(g.ROAD+h,g.TOP+(g.BOTTOM-g.TOP)*t,g.LEVEL+(hall.FLOOR-g.LEVEL)*t)
        for x in np.linspace(g.END,6.,53):
            below(x,g.WALK+h,-4.91)
        for d in np.linspace(g.BOTTOM,g.SOUTH+.448,14):
            below(g.ROAD+h,d,hall.FLOOR)
    def bound(a):
        return sh.box(*a[:,:2].min(axis=0),*a[:,:2].max(axis=0))
    pillars=sh.union_all([bound(v) for v in columns])
    blocks=sh.union_all([bound(a) for a in placements('garage_stop_block')])
    paths=sh.union_all([sh.box(g.ROAD-g.HATCH,g.TOP,g.ROAD+g.HATCH,g.SOUTH),
                        sh.box(g.START,g.WALK-g.OPEN,6.,g.WALK+g.OPEN),sh.box(*g.WELL),
                        sh.box(-36.28,86.436,-15.7,87.205)])
    ground=shaft(surfaces[0],(g.WEST,-g.SOUTH,g.EAST,-g.NORTH))
    car_boxes=[]
    brakes=[]
    tyre_delta=[]
    for name in data['meta']['garage']['models']:
        for v in placements(name):
            # Select the four real patches of contact, two vertices per tyre.
            feet=v[v[:,2]<g.LEVEL+.0005]
            assert len(feet)==8,(name,len(feet))
            for x,d,h in feet:
                col=ground(x,-d)
                tyre_delta.append(float(np.min(abs(col-h))) if len(col) else 999.)
            brakes.append(bound(v[v[:,2]<g.LEVEL+.14]).distance(blocks))
            car_boxes.append(bound(v))
    total=len(car_boxes)
    assert total==data['meta']['garage']['vehicles']>0
    distances=sh.distance(np.asarray(car_boxes)[:,None],np.asarray(car_boxes)[None,:])
    np.fill_diagonal(distances,np.inf)
    result['as_built']=dict(column_count=len(columns),vehicle_count=total,
        wheel_contacts=len(tyre_delta)//2,max_contact_height_error_m=round(max(tyre_delta),7),
        vehicle_to_vehicle_m=round(float(distances.min()),4),
        vehicle_to_column_m=round(min(b.distance(pillars) for b in car_boxes),4),
        tyre_to_stop_m=round(min(brakes),4),vehicle_to_walk_m=round(min(b.distance(paths) for b in car_boxes),4),
        ramp_samples=len(tops),minimum_ramp_clearance_zxd_m=np.round(min(tops),4).tolist(),
        errors=len(errors),examples=np.round([e[1:] for e in errors[:4]],4).tolist())
    return result


def validate(result):
    a=result['as_built']
    assert a['errors']==0 and a['ramp_samples']==1095 and a['minimum_ramp_clearance_zxd_m'][0]>=2.1
    assert a['max_contact_height_error_m']<.001
    for item in ['vehicle_to_vehicle_m','vehicle_to_column_m','tyre_to_stop_m','vehicle_to_walk_m']:
        assert a[item]>.05,(item,a[item])
    assert max(v for k,v in result.items() if k.endswith('_grid_max'))<.01


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path,nargs='?')
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model) if args.model else fit()
    if args.output:
        with args.output.open('x') as f:
            json.dump(result,f,indent=2,allow_nan=False)
            f.write('\n')
    print(result)
    if args.strict:validate(result)
