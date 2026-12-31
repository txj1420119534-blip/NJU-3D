"""Blender 4.5 GLB delivery, local .blend assets and clean-scene reimport.

This operates on the saved scene in a separate Blender process. The editable
campus is never overwritten by the simplified interchange materials.
"""
from __future__ import annotations
import argparse
import gc
import json
import hashlib
from pathlib import Path
from math import floor, radians, degrees, atan2
import sys
import struct
import time
import shutil

import bpy
import numpy as np
from mathutils import Matrix

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/"survey"),str(HERE)]
from glbcheck import package
from frame import grid,ANGLE,dump,load


def fingerprint(path):
    d=hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda:f.read(1<<20),b""):d.update(part)
    return d.hexdigest()


def elements(objects):
    meshes=[o for o in objects if o.type=="MESH"]
    ntri=0;lo=np.full(3,np.inf);hi=-lo.copy();mats=set();cache={}
    for o in meshes:
        mesh=o.data
        if mesh.name not in cache:
            vertices=np.empty(len(mesh.vertices)*3,dtype="f4")
            mesh.vertices.foreach_get("co",vertices)
            cache[mesh.name]=(vertices.reshape(-1,3),len(mesh.polygons))
        v,n=cache[mesh.name]
        matrix=np.asarray(o.matrix_world)
        p=v@matrix[:3,:3].T+matrix[:3,3]
        lo=np.minimum(lo,p.min(0));hi=np.maximum(hi,p.max(0))
        ntri+=n
        mats.update(m.name for m in mesh.materials if m)
    assert np.isfinite(lo).all() and np.isfinite(hi).all()
    return dict(meshes=len(meshes),prototypes=len(cache),bounds=[lo.tolist(),hi.tolist()],
                triangles=ntri,materials=sorted(mats))


def material_copy(data):
    output=[]
    for mat in data:
        if not mat.use_nodes:continue
        node=mat.node_tree.nodes.get("Principled BSDF")
        if node is None:continue
        base=list(mat.diffuse_color)
        rough=node.inputs["Roughness"].default_value
        metal=node.inputs["Metallic"].default_value
        beam=node.inputs["Emission Strength"].default_value
        # Remove procedural texture branches from the interchange copy only.
        for other in list(mat.node_tree.nodes):
            if other.type not in ("BSDF_PRINCIPLED","OUTPUT_MATERIAL"):mat.node_tree.nodes.remove(other)
        if not node.outputs[0].is_linked:
            mat.node_tree.links.new(node.outputs[0],mat.node_tree.nodes["Material Output"].inputs["Surface"])
        alpha=mat.get("alpha_interchange",1.)
        if alpha<1:
            mat.surface_render_method="BLENDED"
            node.inputs["Alpha"].default_value=alpha
            base[3]=alpha
        node.inputs["Base Color"].default_value=base
        node.inputs["Transmission Weight"].default_value=0
        node.inputs["Coat Weight"].default_value=0
        mat.use_backface_culling=False
        output.append(dict(id=mat.name,baseColorLinear=base,roughness=rough,metallic=metal,
                           emissiveStrength=beam,transmission=0,alpha="BLEND" if alpha<1 else "OPAQUE",doubleSided=True))
    return output


def select_export(objects,path):
    if path.exists():raise FileExistsError(path)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:o.select_set(True)
    bpy.context.view_layer.update()
    status=bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",export_yup=True,
        export_cameras=False,export_lights=False,export_animations=False,export_extras=True,
        export_materials="EXPORT",export_texcoords=True,export_normals=True,use_selection=True,
        export_apply=False)
    if "FINISHED" not in status or path.stat().st_size<1024:raise RuntimeError(path)
    print("Exported",path.name,path.stat().st_size,flush=True)


