"""Convert placement and collision metadata, independent of the Blender runtime.

No engine importer is executed. This checks actual package-local glTF nodes and
corner positions for two explicitly specified left-handed world conventions.
"""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import cos, sin
from pathlib import Path
import struct

import numpy as np

GLTF=np.array(((1,0,0),(0,0,1),(0,-1,0)),dtype=float)
SYSTEMS={
    "unity":(np.array(((1,0,0),(0,0,1),(0,1,0)),dtype=float),1.,"m","East Up North"),
    "ue5":(np.array(((0,1,0),(1,0,0),(0,0,1)),dtype=float),100.,"cm","North East Up"),
}
SIGNS=np.asarray(list(product((-1.,1.),repeat=3)))
TOLERANCE=.001


def read_gltf(path):
    with path.open("rb") as f:
        tag,version,size,count,kind=struct.unpack("<4sIII4s",f.read(20))
        if (tag,version,size,kind)!=(b"glTF",2,path.stat().st_size,b"JSON"):
            raise ValueError(f"Unexpected glTF header in {path.name}")
        obj=json.loads(f.read(count))
    return {n["name"]:n for n in obj["nodes"] if n.get("extras",{}).get("asset_id")}


def from_quat(q):
    x,y,z,w=q
    if abs(np.linalg.norm(q)-1)>1.e-5:raise ValueError("Quaternion is not normalized")
    return np.eye(3)+2*np.array((
        (-y*y-z*z,x*y-z*w,x*z+y*w),
        (x*y+z*w,-x*x-z*z,y*z-x*w),
        (x*z-y*w,y*z+x*w,-x*x-y*y),
    ))


def check_pivot(a,node,local):
    if "matrix" in node:raise ValueError("Expected root TRS")
    position=GLTF.T@np.asarray(node.get("translation",[0,0,0]))
    rotation=GLTF.T@from_quat(node.get("rotation",[0,0,0,1]))@GLTF
    expected=np.array(a["localToGrid"])
    err=np.linalg.norm(position-(np.zeros(3) if local else expected[:3,3]))
    if (err>TOLERANCE or np.max(np.abs(rotation-expected[:3,:3]))>1.e-6
            or np.max(np.abs(np.array(node.get("scale",[1]*3))-1))>1.e-6):
        raise ValueError("Root mismatch "+a["id"])
    return float(err)


def collision(item,basis,scale):
    angle=item["zRotationRad"]
    c,s=cos(angle),sin(angle)
    rot=np.array(((c,-s,0),(s,c,0),(0,0,1)))
    center=np.array(item["center"])
    size=np.array(item["size"])
    if np.min(size)<=0.:raise ValueError("Invalid oriented box")
    R=basis@rot@basis.T
    C=scale*(basis@center)
    D=scale*(np.abs(basis)@size)
    # Source Z yaw and a reflection change handedness together. Use a
    # matrix to avoid ambiguous Euler order, and verify all eight corners.
    if abs(np.linalg.det(R)-1)>1.e-7:raise ValueError("Improper box orientation")
    ref=center+(SIGNS*size*.5)@rot.T
    signs=SIGNS@basis.T
    game=C+(signs*D*.5)@R.T
    back=(game.astype("f4")/scale)@basis
    error=np.linalg.norm(ref-back,axis=1).max()
    return dict(worldCenter=C.tolist(),dimensions=D.tolist(),rotationRows=R.tolist()),float(error)


def write(path,item):
    with path.open("x",encoding="utf-8") as f:
        json.dump(item,f,ensure_ascii=False,indent=1,allow_nan=False)


def convert(root,out):
    manifest=root/"manifest.json"
    data=json.loads(manifest.read_text())
    all_nodes=read_gltf(root/"Pukou.glb")
    ids=[a["id"] for a in data["assets"].values()]
    if len(set(ids))!=len(ids) or set(ids)!=set(all_nodes):
        raise ValueError("Missing or duplicate exported pivots")
    report={"packages":len(ids),"manifestSha256":sha256(manifest.read_bytes()).hexdigest(),
            "tolerance_m":TOLERANCE,"checked":"numeric conversion and actual glTF root TRS only"}
    maximum=0.
    for item in data["assets"].values():
        local=read_gltf(root/item["asset"])
        k=item["id"]
        if set(local)!={k}:raise ValueError("Invalid individual package "+k)
        maximum=max(maximum,check_pivot(item,all_nodes[k],False),check_pivot(item,local[k],True))
    report["maxRootError_m"]=maximum
    out.mkdir(parents=True,exist_ok=False)
    for name,(basis,unit,units,axis) in SYSTEMS.items():
        if abs(np.linalg.det(basis)+1)>1.e-8:raise ValueError("Expected a handedness change")
        payload=dict(engine=name,unit=units,axis=axis,gridOrigin=data["gridOrigin"],gridCRS=data["gridCRS"],
                     source="Paths relative to exchange directory. Use single packages OR complete campus.",
                     convertedMesh="For importers returning the chosen axis convention, add placement only.",
                     rawGltf="For raw glTF coordinates only, apply rawGltfToEngine once, reverse winding.",
                     rawGltfToEngine=(basis@GLTF.T*unit).tolist(),
                     placement="Local glTF already includes bearing. World position in engine units.",
                     boxes="World proxies. Rotation matrices multiply column vectors. Full dimensions.",
                     assets={})
        farthest=0.;count=0
        for k,a in data["assets"].items():
            origin=np.array(a["localToGrid"])[:3,3]
            placement=unit*(basis@origin)
            item=dict(file=a["asset"],id=a["id"],name=a["name"],confidence=a["confidence"],
                      placement=placement.tolist(),tileEN128=a["tile"],boxes=[])
            if "lod1" in a:item["lod1"]=a["lod1"]["path"]
            for b in a["collision"]:
                record,err=collision(b,basis,unit)
                farthest=max(farthest,err)
                item["boxes"].append(record)
                count+=1
            payload["assets"][k]=item
        report[name]=dict(boxes=count,cornerMaxFloat32Error_m=farthest)
        if farthest>TOLERANCE:raise ValueError("World-space corner tolerance exceeded")
        write(out/(name+".json"),payload)
    write(out/"audit.json",report)
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("exchange",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    convert(args.exchange,args.out)
