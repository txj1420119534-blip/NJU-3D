"""Read the actual packed HTML without running JS. Compare every visible
source material ID against its three indexed corners, including road tiles.

Cross-check the 16-bit path separately from walk/collision and UI smoke
tests. Coarse trees have no serialized source and are checked for index
and palette validity only.
"""
from pathlib import Path
import argparse
import base64
import gzip
import hashlib
import json
import struct
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import STYLES
from room_light import areas
from sheet_bounds import extents
from mesh_bytes import restore
from elevation_layers import FACADES,shown


def payload(file):
    data=file.read_bytes()
    open_tag=b'<script id="data" type="application/octet-stream">'
    if data.count(open_tag)!=1:raise ValueError("Expected one offline scene")
    start=data.index(open_tag)+len(open_tag)
    stop=data.index(b'</script>',start)
    block=gzip.decompress(base64.b64decode(data[start:stop],validate=True))
    size=struct.unpack_from("<I",block)[0]
    scene=json.loads(block[4:4+size])
    body=restore(memoryview(block)[(size+7)&~3:],scene)
    return scene,body,hashlib.sha256(data).hexdigest()


def check(model,file):
    src=json.loads((model/"scene.json").read_text())
    guide,buf,sha=payload(file)
    rooms=areas(src)
    if guide.get("rooms")!=rooms:raise ValueError("Interior lighting volumes differ")
    palette=guide["materials"]
    expected=[[*bytes.fromhex(q["srgb"]),STYLES.index(q["style"])] for q in src["materials"]]
    if palette!=expected:raise ValueError("Changed material palette")
    hist=np.zeros(len(palette),dtype=np.int64)
    meshes={}
    desc={x["name"]:x for x in guide["mesh"]}
    views=guide["elevations"]
    expect={key for key,rule in FACADES.items() if key in src["cameras"] and rule[0] in src["assets"]}
    if set(views)!=expect:raise ValueError("Unmatched elevation list")
    sheets=extents(guide,buf)
    if set(sheets)!=set(guide["sheets"]):raise ValueError("Missing sheet limits")
    min_border=1.
    for key,limits in sheets.items():
        np.testing.assert_allclose(guide["sheets"][key],limits,rtol=0.,atol=.00001)
        a,b,c,d=limits
        border=.5-max(a,b,c*16/9,d*16/9)/guide["cameras"][key]["ortho"]
        if not np.isfinite(limits).all() or border<.012:raise ValueError("Check orthographic border "+key)
        min_border=min(min_border,border)
    for key,ids in views.items():
        layer=FACADES[key]
        native={p["name"]:p["faces"]*max(1,len(p["instances"])) for p in src["parts"]
                if p["faces"] and shown(p["name"],layer)}
        web=[guide["mesh"][i] for i in ids]
        if not native or len(ids)!=len(native) or native!={m["name"]:m["ni"]//3*m["n"] for m in web}:
            raise ValueError("Unexpected elevation contents "+key)
    reduced=subsets=plants=0
    def transforms(batch):
        return np.frombuffer(buf,dtype="<f4",count=6*batch["n"],offset=batch["inst"])
    for q in guide["mesh"]:
        name=q["name"]
        if name in meshes:raise ValueError("Repeated batch "+name)
        attr=np.frombuffer(buf,dtype="<u2",count=q["nv"]*4,offset=q["v"]).reshape((-1,4))
        idx=np.frombuffer(buf,dtype="<u"+str(q["word"]),count=q["ni"],offset=q["i"]).reshape((-1,3))
        if not len(idx) or idx.max()>=len(attr):raise ValueError("Bad triangle "+name)
        m=attr[idx,3]
        if m.max()>=len(palette) or not np.all(m==m[:,:1]):
            raise ValueError("Mixed material on a face in "+name)
        offset=q["i"]+q["ni"]*q["word"]
        previous=idx
        for detail in ("nlo","nwide"):
            if detail not in q:continue
            low=np.frombuffer(buf,dtype=idx.dtype,count=q[detail],offset=offset).reshape((-1,3))
            offset+=q[detail]*q["word"]
            def keys(rows):
                return rows.astype(np.uint64)@np.array([q["nv"]**2,q["nv"],1],dtype=np.uint64)
            if len(low) and (low.max()>=q["nv"] or not np.isin(keys(low),keys(previous)).all()):
                raise ValueError("Changed distant winding or triangle on "+name)
            previous=low
            subsets+=1
            reduced+=len(low)
        if q.get("plant"):
            other=desc[name[:-4] if q["far"] else name+"_far"]
            if (other["far"]==q["far"] or other["plant"]!=q["plant"] or
                    not np.array_equal(transforms(q),transforms(other))):
                raise ValueError("Plant placement mismatch on "+name)
            if q["far"]:plants+=q["n"]
        hist+=np.bincount(m[:,0],minlength=len(palette))
        meshes[name]=m[:,0].copy()
    checked=wide=0

    def verify(name,m):
        nonlocal checked,wide
        if not len(m):return
        if not np.array_equal(meshes.pop(name),m):raise ValueError("Changed index "+name)
        checked+=len(m)
        wide+=int(np.count_nonzero(m>255))
    walking_grid=None
    with np.load(model/"meshes.npz",allow_pickle=False) as data:
        for p in src["parts"]:
            key,name,group=p["key"],p["name"],p["group"]
            if name=="land_terrain":
                grid=guide["grid"]
                count=grid["width"]*grid["height"]
                scale=grid.get("scale",100)
                source=data[key+"v"][:src["metadata"].get("terrain_nodes"),2].astype(float)
                if len(source)!=count or scale<1:raise ValueError("Wrong terrain footprint")
                values=np.frombuffer(buf,dtype="<i2",count=count,offset=grid["offset"])
                dz=float(np.max(abs(source-values/scale)))
                if not np.isfinite(dz) or dz>.500001/scale:raise ValueError("Grid height drift")
                walking_grid=dict(nodes=count,unit_m=1./scale,peak_mm=round(1.e3*dz,6))
            if name=="fences_wall" or group=="copse":continue
            m=data[key+"m"]
            if group=="grove":
                tri=data[key+"v"][data[key+"f"]]
                m=m[np.ptp(tri,axis=1).max(axis=1)>.37]
            if group in ("land","city") and len(m)>5000:
                size=192 if group=="land" else 480
                xy=data[key+"v"][data[key+"f"],:2].mean(1)
                cells=np.floor(xy/size).astype(np.int32)@np.array([1,128])
                if name=="city_hills":cells[-2:]=-30000
                for i in np.unique(cells):verify(name+"_"+str(i),m[cells==i])
            else:verify(name,m)
    screen=src["metadata"].get("works")
    if screen:
        with np.load(model/screen["file"],allow_pickle=False) as stage:
            verify("october_screen",stage["m"])
    far={m["name"] for m in guide["mesh"] if m["far"] and
         (m["group"] in ("copse","grove") or m.get("plant"))}
    if set(meshes)!=far:raise ValueError("Unexpected auxiliary layer")
    if checked+sum(map(len,meshes.values()))!=hist.sum():raise ValueError("Face count mismatch")
    return dict(html_sha256=sha,rooms=sum(q[2]<q[3] for q in rooms),walking_grid=walking_grid,palette=len(palette),batches=len(guide["mesh"]),elevations=len(views),
                minimum_border_16x9=min_border if sheets else None,
                total_faces=int(hist.sum()),source_compared=checked,auxiliary_trees=len(far),
                lod_batches=subsets,lod_faces=reduced,placed_proxies=plants,
                indices_over_255=wide,face_counts={q["name"]:int(hist[i]) for i,q in enumerate(src["materials"])})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("model",type=Path)
    parser.add_argument("html",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=check(args.model,args.html)
    with args.out.open("x") as stream:json.dump(result,stream,indent=2)
    print({k:d for k,d in result.items() if k!="face_counts"})
