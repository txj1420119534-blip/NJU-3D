"""Test the roof courses, bases, and north loggias in the exported triangles."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from monument_check import profile
from orchard_check import meshes
import gables as g


def rectangle(a,b,v,d,n,m):
    return (q.ravel() for q in np.meshgrid(np.linspace(a,b,n),np.linspace(v,d,m)))


def locate(i,j,u,v):
    return np.array(g.place(i,j,u,v)).T


def perimeter(a,b,c,d):
    xs=np.linspace(a,b,61)
    ys=np.linspace(c,d,18)
    return (np.r_[xs,xs,ys*0+a,ys*0+b],np.r_[xs*0+c,xs*0+d,ys,ys])


def pitched(tri,i,j):
    # Include the true return slopes and any extra rooftop room. Discard
    # starter and end rows close to the flashing and the drains.
    rays=[]
    for a,b,v,h,d,k in [(0.,g.WIDTH,0.,0.,g.RUN,g.RISE),
                          *(g.profile(i,j,q) for q in range(3))]:
        x,y=rectangle(a+.118,b-.118,v+.141,d-.141,57,25)
        z=g.BASE[i][2]+g.offset(i,j)[2]+h+(y-v)*(k-h)/(d-v)
        rays.append(np.c_[locate(i,j,x,y),z])
    xy=np.concatenate(rays)
    errors=profile(tri,xy[:,:2],False)-xy[:,2]
    if not np.max(abs(errors))<.0172:raise ValueError(("course",i,j,np.min(errors),np.max(errors)))
    return dict(samples=len(xy),max_error_m=float(np.max(abs(errors))))


def bases(ground,build,i,j):
    # Shoot upward at actual base slabs and down at the terrain. This
    # catches floating plinths even at the narrow returns of block 8.
    h=g.plinth(i,j)
    fronts=[perimeter(.138,g.WIDTH-.138,.115,4.506)]
    for bay in range(3):
        a,b,c,_,d,_=g.profile(i,j,bay)
        fronts.append(perimeter(a+.125,b-.125,c+.107,d-.142))
    xy=np.concatenate([locate(i,j,u,v) for u,v in fronts])
    rock=profile(ground,xy,False)
    foot=profile(build,xy,True)
    depth=rock-foot
    high=rock-h
    if not (np.min(depth)>.125 and np.max(high)<.393):
        raise ValueError(("foundation",i,j,float(np.min(depth)),float(np.max(high))))
    # Independently verify the bottom of each ground floor opening.
    x=np.array([6.346,g.WIDTH-6.33])
    curb=locate(i,j,x,np.full(2,-1.339))
    sill=h-profile(ground,curb,False)
    if not min(sill)>.04:raise ValueError(("encroachment",i,j,sill))
    return dict(samples=len(xy),min_depth_m=float(np.min(depth)),wall_line_high_m=float(high.max()),
                lowest_balcony_clearance_m=float(sill.min()))


def passage(tri,i,j):
    h=g.plinth(i,j)
    rays=[]
    for a,b in ((g.ENDS[1],g.ENDS[2]),(g.ENDS[3],g.ENDS[4])):
        mid=(a+b)*.5
        rays.append(locate(i,j,*rectangle(mid-.654,mid+.654,5.978,8.638,13,75)))
    xy=np.concatenate(rays)
    z=profile(tri[tri[:,:,2].max(1)<h+.051],xy,False)
    clear=profile(tri[tri[:,:,2].min(1)>h+.139],xy,True)-z
    if not (np.max(np.abs(z-h))<.0005 and clear.min()>2.51 and clear.max()<3.39):
        raise ValueError(("door",i,j,np.max(np.abs(z-h)),clear.min(),clear.max()))
    return dict(samples=len(xy),head_m=float(clear.min()),deck_error_m=float(np.max(np.abs(z-h))))


def check(model):
    path=model/"scene.json"
    parts=json.loads(path.read_text())["parts"]
    units=[]
    with np.load(model/"meshes.npz",allow_pickle=False) as src:
        key=next(p["key"] for p in parts if p["name"]=="land_terrain")
        field=src[key+"v"].astype(float)[src[key+"f"]]
        # Restrict to the residential area before building the ray index.
        x,y=field[:,:,:2].transpose(2,0,1)
        field=field[(x.min(1)<-188.)&(x.max(1)>-504.)&(y.min(1)<130.)&(y.max(1)>-142.)]
        for i in range(1,12):
            name=f"home{i:02}"
            core,_=meshes(parts,src,name)
            roof=core[name+"_tiles"]
            base=np.concatenate([core[name+"_"+p] for p in ("south","north_core")])
            for j in range(g.count(i)):
                units.append(dict(block=i,wing=j+1,slopes=pitched(roof,i,j),
                    foot=bases(field,base,i,j),door=passage(core[name+"_north_core"],i,j)))
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),units=units,
                embed_m=min(q["foot"]["min_depth_m"] for q in units),
                balcony_m=min(q["foot"]["lowest_balcony_clearance_m"] for q in units),
                head_m=min(q["door"]["head_m"] for q in units),
                pitch_error_m=max(q["slopes"]["max_error_m"] for q in units),
                samples={k:sum(q[k]["samples"] for q in units) for k in ("foot","slopes","door")})


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("model",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    result=check(args.model)
    dump(args.out,result)
    print(len(result["units"]),{k:v for k,v in result.items() if k not in ("units","sha256")})
