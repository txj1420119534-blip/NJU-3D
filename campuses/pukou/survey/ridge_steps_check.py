"""Inspect the curved stair, two junctions and west path as exported triangles."""
import argparse
from hashlib import sha256
import json
from math import sin,cos
from pathlib import Path
import sys

import numpy as np
import shapely as sh

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile,solid
from yun_edge_check import load,up,range_on
from yun_lane_check import road
import ridge_steps as r
import yun_lane
import banks


def faces(root,scene):
    d=load(root,scene,east=-464.)
    t={}
    closed={}
    with np.load(root/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            if p["group"]!=r.KEY:continue
            k=p["key"]
            name=p["name"].removeprefix(r.KEY+"_")
            v=src[k+"v"].astype(float)
            f=src[k+"f"]
            if name in ("risers","flags","nosing","pathLamp"):
                closed[name]=solid(name,v,f)
            t[name]=v[f]
    if len(closed)!=4:raise ValueError(list(t))
    return (t,closed,up(d["land_terrain"]),
            np.concatenate([d["land_tracks"],d["land_walkways"]]))


def edges(row,w):
    x,y,h,a=row
    return np.array([x,y])+np.asarray(w)[:,None]*[-sin(a),cos(a)]


def chamfer(tri):
    # The narrow bevel at each nosing can escape even a 5 cm stride test.
    # Check both top-facing triangles along every individual tread.
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    nz=n[:,2]/np.linalg.norm(n,axis=1)
    heights=tri[:,:,2]
    bevel=(np.abs(np.ptp(heights,axis=1)-.012)<1.e-5)
    slopes=nz[bevel]
    if len(slopes)!=2*len(r.flight()) or np.min(slopes)<.72:
        raise ValueError(("Steep nosing",len(slopes),np.min(slopes,initial=1.)))
    return dict(faces=len(slopes),min_normal_z=round(float(min(slopes)),6))


def steps(t,g,guide):
    flight=r.flight()
    tops=np.concatenate([t[k] for k in ("risers","flags","nosing","grooves")])
    # Work from the bottom faces of the actual backing blocks. Clip each
    # terrain triangle against the assembled footprint rather than testing
    # only the four corners.
    face=t["risers"]
    n=np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0])
    bottom=face[n[:,2]<-1.e-6]
    lower=np.unique(bottom[:,:,2])
    if len(lower)!=len(flight):raise ValueError(len(lower))
    clips=0
    cover=[]
    for z in lower:
        patch=bottom[bottom[:,0,2]==z]
        poly=sh.union_all(sh.polygons(patch[:,:,:2]))
        low,high,count=range_on(g,poly)
        cover.append((low-z,z+1.16-high))
        clips+=count
    minimum=np.min(cover,axis=0)
    if min(minimum)<.027:raise ValueError(("stair backing",minimum))
    a=(*r.start(),r.TOP,flight[0][-1])
    points=[]
    expected=[]
    for b in flight:
        for u in np.linspace(.003,.997,61):
            p=(1.-u)*edges(a,np.linspace(-.693,.693,7))+u*edges(b,np.linspace(-.693,.693,7))
            points.extend(p)
            expected.extend([b[2]]*len(p))
        a=b
    xy=np.array(points)
    z=profile(tops,xy,False)
    test=profile(guide,xy,False)
    mismatch=abs(z-test)
    if (not np.isfinite(z+test).all() or max(mismatch)>.0121 or
            max(abs(test-expected))>.00011):
        raise ValueError(("tread height",np.max(mismatch),np.max(abs(test-expected))))
    jumps=np.diff(z.reshape(len(flight),-1)[:,210])
    return dict(count=len(flight),steps_m=[float(min(jumps)),float(max(jumps))],
                samples=len(points),clips=clips,min_burial_m=round(float(minimum[0]),5),
                min_head_to_soil_m=round(float(minimum[1]),5),
                max_guide_offset_mm=round(float(max(mismatch)*1000.),4))


