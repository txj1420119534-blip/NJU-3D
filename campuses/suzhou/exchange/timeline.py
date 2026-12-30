"""Validate all animated source poses on the reopened Blender camera."""
import numpy as np


def channels(block,field,size,frames,stops):
    ad=block.animation_data
    action=ad.action
    all_curves=action.fcurves
    if hasattr(ad,'action_slot'):
        all_curves=[c for layer in action.layers for strip in layer.strips
                    for bag in strip.channelbags if bag.slot_handle==ad.action_slot.handle
                    for c in bag.fcurves]
    curves=sorted((c for c in all_curves if c.data_path==field),key=lambda c:c.array_index)
    if [c.array_index for c in curves]!=list(range(size)):
        raise ValueError(('channels',field))
    columns=[]
    for curve in curves:
        if curve.mute or len(curve.modifiers) or len(curve.keyframe_points)!=frames:
            raise ValueError(('missing or modified keys',field))
        co=np.empty((frames,2),np.float32)
        curve.keyframe_points.foreach_get('co',co.ravel())
        if not np.array_equal(co[:,0],np.arange(1,frames+1)):
            raise ValueError(('frame order',field))
        if not all(k.interpolation==('CONSTANT' if j in stops else 'LINEAR')
                   for j,k in enumerate(curve.keyframe_points)):
            raise ValueError(('interpolation',field))
        columns.append(co[:,1].astype(float))
    return np.column_stack(columns)


def check(scene,data):
    route=data['route']
    n=len(route)
    camera=scene.objects.get('Suzhou_Walk')
    if not camera or camera.parent or camera.constraints or camera.rotation_mode!='QUATERNION':
        raise ValueError('invalid tour camera')
    lens=camera.data
    if lens.type!='PERSP' or lens.sensor_width!=36. or lens.shift_x or lens.shift_y:
        raise ValueError('changed tour gate')
    if (scene.frame_start,scene.frame_end,scene.render.fps/scene.render.fps_base)!=(1,n,24):
        raise ValueError('timeline range or playback changed')
    chapters=data['meta']['chapters']
    markers=sorted((m.frame,m.name) for m in scene.timeline_markers)
    if markers!=[(s['first'],s['title']) for s in chapters]:
        raise ValueError('missing shot markers')
    eyes=np.array([c['eye'] for c in route])
    gazes=np.array([c['target'] for c in route])-eyes
    gazes/=np.linalg.norm(gazes,axis=1)[:,None]
    side=np.cross(gazes,[0,0,1])
    side/=np.linalg.norm(side,axis=1)[:,None]
    stops={s['first']-2 for s in chapters[1:] if s['key'] not in ('turn','bends')}
    pos=channels(camera,'location',3,n,stops)
    q=channels(camera,'rotation_quaternion',4,n,stops)
    sizes=channels(lens,'lens',1,n,stops).ravel()
    if np.any(abs(np.linalg.norm(q,axis=1)-1.)>.00001):
        raise ValueError('camera quaternion length')
    if np.any(np.einsum('ij,ij->i',q[1:],q[:-1])<-.000001):
        raise ValueError('quaternion sign flip')
    def rotate(axis):
        xyz=q[:,1:]
        twice=2*np.cross(xyz,axis)
        return axis+q[:,:1]*twice+np.cross(xyz,twice)
    errors={
        'translation_m':float(np.max(np.linalg.norm(pos-eyes,axis=1))),
        'focal_mm':float(np.max(abs(sizes-[c['lens'] for c in route]))),
        'forward':float(np.max(abs(rotate([0,0,-1])-gazes))),
        'right':float(np.max(abs(rotate([1,0,0])-side)))}
    if not all(np.isfinite(x) and x<.00015 for x in errors.values()):
        raise ValueError(('timeline pose error',errors))
    return dict(frames=n,chapters=len(chapters),cuts=len(stops),channels=8,errors=errors)