def part_library(root,folder,notice,*,compress=True):
    # Save a proper local scene for isolated editing in Blender. Appending the
    # library collection also works. Restore the campus pivot before moving on.
    previous=root.location.copy()
    col=root.users_collection[0]
    local=bpy.data.scenes.new(root["asset_id"]+" local")
    local.unit_settings.system="METRIC";local.unit_settings.scale_length=1
    local["original_grid_translation"]=list(previous)
    local["orientation"]="Campus grid, metres. Local XY pivot, retain Z datum"
    local.collection.children.link(col)
    root.location=(0,0,0)
    bpy.context.view_layer.update()
    file=folder/(root["asset_id"]+".blend")
    bpy.data.libraries.write(str(file),{local,notice},fake_user=False,compress=compress)
    root.location=previous
    local.collection.children.unlink(col)
    bpy.data.scenes.remove(local)
    # Inspect the serialized library index before moving to the next part.
    # The independent Blender reread later checks full geometry.
    with bpy.data.libraries.load(str(file),link=False) as (source,_):
        if not source.scenes or not source.meshes:raise ValueError(file)
    gc.collect()
    return file


def readback(file,expected,local=False):
    translation=np.asarray(expected["localToGrid"])[:3,3] if local else (0.,0.,0.)
    gc.collect()
    result=package(file,expected,translation)
    gc.collect()
    print("Read back",file.name,result["evaluated_triangles"],result["maxGridError_m"],flush=True)
    return result


