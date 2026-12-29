"""Optional FBX handoff for selected buildings. Run in Blender's Python.

Read only the verified editable source libraries in exchange/. Their meshes
are already triangulated. Retain the static root, local orientation, UV0,
metric dimensions and material slots. No imported runtimes or animations.
"""
import argparse
import gc
from pathlib import Path
import shutil
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from exchange import elements, fingerprint, load, dump, material_copy


def snapshot():
    bpy.context.view_layer.update()
    data={}
    objects=bpy.context.scene.objects
    nodes={o.name:o.parent.name if o.parent else None for o in objects}
    for obj in objects:
        if obj.type!="MESH":continue
        m=obj.data
        pts=np.empty((len(m.vertices),3),np.float32)
        m.vertices.foreach_get("co",pts.ravel())
        mat=np.asarray(obj.matrix_world)
        points=pts@mat[:3,:3].T+mat[:3,3]
        if not np.isfinite(points).all() or not len(m.uv_layers):
            raise ValueError("Expected finite vertices and UV0 in "+obj.name)
        tri=np.empty((len(m.loop_triangles),3),np.int32)
        m.loop_triangles.foreach_get("vertices",tri.ravel())
        # Match triangle corners in order, not merely an aggregate AABB.
        uv=np.empty((len(m.loops),2),np.float32)
        m.uv_layers.active.data.foreach_get("uv",uv.ravel())
        if not np.isfinite(uv).all() or len(uv)!=tri.size:
            raise ValueError("Only triangulated finite UVs are supported")
        corners=np.empty((len(m.loops),3),np.float32)
        m.corner_normals.foreach_get("vector",corners.ravel())
        normals=corners@np.linalg.inv(mat[:3,:3])
        norms=np.linalg.norm(normals,axis=1)
        if min(norms)<1.e-5:raise ValueError("Degenerate normals")
        normals/=norms[:,None]
        # The selected architecture is intentionally flat-shaded per face.
        # Rebuilding face normals on import avoids quantized custom loops.
        smooth=np.empty(len(m.polygons),np.bool_)
        m.polygons.foreach_get("use_smooth",smooth)
        if smooth.any():raise ValueError("This preset requires per-face shading: "+obj.name)
        data[obj.name]=(points[tri.reshape(-1)],uv,normals)
    return nodes,data,elements(objects)


def emit(directory,item,output):
    file=directory/item["source"]
    source_hash=fingerprint(file)
    if "sourceSha256" in item and source_hash!=item["sourceSha256"]:raise ValueError(file)
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    names,before,base=snapshot()
    target=np.asarray(item["bounds"])-np.asarray(item["localToGrid"])[:3,3]
    if np.max(np.abs(target-base["bounds"]))>.001:raise ValueError("Local frame mismatch")
    material_copy(bpy.data.materials)
    path=output/(item["id"]+"_lod0.fbx")
    if path.exists():raise FileExistsError(path)
    result=bpy.ops.export_scene.fbx(filepath=str(path),object_types={"MESH","EMPTY"},
              bake_anim=False,apply_unit_scale=True,axis_forward="-Z",axis_up="Y",
              mesh_smooth_type="FACE",use_triangles=False,use_custom_props=True)
    if "FINISHED" not in result or not path.stat().st_size:raise RuntimeError(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "FINISHED" not in bpy.ops.import_scene.fbx(filepath=str(path),use_custom_normals=False):
        raise RuntimeError(path)
    roots,after,reopened=snapshot()
    if names!=roots or set(before)!=set(after):raise ValueError("Changed hierarchy")
    errors=np.zeros(3)
    for label,source in before.items():
        check=after[label]
        if [x.shape for x in source]!=[x.shape for x in check]:raise ValueError("Corner count")
        pos=np.abs(check[0]-source[0]).max()
        uv=np.abs(check[1]-source[1]).max()
        angle=np.degrees(np.arccos(np.sum(source[2]*check[2],axis=1).clip(-1,1))).max()
        if angle>.12:print("Review normals",label,angle,flush=True)
        errors=np.maximum(errors,(pos,uv,angle))
    upper=np.max(np.abs(target-reopened["bounds"]))
    if (reopened["triangles"]!=item["triangles"] or base["materials"]!=reopened["materials"]
            or errors[0]>.001 or errors[1]>.0001 or errors[2]>.35 or upper>.001):
        raise ValueError((path.name,"reimport outside tolerances",errors,upper))
    if fingerprint(file)!=source_hash:raise ValueError("Source file modified")
    return dict(path=path.name,sha256=fingerprint(path),sourceSha256=source_hash,
                localToGrid=item["localToGrid"],meshes=len(before),hierarchy=len(roots),
                triangles=item["triangles"],materialNames=len(base["materials"]),
                maxBoundsError_m=float(upper),maxCornerError_m=float(errors[0]),
                maxUVError=float(errors[1]),maxCornerNormalDegrees=float(errors[2]))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("exchange",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("names",nargs="+")
    args=ap.parse_args()
    src=args.exchange.resolve(strict=True)
    directory=args.out.resolve()
    directory.mkdir(parents=True,exist_ok=False)
    data=load(src/"manifest.json")
    report=dict(blender=bpy.app.version_string,axisForward="-Z",axisUp="Y",applyUnitScale=True,
                meshSmoothType="FACE",importCustomNormals=False,
                parentManifestSha256=fingerprint(src/"manifest.json"),
                scope="Blender round-trip. No production materials, engine import or collision guarantee.",
                assets={})
    for key in args.names:
        details=emit(src,data["assets"][key],directory)
        report["assets"][key]=details
        print(key,details["triangles"],details["maxCornerError_m"],flush=True)
        gc.collect()
    dump(directory/"fbx-check.json",report)
    shutil.copyfile(src/"NOTICE.txt",directory/"NOTICE.txt")


if __name__=="__main__":
    main()
