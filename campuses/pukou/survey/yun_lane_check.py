"""Cross-sections and tyre contacts on the exported triangle surfaces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from yun_check import meshes
from yun_edge_check import load,extent
import yun_lane as a
import yun


def road(name,line,w,g,p):
    d=np.linspace(.153,line.length-.153,1+int(np.ceil(line.length/.179)))
    def section(t):return sh.get_coordinates(sh.line_interpolate_point(line,t))
    mid=section(d)
    v=section(np.minimum(d+.759,line.length))-section(np.maximum(d-.759,.0))
    v=v[:,::-1]*[-1.,1.]/np.linalg.norm(v,axis=1)[:,None]
    xy=np.vstack([mid+v*(w*q) for q in (-.443,-.212,0.,.212,.443)])
    z=profile(p,xy,False)
    h=profile(g,xy,False)
    if not np.isfinite(z+h).all():
        raise ValueError(("Missing surface",name,xy[~np.isfinite(z+h)][:5]))
    above=z-h
    z=z.reshape(5,-1)
    run=np.linalg.norm(np.diff(xy.reshape(5,-1,2),axis=1),axis=2)
    slope=np.abs(np.diff(z,axis=1))/run
    cross=np.abs(z[-1]-z[0])/(.886*w)
    if above.min()<.062 or above.max()>.098 or slope.max()>.065 or cross.max()>.04:
        j,k=np.unravel_index(np.argmax(slope),slope.shape)
        raise ValueError((name,above.min(),above.max(),slope.max(),cross.max(),
                          xy[j*len(d)+k],mid[cross.argmax()]))
    return dict(m=round(float(line.length),3),samples=len(xy),
                lift_mm=np.round([above.min()*1000.,above.max()*1000.],3).tolist(),
                longitudinal_max=round(float(slope.max()),6),
                cross_max=round(float(cross.max()),6))


def contact(root,scene,tracks,key,body,count,margin):
    top=extent(tracks)
    touch=[]
    solids=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for name,t in meshes(src,scene,key):
            v=t.reshape(-1,3)
            if name=="wheel":
                z=v[:,2].min()
                # Both ends of the tread's contact line and the centre.
                points=np.unique(v[abs(v[:,2]-z)<1.e-6,:2],axis=0)
                if len(points)!=2:raise ValueError(("Tyre tread",name,len(points)))
                touch.append(np.c_[np.vstack([points.mean(axis=0),points]),[z]*3])
            elif name.startswith(body):
                solids.append(sh.MultiPoint(v[:,:2]).convex_hull)
    if len(solids)!=count or len(touch)!=4*count:raise ValueError((key,len(solids),len(touch)))
    points=np.vstack(touch)
    diff=abs(profile(tracks,points[:,:2],False)-points[:,2])
    centre=float(diff[::3].max())
    dist=min(top.boundary.distance(s) if top.contains(s) else -1. for s in solids)
    if not np.isfinite(diff).all() or centre>.0002 or diff.max()>.0035 or dist<margin:
        raise ValueError(("Contacts",key,centre,diff.max(),dist))
    return dict(bodies=len(solids),wheels=len(touch),contact_mm=round(1000.*centre,4),
                across_tread_mm=round(1000.*float(diff.max()),4),
                edge_m=round(dist,4)),solids


def portals():
    for n in yun.NUMBERS:
        x,y,_,_=a.portal(n)
        yield str(n),sh.LineString([(x,a.yn(x)),(x,y)]),3.788


def check(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    parts=load(root,scene,east=-442.)
    g=parts["land_terrain"]
    tracks=parts["land_tracks"]
    p=np.concatenate([tracks,parts["land_walkways"]])
    lines=[("curve",a.district(),a.WIDTH),("court",a.court(),a.WIDTH_IN),
           ("north",a.north(),4.71),("row",a.corridor(),3.762),
           ("spur",a.spur(),3.231),("garden",a.garden(),3.284),
           ("join",a.join(),6.1),*portals()]
    rows={n:road(n,r,w,g,p) for n,r,w in lines}
    vans,_=contact(root,scene,tracks,"yunShuttle","coach_",2,.04)
    return dict(source_sha256=sha256(b).hexdigest(),roads=rows,coaches=vans)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    val=check(args.root)
    dump(args.out,val)
    print(val)
