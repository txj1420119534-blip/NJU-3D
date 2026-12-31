"""Losslessly restore the Pukou mesh package, using Python 3 and NumPy.

No Blender or glTF import is needed. Run the trusted release directly
with 'python Pukou-models.zip NEW_DIRECTORY', or use this source with
'python -I bundle/restore.py NEW_DIRECTORY --archive Pukou-models.zip'.
"""
import argparse
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import shutil
import sys
from zipfile import ZipFile

import numpy as np

VERSION="pukou-mesh-1"
NATIVE="Pukou.blend"
GLTF="exchange/Pukou.glb"
GROUPS=("campus","objects","interchange","parts")
ATTACHMENTS=("NOTICE.txt","exchange/NOTICE.txt","exchange/manifest.json",
             "exchange/initial-readback.json","exchange/verification.json")
MAX_BYTES=2_147_483_648


def require(condition,message):
    if not condition:raise ValueError(message)


def safe(path):
    if path in (NATIVE,GLTF):return True
    return bool(re.fullmatch(r"exchange/(?:source/pukou_[A-Za-z0-9_]+\.blend|individual/pukou_[A-Za-z0-9_]+\.glb)",path))


def from_words(data,word,cols=1):
    """Undo column byte shuffle and modular deltas exactly."""
    if word not in (1,2,4) or cols not in (1,2,3):raise ValueError("Unexpected column layout")
    a=np.frombuffer(data,dtype="u1").reshape(cols,word,-1).transpose(2,0,1)
    dtype=np.dtype("<u"+str(word))
    rows=np.ascontiguousarray(a).view(dtype).reshape(-1,cols)
    return np.cumsum(rows,axis=0,dtype=dtype)


def array(buf,at,n,dtype,cols=1):
    """Read rows from a previously reconstructed portion of a file."""
    require(n>0 and at>=0 and at+n*np.dtype(dtype).itemsize*cols<=len(buf),"Out-of-range mesh")
    return np.frombuffer(buf,dtype=dtype,offset=at,count=n*cols).reshape(n,cols)


def project(points,axes):
    # All projections are coordinate selections, including signed zero.
    t=points.reshape(-1,3,3)
    u=np.empty(t.shape[:2]+(2,),dtype="<f4")
    u[:,:,0]=np.where((axes==0)[:,None],t[:,:,1],t[:,:,0])
    u[:,:,1]=np.where((axes==2)[:,None],t[:,:,1],t[:,:,2])
    return u


def corners(glb,blend,index,element,n,mesh,material):
    """Primitive corner correspondence in Blender 4.5's glTF layout."""
    pos,nv,loops,nf,materials,uv=mesh
    points=array(blend,pos,nv,"<f4",3)
    faces=array(blend,loops,nf,"<u4",3)
    tex=array(blend,uv,nf*3,"<f4",2).reshape(-1,3,2)
    mapped=array(glb,index,n,"<u"+str(element)).ravel()
    if materials is not None:
        subset=array(blend,materials,nf,"<u4").ravel()==material
        faces=faces[subset]
        tex=tex[subset]
    require(faces.size==len(mapped),"Primitive size")
    return mapped,points[faces.ravel()],tex.reshape(-1,2)


def encode_axes(xyz,uv):
    p=xyz[:,(0,2,1)].copy()
    p[:,2]*=-1
    t=uv.copy()
    t[:,1]=np.float32(1.)-t[:,1]
    return p,t


def assign(ids,size,values):
    # Overlapping writes have equal values, checked again by the file hash.
    out=np.zeros((size,values.shape[1]),dtype=values.dtype)
    out[ids]=values
    return out


