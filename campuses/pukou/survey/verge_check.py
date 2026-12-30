"""On-mesh inspection of the curved carriageway, dash support and wall joins."""
from pathlib import Path
from hashlib import sha256
import argparse
import sys
import json
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from monument_check import solid,profile
from plaza_check import sample
from frame import dump
import verge as v


def grid(steps,offsets):
    poses=np.stack([np.stack(v.frame(t)) for t in steps])
    return (poses[:,0,None,:]+np.array(offsets)[None,:,None]*poses[:,2,None,:]).reshape(-1,2)


def check(model):
    path=model/"scene.json"
    meta=json.loads(path.read_text())
    m=[p["name"] for p in meta["materials"]]
    ans=dict(scene_sha256=sha256(path.read_bytes()).hexdigest())
    data={}
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        for p in meta["parts"]:
            k,name=p["key"],p["name"]
            if name not in ("verge_elevation","verge_rockwork","hill_rise","land_walkways",
                            "land_tracks","land_marks","land_terrain"):continue
            pts=src[k+"v"].astype(float)
            faces=src[k+"f"]
            if name.startswith("verge"):
                ans[name]=solid(name,pts,faces)
            a=pts[faces]
            lo,hi=a[:,:,:2].min(1),a[:,:,:2].max(1)
            keep=(lo[:,0]<-260.)&(hi[:,0]>-397.)&(hi[:,1]>-318.)&(lo[:,1]<-118.)
            data[name]=a[keep]
            if name=="land_marks":
                data["yellow"]=a[keep&(src[k+"m"]==m.index("yellow"))]
    pavement=data["land_tracks"]
    soil=data["land_terrain"]
    bank=np.concatenate([soil,data["hill_rise"]])
    masonry=np.concatenate([data["verge_elevation"],data["verge_rockwork"]])
    # Check actual road triangles independently of grid interpolation.
    times=np.r_[np.linspace(-74.,-21.6,413,endpoint=False),np.linspace(-21.6,146.25,1321)]
    xy=grid(times,np.linspace(-2.883,2.883,17))
    datum=profile(soil,xy,False)
    z=sample(pavement,xy,datum+v.HEIGHT,"road",.0002)
    high=profile(np.concatenate([bank,masonry]),xy,False)
    if np.any(~np.isfinite(high)) or max(high-z)>-.021:
        raise ValueError(("road buried",xy[np.argmax(high-z)],float(max(high-z))))
    ans["surface"]=dict(samples=len(z),height_error_max_m=round(float(max(abs(z-datum-v.HEIGHT))),6),
                        smallest_gap_m=round(float(min(z-high)),6))
    # The lane centre, 4 cm to either side, must bear yellow paint on
    # a positive normal throughout each of the 37 individual strokes.
    times=np.ravel([i*v.SPACING+np.linspace(.022,v.DASH-.022,49) for i in range(-10,27)])
    xy=grid(times,[-.04,0.,.04])
    base=profile(pavement,xy,False)
    paint=sample(data["yellow"],xy,base+.0036,"dashes",.0001)
    ans["dashes"]=dict(samples=len(xy),range_mm=np.round([min(paint-base)*1000,
                                                           max(paint-base)*1000],4).tolist())
    times=np.linspace(v.START+1.533,v.END-1.533,206)
    xy=grid(times,[4.552])
    top=profile(masonry,xy,False)
    rear=profile(bank,grid(times,[4.992]),False)
    err=top-v.crest(times)
    if np.max(abs(err))>.044 or min(rear-top)<-.146:
        raise ValueError(("wall contact",min(err),max(err),min(rear-top),max(rear-top)))
    ans["wall"]=dict(samples=len(top),max_top_error_m=round(float(max(abs(err))),5),
                     ground_minus_top_m=np.round([min(rear-top),max(rear-top)],5).tolist())
    return ans


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    report=check(args.model)
    dump(args.output,report)
    print(report)
