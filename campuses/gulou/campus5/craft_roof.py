"""Two fixed photographic tests. Read only, never edit the asset libraries."""
import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'campus'), str(ROOT/'campus4')]
import shoot
import north_match as ref

PREFIX = 'gulou_bld_north_01_towerroof_'


def roof(scene):
    # Mesh coordinates are local to each batch. Recover actual positions.
    out = {}
    for obj in scene.objects:
        if obj.type!='MESH' or not obj.name.startswith(PREFIX):
            continue
        points = np.empty((len(obj.data.vertices), 3), 'f')
        obj.data.vertices.foreach_get('co', points.ravel())
        m = np.array(obj.matrix_world)
        out[obj.name[len(PREFIX):]] = points @ m[:3,:3].T + m[:3,3]
    return out


def base_span(scene, arrays):
    # Same corner pair, measurement plane and image dimensions as study/viewpoints.
    scene.render.resolution_x, scene.render.resolution_y = 1080,699
    cam = scene.objects['archive']
    u = []
    for side, sign in (('w',-1), ('e',1)):
        pts = arrays[side+'_slate']
        top = pts[np.isclose(pts[:,2],30.513,atol=.0001,rtol=0)]
        edge = top[np.isclose(sign*top[:,0],(sign*top[:,0]).max(),atol=.0001,rtol=0)]
        if len(edge)!=2:
            raise ValueError('Ridge end landmarks')
        u.append(np.mean([1080*world_to_camera_view(scene,cam,Vector(x)).x for x in edge]))
    return float(u[1]-u[0])


def verify(old,new,fit,dest,preview):
    if not fit.is_file():
        raise FileNotFoundError('Fit the fourth-round autumn photo first with north_match.py')
    pose = json.loads(fit.read_text())['camera']
    dest.mkdir(parents=True,exist_ok=False)
    a = shoot.load(old)
    v4 = roof(a)
    previous = base_span(a,v4)
    b = shoot.load(new)
    v5 = roof(b)
    latest = base_span(b,v5)
    differences = {k:v5[k]-v4[k] for k in v4}
    delta = np.concatenate(list(differences.values()))
    if np.max(abs(delta[:,1:]))>1e-5 or np.max(abs(differences['s_red']))>1e-5:
        raise ValueError('Unexpected height, depth or star displacement')
    first = ref.project(pose)
    measured = []
    probe = ref.XYZ.copy()
    # Transfer the nominal scroll centres separately from the plinth edges.
    # Use only displacement at nearby vertices on the transverse ridge.
    for side in ('w','e'):
        j = list(ref.ROWS).index('cross_'+side)
        pts = v4[side+'_tile']
        neighbourhood = (np.linalg.norm(pts-ref.XYZ[j],axis=1)<.28) & (np.abs(pts[:,0])>2.435)
        dx = differences[side+'_tile'][neighbourhood,0]
        if not dx.size or np.ptp(dx) > .001:
            raise ValueError('Ambiguous displacement at scroll centre')
        measured.append(dict(side=side, n=int(dx.size), mean_dx_m=float(dx.mean())))
        probe[j,0] += dx.mean()
    original = ref.XYZ
    try:
        ref.XYZ = probe
        after = ref.project(pose)
    finally:
        ref.XYZ = original
    report = dict(
        archive_plinth_px=dict(photo_approx=155, prior=previous, current=latest),
        autumn_scroll_px=dict(photo_approx=135, prior=float(first[-3,0]-first[-4,0]),
                              current=float(after[-3,0]-after[-4,0])),
        neighbouring_vertices=measured,
        max_change_m=np.max(np.abs(delta),axis=0).tolist(),
        unchanged_star_tip_m=float(np.max(abs(differences['s_red']))),
        tested_vertices=int(len(delta)), shifted_over_1mm=int(np.sum(abs(delta[:,0])>.001)))
    with (dest/'roof.json').open('x') as stream:
        json.dump(report,stream,indent=2)
        stream.write('\n')
    if preview:
        b.render.threads_mode='FIXED'
        b.render.threads=1
        b.cycles.use_denoising=True
        shoot.render(b,dest,'archive',540,3)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('old','new','fit','dest'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--preview',action='store_true')
    args = cli.parse_args()
    verify(**vars(args))
