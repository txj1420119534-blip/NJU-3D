"""Join a fresh copy of the 05 scene with six conserved libraries and 06 studies.

All library files stay relative to the assembled scene. Never save to an
inherited path. The immutable fifth edition can be rebuilt in another directory.
"""
from pathlib import Path
import sys
import json
import argparse
import hashlib
import shutil
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus5')]
from kit import mesh_check,json_write
HEROES=('north','hall','east','west','museum','quads')
KEYS=('north','hall','east','west','museum','jia','bing','wu','xin','se','sw')
DOWN=Vector((0,0,-1))


def load(p):
    return json.loads(p.read_text())


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if sc.frame_current!=1:sc.frame_set(1)
    return sc


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def link(src,names):
    if not src.is_file():raise FileNotFoundError(src)
    with bpy.data.libraries.load(str(src),link=True) as (available,used):
        missing=set(names)-set(available.collections)
        if missing:raise KeyError(missing)
        used.collections=names
    lib=used.collections[0].library
    lib.filepath='//'+src.name
    return {c.name:c for c in used.collections}


def instance(col,name,group,pose):
    obj=bpy.data.objects.new(name,None)
    obj.instance_type='COLLECTION'
    obj.instance_collection=group
    obj.empty_display_size=.63
    obj.location=pose[:3]
    obj.rotation_euler.z=pose[3]
    col.objects.link(obj)
    return obj


def array(mesh):
    v=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',v.ravel())
    return v


def project(scene,raw,data):
    """Apply the same displacement to plants, their shape keys and the eleven anchors."""
    base=raw['surface'];new=data['surface']
    original=np.asarray(base['vertices'],'f')
    terrain=np.asarray(new['vertices'],'f')
    if not np.array_equal(original[:,:2],terrain[:,:2]) or base['faces']!=new['faces']:
        raise ValueError('Ground topology changed. Review projected accessories.')
    surface=scene.objects['gulou_terrain_site_02']
    m=surface.data
    if not np.allclose(array(m),original,atol=.00001,rtol=0):
        raise ValueError('Use matching 05 project and metric')
    m.vertices.foreach_set('co',terrain.ravel())
    m.update()
    surface['revision']='06 | smoothed field preserving native alignments'
    skirt=scene.objects['gulou_terrain_skirt_02'].data
    rim=array(skirt)
    bound=np.asarray(new['rim'])
    if len(rim)!=4*len(bound)+8:raise ValueError('Unexpected plinth')
    strip=rim[:-8].reshape(-1,4,3)
    if not np.allclose(strip[:,[0,3],:2],terrain[bound,:2],atol=.00008,rtol=0):
        raise ValueError('Mismatched rim indices')
    strip[:,[0,3],:]=terrain[bound]
    # A distant rectangle in the old model is buried below the larger city base.
    rim[-8:,2]-=6.5
    skirt.vertices.foreach_set('co',rim.ravel())
    skirt.update()
    old,newtree=[BVHTree.FromPolygons(s['vertices'],s['faces'],all_triangles=True)
                 for s in (base,new)]
    def delta(x,y):
        if not -179<x<159 or not -268<y<45:return 0.
        p=(float(x),float(y),50)
        a=old.ray_cast(p,DOWN)[0];b=newtree.ray_cast(p,DOWN)[0]
        if a is None and b is None:return 0.
        if a is None or b is None:raise ValueError((x,y,'terrain changed laterally'))
        return b.z-a.z
    plants={}
    for ob in scene.objects:
        if ob.name.startswith(('gulou_veg_hedge_','gulou_veg_tree_','gulou_veg_canopy_',
                               'gulou_veg_frontborder_','gulou_veg_05_')):
            dz=delta(*ob.location.xy)
            if abs(dz)>.00001:
                ob.location.z+=dz
                plants[ob.name]=round(dz,5)
    count={}
    for name in ('gulou_lamps_02','gulou_veg_verges_03','gulou_veg_grove4_turf',
                 'gulou_veg_grove4_fallen','gulou_veg_grove5_fallen'):
        ob=scene.objects[name]
        if ob.location.length>1.e-6 or sum(abs(t) for t in ob.rotation_euler)>1.e-6:
            raise ValueError(('Expected global coordinates for',name))
        mesh=ob.data
        xyz=array(mesh)
        dz=np.zeros(len(xyz),'f')
        if name=='gulou_lamps_02':
            assert len(xyz)==len(raw['lamps'])*44
            for j,(x,y) in enumerate(raw['lamps']):dz[j*44:(j+1)*44]=delta(x,y)
        else:
            x,y=xyz[:,:2].T
            ii=np.flatnonzero((x>-179)&(x<159)&(y>-268)&(y<45))
            dz[ii]=np.fromiter((delta(x,y) for x,y in xyz[ii,:2]),'f')
        xyz[:,2]+=dz
        mesh.vertices.foreach_set('co',xyz.ravel())
        if mesh.shape_keys:
            for block in mesh.shape_keys.key_blocks:
                block.data.foreach_get('co',xyz.ravel())
                xyz[:,2]+=dz
                block.data.foreach_set('co',xyz.ravel())
        mesh.update()
        count[name]=int((abs(dz)>.00001).sum())
    for b in data['buildings']:
        if b['asset']:
            o=scene.objects['gulou_bld_'+b['asset']+'_02']
            o.location.z=b['grade']+(.85 if b['asset']=='hall' else 0)
            o['entry_grade']=b['grade']
    # The thin backing plate is at the internal entrance of North; fixed datum.
    return dict(vegetation=plants,joined=count,ground_vertices=len(terrain),
                altered_vertices=int((abs(terrain[:,2]-original[:,2])>.00001).sum()))


