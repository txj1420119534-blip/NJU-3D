"""Read-only checks of the assembled North 04. Optional archive sightline preview."""
import argparse
import hashlib
import json
from math import radians, tan
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

GULOU = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(GULOU / directory) for directory in ('campus', 'study', 'court')]
import north as base
import shoot

DETAILS = ('portal', 'hall', 'inscription', 'drums', 'coffers', 'screens', 'stairs')
PREFIX = 'gulou_bld_north_'


def inspect(ob, graph):
    mesh = ob.data
    uv = mesh.uv_layers.get('UV0')
    if not uv or len(uv.data) != len(mesh.loops):
        raise ValueError(ob.name+' has no complete UV0')
    bm = bmesh.new()
    bm.from_mesh(mesh)
    border = sum(e.is_boundary for e in bm.edges)
    bm.free()
    return dict(triangles=len(mesh.loop_triangles),
                evaluated_triangles=len(ob.evaluated_get(graph).data.loop_triangles),
                faces=len(mesh.polygons), uv_loops=len(uv.data), boundary_edges=border,
                tiny_face_ids=[p.index for p in mesh.polygons if p.area < 1.e-10],
                tiny_triangles=sum(tri.area < 1.e-10 for tri in mesh.loop_triangles))


def preview(scene, dest, width, samples):
    # Match the view direction of the 2019 footage, not a metric registration.
    camera = scene.objects['passage'].copy()
    camera.data = camera.data.copy()
    camera.location = (0, -9.80, 2.42)
    camera.name = 'Archive'
    camera['aspect'] = 16/9
    camera.data.lens = 21
    camera.rotation_euler = Vector((0, 1, tan(radians(13)))).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(camera)
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    scene.cycles.use_denoising = True
    shoot.render(scene, dest, camera.name, width, samples)


def check(source, dest, width, samples):
    dest.mkdir(exist_ok=False, parents=True)
    scene = shoot.load(source)
    graph = bpy.context.evaluated_depsgraph_get()
    details = {label:inspect(scene.objects[PREFIX+label+'_04'], graph) for label in DETAILS}
    probes = base.verify()
    # Report geometry defects instead of dropping them from the film library.
    flags = [name for name, metrics in details.items() if metrics['tiny_face_ids']
             or metrics['boundary_edges'] or metrics['tiny_triangles']]
    report = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  meshes=details, inspect_before_export=flags, probes=probes)
    with (dest/'north-audit.json').open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')
    print('Review before export:', flags, flush=True)
    if width:
        preview(scene, dest, width, samples)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--width', type=int, default=0, help='Set to 440 to render the archive sightline')
    parser.add_argument('--samples', type=int, default=4)
    args = parser.parse_args()
    check(args.source.resolve(), args.dest.resolve(), args.width, args.samples)
