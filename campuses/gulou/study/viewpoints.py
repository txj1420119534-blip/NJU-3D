"""Fixed architectural study cameras in local metres. Usable on all three revisions."""
import bpy
from mathutils import Matrix, Vector
from math import sin, cos

# Each tuple specifies eye, centre of view, focal length (36 mm gate), width / height.
RIG = {
    'wing': ((47,-23.5,11.4),(32.4,-10.2,11.75),85,1.6),
    'archive': ((0,-63.67,26.346),(0,-6.8,20.37),50.26,1080/699),
    'reverse': ((0,25.324,1.55),(0,0,15.342),28.6933,4/3),
    'crest': ((12,-28.79,31.6),(2.26,-10.24,29.6),78,1.6),
    'roundel': ((4.4,-18.2,23.9),(3,-13.05,25.7),80,1.6),
    'portal': ((6,-26,5),(0,-10,5.23),37,1.5),
    'sash': ((8,-14,7),(9.46,-9.5,7.5),42,1.5),
    'tendril': ((4.83,-14.9,4.8),(3.49,-12.14,5.15),63,1.5),
    'return': ((16,-16,1.65),(5.5,-11,13.45),22,1080/683),
}


# Matched to three Commons photographs in the study-03 report.
# eye (m), yaw/pitch/image roll (radians), horizontal-gate lens (mm), aspect.
FIELD = {
    'winter': ((-27.3875,-58.8581,1.61833),.39170,.20985,-.03373,28.09149,3675/2067),
    'autumn': ((-38.74689,-60.92706,1.6021),.49876,.19135,.00105,25.19443,4912/3264),
    'axis': ((-.39775,-55.43244,1.55718),.00810,.22314,.00559,75.74113,3482/5261),
}
for label,(eye,yaw,pitch,roll,lens,aspect) in FIELD.items():
    target = Vector(eye)+50*Vector((sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)))
    RIG[label] = (eye,target,lens,aspect)


def install(*, inspection=False):
    for name,(eye,aim,focal,aspect) in RIG.items():
        # Wing close-up is an inspection camera added only during review.
        if name=='wing' and not inspection:
            continue
        if name in bpy.data.objects:
            continue
        optics = bpy.data.cameras.new(name)
        optics.lens, optics.sensor_fit = focal, 'HORIZONTAL'
        camera = bpy.data.objects.new(name, optics)
        camera.location = eye
        camera.rotation_euler = (Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        if name in FIELD:
            rotation = camera.rotation_euler.to_matrix() @ Matrix.Rotation(-FIELD[name][3],3,'Z')
            camera.rotation_euler = rotation.to_euler()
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
    install(inspection=True)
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
    # The outer top corners of the dark ridge-end plinth are actual mesh
    # vertices. Compare the mean x on each side, keeping the star independent.
    abscissas = []
    for side,sign in [('w',-1),('e',1)]:
        pts = faces[ASSET+f'_towerroof_{side}_slate'][0]
        top = pts[np.isclose(pts[:,2],30.513,atol=.0001,rtol=0)]
        edge = top[np.isclose(sign*top[:,0],(sign*top[:,0]).max(),atol=.0001,rtol=0)]
        if len(edge)!=2:
            raise ValueError('Inspect the ridge-end profile before comparing this revision')
        abscissas.append(np.mean([1080*world_to_camera_view(scene,view,Vector(p)).x for p in edge]))
    sun = bpy.data.objects['South east']
    color = scene.view_settings
    return dict(id=root['revision'],model_m=plan_measurements(transforms,faces),cameras=cameras,
                sun=[sun.data.energy,list(sun.data.color),list(sun.rotation_euler),sun.data.angle],
                color=[color.view_transform,color.look,color.exposure],
                archive_ridge_px=round(float(abscissas[1]-abscissas[0]),2),
                archive_star_bbox_px=np.r_[xy.min(0),xy.max(0)].round(1).tolist())


if __name__=='__main__':
    import json
    import sys
    from pathlib import Path
    first,second,third = map(Path,sys.argv[1:])
    revisions = [record(folder) for folder in (first,second,third)]
    if [r['id'] for r in revisions] != ['study-01','study-02','study-03']:
        raise ValueError('Use all three studies in chronological order')
    report = {}
    for key in ('cameras','sun','color'):
        values = [r.pop(key) for r in revisions]
        if not values[0]==values[1]==values[2]:
            raise ValueError('Mismatch in '+key)
        report[key] = values[0]
    report['revisions'] = revisions
    with (third/'poses.json').open('x') as out:
        print(json.dumps(report,indent=2),file=out)
