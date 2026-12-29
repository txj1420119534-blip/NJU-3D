"""Inspect the actual geometry payload of the Blender-exported static GLBs.

This is a narrow verifier for the uncompressed, non-sparse packages generated
by exchange.py, not a general glTF loader. Checks all primitive indices,
positions, UV0 and normals as well as evaluated hierarchy transforms.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from collections import Counter

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engines import GLTF, TOLERANCE, from_quat

TYPES={5121:"u1",5123:"<u2",5125:"<u4",5126:"<f4"}
WIDTH={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}


def check(condition,reason):
    if not condition:raise ValueError(reason)


def open_glb(path):
    with path.open("rb") as f:
        magic,version,size,n,kind=struct.unpack("<4sIII4s",f.read(20))
        check((magic,version,size,kind)==(b"glTF",2,path.stat().st_size,b"JSON"),"Header")
        obj=json.loads(f.read(n))
        count,kind=struct.unpack("<I4s",f.read(8))
        data=f.read()
        check(len(data)==count and kind==b"BIN\0","Binary payload")
        buffers=obj["buffers"]
        check(len(buffers)==1 and "uri" not in buffers[0] and
              0<=len(data)-buffers[0]["byteLength"]<=3,"Embedded buffer")
    return obj,data


def array(obj,data,n):
    entry=obj["accessors"][n]
    view=obj["bufferViews"][entry["bufferView"]]
    check("sparse" not in entry and not entry.get("normalized"),"Uncompressed typed accessors required")
    dtype=np.dtype(TYPES[entry["componentType"]])
    count=entry["count"]
    components=WIDTH[entry["type"]]
    offset=entry.get("byteOffset",0)
    width=dtype.itemsize*components
    stride=view.get("byteStride",width)
    start=view.get("byteOffset",0)
    check(count>0 and 0<=offset and width<=stride and
          offset+(count-1)*stride+width<=view["byteLength"],"Accessor extent")
    check(view.get("buffer",0)==0 and start+view["byteLength"]<=len(data),"Buffer view extent")
    return np.ndarray((count,components),dtype,buffer=data,offset=start+offset,strides=(stride,dtype.itemsize))


def matrix(n):
    if "matrix" in n:return np.asarray(n["matrix"]).reshape(4,4).T
    m=np.eye(4)
    m[:3,:3]=from_quat(n.get("rotation",(0.,0.,0.,1.)))@np.diag(n.get("scale",(1.,1.,1.)))
    m[:3,3]=n.get("translation",(0.,0.,0.))
    return m


def package(path,expected,translation=(0.,0.,0.)):
    obj,data=open_glb(path)
    primitives=[];nrm_err=0.;count=Counter()
    check(not obj.get("skins") and not obj.get("animations") and not obj.get("images"),"Static GLB scope")
    glass=set()
    for k,m in enumerate(obj["materials"]):
        # A missing alpha can leave the geometry and bounds intact while
        # turning the lobby wall into an opaque sheet.
        mode=m.get("alphaMode","OPAQUE")
        rgba=m.get("pbrMetallicRoughness",{}).get("baseColorFactor",[1.,1.,1.,1.])
        if m.get("name")=="pukou_mat_curtain_01":
            check(mode=="BLEND" and abs(rgba[3]-.4)<1.e-5 and m.get("doubleSided"),
                  "Curtain wall transmission")
            glass.add(k)
        else:
            check(mode=="OPAQUE" and abs(rgba[3]-1.)<1.e-5,"Unexpected translucent material")
    check(bool(glass)==("pukou_mat_curtain_01" in expected["materials"]),"Missing glazing material")
    for mesh in obj["meshes"]:
        parts=[]
        for p in mesh["primitives"]:
            check(p.get("mode",4)==4,"Non-triangle primitive")
            idx=array(obj,data,p["indices"])
            streams=p["attributes"]
            pos=array(obj,data,streams["POSITION"])
            nrm=array(obj,data,streams["NORMAL"])
            uv=array(obj,data,streams["TEXCOORD_0"])
            check(idx.dtype.kind=="u" and idx.shape[1]==1 and len(idx)%3==0,"Triangle indices")
            check(int(np.max(idx))<len(pos),"Out-of-range face index")
            check(pos.shape==nrm.shape==(len(pos),3) and uv.shape==(len(pos),2),"Stream length")
            check(all(arr.dtype.kind=="f" and np.isfinite(arr).all() for arr in (pos,nrm,uv)),"Vertex streams")
            nrm_err=max(nrm_err,float(np.max(np.abs(np.linalg.norm(nrm,axis=1)-1))))
            check(0<=p["material"]<len(obj["materials"]),"Primitive material")
            if mesh.get("name","").endswith("_glazing"):
                check(p["material"] in glass,"Opaque glazing face")
            if p["material"] in glass:
                count.update(glazed_triangles=len(idx)//3)
            part=(pos,len(idx)//3)
            parts.append(part)
            count.update(primitives=1,unique_vertices=len(pos),source_triangles=part[1])
        primitives.append(parts)
    check(nrm_err<.002,"Non-unit normals")
    lo=np.full(3,np.inf);hi=-lo.copy()
    stack=[(k,np.eye(4)) for k in obj["scenes"][obj.get("scene",0)]["nodes"]]
    done=set()
    while stack:
        n,base=stack.pop()
        check(n not in done,"Shared or cyclic node")
        done.add(n)
        entry=obj["nodes"][n]
        world=base@matrix(entry)
        check(np.isfinite(world).all() and np.linalg.det(world[:3,:3])>1.e-9,"Improper TRS")
        stack.extend((k,world) for k in entry.get("children",[]))
        if "mesh" not in entry:continue
        count.update(instances=1)
        rs=GLTF.T@world[:3,:3]
        t=GLTF.T@world[:3,3]+translation
        for pos,faces in primitives[entry["mesh"]]:
            count.update(evaluated_triangles=faces)
            # Avoid a large world-space copy for the district and the terrain.
            for i in range(0,len(pos),65536):
                v=pos[i:i+65536]@rs.T+t
                lo=np.minimum(lo,v.min(axis=0));hi=np.maximum(hi,v.max(axis=0))
    check(len(done)==len(obj["nodes"]),"Unreachable nodes")
    error=float(np.max(np.abs(np.asarray([lo,hi])-expected["bounds"])))
    check(error<TOLERANCE,"World extents")
    check(count["evaluated_triangles"]==expected["triangles"],"Evaluated triangle count")
    check(count["instances"]==expected["meshes"],"Evaluated mesh count")
    return dict(count,maxNormalError=nrm_err,maxGridError_m=error)


def run(root,out):
    meta=json.loads((root/"manifest.json").read_text())
    results={}
    results["campus"]=package(root/"Pukou.glb",meta["sourceGeometry"])
    for name,a in meta["assets"].items():
        try:
            t=np.asarray(a["localToGrid"])[:3,3]
            results[name]=package(root/a["asset"],a,t)
            if a.get("lod1"):
                lod=a["lod1"]
                results[name+"_lod1"]=package(root/lod["path"],lod["geometry"])
        except Exception as exc:raise ValueError(name) from exc
    summary=dict(files=len(results),maxError_m=max(q["maxGridError_m"] for q in results.values()),
                 maxNormalError=max(q["maxNormalError"] for q in results.values()),
                 manifestSha256=sha256((root/"manifest.json").read_bytes()).hexdigest(),
                 scope="Uncompressed static GLBs. No engine, shader, UV overlap or collision simulation.")
    with out.open("x",encoding="utf-8") as f:json.dump(dict(summary=summary,geometry=results),f,indent=2)
    print(summary)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("exchange",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    run(args.exchange,args.out)
