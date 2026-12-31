"""Low-memory studies at the base of North.

A distance-limited preview only. Reuse the original camera, lights and
wall. Omit remote geometry outside the box. The source is read-only.
The matched control uses the previous stone in the same wall.
"""
from pathlib import Path
import argparse
import sys
import bpy
from mathutils import Matrix,Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import corner6 as joint
from stoneplate6 import sha,save_json
from portico6 import setup,mem


def local_basis(ob):
    """Linked collection children can still have an identity world cache."""
    if ob.constraints or ob.parent and ob.parent_type!='OBJECT':
        raise ValueError('Evaluate non-static dependencies first')
    if ob.parent:
        return local_basis(ob.parent)@ob.matrix_parent_inverse@ob.matrix_basis
    return ob.matrix_basis


def bounds(ob):
    xy=local_basis(ob)
    centre=Vector(joint.die.REGISTER)
    if ob.type in ('LIGHT','EMPTY'):return None
    points=np.array([xy@Vector(v)-centre for v in ob.bound_box])
    if not np.any(np.ptp(points,axis=0)>0):return None
    return [points.min(axis=0),points.max(axis=0)]


def section(actor):
    source=actor.instance_collection
    if source.instance_offset.length>1.e-6 or actor.library:
        raise ValueError('Expected an editable wrapper')
    stage=bpy.data.collections.new('Lens test | SW')
    for ob in source.all_objects:
        if ob.instance_collection:raise ValueError('Nested '+ob.name)
        box=bounds(ob)
        if (not ob.get(joint.NEW) and box is not None and
                (np.any(box[0]>[14.,8.,11.]) or np.any(box[1]<[-6.,-6.,-3.]))):
            continue
        stage.objects.link(ob)
    names=sorted(ob.name for ob in stage.objects)
    if ('Garden_Ivy_Wing_-1' not in names or 'Garden_Ivy_Tower' in names or
       not any(name.endswith('_south_brick') for name in names)):
        raise ValueError('Cropped the wrong wing')
    actor.instance_collection=stage
    bpy.context.view_layer.update()
    print('Objects in the wall',len(names),'of',len(source.all_objects),mem(),flush=True)
    return names


def research(o):
    name=joint.PORCH if o.old else 'Gulou-Crown'
    record=joint.source(o.file,'portico' if o.old else 'crown')
    if o.file.stem!=name:raise ValueError(('Choose',name))
    bpy.ops.wm.open_mainfile(filepath=str(o.file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    bpy.context.view_layer.update()
    tower=joint.one(sc.objects,joint.NORTH)
    reference=joint.source(o.file.parent/'Gulou-Crown.blend','crown')['inspection']
    guide=tower.matrix_world@Matrix.Translation(Vector(joint.die.REGISTER))
    if not np.allclose(guide,reference['pose'],rtol=0,atol=1.e-6):
        raise ValueError('Datum')
    if o.old:joint.more_cameras(sc,guide,9)
    names=section(tower)
    if o.old==('SW | North · 1919' in names):raise ValueError('Wrong stone')
    frames={m.camera['gulou_plate']:m.frame for m in sc.timeline_markers}
    if not o.out:return
    o.out.mkdir()
    setup(sc,o.width,o.samples,o.threads,sc.view_settings.exposure)
    shots={}
    for k in o.names:
        pose=reference['cameras'][k]
        sc.frame_set(frames[k])
        cam=sc.camera
        if (cam['gulou_plate']!=k or pose['lens']!=cam.data.lens or
            not np.allclose(cam.matrix_world,pose['matrix'],atol=1.e-5,rtol=0)):
            raise ValueError(('Unmatched camera',k))
        path=o.out/(k+'.jpg')
        sc.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        shots[k]=dict(sha256=sha(path),frame=frames[k],lens=cam.data.lens,
            matrix=[list(v) for v in cam.matrix_world],focus=cam.data.dof.focus_distance,
            fstop=cam.data.dof.aperture_fstop)
        print('Shot',k,mem(),flush=True)
    lamps={ob.name:dict(matrix=[list(r) for r in ob.matrix_world],energy=ob.data.energy,
           color=list(ob.data.color)) for ob in sc.objects if ob.type=='LIGHT'}
    trees=sorted([ob.name for ob in sc.objects if ob!=tower and ob.instance_collection])
    save_json(o.out/'proof.json',dict(scene=record['sha256'],objects=names,trees=trees,
        lights=lamps,ev=sc.view_settings.exposure,photos=shots,old=o.old,
        partial=True,width=o.width,samples=o.samples))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=lambda s:Path(s).absolute())
    p.add_argument('--old',action='store_true')
    p.add_argument('--out',type=lambda s:Path(s).absolute())
    p.add_argument('--width',type=int,default=704)
    p.add_argument('--samples',type=int,default=6)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--names',nargs='+',default=['date','portrait','ground','return','passage'])
    o=p.parse_args()
    if o.width%64 or o.width<320 or o.samples<1:p.error('Image format')
    research(o)