def replace(scene,here,db):
    legacy=[o for o in scene.objects if o.name.startswith('gulou_bld_osm_')]
    if len(legacy)!=120 or len(db)!=120:raise ValueError('Unexpected coverage')
    parent=legacy[0].users_collection[0]
    for o in legacy:bpy.data.objects.remove(o,do_unlink=True)
    parent.name='01 | Buildings by district'
    classes={}
    cols=link(here/'district.blend',[b['collection'] for b in db])
    for b in db:
        family=b['family']
        if family not in classes:
            classes[family]=bpy.data.collections.new('06 | '+family)
            parent.children.link(classes[family])
        ob=instance(classes[family],b['object'],cols[b['collection']],b['pose'])
        ob['label']=b['name']
        ob['source']=b['facade']
        ob['osm_way']=str(b['way'])
    proxy=scene.objects['Gulou 04 | distant skyline (illustrative)']
    owner=proxy.users_collection[0]
    bpy.data.objects.remove(proxy,do_unlink=True)
    owner.name='09 | OSM urban context'
    surroundings=link(here/'context.blend',['G06_context'])
    instance(owner,'gulou_city_06',surroundings['G06_context'],(0,0,0,0))
    return len(classes)


def package(args):
    prior=args.previous.resolve()
    here=args.dest.resolve()
    here.mkdir(parents=True,exist_ok=False)
    raw=load(prior/'metric.json')
    data=load(args.site/'metric.json')
    db=load(args.district/'district.json')['buildings']
    sources=[]
    for key in HEROES:
        base=load(prior/(key+'-craft.json'))['sha256']
        src=prior/(key+'.blend')
        if args.heritage:
            report=args.heritage/(key+'-06.json')
            if report.exists():
                r=load(report)
                src=args.heritage/src.name
                if r['key']!=key or r['source_sha256']!=base or r['sha256']!=sha(src):
                    raise ValueError(('06 provenance',key))
                sources.append(report)
            elif not args.draft:raise FileNotFoundError(report)
        if src.parent==prior and sha(src)!=base:raise ValueError(('05 checksum',src))
        sources.append(src)
    for folder,base in ((args.district,'district'),(args.surround,'context')):
        sources.extend(folder/(base+ext) for ext in ('.blend','.json'))
    sources.extend(args.site/name for name in ('metric.json','contour.json','siting.json'))
    if args.garden:
        from garden6 import CIVIC_FILES
        sources.extend(args.garden/name for name in CIVIC_FILES)
    for src in sources:
        if args.draft and src.suffix=='.blend':
            (here/src.name).symlink_to(src.resolve())
        else:shutil.copyfile(src,here/src.name)
    scene=open_scene(prior/'campus.blend')
    if scene.get('edition')!='campus-05':raise ValueError('Incompatible source')
    paths={lib.filepath for lib in bpy.data.libraries}
    if paths!={'//'+k+'.blend' for k in HEROES}:raise ValueError(paths)
    print('Opened original, checking ground',flush=True)
    report=project(scene,raw,data)
    print('Reseated',len(report['vegetation']),'individuals',report['joined'],flush=True)
    report['families']=replace(scene,here,db)
    scene.name='NJU | Gulou 06'
    scene['edition']='campus-06'
    scene['source']='Built from campus-05. Surface incidence and study alignment preserved.'
    scene['attribution']=data['report']['attribution']
    scene['paths']='Metric data in metric.json. See campus.json for relative geometry libraries.'
    scene['draft']=args.draft
    scene.render.filepath='//frames/gulou6_'
    if args.garden:
        from garden6 import install
        report['garden']=install(scene,here,args.garden)
    bpy.context.view_layer.update()
    print('Saving assembled scene',flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(here/'campus.blend'),compress=True,relative_remap=False)
    json_write(here/'movement.json',report)


