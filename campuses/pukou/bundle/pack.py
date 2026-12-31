"""Lossless package for the campus and its editable and interchange files.

The sender has the full, uncompressed Blender export. Byte offsets are
local to these files. The reader needs only the precomputed recipe,
payloads and NumPy. No Blender exporter algorithms run on the client.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile,ZIP_DEFLATED

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from restore import (VERSION,NATIVE,GLTF,GROUPS,array,assign,corners,
                     encode_axes,project,require,ATTACHMENTS,safe)


def words(raw,word,columns=1):
    """Unsigned arithmetic preserves every bit, also on float data."""
    dtype=np.dtype("<u"+str(word))
    rows=np.frombuffer(raw,dtype=dtype).reshape(-1,columns)
    delta=np.empty_like(rows)
    delta[0]=rows[0]
    np.subtract(rows[1:],rows[:-1],out=delta[1:])
    u=delta.view("u1").reshape(-1,columns,word)
    return u.transpose(1,2,0).tobytes()


def key(raw):
    return len(raw),sha256(raw).digest()


def native_chunks(src):
    require(bytes(src[:12])==b"BLENDER-v405","Use raw 64-bit Blender 4.5 files")
    pos=12
    while pos<len(src):
        tag,n,_,sdna,count=struct.unpack_from("<4sIQII",src,pos)
        pos+=24
        require(pos+n<=len(src),"Truncated Blender block")
        yield tag,pos,n,sdna,count
        pos+=n


def mesh_table(src):
    """Only recognise the known 4.5 SDNA, data sizes and triangle layout."""
    result={}
    name=None
    mesh=None
    for tag,pos,n,sdna,count in native_chunks(src):
        if tag==b"ME\0\0":
            name=bytes(src[pos+42:pos+106]).split(b"\0")[0].decode("utf-8")
            mesh=None
        elif tag!=b"DATA":name=None
        elif name and sdna==907 and n==count*12:
            mesh=[pos,count,None,None,None,None]
        elif mesh is not None and name:
            if sdna==331 and mesh[2] is None and count%3==0 and n==count*4:
                mesh[2:4]=[pos,count//3]
            elif sdna==904 and n==count*8 and count==mesh[3]*3:
                mesh[5]=pos
                result[name]=mesh
            elif sdna==331 and count==mesh[3]:
                mesh[4]=pos
    return result


class File:
    def __init__(self,src):
        self.src=src
        self.out=bytearray(src)
        self.steps=[]
        self.gains=Counter()

    def put(self,kind,pos,n,data,*args):
        require(0<=len(data)<=n and 0<=pos<=len(self.out)-n,"Invalid span")
        self.out[pos:pos+n]=data+bytes(n-len(data))
        self.steps.append((kind,pos,n,*args))
        self.gains[kind]+=n-len(data)

    def share(self,pos,n,ref,lookup):
        raw=memoryview(self.src)[pos:pos+n]
        token=key(raw)
        if ref is None:
            lookup.setdefault(token,pos)
        else:
            other=lookup.get(token)
            if other is not None and raw==memoryview(ref)[other:other+n]:
                self.put("copy",pos,n,b"",other)
                return True
        return False

    def delta(self,pos,n,word,cols=1):
        self.put("words",pos,n,words(memoryview(self.src)[pos:pos+n],word,cols),word,cols)

    def texture(self,pos,n,mesh):
        start,nv,loops,nf,_,_=mesh
        require(n==nf*24,"Bad triangle projection")
        vertices=array(self.src,start,nv,"<f4",3)
        points=vertices[array(self.src,loops,nf*3,"<u4").ravel()].reshape(nf,3,3)
        normal=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0])
        axis=np.argmax(abs(normal),axis=1).astype("u1")
        uv=project(points,axis)
        if uv.tobytes()==memoryview(self.src)[pos:pos+n]:
            self.put("texture",pos,n,axis.tobytes(),start,nv,loops)

    def blend(self,ref,lookup):
        table=mesh_table(self.src)
        tex={m[5]:m for m in table.values()}
        for tag,pos,n,sdna,count in native_chunks(self.src):
            if n<64 or tag!=b"DATA":continue
            if self.share(pos,n,ref,lookup):continue
            if sdna==904 and pos in tex:
                self.texture(pos,n,tex[pos])
            elif sdna in (905,907,331):
                cols={905:2,907:3,331:1}[sdna]
                if n==count*cols*4:self.delta(pos,n,4,cols)
            elif sdna==0 and n%4==0 and bytes(self.src[pos:pos+12])==struct.pack("<III",0,3,6):
                if np.array_equal(array(self.src,pos,n//4,"<u4").ravel(),np.arange(n//4,dtype="<u4")*3):
                    self.put("faces",pos,n,b"")
        return table

    def normals(self,pos,n):
        # Flat shading repeats most normals. Keep their exact binary
        # values in first-use order. No surface normal is recalculated.
        if n<384:return
        normal=np.frombuffer(self.src,dtype="V12",count=n//12,offset=pos)
        _,first,inv=np.unique(normal,return_index=True,return_inverse=True)
        word=1 if len(first)<=256 else 2 if len(first)<=65536 else 4
        if len(first)*12+word*len(normal)>=n*.88:return
        order=np.argsort(first)
        values=normal[first[order]].tobytes()
        mapped=np.argsort(order)[inv.ravel()].astype("<u"+str(word))
        self.put("palette",pos,n,values+words(mapped,word),len(first),word)

    def primitive(self,blend,mesh,material,views):
        a,n,w=views["INDICES"]
        pos,length,pw=views["POSITION"]
        at_uv,n_uv,tw=views["TEXCOORD_0"]
        require(w in (2,4) and pw==tw==4 and length*2==n_uv*3,"Unsupported accessor")
        if length<128:return
        ids,xyz,uv=corners(self.src,blend,a,w,n//w,mesh,material)
        p,t=encode_axes(xyz,uv)
        flag=0
        for src,at,m,bit in ((p,pos,length,1),(t,at_uv,n_uv,2)):
            expected=memoryview(self.src)[at:at+m]
            out=assign(ids,length//12,src)
            if out.tobytes()==expected:continue
            out[out==0]=0
            if out.tobytes()!=expected:return
            flag|=bit
        self.put("primitive",pos,length,b"",a,w,n//w,mesh,int(material),at_uv,flag)
        self.out[at_uv:at_uv+n_uv]=bytes(n_uv)
        self.gains["uv"]+=n_uv

    def glb(self,ref,lookup,blend=None,table=None):
        magic,version,total,n,kind=struct.unpack_from("<4sIII4s",self.src)
        require((magic,version,total,kind)==(b"glTF",2,len(self.src),b"JSON"),"Invalid GLB")
        header=json.loads(bytes(self.src[20:20+n]))
        begin=28+n
        seen=set()
        for obj in header["meshes"]:
            name=obj["name"]
            mesh=table.get(name) if table else None
            if mesh and mesh[4] is not None:
                materials=np.unique(array(blend,mesh[4],mesh[3],"<u4"))
            else:materials=(0,)
            for j,prim in enumerate(obj["primitives"]):
                views={}
                for tag,access in {"INDICES":prim["indices"],**prim["attributes"]}.items():
                    acc=header["accessors"][access]
                    i=acc["bufferView"]
                    if i in seen:continue
                    seen.add(i)
                    v=header["bufferViews"][i]
                    if acc.get("byteOffset",0) or "byteStride" in v:continue
                    pos=begin+v.get("byteOffset",0)
                    length=v["byteLength"]
                    word={5123:2,5125:4,5126:4}.get(acc["componentType"])
                    if word is None or length%word:continue
                    if length>=32 and self.share(pos,length,ref,lookup):continue
                    views[tag]=(pos,length,word)
                if ref is not None:continue
                if "INDICES" in views:self.delta(*views["INDICES"])
                if "NORMAL" in views:self.normals(*views["NORMAL"][:2])
                required={"INDICES","POSITION","TEXCOORD_0"}
                if required<=views.keys() and mesh and j<len(materials):
                    self.primitive(blend,mesh,materials[j],views)


def manifest(root):
    folder=root/"exchange"
    groups=([root/NATIVE],sorted((folder/"source").glob("*.blend")),
            [root/GLTF],sorted((folder/"individual").glob("*.glb")))
    ids={p.stem for p in groups[1]}
    require(ids and ids<={p.stem.removesuffix("_lod0") for p in groups[3]},"Unpaired assets")
    for paths in groups:
        for path in paths:
            require(path.is_file() and not path.is_symlink() and safe(path.relative_to(root).as_posix()),str(path))
    return groups


def compressed(z):
    params=[dict(id=lzma.FILTER_LZMA2,dict_size=32<<20,mf=lzma.MF_HC4,
                 nice_len=42,mode=lzma.MODE_NORMAL)]
    return lzma.LZMAFile(z,"wb",filters=params)


def pack(root,dest,revision):
    t0=time.monotonic()
    groups=manifest(root)
    hashes=expected(root)
    records=[]
    with ZipFile(dest,"x") as z:
        z.write(HERE/"restore.py","__main__.py")
        z.writestr("README.txt",readme(revision))
        reports={}
        for name in ATTACHMENTS:
            raw=(root/name).read_bytes()
            z.writestr(name,raw,compress_type=ZIP_DEFLATED)
            reports[name]=sha256(raw).hexdigest()
        native=np.memmap(root/NATIVE,mode="r",dtype="u1")
        glb=np.memmap(root/GLTF,mode="r",dtype="u1")
        table=None
        for group,paths,base in zip(GROUPS,groups,(None,native,None,glb)):
            if base is None:lookup={}
            gains=Counter()
            member=f"data/{group}.xz"
            with z.open(member,"w") as stream,compressed(stream) as dst:
                for path in paths:
                    buf=np.memmap(path,mode="r",dtype="u1")
                    row=File(buf)
                    if path.suffix==".blend":
                        current=row.blend(base,lookup)
                        if base is None:table=current
                    else:row.glb(base,lookup,native,table)
                    records.append(dict(name=path.relative_to(root).as_posix(),group=group,
                                        size=len(buf),sha256=sha256(buf).hexdigest(),steps=row.steps))
                    gains.update(row.gains)
                    dst.write(row.out)
                    del buf,row
            print(group,len(paths),z.getinfo(member).file_size,dict(gains),
                  round(time.monotonic()-t0,2),flush=True)
        require({i["name"]:i["sha256"] for i in records}==hashes,"File set or checksum differs from exchange")
        info=dict(format=VERSION,revision=revision,files=records,reports=reports)
        z.writestr("data/index.json.xz",lzma.compress(json.dumps(info,separators=(",",":")).encode(),preset=3))
    print(dest.name,len(records),dest.stat().st_size,round(time.monotonic()-t0,2),flush=True)

def expected(root):
    def read(name):return json.loads((root/"exchange"/name).read_bytes())
    meta=read("manifest.json")
    audit=read("verification.json")
    groups=meta["assets"]
    require(not audit["exceptions"] and audit["checkedPackages"]==len(groups)
            and set(groups)==set(audit["independentRereads"]),"Run exchange.py verify --all")
    require(audit["sourceTriangleCount"]==audit["glbTriangleCount"]==audit["importedTriangleCount"],
            "Triangle mismatch")
    values={NATIVE:meta["sourceHash"],GLTF:meta["glbHash"]}
    for name,r in groups.items():
        values["exchange/"+r["asset"]]=r["glbSha256"]
        if "source" in r:
            require("blendError_m" in audit["independentRereads"][name],"Missing Blender reread")
            values["exchange/"+r["source"]]=r["sourceSha256"]
        if "lod1" in r:
            values["exchange/"+r["lod1"]["path"]]=r["lod1"]["sha256"]
    return values


def readme(revision):
    return f"""NJU-3D · 南京大学浦口校区

