"""Incremental G -> H. Refit the library entrance in its original grid.
Only the linked district, street and central scene need new datablocks.
"""
from pathlib import Path
import sys,os,shutil,argparse
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble6 import HEROES,load,open_scene,sha,array
from kit import Batch,Palette,mesh_check,uv0,json_write
from stacks import library
from publicway import street_lip

WAY=88778617


def facade(src,out):
    scene=open_scene(src/'district.blend')
    register=load(src/'district.json')
    b=next(b for b in register['buildings'] if b['way']==WAY)
    c=scene.objects[b['object']].instance_collection
    if c.name!=b['collection'] or b['family']!='stacks':raise ValueError('Library pad')
    shell=Batch()
    trim=Batch()
    obs=library(shell,trim,b)
    pal=Palette('gulou06_district')
    for m in bpy.data.materials:
        if m.name.startswith(pal.prefix+'_'):pal[m.name[len(pal.prefix)+1:]]=m
    before=dict(b['triangles'])
    for ob in c.objects:
        key=ob['component']
        part={'envelope':shell,'details':trim}[key]
        if mesh_check(ob.data)!=before[key]:raise ValueError(ob.name)
        old=ob.data
        if old.users!=1:raise ValueError('Shared block')
        old.name='Origin | '+key
        ob.data=part.mesh(ob.name,pal)
        uv0(ob.data)
        b['triangles'][key]=mesh_check(ob.data)
    b['observations']=obs
    for sign,op in ((-1,min),(1,max)):
        if abs(op(v[2] for part in (shell,trim) for v in part.v)-b['z_local'][int(sign>0)])>.0001:
            raise ValueError('Envelope changed')
    register['triangles']=sum(sum(v['triangles'].values()) for v in register['buildings'])
    json_write(out/'district.json',register)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'district.blend'),compress=True)
    print('Entrance',before,b['triangles'],flush=True)


def rebuild(ob,v,f,slots):
    old=ob.data
    if old.users!=1 or old.shape_keys:raise ValueError(('Shared',ob.name))
    key=old.name
    old.name='Source | '+ob.name
    m=bpy.data.meshes.new(key)
    m.from_pydata(v,[],f)
    for p in old.materials:m.materials.append(p)
    m.polygons.foreach_set('material_index',np.asarray(slots,dtype='i4').ravel())
    m.update()
    uv0(m)
    ob.data=m
    return mesh_check(m)


def planar(ob,points):
    n=len(points)//3
    if len(points)!=n*3 or len(ob.data.materials)!=1:raise ValueError('Pavement')
    return rebuild(ob,points,np.arange(n*3).reshape(-1,3).tolist(),np.zeros(n,'i'))


