"""Sampled, editable transforms shared by the Blender timeline and CPU film.

Lengths in metres. XY ground plane, WXYZ quaternions. Compressed numeric
arrays have no pickled objects. Every track has a distinct stable name.
"""
from pathlib import Path
import numpy as np


def normalize(t):
    length=np.linalg.norm(t,axis=-1,keepdims=True)
    if np.any(length<1.e-8):
        raise ValueError('Zero axis')
    return t/length


def forward(points,directions):
    f=normalize(directions)
    b=normalize(np.cross([0.,0.,1.],f))
    return np.stack((f,b,np.cross(f,b),points),axis=-1)


def save(path,names,templates,frames,matrices):
    from scipy.spatial.transform import Rotation
    if len(set(names))!=len(names) or any(len(x)>53 or not x.isascii() for x in names):
        raise ValueError('Duplicate or long action name')
    if len(names)!=len(templates) or len(frames)<2 or np.min(np.diff(frames))<1:
        raise ValueError('Expected ordered frame numbers and prototype identifiers')
    if not np.isfinite(matrices).all() or matrices.shape!=(len(frames),len(names),3,4):
        raise ValueError('Bad matrix shape or values')
    rotation=matrices[:,:,:,:3]
    scale=np.linalg.norm(rotation,axis=2)
    if scale.min()<1.e-5:
        raise ValueError('Zero scale')
    rotation=rotation/scale[:,:,None,:]
    if np.max(np.abs(np.linalg.det(rotation)-1.))>.00001:
        raise ValueError('Reflected transform or shear')
    q=Rotation.from_matrix(rotation.reshape((-1,3,3))).as_quat(scalar_first=True)
    q=q.reshape((len(frames),len(names),4))
    flip=(q[1:]*q[:-1]).sum(-1)<0
    q[1:]*=np.cumprod(np.where(flip,-1.,1.),axis=0)[:,:,None]
    pose=np.concatenate((matrices[:,:,:,3],q,scale),axis=-1)
    with Path(path).open('xb') as dst:
        np.savez_compressed(dst,names=names,templates=templates,frames=np.int32(frames),
                            pose=np.asarray(pose,dtype='f'))


def load(path):
    with np.load(path,allow_pickle=False) as cache:
        names=cache['names'].tolist()
        src=cache['templates'].tolist()
        fr=cache['frames']
        poses=cache['pose']
    if (len(names)!=len(src) or poses.shape!=(len(fr),len(src),10) or not np.isfinite(poses).all()
            or len(fr)<2 or fr[0]<1 or np.any(np.diff(fr)<1)):
        raise ValueError('Invalid tracks '+str(path))
    return names,src,fr,poses


def matrices(path,times):
    """Evaluate linear channels and normalized quaternion interpolation as in Blender."""
    from scipy.spatial.transform import Rotation
    names,src,frames,pose=load(path)
    t=np.clip(np.asarray(times),frames[0],frames[-1])
    a=np.clip(np.searchsorted(frames,t)-1,0,len(frames)-2)
    fac=((t-frames[a])/(frames[a+1]-frames[a]))[:,None,None]
    state=pose[a]+(pose[a+1]-pose[a])*fac
    n=len(names)
    R=Rotation.from_quat(state[:,:,3:7].reshape(-1,4),scalar_first=True).as_matrix()
    m=np.empty((len(t),n,3,4),dtype='f')
    m[:,:,:,:3]=R.reshape((len(t),n,3,3))*state[:,:,None,7:]
    m[:,:,:,3]=state[:,:,:3]
    return names,m


def animate(owner,label,frames,parts):
    """Blender 4.5 single-slot actions. Each channel has linear interpolation."""
    import bpy
    owner.animation_data_create()
    action=bpy.data.actions.new(label)
    owner.animation_data.action=action
    for path,data in parts:
        if data.ndim==1:
            data=data[:,None]
        for index,y in enumerate(data.T):
            curve=action.fcurves.new(path,index=index)
            values=np.ascontiguousarray(np.column_stack([frames,y]),dtype='f')
            curve.keyframe_points.add(len(y))
            curve.keyframe_points.foreach_set('co',values.ravel())
            for p in curve.keyframe_points:
                p.interpolation='LINEAR'
            curve.update()
    owner.animation_data.action_slot=action.slots[0]


def install(scene,group,templates,files):
    import bpy
    names=set()
    for path in files:
        keys,source,frames,poses=load(path)
        scene.frame_end=max(scene.frame_end,int(frames[-1]))
        for i,(key,kind) in enumerate(zip(keys,source)):
            if key in names or kind not in templates:
                raise ValueError('Non-unique name or unknown prototype '+key+' '+kind)
            names.add(key)
            proto=templates[kind]
            obj=bpy.data.objects.new('xl_rig_'+key,proto.data)
            group.objects.link(obj)
            obj['xl_rig']=key
            obj['xl_shape']=kind
            obj.rotation_mode='QUATERNION'
            p=poses[:,i]
            animate(obj,obj.name,frames,[('location',p[:,:3]),('rotation_quaternion',p[:,3:7]),('scale',p[:,7:])])
    scene['xl_actor_count']=len(names)
    return len(names)


def confirm(scene,files):
    """Check WXYZ, location, scale and parenting after saving and reopening."""
    import bpy
    from mathutils import Matrix,Vector,Quaternion
    actual={obj.get('xl_rig'):obj for obj in scene.objects if obj.get('xl_rig')}
    data=[load(path) for path in files]
    expected=[key for names,_,_,_ in data for key in names]
    if set(actual)!=set(expected) or len(actual)!=len(expected):
        raise ValueError('Changed moving object inventory')
    result=[]
    times=sorted({int(f) for _,_,fr,_ in data for f in (fr[0],fr[len(fr)//3],fr[-1])}|
                 {9,47,217,268,436,907,1915})
    count=0
    try:
        for frame in times:
            scene.frame_set(frame)
            error=0.
            for names,source,fr,poses in data:
                t=min(max(frame,fr[0]),fr[-1])
                k=max(0,np.searchsorted(fr,t)-1)
                u=(t-fr[k])/(fr[k+1]-fr[k])
                state=poses[k]*(1.-u)+poses[k+1]*u
                for j,key in enumerate(names):
                    ob=actual[key]
                    if ob['xl_shape']!=source[j] or not ob.animation_data or not ob.animation_data.action:
                        raise ValueError('Broken animated mesh or motion channel '+key)
                    pose=state[j]
                    m=Matrix.LocRotScale(Vector(pose[:3]),Quaternion(pose[3:7]).normalized(),Vector(pose[7:]))
                    delta=float(np.max(np.abs(np.asarray(m)-np.asarray(ob.matrix_world))))
                    if delta>.000221:
                        raise ValueError(f'Incorrect pose {key} at frame {frame}: {delta}')
                    error=max(error,delta)
                    count+=1
            result.append(dict(frame=frame,max_component_error=error))
    finally:
        scene.frame_set(1)
    return dict(actors=len(names) if len(data)==1 else len(actual),comparisons=count,checks=result)
