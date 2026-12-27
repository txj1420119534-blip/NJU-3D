"""Standalone context checks. The temporary ground/water are never saved into the library."""
from pathlib import Path
import sys
import json
import resource
import time
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import Batch, MATERIALS
from surface import finish


def run(lib,site,out,width,samples,names):
    bpy.ops.wm.open_mainfile(filepath=str(lib),load_ui=False,use_scripts=False)
    s = bpy.context.scene
    out.mkdir(parents=True,exist_ok=False)
    ground = json.loads(site.read_text())
    finish('review','b7b1a6',.56,0.,.18)
    finish('pool','627c7c',.083,.81,0.)
    for k,mat,h in (('land','review',-.035),('water','pool',-.66)):
        g = Batch()
        g.patch(mat,ground[k],-1.2,h)
        g.finish(k,'Review context')
        bpy.data.objects['xianlin_bld_duxia_01_'+k].rotation_euler.z=0
    # Soft north-sky gradient, with pale horizon.
    tree = s.world.node_tree
    tex = tree.nodes.new('ShaderNodeTexCoord')
    sep = tree.nodes.new('ShaderNodeSeparateXYZ')
    col = tree.nodes.new('ShaderNodeValToRGB')
    tree.links.new(tex.outputs['Normal'],sep.inputs[0])
    tree.links.new(sep.outputs['Z'],col.inputs[0])
    for e,t,rgb in zip(col.color_ramp.elements,(.06,.91),((1.,1.15,1.45),(.27,.52,1.12))):
        e.position = t
        e.color = (*rgb,1)
    tree.links.new(col.outputs[0],tree.nodes['Background'].inputs[0])
    s.cycles.samples=samples
    s.cycles.sample_clamp_indirect=6
    s.cycles.max_bounces=5
    s.cycles.diffuse_bounces=2
    s.cycles.glossy_bounces=3
    s.cycles.seed=2009
    s.render.threads_mode='FIXED'
    s.render.threads=1
    s.render.resolution_x=width
    for key in names:
        if key.startswith('@'):
            fr=json.loads((lib.parent/'walk.json').read_text())['frames'][int(key[1:])-1]
            from mathutils import Vector
            cam=s.objects['xl_dx_entrance']
            cam.location=fr['eye']
            cam.rotation_euler=(Vector(fr['aim'])-cam.location).to_track_quat('-Z','Y').to_euler()
            cam.data.lens=fr['lens']
            s.camera=cam
        else:
            s.camera = s.objects['xl_dx_'+key]
            if s.camera.type != 'CAMERA':
                raise ValueError('Expected a camera '+key)
        s.render.resolution_y=round(width*(9/16 if key.startswith('@') else .75 if key in ('south','front','air') else 2/3))
        interior=key in ('books','counter','return','canyon','aisle','loft','desk','overlook','reading','upper')
        s.view_settings.exposure=-.34 if interior else -.13
        s.render.filepath=str(out/(key+'.png'))
        start=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        report=dict(key=key,seconds=round(time.perf_counter()-start,3),
                    peak_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,3),
                    samples=samples,size=[width,s.render.resolution_y],exposure=s.view_settings.exposure)
        (out/(key+'.json')).write_text(json.dumps(report,indent=1))


if __name__=='__main__':
    run(*[Path(x).resolve() for x in sys.argv[1:4]],*map(int,sys.argv[4:6]),sys.argv[6:])
