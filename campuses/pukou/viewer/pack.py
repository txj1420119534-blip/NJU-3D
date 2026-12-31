"""Compile one offline HTML file. Geometry, controls and route are embedded."""
from base64 import b64encode
from pathlib import Path
import argparse
import json
import struct
import sys
import gzip

import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE)]+[str(HERE.parent/x) for x in ("models","survey")]
from forms import Part
from detail import distant_plant,distant_faces
from frame import shapes
from materials import MAT
from sun import direction
from elevation_layers import layers
from room_light import areas
from sheet_bounds import extents
import mesh_bytes

STYLES=["matte","grass","wall","alloy","glass","window","water","leaf","paver","beam","asphalt","wood","concrete","curtain","ceramic","courses"]


def far_tree(name):
    p=Part("veg",name,0)
    shade=int(name.split("_")[-3])
    tall=int(name.split("_")[-2])
    p.frustum(0,0,-.41,.289,.116,5.96,"bark",4)
    p.oval(0,0,6.36+tall*.89,3.44-tall,3.26-tall,3.47+tall*.42,
           f"leaf{shade}_2",7,4)
    return p


def web_scene(root,shots,walks,*,plain=False):
    scene=json.loads((root/"scene.json").read_text())
    body=bytearray()
    def append(array):
        offset=len(body)
        body.extend(array.tobytes())
        body.extend(bytes(-len(body)%4))
        return offset

    def add(key,group,v,f,m,instances,detail,far=False,plant=0):
        if len(f)==0:return
        # Attributes use a part-specific 16-bit range. No per-face colour merging
        # across material boundaries. Indexed sharing remains intact elsewhere.
        if m.min()<0 or m.max()>=len(materials):raise ValueError("Unknown material on "+key)
        # The fourth UNSIGNED_SHORT component already stores the full
        # palette ID. Use the same bit width when welding corners, or
        # material 256 aliases the next vertex on a shared edge.
        tokens=(f.astype(np.int64)<<16)|m.astype(np.int64)[:,None]
        codes,indices=np.unique(tokens,return_inverse=True)
        indices=indices.ravel()
        v=v[codes>>16].astype(float)
        lower=v.min(0)
        span=np.maximum(1e-5,v.max(0)-lower)
        attrib=np.c_[np.rint((v-lower)/span*65535),codes&65535].astype("<u2")
        itype=2 if len(v)<65536 else 4
        indices=indices.astype("<u2" if itype==2 else "<u4")
        corners=indices.reshape(f.shape)
        if (not np.array_equal(codes[corners]>>16,f)
                or np.any(attrib[corners,3]!=m[:,None])):
            raise ValueError("Corner or palette mismatch on "+key)
        instances=np.asarray(instances or [[0,0,0,0,1]],dtype=float)
        ins=np.c_[instances[:,:3],instances[:,4],np.cos(instances[:,3]),np.sin(instances[:,3])].astype("<f4")
        glazing=key.endswith("_glazing")
        if np.any(np.asarray(materials)[np.unique(m),3]==13)!=glazing:
            raise ValueError("Transparent panes require a separate glazing batch")
        if glazing and not np.all(np.asarray(materials)[np.unique(m),3]==13):
            raise ValueError("Opaque elements in curtain glass batch")
        low,wide=((None,None) if plant or far else distant_faces(key,group,v,corners,styles[m]))
        stored=np.concatenate([a for a in (indices,low,wide) if a is not None])
        desc=dict(name=key,group=group,views=detail,far=far,glazing=glazing,origin=lower.tolist(),span=span.tolist(),
                  v=append(attrib),nv=len(attrib),i=append(stored),ni=len(indices),word=itype,
                  inst=append(ins),n=len(ins))
        if low is not None:desc["nlo"]=len(low)
        if wide is not None:desc["nwide"]=len(wide)
        if plant:desc["plant"]=plant
        meshes.append(desc)

    materials=[[*bytes.fromhex(m["srgb"]),STYLES.index(m["style"])] for m in scene["materials"]]
    styles=np.array([m[3] for m in materials])
    if not 0<len(materials)<=65536:
        raise ValueError("Packed material index must fit the unsigned 16-bit key")
    meshes=[];grid={}
    with np.load(root/"meshes.npz",allow_pickle=False) as file:
        for part in scene["parts"]:
            k=part["key"];key=part["name"];group=part["group"];detail=0
            v=file[k+"v"];f=file[k+"f"];m=file[k+"m"];inst=part["instances"]
            if key=="land_terrain":
                # Keep all split triangles for display. The regular
                # navigation grid precedes the buried wall footings.
                dem=v[:scene["metadata"].get("terrain_nodes")]
                x,y,h=dem[0];step=float(dem[1,0]-x);nx=len(np.unique(dem[:,0]))
                # 0.5 mm in this local datum. Retain signed shorts and
                # choose a coarser unit for scenes above the present ridge.
                heights=dem[:,2].astype(float)
                peak=float(np.max(abs(heights)))
                if not np.isfinite(peak) or peak>32767:raise ValueError("Invalid walking elevations")
                scale=max(k for k in (1,10,100,500,1000,2000) if peak*k<=32767.)
                grid=dict(x=float(x),y=float(y),step=step,width=nx,height=len(dem)//nx,scale=scale,
                          offset=append(np.rint(heights*scale).astype("<i2")))
            if key=="xinghu_slopes":
                # The retaining wall rises above the DEM. Use the same
                # upward triangles as the visible bank for free walking.
                tr=v[f].astype(float)
                nz=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])[:,2]
                scene["metadata"]["xinghu"]["slopes"]=tr[nz>1e-6].reshape(-1,9).round(4).tolist()
            if group in ("grove","copse"):
                tree=far_tree(key)
                add(key+"_far",group,np.asarray(tree.vertices),np.asarray(tree.faces),np.asarray(tree.materials),
                    inst,0,True)
                if group=="copse":continue
                detail=1
            elif group in ("garden","bamboo","walkers","bikes","lighting"): detail=2
            # The gate aerial is above the software detail cut. Keep the
            # crosswalks with their asphalt even at wider viewing angles.
            elif key=="land_marks":detail=0
            elif part["detail"] and group not in ("hall","south","yuhui","teaching","octagon","star","siyuan","gym","sportAnnex","dining15","noticeGallery","lion"):
                detail=3
            # Keep the planted silhouettes. Leaf-tip ribbons are the highest geometric
            # frequency and are culled in the browser at all but architectural scale.
            if group=="grove":
                tri=v[f]
                size=np.max(np.ptp(tri,axis=1),axis=1)
                use=size>.37
                f=f[use];m=m[use]
            if key=="fences_wall":continue
            if group in ("land","city") and len(f)>5000:
                # Grid bins retain whole triangles, including shared boundary vertices.
                tile=192 if group=="land" else 480
                local=np.floor(v[f][:,:,:2].mean(1)/tile).astype(np.int32)
                cells=local[:,0]+128*local[:,1]
                # Keep the distant ground plane separate. A 17 km extent
                # in a local uint16 tile would lose the 1 cm street joins.
                if key=="city_hills":cells[-2:]=-30000
                for cell in np.unique(cells):
                    mask=cells==cell
                    add(key+"_"+str(int(cell)),group,v,f[mask],m[mask],inst,detail)
            else:
                tree=(distant_plant(key,v,f,m,scene["materials"]) if
                      inst and group not in ("grove","copse") else None)
                if tree:
                    sub,cut=tree
                    add(key+"_far",group,np.asarray(sub.vertices),np.asarray(sub.faces),
                        np.asarray(sub.materials),inst,0,True,cut)
                    add(key,group,v,f,m,inst,0,False,cut)
                else:add(key,group,v,f,m,inst,detail)
    stage=scene["metadata"].get("works")
    if stage:
        with np.load(root/stage["file"],allow_pickle=False) as file:
            add("october_screen","works",file["v"],file["f"],file["m"],[],0)
    vec=shapes()
    water=[[[round(x,2),round(y,2)] for x,y in vec[idx][1].exterior.coords]
           for idx in (1525414332,89782241,593198433,89782243)
           if (idx!=89782243 or not scene["metadata"].get("yun_water")) and
              (idx!=1525414332 or not scene["metadata"].get("xinghu")) and
              (idx not in (89782241,593198433) or not scene["metadata"].get("minghu"))]
    lake=scene["metadata"].pop("yun_water",None)
    if lake:water.append(lake["water"])
    if scene["metadata"].get("minghu"):
        # Preserve the grading under the small paths independently of the
        # coarser DEM. The actual support at the deck and kerb is analytic.
        import minghu
        lot=scene["metadata"]["minghu"]
        water.extend(lot["lakes"])
        x0,y0,x1,y1=lot["bounds"]
        u,v=np.meshgrid(np.arange(x0,x1+1.),np.arange(y0,int(y1)+1.))
        lot["grade"]=[u.shape[1],append(np.rint(minghu.profile(u,v)*1000).astype("<i2"))]
    outline=scene["metadata"].pop("outline",None) or vec[89782182][1].exterior.coords
    boundary=[[round(x,2),round(y,2)] for x,y in outline]
    data=dict(version=1,materials=materials,mesh=meshes,barriers=scene["barriers"],grid=grid,
              assets=scene["assets"],cameras=scene["cameras"],lanes=scene["lanes"],
              elevations=layers(scene,meshes),rooms=areas(scene),
              metadata=scene["metadata"],boundary=boundary,water=water,
              track=json.loads(shots.read_text()),triangles=scene["evaluated_triangles"])
    data["sheets"]=extents(data,body)
    if walks is None:
        sys.path.insert(0,str(HERE.parent))
        from walks import compose,audit
        walking=compose(scene,root)
        walking["obstacleCheck"]=audit(root,scene,walking)
    else:
        walking=json.loads(walks.read_text())
    if walking["obstacleCheck"]:raise ValueError("Check walking route conflicts")
    data["walking"]=walking
    data["suns"]=[direction(f"2026-09-24T{time}") for time in ("08:24","09:38","15:45")]
    if not plain:mesh_bytes.encode(body,data)
    js=json.dumps(data,ensure_ascii=False,separators=(",",":")).encode("utf8")
    buf=struct.pack("<I",len(js))+js+bytes(-len(js)%4)+bytes(body)
    print(len(meshes),"batches",sum(p["ni"]//3 for p in meshes),"packed unique triangles",
          len(buf),"uncompressed bytes")
    return b64encode(gzip.compress(buf,compresslevel=7,mtime=0)).decode("ascii")


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("shots",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--walks",type=Path)
    ap.add_argument("--plain",action="store_true",help="Skip lossless mesh preprocessing")
    a=ap.parse_args()
    payload=web_scene(a.root,a.shots,a.walks,plain=a.plain)
    template=(HERE/"view.html").read_text()
    out=template.replace("__STYLE__",(HERE/"viewer.css").read_text())
    out=out.replace("__COVERAGE__",(HERE/"coverage.js").read_text()).replace("__JS__",(HERE/"view.js").read_text())
    with a.out.open("x",encoding="utf-8") as f:f.write(out.replace("__DATA__",payload))
    print(a.out,a.out.stat().st_size,"bytes")


if __name__=="__main__":main()
