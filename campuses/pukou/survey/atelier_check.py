"""Read back actual solids at the art centre entries. Metres in campus frame."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_check import grid,opened
from frame import dump
from plaza_check import sample
import atelier as a


def check(root):
    path=root/"scene.json"
    scene=json.loads(path.read_text())
    if scene["metadata"]["atelier"]!=a.META:raise ValueError("stale court layout")
    parts=[]
    salon=[]
    with np.load(root/"meshes.npz",allow_pickle=False) as data:
        for part in scene["parts"]:
            if part["group"] in ("atelier","porch"):
                k=part["key"]
                parts.append(data[k+"v"].astype(float)[data[k+"f"]])
            if part["group"]=="salon":
                k=part["key"]
                salon.append(data[k+"v"].astype(float)[data[k+"f"]])
    body=np.concatenate(parts)
    z=a.PAVING
    stats=dict(sha256=sha256(path.read_bytes()).hexdigest())
    # Hold on to all entry pieces for the above-head test. For support use
    # only facets below the seated eye height, including tiny curved details.
    keep=((body[:,:,0].max(1)>-266)&(body[:,:,0].min(1)<-226)&
          (body[:,:,1].min(1)<-334)&(body[:,:,1].max(1)>-376))
    body=body[keep]
    floor=body[body[:,:,2].max(1)<z+1.13]
    count=0
    for j in range(5):
        for q in (-1,1):
            xy=grid(np.linspace(-2.389,2.389,97)+a.STREET,[a.FOOT+a.STEP*j+.047*q])
            level=z+a.LIFT*(j+(q>0))
            sample(floor,xy,level,"moon "+str(j),.021 if (j==0 and q<0) else .001)
            count+=len(xy)
    stats["five_risers"]=count
    count=0
    for side in (-1,1):
        for j in range(3):
            for q in (-1,1):
                x=a.GALLERY+side*(a.GALLERY_TOE-a.TREAD*j-.047*q)
                xy=grid([x],np.linspace(-1.386,1.386,81)+a.CENTER)
                level=z+.125*(j+(q>0))
                sample(floor,xy,level,"gallery "+str(j),.029 if (j==0 and q<0) else .001)
                count+=len(xy)
    stats["three_risers_both_ends"]=count
    xy=grid(np.linspace(a.START-.222,a.END+1.629,249),
            a.RAMP+np.linspace(-a.HALF+.087,a.HALF-.087,31))
    expected=z+a.DECK+(a.SILL-a.DECK)*np.clip((xy[:,0]-a.START)/(a.END-a.START),0,1)
    h=sample(floor,xy,expected,"ramp",.005)
    stats["ramp"]=dict(samples=len(xy),max_diff_m=float(abs(h-expected).max()),
                       built_slope=float((a.DECK-a.SILL)/(a.END-a.START)))
    xy=grid(np.linspace(a.STREET,a.START,113),a.RAMP+np.linspace(-.669,.669,32))
    sample(floor,xy,z+a.DECK,"landing",.012)
    stats["lateral"]=opened(body,xy,z+a.DECK,"landing",2.052)
    # Check the mouth and the *inside* reveal, not just the centreline.
    xy=grid(a.STREET+np.linspace(-.441,.441,33),np.linspace(-341.781,-335.832,159))
    sample(floor,xy,z+a.DECK,"sill",.012)
    stats["door"]=opened(body,xy,z+a.DECK,"door",2.069)
    xy=grid(np.linspace(-261.614,-254.492,169),a.CENTER+np.linspace(-1.154,1.154,37))
    sample(floor,xy,z+a.GALLERY_DECK,"gallery",.012)
    stats["gallery"]=opened(body,xy,z+a.GALLERY_DECK,"gallery",2.08)
    xy=grid(a.STREET+np.linspace(-1.434,1.434,37),np.linspace(-374.7,-371.3,83))
    sample(floor,xy,z+.004,"gate",.022)
    stats["gate"]=opened(body,xy,z+.016,"gate",3.012)
    # Verify support beyond the last riser, all the way to the closed door.
    wing=np.concatenate(salon)
    base=wing[wing[:,:,2].max(1)<a.SALON_DECK+.079]
    total=0
    for j in range(3):
        for side in (-1,1):
            xy=grid([a.SALON_TOE+j*a.SALON_STEP+side*.071],
                    a.SALON_Y+np.linspace(-1.382,1.382,83))
            expected=a.SALON_DECK-(3-j-(side>0))*a.SALON_RISE
            sample(base,xy,expected,"salon stair",.019 if (j==0 and side<0) else .003)
            total+=len(xy)
    stats["salon_risers"]=total
    xy=grid(np.linspace(a.SALON_TOE+3*a.SALON_STEP-.039,a.SALON_X-.542,110),
            a.SALON_Y+np.linspace(-.852,.852,57))
    sample(base,xy,a.SALON_DECK,"salon platform",.003)
    stats["salon_platform"]=opened(wing,xy,a.SALON_DECK,"salon canopy",2.14)
    return stats


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    info=check(args.root)
    dump(args.out,info)
    print(info)
