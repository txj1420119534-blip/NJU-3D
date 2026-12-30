"""Check all three surfaces at the south side of Yuying Road on the saved mesh."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import gallery_site as g
from monument_check import profile
from gallery_fit import fit


def inspect(model):
    scene=json.loads((model/"scene.json").read_bytes())
    geom=scene["metadata"]["notice_gallery"]
    names=[m["name"] for m in scene["materials"]]
    points=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for p in scene["parts"]:
            k,name=p["key"],p["name"]
            if name.startswith("noticeGallery_cycle"):
                x,y,z,t,h=p["instances"][0]
                v=src[k+"v"].astype(float)*h
                for sign in (-1.,1.):
                    use=v[sign*v[:,1]>.298]
                    a,b,c=use[use[:,2].argmin()]
                    points.append([x+a*np.cos(t)-b*np.sin(t),y+a*np.sin(t)+b*np.cos(t),z+c])
                continue
            if name not in ("noticeGallery_structure","land_tracks","land_terrain","land_walkways"):continue
            tri=src[k+"v"].astype(float)[src[k+"f"]]
            a,b=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
            keep=(a[:,0]<-167.)&(b[:,0]>-216.)&(a[:,1]<-150.)&(b[:,1]>-191.)
            if name=="noticeGallery_structure":wall=tri
            elif name=="land_terrain":terrain=tri[keep]
            elif name=="land_tracks":street=tri[keep&(src[k+"m"]==names.index("asphalt"))]
            else:stand=tri[keep&(src[k+"m"]==names.index("concrete"))]
    flights=[]
    for a,b,n,t,left,right in geom["flights"]:
        u,v=np.meshgrid(np.linspace(a+.052,b-.052,117),
                        g.EDGE+(.5-np.arange(n+1))*t)
        xy=np.array(g.xy(u,v)).reshape(2,-1).T
        terrain_z=profile(terrain,xy,False)
        road_z=profile(street,xy,False)
        seen=np.maximum(profile(wall,xy,False),road_z)
        actual=seen.reshape(u.shape)
        rise=-np.diff(actual,axis=0)
        target=np.array([g.level(x,y,z+.073,geom) for (x,y),z in zip(xy,terrain_z)])
        err=abs(seen-target)
        if not np.isfinite(seen).all() or np.max(err)>.0051 or rise.min()<.092 or rise.max()>.207:
            raise ValueError(("flight",a,err.max(),rise.min(),rise.max()))
        flights.append(dict(run=t,samples=len(xy),max_abs_mm=round(float(1000*err.max()),3),
                            min_rise=float(rise.min()),max_rise=float(rise.max())))
    u,v=np.meshgrid(np.linspace(g.EAST+.046,g.WEST-.042,471),np.linspace(g.EDGE+.035,-1.452,19))
    xy=np.array(g.xy(u,v)).reshape(2,-1).T
    deck=profile(wall,xy,False)
    underground=profile(terrain,xy,False)
    gap=deck-underground
    if (not np.isfinite(gap).all() or gap.min()<.108 or
            abs(deck-g.deck(u.ravel())).max()>.00015):
        raise ValueError(("pavement",gap.min(),abs(deck-g.deck(u.ravel())).max()))
    bike=np.array(points)
    error=bike[:,2]-profile(stand,bike[:,:2],False)
    if len(bike)!=12 or not np.isfinite(error).all() or abs(error).max()>.009:
        raise ValueError(("tyres",error))
    return dict(sha256=sha256((model/"meshes.npz").read_bytes()).hexdigest(),
                step=scene["metadata"]["terrain_step"],fit=fit(),flights=flights,
                samples=len(deck),min_deck_above_ground=float(min(gap)),
                wheel_count=len(error),max_tyre_offset_mm=float(1000*max(abs(error))))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    data=inspect(args.model)
    with args.report.open("x") as f:json.dump(data,f,indent=2)
    print(data["flights"])
    print(data["min_deck_above_ground"],data["max_tyre_offset_mm"])
