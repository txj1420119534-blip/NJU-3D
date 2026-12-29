"""Check the actual vertices, built-in camera poses and foreground surfaces.

West building frames are aligned to the guide. Use centre None for the east
spine. Gate coordinates increase rightward and downward. Both principal-point
offsets in the renderer and Blender are normalised by the full image width.
"""
from math import cos, sin, radians, tan
from pathlib import Path
import argparse
import sys
import json

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model, GRID, AXIS, wing, rotate
from check import apply
from civic import xyz
from visibility import hits
from forumfit import project, render


def summarise(rows):
    err=np.array([r['error_px'] for r in rows])
    visible=np.array([r['error_px'] for r in rows if not r['sight']['blocked']])
    def rms(e):
        return round(float(np.sqrt(np.mean(e**2))),3) if len(e) else None
    return dict(count=len(rows),blocked=len(err)-len(visible),rms_px=rms(err),
                visible_rms_px=rms(visible),max_px=float(err.max()) if len(err) else None)


def assess(model,views,fit,controls,heldout,center,pad=.33,*,out=None,tool=None,
           spp=6,features=None,rolls=None):
    meta,read=read_model(model)
    lookup={p['key']:p for p in meta['parts']}
    vertices={}
    axis=GRID if center is not None else AXIS
    def world_point(x,y,z):
        if center is not None:return xyz(center,x,y,z)
        return *wing(x,y),z
    origin=np.array(world_point(0.,0.,0.))
    data={}
    for i,(name,key,(width,height),*_) in enumerate(views):
        camera=meta['cameras'][key]
        pos=np.round(fit[i*8:i*8+8],3).tolist()
        x,y,z,yaw,alt,f,cx,cy=pos
        eye=world_point(x,y,z)
        delta=np.subtract(camera['target'],camera['eye'])
        assert np.allclose(camera['eye'],eye,atol=.002,rtol=0.)
        assert np.allclose(delta/np.linalg.norm(delta[:2]),
                           [cos(axis+radians(yaw)),sin(axis+radians(yaw)),tan(radians(alt))],
                           atol=.00005)
        assert abs(camera['lens']*width/36-f)<.01
        offset=camera.get('offset',[0.,0.])
        roll=rolls[i] if rolls is not None else 0.
        assert abs(camera.get('roll',0.)-roll)<.00001
        assert np.allclose(np.multiply(offset,width)+[width/2,height/2],[cx,cy],atol=.01)
        rows=[]
        targets=[]
        for used,samples in [(True,controls[i]),(False,heldout[i])]:
            for label,part,q,observed,*_ in samples:
                if part not in vertices:
                    v,faces,ma,transforms=read(lookup[part])
                    if features and part in features:
                        v=features[part](v,faces,ma)
                    vertices[part]=np.vstack([apply(v,t) for t in transforms])
                V=vertices[part]
                world=world_point(*q)
                near=V[np.argmin(np.linalg.norm(V-world,axis=1))]
                u,v,w=near-origin
                local=[*rotate(u,v,-axis),w]
                px=project(pos,[local],roll=roll)[0]
                rows.append(dict(feature=label,fit=used,part=part,mark=observed,
                    mesh_local=np.round(local,3).tolist(),
                    snap_m=round(float(np.linalg.norm(near-world)),3),
                    px=px.round(2).tolist(),error_px=round(float(np.linalg.norm(px-observed)),3)))
                targets.append(near)
        for row,hit in zip(rows,hits(meta,read,camera['eye'],targets,pad=pad)):
            row['sight']=hit
        fit_stats=summarise([r for r in rows if r['fit']])
        extra=summarise([r for r in rows if not r['fit']])
        data[name]=dict(camera=key,width=width,height=height,pose=pos,
                        fit=fit_stats,other=extra,rows=rows)
        if roll:data[name]['roll_rad']=float(roll)
        print(name,'fit',fit_stats,'other',extra)
        print('occluded',[(r['feature'],r['sight']['part']) for r in rows if r['sight']['blocked']])
        if tool:
            render(tool,model,meta,out,name,dict(camera,offset=offset),width,height,spp)
    return data


def command(main):
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--tool',type=Path)
    ap.add_argument('--spp',type=int,default=6)
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    report=main(**vars(args))
    with (args.out/'report.json').open('x') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write('\n')
