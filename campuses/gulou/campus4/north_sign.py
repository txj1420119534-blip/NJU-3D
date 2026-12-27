"""Close only the converted inscription seams and retriangulate its flat caps.

This postprocess writes a separate North library. It never runs on the
historic façade, foliage, or the archive frames.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from north_audit import PREFIX, DETAILS, inspect, base, shoot
import model

LABEL = PREFIX+'inscription_04'
EPS = 1e-10


def area(face):
    if len(face.verts) != 3:
        return face.calc_area()
    a, b, c = (v.co for v in face.verts)
    return .5*(b-a).cross(c-a).length


def geometry(mesh):
    return dict(vertices=len(mesh.verts), tiny=sum(area(f)<EPS for f in mesh.faces),
                area_m2=sum(area(f) for f in mesh.faces), volume_m3=mesh.calc_volume(),
                open_edges=sum(e.is_boundary for e in mesh.edges),
                bad_edges=sum(not e.is_contiguous for e in mesh.edges))


def repair(mesh):
    positions = {tuple(v.co) for v in mesh.vertices}
    bm = bmesh.new()
    bm.from_mesh(mesh)
    before = geometry(bm)
    # The Blender font converter emits separate, coincident cap and rim vertices.
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    flips = 0
    while True:
        tiny = [f for f in bm.faces if area(f)<EPS]
        if not tiny:
            break
        if flips >= before['tiny']:
            raise ValueError('Unexpected number of degenerate faces')
        for f in tiny:
            if len(f.verts) != 3:
                raise ValueError('Unexpected non-triangle')
            edge = max(f.edges, key=lambda e:e.calc_length())
            other = next(t for t in edge.link_faces if t!=f)
            if len(other.verts)!=3 or area(other)<EPS:
                continue
            if not all(abs(v.co.y-f.verts[0].co.y)<1e-6 for v in other.verts):
                raise ValueError('Would cross a letter edge')
            if bmesh.utils.edge_rotate(edge, True):
                flips += 1
                break
        else:
            raise ValueError('No planar neighbour for a collapsed triangle')
    bm.normal_update()
    after = geometry(bm)
    if after['tiny'] or after['bad_edges'] or after['open_edges']:
        raise ValueError(after)
    for key in ('area_m2', 'volume_m3'):
        if abs(before[key]-after[key])>1e-7:
            raise ValueError((key, before[key], after[key]))
    if positions != {tuple(v.co) for v in bm.verts}:
        raise ValueError('Glyph outline changed')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.uv_layers.remove(mesh.uv_layers['UV0'])
    model.uv0(mesh)
    return dict(before=before, after=after, flips=flips, unique_positions_preserved=True)


def main(source, dest):
    dest.mkdir(exist_ok=False, parents=True)
    scene = shoot.load(source)
    poses = {o.name:shoot.pose(o) for o in scene.objects if o.type=='CAMERA'}
    report = repair(scene.objects[LABEL].data)
    target = dest/'north.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
    scene = shoot.load(target)
    if poses != {o.name:shoot.pose(o) for o in scene.objects if o.type=='CAMERA'}:
        raise ValueError('Camera drift')
    graph = bpy.context.evaluated_depsgraph_get()
    measurements = {key:inspect(scene.objects[PREFIX+key+'_04'], graph) for key in DETAILS}
    for key, m in measurements.items():
        if m['boundary_edges'] or m['tiny_face_ids'] or m['tiny_triangles']:
            raise ValueError((key, m))
    report.update(source_hash=hashlib.sha256(source.read_bytes()).hexdigest(),
                  sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                  cameras=list(poses), meshes=measurements, probes=base.verify())
    with (dest/'north.json').open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    main(args.source.resolve(), args.dest.resolve())
