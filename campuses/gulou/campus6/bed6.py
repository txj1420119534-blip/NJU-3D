"""Let the summer path sit above the older planting.

The new path was already above the terrain, but in one place an older
kerb and several blades stood proud of it. Make the *same* local change
in the ray scene and the single-use Blender mesh copies. Never modify a
linked source. The calibration, grade, kerb, lawn and people stay fixed.
"""
import hashlib,struct
from types import SimpleNamespace
import numpy as np

OLD=('gulou_veg_verges_03','gulou_veg_grove4_turf','gulou_way_edge_garden')
DROP=np.float32(.125)


def sha(x):
    return hashlib.sha256(x).hexdigest()


def build(s,centre,clearance):
    from lawnfit6 import BASIS
    packets=[]
    history=[]
    for name in OLD:
        i,=[i for i,q in enumerate(s.objects) if q[1]==name]
        k=s.ids[i]
        if len(s.users[k])!=1 or not np.array_equal(s.instances[i],np.eye(3,4)):
            raise ValueError(('Use a unique untransformed mesh',name))
        v,t,_=s.geo[k]
        p=v@BASIS.T
        w=p[:,0]-centre(p[:,1])
        x,y=w[t],p[:,1][t]
        # Test every face box in path coordinates. Keep all vertices of
        # participating triangles, including the ones outside the walk.
        mask=(x.min(1)<=2.18)&(x.max(1)>=-2.18)&(y.min(1)<=-40.9)&(y.max(1)>=-72.1)
        ids=np.unique(t[mask]).astype('<u4')
        f=p[t[mask]]
        def check(faces):
            g=SimpleNamespace(faces=faces,lo=faces.min(1),hi=faces.max(1))
            return clearance(g,verify=False)
        before=check(f)
        q=v.copy()
        q[ids,2]-=DROP
        after=check((q[ids]@BASIS.T)[np.searchsorted(ids,t[mask])])
        if before['least']>=0. or after['least']<.012:raise ValueError(('Underlay',name,before,after))
        history.append(dict(name=name,parent=s.objects[i][0],mesh=s.parts[k]['name'],instance=i,form=int(k),
                            vertices=len(v),faces=len(t),moved=len(ids),drop=float(DROP),
                            original=sha(v),result=sha(q),before=before,after=after))
        packets.append(struct.pack('<IIII',i,k,len(v),len(ids))+ids.tobytes())
        print('Underlay',name,len(ids),before['least'],after['least'],flush=True)
    return b''.join(packets),history


def verify(layer,meta):
    path=layer/'bed.bin'
    if ('underlay' in meta)!=path.exists():raise ValueError('Paving version')
    if not path.exists():return {}
    buf=path.read_bytes()
    if sha(buf)!=meta['bed_sha256']:raise ValueError('Paving list')
    refs={}
    pos=0
    for label,desc in zip(OLD,meta['underlay'],strict=True):
        i,k,n,sz=struct.unpack_from('<IIII',buf,pos)
        pos+=16
        ids=np.frombuffer(buf,'<u4',count=sz,offset=pos)
        pos+=4*sz
        if (desc['name']!=label or desc['drop']!=float(DROP) or
            (i,k,n,sz)!=(desc['instance'],desc['form'],desc['vertices'],desc['moved'])
            or not len(ids) or ids[-1]>=n or np.any(ids[1:]<=ids[:-1])):raise ValueError(label)
        refs[label]=(desc,ids)
    if pos!=len(buf):raise ValueError('Extra underlay geometry')
    return refs


def points(ob,desc):
    if ob.type!='MESH':raise ValueError(('Wrong grass type',ob.name,ob.type))
    if len(ob.data.vertices)!=desc['vertices']:
        raise ValueError(('Wrong grass object',ob.name,ob.type,len(ob.data.vertices),desc['vertices']))
    v=np.empty((desc['vertices'],3),'<f4')
    ob.data.vertices.foreach_get('co',v.ravel())
    return v


def at_frame_one(ob,desc):
    if ob.data.shape_keys:
        import bpy
        scene=bpy.context.scene
        if scene.frame_current!=1:raise ValueError('Use frame one for the lawn audit')
        # The survey stream includes shaped grass with the first-frame wind.
        ob=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return points(ob,desc)


def apply(scene,layer,meta):
    import bpy
    table=verify(layer,meta)
    for ob in list(scene.objects):
        ref=ob.get('source_object',ob.name)
        if ref not in table:
            match=[k for k,(r,_) in table.items() if r['parent']==ref]
            if not match:continue
            ref,=match
            old=ob.instance_collection
            if not old:raise ValueError(('Missing paving collection',ref))
            group=bpy.data.collections.new('W47 | '+ref)
            group.instance_offset=old.instance_offset
            for child in old.children:group.children.link(child)
            selected=None
            for item in old.objects:
                if item.type=='MESH' and item.data.name==table[ref][0]['mesh']:
                    if selected or item.parent:raise ValueError('Paving hierarchy')
                    selected=item.copy()
                    group.objects.link(selected)
                else:group.objects.link(item)
            if not selected:raise ValueError(('Missing paving',ref))
            ob.instance_collection=group
            ob['W47_bed_collection']=ref
            ob=selected
        desc,ids=table.pop(ref)
        if ob.library or sha(at_frame_one(ob,desc))!=desc['original']:
            raise ValueError(('Mismatched lawn geometry',ref))
        v=points(ob,desc)
        ob.data=ob.data.copy()
        ob.data.name=ref+'_W47'
        if ob.data.shape_keys:
            if ob.data.shape_keys.library:raise ValueError('Grass keys must be local')
            for key in ob.data.shape_keys.key_blocks:
                xyz=np.empty_like(v)
                key.data.foreach_get('co',xyz.ravel())
                xyz[ids,2]-=DROP
                key.data.foreach_set('co',xyz.ravel())
        v[ids,2]-=DROP
        ob.data.vertices.foreach_set('co',v.ravel())
        ob.data.update()
        ob['W47_underlay']=ref
    if table:raise ValueError(('Missing garden object',list(table)))


def audit(scene,layer,meta):
    table=verify(layer,meta)
    counts={}
    for ob in scene.objects:
        if 'W47_bed_collection' in ob:
            ob,=[q for q in ob.instance_collection.objects if 'W47_underlay' in q]
        if 'W47_underlay' not in ob:continue
        ref=ob['W47_underlay']
        desc,ids=table.pop(ref)
        if ob.data.library or sha(at_frame_one(ob,desc))!=desc['result']:raise ValueError(('Bed moved',ref))
        counts[ref]=len(ids)
    if table:raise ValueError(('Underlay missing on reopen',list(table)))
    return counts