def decode(data,steps,base=None):
    """Every step addresses a contiguous span of the original file.

    Unlisted bytes are literal. Indices precede the operations that use
    them. Shared ranges always come from a verified campus file.
    """
    for kind,offset,length,*args in steps:
        end=offset+length
        require(length>0 and offset>=0 and end<=len(data),"Out-of-range step")
        block=memoryview(data)[offset:end]
        if kind=="copy":
            origin,=args
            require(base is not None and origin>=0 and origin+length<=len(base),"Bad copy")
            value=memoryview(base)[origin:origin+length]
        elif kind=="words":
            value=from_words(block,*args)
        elif kind=="faces":
            value=np.arange(length//4,dtype="<u4")*3
        elif kind=="texture":
            pos,nv,loops=args
            nf=length//24
            axis=np.frombuffer(block,dtype="u1",count=nf)
            vertices=array(data,pos,nv,"<f4",3)
            v=array(data,loops,nf*3,"<u4").ravel()
            value=project(vertices[v],axis)
        elif kind=="primitive":
            require(base is not None,"Missing native geometry")
            index,element,n,mesh,material,at_uv,flag=args
            require(element in (2,4),"Invalid index size")
            ids,xyz,uv=corners(data,base,index,element,n,mesh,material)
            p,t=encode_axes(xyz,uv)
            p=assign(ids,length//12,p)
            t=assign(ids,length//12,t)
            if flag&1:p[p==0]=0
            if flag&2:t[t==0]=0
            require(at_uv>=0 and at_uv+t.nbytes<=len(data),"Invalid UV offset")
            memoryview(data)[at_uv:at_uv+t.nbytes]=t.tobytes()
            value=p
        elif kind=="palette":
            n,word=args
            require(0<n<=length//12 and word in (1,2,4),"Invalid normal palette")
            table=np.frombuffer(block,dtype="<u4",count=n*3).reshape(n,3)
            ids=from_words(block[n*12:n*12+length//12*word],word).ravel()
            value=table[ids]
        else:raise ValueError("Unsupported step")
        src=memoryview(value).cast("B") if isinstance(value,np.ndarray) else value
        require(len(src)==length,"Decode size")
        block[:]=src
    return data


def index(archive):
    table=json.loads(lzma.decompress(archive.read("data/index.json.xz")))
    require(table["format"]==VERSION,"Not a Pukou model archive")
    files=table["files"]
    seen=set()
    for item in files:
        name=item["name"]
        require(safe(name) and name not in seen,"Unexpected name "+name)
        expected=("campus" if name==NATIVE else "interchange" if name==GLTF
                  else "objects" if name.endswith(".blend") else "parts")
        require(item["group"]==expected and 0<item["size"]<=MAX_BYTES,"Unexpected file")
        require(re.fullmatch("[0-9a-f]{64}",item["sha256"]),"Invalid checksum")
        seen.add(name)
    require({NATIVE,GLTF}.issubset(seen),"Missing campus")
    return table


def restore(archive,root,main_only=False):
    """Read one stream at a time. Do not extract arbitrary ZIP entries."""
    with ZipFile(archive) as z:
        table=index(z)
        records=table["files"]
        keep=("campus","interchange") if main_only else GROUPS
        need=sum(r["size"] for r in records if r["group"] in keep)
        extra=sum(z.getinfo(n).file_size for n in ATTACHMENTS)
        require(extra<268435456,"Metadata too large")
        require(shutil.disk_usage(root.parent).free>=need+extra+4194304,"Insufficient disk space")
        root.mkdir(exist_ok=False)
        (root/"exchange").mkdir()
        if not main_only:
            for folder in ("source","individual"):(root/"exchange"/folder).mkdir()
        counts={}
        for group in keep:
            rows=[r for r in records if r["group"]==group]
            base=None
            if group!="campus":
                base=np.memmap(root/(GLTF if group=="parts" else NATIVE),mode="r",dtype="u1")
            with z.open(f"data/{group}.xz") as stream,lzma.LZMAFile(stream) as src:
                for row in rows:
                    data=bytearray(row["size"])
                    require(src.readinto(data)==len(data),"Truncated stream")
                    decode(data,row["steps"],base)
                    path=root/row["name"]
                    require(sha256(data).hexdigest()==row["sha256"],"Checksum "+row["name"])
                    with path.open("xb") as out:out.write(data)
                    del data
                require(not src.read(1),"Extra stream data")
            del base
            counts[group]=len(rows)
            print(f"{group}  {len(rows)}  SHA-256 OK",flush=True)
        # Restore only this fixed set of documents. No ZIP member can
        # select an arbitrary output path, even in a damaged package.
        reports={}
        for name in ATTACHMENTS:
            raw=z.read(name)
            reports[name]=sha256(raw).hexdigest()
            require(reports[name]==table["reports"][name],"Checksum "+name)
            with (root/name).open("xb") as out:out.write(raw)
        report=dict(revision=table.get("revision"),bytes=need,verified=counts,reports=reports,
                    files=[{k:r[k] for k in ("name","size","sha256")}
                           for r in records if r["group"] in keep])
        with (root/"model-hashes.json").open("x",encoding="utf-8") as out:
            json.dump(report,out,ensure_ascii=False,indent=2)
            out.write("\n")
        return report


def main():
    ap=argparse.ArgumentParser(description="还原南京大学浦口校区整校、分栋 Blender 和 GLB 文件")
    ap.add_argument("output",type=Path,help="新目录，必须尚未创建")
    ap.add_argument("--archive",type=Path,default=Path(sys.argv[0]),help="从源码运行时指定发布 ZIP")
    ap.add_argument("--main-only",action="store_true",help="只取整校 Blender 和 GLB")
    args=ap.parse_args()
    result=restore(args.archive,args.output,args.main_only)
    print(f"{len(result['files'])} files verified · {result['bytes']} bytes")


if __name__=="__main__":main()