保留 ZIP 不动，用带 NumPy 的 Python 3 从命令行还原至一个尚不存在的新目录。
python Pukou-models.zip Pukou
只需整校时，在命令末尾加 --main-only。实际文件名若有变化，请相应替换。
也可使用仓库内的 bundle/restore.py，对应源码提交为 {revision}。

Pukou.blend 为 Blender 4.5 整校场景。exchange/Pukou.glb 为整校交换场景。
exchange/source 是按本地原点保存的分栋 Blender 源件。
exchange/individual 是资产组 GLB。编号、变换、来源与碰撞盒见 exchange/manifest.json。
--main-only 仍含完整清单，分栋文件需按第一条命令另取新目录还原。
导出和回读记录都在 exchange。每个还原文件均经 SHA-256 校验，见 model-hashes.json。
格网 X 东 Y 北 Z 上，米制，相对高程。位置、尺度和建成年代的不确定性见仓库说明。
禁止将估算模型作为测绘、施工或通行依据。数据署名和许可见 NOTICE.txt。
""".encode("utf-8")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path,help="New model folder with raw .blend and verified exchange/")
    ap.add_argument("destination",type=Path)
    ap.add_argument("--scratch",type=Path,required=True,help="Parent folder for temporary restore")
    ap.add_argument("--revision",default="HEAD",help="Documented geometry source")
    opts=ap.parse_args()
    archive=opts.destination
    require(archive.suffix==".zip" and not archive.exists(),"Use a new .zip")
    stamp=archive.with_suffix(".verified.json")
    require(not stamp.exists(),"Verification record already exists")
    revision=subprocess.check_output(["git","rev-parse","--verify",opts.revision+"^{commit}"],
                                     cwd=HERE,text=True).strip()
    pack(opts.root,archive,revision)
    with tempfile.TemporaryDirectory(dir=opts.scratch,prefix="pukou-check-") as t:
        out=Path(t)/"campus"
        # Exercise the actual self-contained ZIP entry point and compare
        # the bytes written, independently of the encoder and recipe.
        subprocess.run([sys.executable,"-I",str(archive.resolve()),str(out)],check=True)
        result=json.loads((out/"model-hashes.json").read_bytes())
        files=expected(opts.root)
        require({r["name"]:r["sha256"] for r in result["files"]}==files,"Unexpected restored file")
        for name,digest in {**files,**result["reports"]}.items():
            with (out/name).open("rb") as stream:
                actual=sha256()
                while buf:=stream.read(4194304):actual.update(buf)
            require(actual.hexdigest()==digest,"Disk verification "+name)
    result.update(archive=archive.name,size=archive.stat().st_size,
                  sha256=sha256(archive.read_bytes()).hexdigest())
    with stamp.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2,ensure_ascii=False)
        out.write("\n")
    print(stamp,result["sha256"],flush=True)


if __name__=="__main__":main()