def linked_heritage(here,scene):
    """Check real collection instances. Stand-alone lamps, cameras and the
    removable ceremony covers do not belong to the daytime campus assembly.
    """
    seen={}
    for key in KEYS:
        root=scene.objects['gulou_bld_'+key+'_02'].instance_collection
        # North and Hall have local wrapper collections with linked children.
        lib='quads' if key not in HEROES else key
        actual={Path(o.library.filepath).stem if o.library else None
                for o in root.all_objects if o.type=='MESH'}
        if actual!={lib}:raise ValueError(('Library key',key,actual))
        seen.setdefault(lib,set()).update(o.name for o in root.all_objects)
    result={}
    for k in HEROES:
        report=here/(k+'-06.json')
        if not report.is_file():continue
        r=load(report)
        if sha(here/(k+'.blend'))!=r['sha256']:raise ValueError(('Library changed',k))
        keep={n for n,t in r['layers'].items() if t['collection']!='10 Hall | 2024 ceremony (optional)'}
        omit=set(r['layers'])-keep
        # Only the quads hold downlights directly inside the six instanced
        # source collections. Other study lamps live in a separate studio rig.
        lamps=set(r.get('lamps',{}))
        if k=='quads':
            if lamps-seen[k]:raise ValueError(('Missing wing downlights',lamps-seen[k]))
        else:omit.update(lamps)
        if keep-seen[k] or omit&seen[k]:
            raise ValueError(('Invalid assembly contents',k,sorted(keep-seen[k])[:5]))
        result[k]=dict(sha256=r['sha256'],added_layers=len(keep),optional=len(omit-lamps),
                       instanced_fixtures=len(lamps&seen[k]),
                       added_faces_tri=sum(r['layers'][n]['triangles'] for n in keep))
    return result


def audit(here,export=False):
    data=load(here/'metric.json')
    db=load(here/'district.json')['buildings']
    scene=open_scene(here/'campus.blend')
    if scene.get('edition')!='campus-06':raise ValueError('Edition')
    missing=[c.name for c in bpy.data.collections if c.is_missing]
    if missing:raise ValueError(('Missing collections',missing))
    libs={l.filepath for l in bpy.data.libraries}
    want={'//'+k+'.blend' for k in (*HEROES,'district','context')}
    garden={}
    if (here/'garden.json').exists():
        import garden6
        garden=garden6.audit(scene,here)
        want.update({'//street.blend','//public.blend'})
    if want!=libs:raise ValueError((want,libs))
    for b in db:
        obj=scene.objects[b['object']]
        c=obj.instance_collection
        if c.name!=b['collection'] or c.library.filepath!='//district.blend':
            raise ValueError(obj.name)
        if (obj.location-Vector(b['pose'][:3])).length>.0002 or abs(obj.rotation_euler.z-b['pose'][3])>1.e-5:
            raise ValueError(('Moved group',obj.name))
        if sum(mesh_check(o.data) for o in c.objects if o.type=='MESH')!=sum(b['triangles'].values()):
            raise ValueError(('Triangle count',obj.name))
    bld=[o for o in scene.objects if o.name.startswith('gulou_bld_')]
    if len(bld)!=131:raise ValueError(len(bld))
    for b in data['buildings']:
        if b['asset']:
            key=b['asset']
            o=scene.objects['gulou_bld_'+key+'_02']
            name=('Source ' if key in ('hall','north') else 'Asset ')+key
            if o.instance_collection.name!=name or abs(o.location.z-b['grade']-(.85 if key=='hall' else 0.))>.00003:
                raise ValueError(('Asset misalignment',key))
    terrain=array(scene.objects['gulou_terrain_site_02'].data)
    if not np.array_equal(terrain,np.asarray(data['surface']['vertices'],'f')):
        raise ValueError('Reopened terrain')
    if bpy.data.filepath!=str((here/'campus.blend').resolve()):raise ValueError('Wrong version')
    inheritance=linked_heritage(here,scene)
    if (here/'court.json').exists():
        from court6 import audit as audit_court
        garden['court']=audit_court(scene,here)
    if (here/'stands.json').exists():
        from streetscene6 import audit as verify_furniture
        garden['stands']=verify_furniture(scene,here)
    if export:
        from stream6 import export as motion_geometry
        motion_geometry(here/'survey.geo')
    facts=dict(edition=scene['edition'],draft=scene['draft'],libraries=sorted(libs),buildings=len(bld),heritage=inheritance,
               objects=len(scene.objects),polygons=len(data['surface']['faces']),garden=garden,
               attribution=scene['attribution'],urban=load(here/'context.json')['ways'])
    print('Reopened',facts,flush=True)
    return facts


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('dest',type=Path)
    p.add_argument('--previous',type=Path)
    p.add_argument('--site',type=Path)
    p.add_argument('--district',type=Path)
    p.add_argument('--surround',type=Path)
    p.add_argument('--heritage',type=Path)
    p.add_argument('--garden',type=Path)
    p.add_argument('--draft',action='store_true',help='Scratch only: keep large libraries in place with symbolic links')
    p.add_argument('--export',action='store_true')
    a=p.parse_args()
    if a.previous:package(a)
    else:
        check=audit(a.dest.resolve(),a.export)
        if not (a.dest/'campus.json').exists():json_write(a.dest/'campus.json',check)