def shorten(ob,remove,vertices,faces,extra=None):
    m=ob.data
    p=array(m).reshape(-1,vertices,3)
    a=np.empty(len(m.loops),'i4')
    m.loops.foreach_get('vertex_index',a)
    a=a.reshape(len(p),faces,4)
    keys=np.empty(len(m.polygons),'i4')
    m.polygons.foreach_get('material_index',keys)
    keys=keys.reshape(len(p),faces)
    if not np.all(a//vertices==np.arange(len(p))[:,None,None]):
        raise ValueError('Not contiguous '+ob.name)
    keep=np.ones(len(p),bool)
    keep[remove]=False
    n=int(keep.sum())
    b=Batch()
    b.v=p[keep].reshape(-1,3).tolist()
    b.m=keys[keep].ravel().tolist()
    b.f=((a[keep]%vertices)+vertices*np.arange(n)[:,None,None]).reshape(-1,4).tolist()
    for i,strip in enumerate(extra or ()):
        x,y=np.asarray(strip).reshape(2,3)
        d=(y-x)*.003/np.linalg.norm(y-x)
        street_lip(b,i%len(m.materials),x+d,y-d,.057,.04,-.093)
    return rebuild(ob,b.v,b.f,b.m)


def paving(src,change,out):
    scene=open_scene(src/'street.blend')
    street=load(src/'street.json')
    movement=load(src/'movement.json')
    stands=load(src/'stands.json')
    garden=load(src/'garden.json')
    for k,v in change['surfaces'].items():
        ob=scene.objects['gulou_library_'+k+'_06']
        street['stands']['ground'][k]=planar(ob,v['points'])
    stands['surfaces']=change['surfaces']
    stands['report']['library_m2']=change['report']['court_m2']
    for key,v in change['kerbs'].items():
        label='edge_'+key
        ob=scene.objects['gulou_way_'+label]
        if len(v['remove'])>48:raise ValueError('Kerb edit extends beyond crossing')
        if key!='garden' and len(ob.data.vertices)!=v['prior']*8:
            raise ValueError('Source kerb list')
        # Previous North forecourt trimming renumbered a subset of garden stones.
        # Match each garden stone in geometry space, not its original ordinal.
        ids=v['remove']
        if key=='garden':
            orig=np.asarray(garden['kerbs']['garden']).reshape(-1,2,3)[ids].mean(axis=1)
            mid=array(ob.data).reshape(-1,8,3).mean(axis=1)
            q=np.linalg.norm(orig[:,None,:2]-mid[None,:,:2],axis=2)
            if q.min(1).max()>.00016:raise ValueError('Moved edging in the court')
            ids=q.argmin(1)
        count=shorten(ob,ids,8,6,change['border'] if key=='garden' else None)
        street['street'][label]=count
        if key=='garden':
            stat=movement['court']['edging']
            stat['north_triangles']=stat['triangles']
            stat['triangles']=count
            stat['library']=dict(removed=len(ids),added=len(change['border']))
        garden['kerbs'][key]=[row for j,row in enumerate(garden['kerbs'][key]) if j not in set(v['remove'])]
    garden['kerbs']['garden'].extend(change['border'])
    street['street']['surface_strip']=planar(scene.objects['gulou_way_surface_strip'],change['strip'])
    garden['surfaces']['strip']['points']=change['strip']
    t=np.array(change['strip']).reshape(-1,3,3)[:,:,:2]
    e=t[:,1]-t[:,0];f=t[:,2]-t[:,0]
    area=float((e[:,0]*f[:,1]-e[:,1]*f[:,0]).sum()*.5)
    garden['surfaces']['strip']['area']=area
    garden['surfaces']['strip']['planned']=area
    street['street']['island_grasses']=shorten(scene.objects['gulou_way_island_grasses'],change['tufts'],20,5)
    remove=set(change['tufts'])
    garden['tufts']=[p for i,p in enumerate(garden['tufts']) if i not in remove]
    for k,p in change['plants'].items():
        garden['transplant'].setdefault(k,{})['xyz']=p['xyz']
    movement['library']=change['report']
    street['library']=change['report']
    if 'strip' in garden['summary']:
        garden['summary']['strip']=dict(area=area,triangles=len(t))
    json_write(out/'garden.json',garden)
    stands['garden']=sha(out/'garden.json')
    json_write(out/'stands.json',stands)
    json_write(out/'street.json',street)
    json_write(out/'movement.json',movement)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'street.blend'),compress=True)
    print('Square',change['report'],flush=True)


def plant(src,change,out):
    scene=open_scene(src/'campus.blend')
    for key,edit in change['plants'].items():
        ob=scene.objects[key]
        if (ob.location-Vector(edit['previous'])).xy.length>.0002:raise ValueError((key,list(ob.location)))
        ob.location=edit['xyz']
        if 'proxy06' in ob:bpy.data.objects[ob['proxy06']].location=ob.location
    scene['library06']='VR35r. Re-estimated exterior entrance, recessed door screens and striped crossing.'
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'campus.blend'),compress=True,relative_remap=False)


def create(src,marks,out,shared):
    c=load(marks)
    for name,signature in c['parents'].items():
        if sha(src/(name+'.json'))!=signature:raise ValueError('Stale '+name)
    out.mkdir(exist_ok=False,parents=True)
    for name in [k+'.blend' for k in (*HEROES,'context','public')]+[
                k+'.json' for k in (*[h+'-06' for h in HEROES],'public','context',
                         'metric','contour','court','siting','beds')]+['cover.npz','grass.npz']:
        if (src/name).is_symlink():raise ValueError(name)
        if shared:os.link(src/name,out/name)
        else:shutil.copy2(src/name,out/name)
    shutil.copy2(marks,out/'library.json')
    facade(src,out)
    paving(src,c,out)
    plant(src,c,out)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('src','marks','out'):p.add_argument(k,type=Path)
    p.add_argument('--link-cache',action='store_true')
    a=p.parse_args()
    create(a.src.resolve(),a.marks.resolve(),a.out.resolve(),a.link_cache)