def export(root,out,subset,*,compress=True):
    out.mkdir(parents=True,exist_ok=False)
    (out/"individual").mkdir();(out/"source").mkdir()
    scene=load(root/"scene.json")
    path=root/"Pukou.blend"
    before=fingerprint(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    full=bpy.context.scene
    assert abs(full.unit_settings.scale_length-1)<1e-6
    assets=scene["assets"]
    keys=subset or list(assets)
    roots={key:bpy.data.objects[assets[key]["id"]] for key in keys}
    notice=bpy.data.texts["NOTICE.txt"]
    dossier={}
    for key,r in roots.items():
        a=assets[key]
        children=[r,*r.children_recursive]
        info=elements(children)
        x,y,z=r.location
        info.update(dict(id=a["id"],name=a["title"],classification=a["kind"],
                         localToGrid=[list(row) for row in r.matrix_world],
                         forwardWorking="entry generally -Y, verify individual orientations",
                         tile=[floor(x/128),floor(y/128)],ref=a["ref"],confidence=a["confidence"],
                         instances=[dict(name=o.name,mesh=o.data.name,matrix=[list(row) for row in o.matrix_local])
                                    for o in children if o.type=="MESH"]))
        info["collision"]=[]
        for kind,u,v,w,d,h0,height,angle in scene["barriers"]:
            if kind!=key:continue
            gx,gy=grid(u,v)
            info["collision"].append(dict(center=[gx,gy,h0+height/2],size=[w,d,height],
                                           zRotationRad=angle+radians(ANGLE)))
        if a["kind"] in ("bld","prop") and key!="fences":
            file=part_library(r,out/"source",notice,compress=compress)
            info["source"]=str(file.relative_to(out))
            info["sourceSha256"]=fingerprint(file)
        dossier[key]=info
    # Source libraries keep the richer Cycles node trees and the actual unit scale.
    bpy.context.view_layer.update()
    materials=material_copy(bpy.data.materials)
    all_objects=[]
    for key,r in roots.items():all_objects.extend([r,*r.children_recursive])
    reference=elements(all_objects)
    combined=out/"Pukou.glb"
    select_export(all_objects,combined)
    stream_info={"campus":readback(combined,reference)}
    for key,r in roots.items():
        obj=[r,*r.children_recursive]
        loc=r.location.copy();r.location=(0,0,0)
        bpy.context.view_layer.update()
        file=out/"individual"/(assets[key]["id"]+"_lod0.glb")
        select_export(obj,file)
        stream_info[key]=readback(file,dossier[key],True)
        dossier[key]["asset"]=str(file.relative_to(out))
        dossier[key]["glbSha256"]=fingerprint(file)
        r.location=loc
        bpy.context.view_layer.update()
    if "hall" in roots:
        r=roots["hall"];loc=r.location.copy();r.location=(0,0,0)
        bpy.context.view_layer.update()
        slim=[r,*[o for o in r.children_recursive if o.get("detail")==0]]
        file=out/"individual"/(assets["hall"]["id"]+"_lod1.glb")
        select_export(slim,file)
        dossier["hall"]["lod1"]=dict(path=str(file.relative_to(out)),geometry=elements(slim),
                                     omission="lettering, interior finishes and internal partitions")
        stream_info["hall_lod1"]=readback(file,dossier["hall"]["lod1"]["geometry"])
        dossier["hall"]["lod1"]["sha256"]=fingerprint(file)
        r.location=loc
    assert before==fingerprint(path)
    report=dict(blender=bpy.app.version_string,sourceHash=before,glbHash=fingerprint(combined),
                workingToGridDeg=ANGLE,gridOrigin=scene["metadata"]["origin"],gridCRS="EPSG:32650",
                vertical="Relative to the science hall threshold only",
                axes=dict(source="XYZ = grid East North Up, metres",glTF="X Z -Y, metres",
                          unity="X Z Y, metres",ue5="100*(Y X Z), centimetres"),
                localConvention="Individual packages subtract grid translation only. Retain root rotation.",
                lod="LOD0 full detail. Hall LOD1 strips interiors and lettering. No production engine claim.",
                collisionConvention="Grid-space boxes in metres, positive yaw counterclockwise around +Z",
                sourceGeometry=reference,assets=dossier,materials=materials)
    dump(out/"manifest.json",report)
    dump(out/"initial-readback.json",stream_info)
    shutil.copyfile(root/"NOTICE.txt",out/"NOTICE.txt")
    print("Manifest",len(dossier),"assets",reference["triangles"],"triangles",flush=True)


def inspect_glb(path):
    with path.open("rb") as f:
        magic,version,size,jsize,chunk=struct.unpack("<4sIII4s",f.read(20))
        if magic!=b"glTF" or version!=2 or size!=path.stat().st_size or chunk!=b"JSON":raise ValueError(path)
        d=json.loads(f.read(jsize))
    assert not d.get("cameras") and not d.get("animations")
    assert all("uri" not in b for b in d["buffers"]) and not d.get("images")
    tri=0
    for node in d["nodes"]:
        if "mesh" in node:
            for primitive in d["meshes"][node["mesh"]]["primitives"]:
                assert "POSITION" in primitive["attributes"] and "NORMAL" in primitive["attributes"]
                assert "TEXCOORD_0" in primitive["attributes"] and "material" in primitive
                assert primitive.get("mode",4)==4
                tri+=d["accessors"][primitive["indices"]]["count"]//3
    return d,tri


def fresh(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gc.collect()
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(path)):
        raise RuntimeError(path)
    bpy.context.view_layer.update()
    return elements(bpy.context.scene.objects)


def verify(folder,full=False):
    manifest=load(folder/"manifest.json")
    source=manifest["sourceGeometry"];assets=manifest["assets"]
    file=folder/"Pukou.glb"
    if fingerprint(file)!=manifest["glbHash"]:raise RuntimeError("changed GLB")
    d,total=inspect_glb(file)
    pivots={o["name"]:o for o in d["nodes"] if "name" in o}
    error=0.;exceptions=[]
    for key,asset in assets.items():
        node=pivots[asset["id"]]
        x,y,z=np.asarray(asset["localToGrid"])[:3,3]
        error=max(error,float(np.max(np.abs(np.array(node.get("translation",[0,0,0]))-[x,z,-y]))))
        path=folder/asset["asset"]
        if fingerprint(path)!=asset["glbSha256"]:raise RuntimeError("changed "+key)
        _,n=inspect_glb(path)
        if n!=asset["triangles"]:exceptions.append([key,n,asset["triangles"]])
    del d,pivots
    result=fresh(file)
    errors={}
    for key,a in assets.items():
        pivot=bpy.data.objects.get(a["id"])
        if not pivot:
            exceptions.append([key,"missing pivot"]);continue
        if len(pivot.children_recursive)!=a["meshes"]:
            exceptions.append([key,"hierarchy",len(pivot.children_recursive),a["meshes"]])
        obs=elements(pivot.children_recursive)
        errors[key]=float(np.max(np.abs(np.array(obs["bounds"])-a["bounds"])))
    maximum=max(errors.values())
    tested={}
    representatives=("hall","star","south","siyuan","yuhui","teaching","gym","dining15",
                     "home19","room109","atelier")
    for key in (assets if full else representatives):
        if key not in assets:continue
        rec=assets[key];path=folder/rec["asset"]
        local=fresh(path)
        target=np.asarray(rec["bounds"])-np.asarray(rec["localToGrid"])[:3,3]
        err=float(np.max(np.abs(target-local["bounds"])))
        tested[key]=dict(error_m=err,triangles=local["triangles"])
        if err>.001 or local["triangles"]!=rec["triangles"]:exceptions.append([key,"local",err])
        if "source" in rec:
            if "sourceSha256" in rec and rec["sourceSha256"]!=fingerprint(folder/rec["source"]):
                exceptions.append([key,"source hash"])
            bpy.ops.wm.open_mainfile(filepath=str(folder/rec["source"]),load_ui=False,use_scripts=False)
            bpy.context.view_layer.update()
            blend=elements(bpy.context.scene.objects)
            err2=float(np.max(np.abs(target-blend["bounds"])))
            tested[key]["blendError_m"]=err2
            if err2>.001 or blend["triangles"]!=rec["triangles"]:exceptions.append([key,"local source",err2])
        print("Clean scene",key,tested[key],flush=True)
        gc.collect()
    if "hall" in assets:
        obj=assets["hall"]["lod1"]
        if "sha256" in obj and fingerprint(folder/obj["path"])!=obj["sha256"]:
            exceptions.append(["hall","lod1 hash"])
        lod=fresh(folder/obj["path"])
        if lod["triangles"]!=obj["geometry"]["triangles"]:exceptions.append(["hall","lod1 triangle count"])
        tested["hall"]["lod1"]=lod["triangles"]
    metrics=dict(axisMax_m=error,sourceTriangleCount=source["triangles"],glbTriangleCount=total,
                 importedTriangleCount=result["triangles"],importedMeshes=result["meshes"],
                 materials=len(result["materials"]),preExportMaterials=len(source["materials"]),
                 maxAssetBoundsError_m=maximum,perAssetError_m=errors,independentRereads=tested,
                 exceptions=exceptions,checkedPackages=len(assets),tolerance_m=.001)
    dump(folder/"verification.json",metrics)
    print(json.dumps({k:v for k,v in metrics.items() if k!="perAssetError_m"},ensure_ascii=False))
    if (error>.001 or maximum>.001 or total!=source["triangles"] or result["triangles"]!=total
            or len(result["materials"])!=len(source["materials"]) or exceptions):
        raise RuntimeError("Asset exchange needs review")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("mode",choices=("export","verify"))
    ap.add_argument("root",type=Path)
    ap.add_argument("output",nargs="?",type=Path)
    ap.add_argument("--only",nargs="+")
    ap.add_argument("--all",action="store_true",help="Reimport every single GLB and editable source")
    ap.add_argument("--raw-blend",action="store_true",
                    help="Leave the editable sources uncompressed for solid archiving")
    a=ap.parse_args()
    if a.mode=="export":
        if a.output is None:ap.error("supply output directory")
        export(a.root.resolve(),a.output.resolve(),a.only,compress=not a.raw_blend)
    else:
        if a.raw_blend:ap.error("--raw-blend applies to export")
        verify(a.root.resolve(),a.all)
