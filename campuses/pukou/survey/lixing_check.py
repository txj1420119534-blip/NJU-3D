"""Inspect the terrace and its relation to the recovered camera.
Read the saved triangles, not the manual walking surface. Units are metres.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile,solid
import lixing as a
import lixing_fit as fit


def deck(landing,earth):
    log={}
    def strip(label,ux,vy,want):
        x,y,h=[t.ravel() for t in np.broadcast_arrays(ux,vy,want)]
        xy=np.array(a.world(x,y)).T
        top=profile(landing,xy,False)
        buried=profile(earth,xy,False)
        bad=(~np.isfinite(top))|(~np.isfinite(buried))|(np.abs(h-top)>.0002)|(buried>top-.012)
        if np.any(bad):
            i=np.flatnonzero(bad)[0]
            raise ValueError(("Stair or seam",label,int(bad.sum()),x[i],y[i],h[i],top[i],buried[i]))
        log[label]=dict(count=len(h),max_error_m=round(float(abs(h-top).max()),7),
                        min_above_terrain_m=round(float((top-buried).min()),5))
        return top
    def distances(n,delta):
        # Stay off the millimetre-wide contact. Include both sides.
        return (np.arange(n)[:,None]*delta+np.linspace(-.027,delta*.895,13)).ravel()[:,None]
    def run(name,n,l,r,start,delta,rise,base,finish=None):
        k=distances(n,delta)
        floor=base+rise*(1+np.floor(k/delta))
        if finish is not None:
            floor+=(a.UPPER-base-n*rise)*np.maximum(k-(n-1)*delta,.0)/(finish-start-(n-1)*delta)
        strip(name,np.linspace(l+.062,r-.062,139),start+k,floor)
    run("main",9,a.LEFT,a.RIGHT,a.FOOT,a.GO,a.RISE,a.BASE,a.FIRST)
    run("east",9,a.SIDE,a.END,a.TOE,a.RUN,a.UP,a.BASE,.0)
    u=a.BAY+a.PIER
    k=distances(3,a.TREAD)
    wish=a.UPPER+a.LIFT*(1+np.floor(k/a.TREAD))
    wish+=(a.UPPER-a.MAIN)*np.minimum(k,.0)/(a.FIRST-a.HEAD)
    strip("porch",np.linspace(u+.066,2*a.BAY-.066,107),a.FIRST+k,wish)
    k=distances(10,a.DY)
    for j,(x0,x1) in enumerate(((a.LOW_X,a.RAMP),(a.LIMIT,a.TERRACE))):
        strip("lawn"+str(j),np.linspace(x0+.021,x1-.021,149),a.Y0-k,
              a.BASE-a.DZ*(1.+np.floor(k/a.DY)))
    k=distances(10,a.DX)
    strip("corner",a.X0+k,np.linspace(a.LOW_Y+.021,a.Y0-9*a.DY-.021,103),
          a.BASE-a.DZ*(1.+np.floor(k/a.DX)))
    # The limiting stair changes at the diagonal. Cross the inside
    # corner with paired rays on both sides of this line.
    d=np.arange(.008,10.,.019)[:,None]
    e=np.linspace(-.175,.175,45)
    q=np.minimum(d+e,d-e)
    h=a.BASE-a.DZ*np.clip(1.+np.floor(q+1.e-9),0.,10.)
    keep=(np.abs(q-np.round(q))>.001)&(d+e>0.)
    strip("joint",(a.X0+(d+e)*a.DX)[keep],(a.Y0-(d-e)*a.DY)[keep],h[keep])
    k=distances(3,a.DX)
    strip("west",a.X0-a.DX-k,np.linspace(a.WEST_Y+.061,a.Y1-.061,171),
          a.BASE+a.LAST*(1.+np.floor(k/a.DX)))
    q=np.linspace(.016,9.983,101)[:,None]
    strip("incline",np.linspace(a.RAMP+.023,a.LIMIT-.023,69),a.Y0-q*a.DY,a.BASE-q*a.DZ)
    x,y=np.meshgrid(np.linspace(a.SEAM+.019,a.BRINK-.019,391),
                    np.linspace(a.E_HEAD+.014,a.FIRST-.011,73))
    h=np.array([a.platform(u,v) for u,v in zip(x.ravel(),y.ravel())])
    strip("across",x.ravel(),y.ravel(),h)
    return log


def inspect(model):
    scene_path=model/"scene.json"
    scene=json.loads(scene_path.read_text())
    keys={p["name"]:p["key"] for p in scene["parts"]}
    def vf(k):
        p=keys[k]
        return mesh[p+"v"].astype(float),mesh[p+"f"]
    def tri(k):
        v,f=vf(k)
        return v[f]
    with np.load(model/"meshes.npz",allow_pickle=False) as mesh:
        v,f=vf("lixing_landings")
        body=solid("landings",v-(a.X,a.Y,0.),f)
        earth=np.concatenate([tri("land_"+k) for k in ("terrain","walkways","tracks","marks")])
        x,y=earth[:,:,:2].transpose(2,0,1)
        earth=earth[(x.max(1)>-431)&(x.min(1)<-388)&(y.max(1)>43)&(y.min(1)<76)]
        report=deck(v[f],earth)
        # Check the actual endpoints against the points used in the
        # oblique reconstruction, including the mitres and last 3 steps.
        nodes=cKDTree(v)
        points=fit.steps(a.STAIRS)
        dx={}
        for group in ("main","small","west","south","upper"):
            fixed=points[group][1:] if group in ("main","small") else points[group]
            miss=nodes.query([a.world(*pt) for pt in fixed])[0]
            dx[group]=float(miss.max())
            if dx[group]>(.02 if group=="upper" else .00005):
                raise ValueError(("Nosing",group,miss))
        roof=vf("lixing_lights")[0]
        tops=np.unique(roof[roof[:,2]>a.SKY_Z+.85],axis=0)
        match=fit.rooflights(list(a.EYE)+list(a.BUILDING))[1]
        err=float(cKDTree(tops).query(match)[0].max())
        if len(tops)!=14 or err>.00004:raise ValueError(("Roof",len(tops),err))
        pane=tri("lixing_porch_00_glazing")
        if len(pane)!=24:raise ValueError("Six doors and six fanlights")
        # Top of the last stair and the public vestibule. Exclude
        # the lintel beyond the door itself.
        x,y=np.meshgrid(np.linspace(a.CENTRE-1.971,a.CENTRE+1.971,101),
                        np.linspace(.824,2.89,77))
        xy=np.array(a.world(x.ravel(),y.ravel())).T
        over=np.concatenate([tri("lixing_"+p) for p in ("hall","porch","porch_trim","front")])
        over=over[over[:,:,2].min(1)>=a.DOOR+1.98]
        clearance=profile(over,xy,True)-profile(v[f],xy,False)
        if not np.isfinite(clearance).all() or clearance.min()<2.6:raise ValueError("Clearance")
    return dict(scene_sha256=sha256(scene_path.read_bytes()).hexdigest(),landings=body,
                deck=report,tread_count=9+9+3+10+3,apices=len(tops),apex_error_m=err,
                points_error_m=dx,door_sample_count=len(xy),
                door_clearance_m=float(clearance.min()),glass_triangles=len(pane))


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("model",type=Path)
    args.add_argument("out",type=Path)
    data=args.parse_args()
    result=inspect(data.model)
    dump(data.out,result)
    print("Deck",sum(p["count"] for p in result["deck"].values()),"samples",
          round(result["door_clearance_m"],4),"m porch",result["apices"],"roof lights")
