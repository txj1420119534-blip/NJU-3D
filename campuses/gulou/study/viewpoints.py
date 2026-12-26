"""Fixed architectural study cameras in local metres. Usable on both revisions."""
import bpy
from mathutils import Vector

# Each tuple specifies eye, centre of view, focal length (36 mm gate), width / height.
RIG = {
    'archive': ((0,-63.67,26.346),(0,-6.8,20.37),50.26,1080/699),
    'reverse': ((0,25.324,1.55),(0,0,15.342),28.6933,4/3),
    'crest': ((12,-28.79,31.6),(2.26,-10.24,29.6),78,1.6),
    'roundel': ((4.4,-18.2,23.9),(3,-13.05,25.7),80,1.6),
    'portal': ((6,-26,5),(0,-10,5.23),37,1.5),
    'sash': ((8,-14,7),(9.46,-9.5,7.5),42,1.5),
    'tendril': ((4.83,-14.9,4.8),(3.49,-12.14,5.15),63,1.5),
    'return': ((16,-16,1.65),(5.5,-11,13.45),22,1080/683),
}


def install():
    for name,(eye,aim,focal,aspect) in RIG.items():
        if name in bpy.data.objects:
            continue
        optics = bpy.data.cameras.new(name)
        optics.lens, optics.sensor_fit = focal, 'HORIZONTAL'
        camera = bpy.data.objects.new(name, optics)
        camera.location = eye
        camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        camera['aspect'] = aspect
        bpy.data.collections['Cameras and daylight'].objects.link(camera)


def record(folder):
    """Read controls from the saved project. Apply the extra rig to v1 in memory."""
    import sys
    from pathlib import Path
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from inspect_asset import ASSET, plan_measurements

    bpy.ops.wm.open_mainfile(filepath=str(folder.resolve()/'north-study.blend'),
                             load_ui=False,use_scripts=False)
    install()
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    root = bpy.data.objects[ASSET]
    transforms,faces = {},{}
    for obj in root.children_recursive:
        matrix = transforms[obj.name] = np.array(obj.matrix_world)
        if obj.type=='MESH':
            points = np.empty((len(obj.data.vertices),3),'f')
            obj.data.vertices.foreach_get('co',points.ravel())
            faces[obj.name] = (points@matrix[:3,:3].T + matrix[:3,3],)
    cameras = {}
    for obj in scene.objects:
        if obj.type=='CAMERA':
            d = obj.data
            cameras[obj.name] = dict(pose=[list(r) for r in obj.matrix_world],
                                     projection=d.type,lens_mm=d.lens,scale=d.ortho_scale,
                                     gate=d.sensor_width,fit=d.sensor_fit,
                                     shift=[d.shift_x,d.shift_y],aspect=obj['aspect'])
    # Project vertices on the full, uncropped archive photograph grid.
    view = bpy.data.objects['archive']
    scene.render.resolution_x,scene.render.resolution_y = 1080,699
    star = faces[ASSET+'_towerroof_s_red'][0]
    projected = [world_to_camera_view(scene,view,Vector(p)) for p in star]
    xy = np.array([(1080*p.x,699*(1-p.y)) for p in projected])
    sun = bpy.data.objects['South east']
    color = scene.view_settings
    return dict(id=root['revision'],model_m=plan_measurements(transforms,faces),cameras=cameras,
                sun=[sun.data.energy,list(sun.data.color),list(sun.rotation_euler),sun.data.angle],
                color=[color.view_transform,color.look,color.exposure],
                archive_star_bbox_px=np.r_[xy.min(0),xy.max(0)].round(1).tolist())


if __name__=='__main__':
    import json
    import sys
    from pathlib import Path
    first,second = map(Path,sys.argv[1:])
    old,new = record(first),record(second)
    if (old['id'],new['id']) != ('study-01','study-02'):
        raise ValueError('Use the first and second study, in that order')
    report = {}
    for key in ('cameras','sun','color'):
        if old[key]!=new[key]:
            raise ValueError('Mismatch in '+key)
        report[key] = old.pop(key)
        new.pop(key)
    report.update(before=old,after=new)
    with (second/'poses.json').open('x') as out:
        print(json.dumps(report,indent=2),file=out)
