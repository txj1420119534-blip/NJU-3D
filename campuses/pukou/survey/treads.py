"""Sample actual hall steps from the serialized mesh along independent strips."""
from pathlib import Path
import sys
import argparse
import json

from shapely import points,polygons,STRtree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from forecourt import FLIGHTS,APRON,LANDING


def check(model):
    scene=json.loads((model/"scene.json").read_text())
    sources=("hall_steps","hall_pavement","hall_interior","hall_shell","land_walkways")
    with np.load(model/"meshes.npz",allow_pickle=False) as m:
        faces=[m[p["key"]+"v"][m[p["key"]+"f"]] for p in scene["parts"] if p["name"] in sources]
    tri=np.concatenate(faces).astype(float)
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    keep=(n[:,2]>1.e-8)&(tri[:,:,2].max(axis=1)<.08)
    t=tri[keep]
    n=n[keep]
    tree=STRtree(polygons(t[:,:,:2]))
    strips=[]
    y=np.arange(-17.3,.06,.01)
    for x in (-9.23,-4.03,-.543,.238,4.614,8.79):
        xy=np.column_stack((x+0*y,y))
        i,k=tree.query(points(xy),predicate="intersects")
        z=np.full(len(y),-np.inf)
        np.maximum.at(z,i,t[k,0,2]-((xy[i]-t[k,0,:2])*n[k,:2]).sum(axis=1)/n[k,2])
        if not np.isfinite(z).all():
            raise ValueError(f"Unsupported at {x},{y[np.argmax(~np.isfinite(z))]}")
        changes=np.diff(z)
        risers=np.flatnonzero(changes>.09)
        actual=y[risers+1]
        measured=changes[risers]
        expected=[b+i*p for _,_,b,p,count,_,_ in FLIGHTS for i in range(count)]
        lower=sum(actual<-12)
        if (len(actual)!=16 or lower!=7 or np.max(np.abs(actual-expected))>.042
                or np.min(changes)<-.038 or np.max(changes)>.181
                or abs(z[0]-APRON)>.03 or abs(z[-1])>.03
                or abs(z[np.argmin(abs(y+10))]-LANDING)>.02):
            raise ValueError(f"Nonconforming stair at {x}: {actual}, {measured}, min={changes.min()}")
        strips.append(dict(x=x,count=[int(lower),int(len(actual)-lower)],
                           max_drop_m=round(float(-changes.min()),5),
                           nosing_y_m=actual.round(3).tolist(),
                           measured_rise_m=measured.round(5).tolist(),
                           max_rise_m=round(float(np.max(measured)),5)))
    return dict(step_m=.01,samples=len(strips)*len(y),strips=strips)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("output",type=Path)
    opt=ap.parse_args()
    report=check(opt.model)
    with opt.output.open("x") as f:
        json.dump(report,f,indent=2)
    print(report["samples"],"tread samples",report["strips"][0])
