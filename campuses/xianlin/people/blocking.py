"""Assemble independent walking cycles on surveyed, clear paving corridors.

Only place adult figures after verifying clearance. Each spatial track has
two planted feet and independent rotations at both knees, elbows, and ankles.
All times are part of a fictional blocking plan, with no identified people.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
import actions
import clothed
from gait import unit,walk,xyz,extend

FPS=24


def lane(x,y,z,width):
    # The path is surveyed in arc length. Densify before sampling heights,
    # not after, so a path over a stair isn't silently treated as a ramp.
    f=unit(np.diff(np.column_stack((x,y)),axis=0))
    f=unit(np.vstack((f[0],f[:-1]+f[1:],f[-1])))
    s=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    profile=np.column_stack((x,y,z))
    def at(dist):
        point=np.stack([np.interp(dist,s,q) for q in profile.T],axis=-1)
        tangent=unit(xyz(np.interp(dist,s,f[:,0]),np.interp(dist,s,f[:,1]),0.))
        up=np.zeros_like(point)
        up[:,2]=1.
        left=np.cross(up,tangent)
        return point+left*width,tangent,left,up
    return at,s[-1]


def basis(a,b,forward,left,foot=False):
    if foot:
        x=unit(b-a)
        z=unit(np.cross(x,left))
        y=unit(np.cross(z,x))
    else:
        z=unit(b-a)
        x=unit(np.cross(left,z))
        y=unit(np.cross(z,x))
    return np.stack([x,y,z],axis=-1)


def animate(index,row,path,frames):
    size=row.get('stature',1.)
    offset=row.get('offset',0.)
    x,y,z=np.asarray(path).T
    sample,distance=lane(x,y,z,offset)
    meters=distance-1.427
    t=np.clip((frames-row['start'])/(row['end']-row['start']),0.,1.)
    # Constant walking speed across the central part of a route. Slow
    # before subjects leave frame and while entering from the wings.
    a=.12
    edge=np.minimum(t,1.-t)
    q=np.where(edge<a,edge*edge/(2*a),edge-.5*a)/(1.-a)
    d=(.72+meters*np.where(t<.5,q,1.-q))/size

    def metric(dist):
        c,fx,fy,fz=sample(dist*size)
        return c/size,fx,fy,fz

    sel=row.get('style',index%6)
    parts,feet=walk(d,metric,phase=row.get('phase',.17+index*.171),
                   stride=row.get('stride',1.258))
    pos,front,left,up=sample(d*size)
    states=[]
    for name,(a,b) in parts.items():
        high=name in ('head','body')
        foot=name.endswith('Shoe')
        r=basis(a,b if high or foot else 2*a-b,front,left,foot=foot)
        scale=size
        if not high and not foot:
            # All joint lengths in gait are solved at the same frame.
            length={'Thigh':.452,'Calf':.451,'Sleeve':.306,'Wrist':.279}[name[1:]]
            if np.max(np.abs(np.linalg.norm(a-b,axis=1)-length))>.0003:
                raise ValueError('Limb length changed: '+name)
        if name=='head':
            from scipy.spatial.transform import Rotation
            yaw=.118*np.cos((frames-1)*.041+sel)+.064*np.sin(.093*frames+sel)
            if row.get('look'):
                yaw+=row['look']*(.702+.296*np.cos((frames-1)*.024))
            r=r@Rotation.from_euler('z',yaw[:,None]).as_matrix()
        m=np.concatenate([r*scale,extend(a*size)],axis=-1)
        states.append(m)
    contacts=[]
    hold=[]
    for side,(active,p,roll) in feet.items():
        planted=np.flatnonzero(active[:-1]&active[1:])
        slip=np.linalg.norm(np.diff(p,axis=0)[planted],axis=1)*size
        hold.extend(slip)
        contacts.append(len(planted))
    speed=np.linalg.norm(np.diff(pos,axis=0),axis=1)*FPS/np.diff(frames)
    peak=float(speed.max())
    if peak>1.91 or peak<.54:
        raise ValueError(f'Walking speed {peak:.2f} m/s on lane {index}')
    report=dict(peak_mps=round(peak,4),metres=round(meters,3),stance_intervals=contacts,
                max_slip_mm=float(max(hold)*1000),hip_height_m=round(.892*size,4))
    if report['max_slip_mm']>.1:
        raise ValueError('Sliding foot')
    return list(parts),np.stack(states,axis=1),pos,report


def collision(rows,points,frames,traffic):
    result={}
    for i,pt in enumerate(points):
        for j in range(i):
            d=np.linalg.norm(pt-points[j],axis=-1)
            if d.min()<.64:
                raise ValueError(f'Pedestrians {i} and {j} intersect on frame {frames[d.argmin()]}')
            if 'closest_people_m' not in result or result['closest_people_m']>d.min():
                result.update(closest_people_m=float(d.min()),people=[i,j],frame=int(frames[d.argmin()]))
    if traffic:
        names,mats=actions.matrices(traffic,frames)
        for name,length,width in (('AxisCar_E',5.309,2.267),('AxisCar_W',4.816,2.222)):
            car=mats[:,names.index(name)]
            for i,pt in enumerate(points):
                v=np.einsum('nij,ni->nj',car[:,:,:3],pt-car[:,:,3])
                # Distance to the horizontal extent of the moving shell,
                # not just the vehicle centreline.
                d=np.linalg.norm(np.maximum(np.abs(v[:,:2])-[length/2,width/2],0.),axis=1)
                if d.min()<1.12:
                    raise ValueError(f'Person {i} too close to {name} at {frames[d.argmin()]}')
                if 'car_gap_m' not in result or result['car_gap_m']>d.min():
                    result.update(car_gap_m=float(d.min()),pedestrian=i,car=name,
                                  car_frame=int(frames[d.argmin()]))
    return result


def build(path,dest,traffic):
    rows=json.loads(path.read_text())
    dest.mkdir(parents=True,exist_ok=False)
    actors=[]
    templates=[]
    pos=[]
    poses=[]
    done=set()
    audit={'walks':[]}
    first=min(r['start'] for r in rows)
    last=max(r['end'] for r in rows)
    frames=np.arange(first,last+1)
    for i,row in enumerate(rows):
        style=row.get('style',i%6)
        parts,state,centres,notes=animate(i,row,row['path'],frames)
        pos.append(centres)
        if style not in done:
            clothed.save(dest/'models',style,parts)
            done.add(style)
        actors.extend([f'Pedestrian_{i:02d}_{j}' for j in parts])
        templates.extend([f'Walker{style}_{j}' for j in parts])
        poses.append(state)
        audit['walks'].append(notes)
    audit.update(collision(rows,pos,frames,traffic))
    vals=np.concatenate(poses,axis=1)
    # At heel strike, interpolating two frames can exceed the 12 mm tolerance.
    actions.save(dest/'people.npz',actors,templates,frames,vals)
    order,m=actions.matrices(dest/'people.npz',frames)
    if order!=actors:
        raise ValueError('Actor order changed')
    missed=np.linalg.norm(m[:,:,:,3]-vals[:,:,:,3],axis=2)
    audit.update(parts=len(actors),frames=[int(first),int(last)],
                 peak_position_error_mm=float(missed.max()*1000.))
    if audit['peak_position_error_mm']>.033:
        raise ValueError('Increase keyframe density')
    (dest/'blocking.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(audit)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('lanes',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--traffic',type=Path)
    opt=p.parse_args()
    build(opt.lanes,opt.dest,opt.traffic)