def slopes(name,line,g,p,offsets,guide):
    d=np.linspace(.089,line.length-.089,int(line.length/.098)+1)
    def mid(u):
        return sh.get_coordinates(sh.line_interpolate_point(line,u))
    v=mid(d+.065)-mid(d-.065)
    v=v[:,::-1]*[-1.,1.]/np.linalg.norm(v,axis=1)[:,None]
    xy=np.concatenate([mid(d)+v*off for off in offsets])
    z=profile(p,xy,False)
    h=profile(g,xy,False)
    test=profile(guide,xy,False)
    if not np.isfinite(z+h).all():
        raise ValueError(("Missing surface",name,xy[~np.isfinite(z+h)][:5]))
    dz=z-h
    err=np.abs(z-test)
    z=z.reshape(len(offsets),-1)
    dist=np.linalg.norm(np.diff(xy.reshape(*z.shape,2),axis=1),axis=2)
    cross=abs(z[-1]-z[0])/(offsets[-1]-offsets[0])
    pitch=abs(np.diff(z,axis=1))/dist
    j,k=np.unravel_index(np.argmax(pitch),pitch.shape)
    out=dict(samples=len(h),min_relief_m=round(float(min(dz)),5),
             max_longitudinal=round(float(pitch.max()),6),
             max_transverse=round(float(max(cross)),6),
             max_guide_offset_mm=round(float(max(err)*1000.),4))
    if (min(dz)<.021 or pitch.max()>.138 or max(cross)>.055
            or not np.isfinite(test).all() or max(err)>.001):
        raise ValueError((name,out,xy[j*len(d)+k],mid(d)[np.argmax(cross)],
                          xy[np.argmax(err)]))
    return out


def shoulders(t,p,g):
    """Every boundary of the added soil must end within the hill or paving."""
    v,ids=np.unique(t["verge"].reshape(-1,3),axis=0,return_inverse=True)
    ends=ids.reshape(-1,3)[:,[0,1,1,2,2,0]].reshape(-1,2)
    segments,n=np.unique(np.sort(ends,axis=1),axis=0,return_counts=True)
    if np.any(n>2):raise ValueError("Overlapping verge edges")
    edges=v[segments[n==1]]
    if not len(edges):raise ValueError("Missing verge")
    xyz=np.concatenate([np.linspace(a,b,int(np.ceil(np.linalg.norm(a-b)/.04))+1)
                        for a,b in edges])
    q=np.concatenate([p,t["landing"],t["risers"],t["flags"],t["nosing"]])
    a=profile(g,xyz[:,:2],False)
    b=profile(q,xyz[:,:2],False)
    d=np.maximum(a,b)-xyz[:,2]
    if not np.all(np.isfinite(a)) or min(d)<-.001:
        raise ValueError(("Exposed verge",np.sum(d<-.001),min(d),xyz[np.argmin(d)]))
    return dict(edges=len(edges),probes=len(d),min_cover_m=round(float(min(d)),6))


def seam(t,p,g,guide):
    # Compare opposite sides of each flush join. Exclude the vertical
    # face of the lowest riser when checking the toe landing.
    x,y=banks.LINE[0]
    u,v=banks.LINE[1]
    a=np.arctan2(v-y,u-x)
    head=(*r.start(),r.TOP,r.flight()[0][-1])
    end=(x,y,r.BASE,a)
    def compare(q,half,one,two):
        pts=edges(q,np.linspace(-half,half,143))
        delta=np.array([cos(q[-1]),sin(q[-1])])*.001
        d=abs(profile(one,pts-delta,False)-profile(two,pts+delta,False))
        if not np.isfinite(d).all() or max(d)>.001:raise ValueError(("seam",q,max(d)))
        return round(float(max(d)*1000.),4)
    nose=r.flight()[-1]
    box=edges(nose,np.linspace(-.731,.731,93))
    check=box+.002*np.array([cos(nose[-1]),sin(nose[-1])])
    height=profile(t["landing"],check,False)
    if not np.isfinite(height).all() or max(abs(height-r.BASE))>.001:
        raise ValueError(("last",height))
    fan=sh.LineString([nose[:2],(-489.405,131.525),(x,y)])
    return dict(upper_mm=compare(head,.731,p,t["flags"]),
                street_mm=compare(end,banks.WIDTH*.5-.16,t["landing"],p),
                foot_mm=round(float(1000.*max(abs(height-r.BASE))),4),
                fan=slopes("fan",fan,g,t["landing"],[-.62,-.31,0.,.31,.62],guide))


def test(root):
    b=(root/"scene.json").read_bytes()
    scene=json.loads(b)
    t,closed,ground,p=faces(root,scene)
    guide=np.asarray(scene["metadata"]["wood_steps"]).reshape(-1,3,3)
    out=dict(source_sha256=sha256(b).hexdigest(),closed=closed)
    out["stairs"]=steps(t,ground,guide)
    out["chamfer"]=chamfer(t["nosing"])
    out["verge"]=shoulders(t,p,ground)
    out["joints"]=seam(t,p,ground,guide)
    out["entry"]=road("join",yun_lane.join(),6.1,ground,p)
    for name,row,w in (("west",[*r.TRAIL,r.start()],.647),
                       ("link",[*r.LINK[:-1],(-636.799,113.483)],.814)):
        out[name]=slopes(name,sh.LineString(row),ground,p,np.linspace(-w,w,5),guide)
    print(out,flush=True)
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    dump(a.output,test(a.root))
