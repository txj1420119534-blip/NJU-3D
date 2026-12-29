"""Attach the VR25 and VR35 furniture layer to a *new* street library.
The campus file addresses it with //street.blend and needs no edits.
"""
from pathlib import Path
import json,csv,sys,os,shutil,argparse
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble6 import open_scene,sha,instance,load,HEROES
from cycle6 import cycle,bin_unit,seat
from kit import mesh_check,Palette,Batch,json_write


def support(src,marks,register):
    lib=load(src/'survey.parts.json')['instances']
    with (marks/'support.csv').open() as f:poses=list(csv.DictReader(f))
    raw=np.loadtxt(marks/'support.txt')
    if len(poses)!=len(register['contacts']) or len(poses)!=len(raw):raise ValueError('Axle count')
    if np.max(np.abs(raw[:,:3]-np.array(register['contacts'])-[0,0,.15]))>1e-6:
        raise ValueError('Contact manifest')
    delta=0.
    for i,row in enumerate(poses):
        if int(row['frame'])!=i or int(row['cut'])!=i:raise ValueError('Ray order')
        floor=lib[int(row['floor_id'])][1]
        if floor not in ('gulou_terrain_site_02','gulou_way_surface_service'):
            raise ValueError(('Hard ground required',floor,i))
        delta=max(delta,abs(float(row['floor'])-.15))
    if delta>.00025:raise ValueError(('Unexpected contact surface',delta))
    return dict(max_m=round(delta,7),tyres=len(poses),source=sha(marks/'support.csv'))


def ties(sc,paving,b):
    palette=Palette('gulou_street06')
    modules=bpy.data.collections.new('G06_through_lane')
    paving.children.link(modules)
    forms={}
    ledger={}
    for key in sorted(set(row['type'] for row in b['objects'])):
        group=bpy.data.collections.new('G06_stand_'+key)
        mesh=cycle(int(key[5:])) if key.startswith('cycle') else seat() if key=='seat' else bin_unit()
        ob=mesh.build('gulou_outer_'+key+'_06',palette,group)
        ledger[key]=dict(triangles=mesh_check(ob.data),used=0)
        forms[key]=group
    for i,row in enumerate(b['objects']):
        key=row['type']
        ob=instance(modules,f'gulou_stop_{i:03}_06',forms[key],[*row['at'],row['rotation']])
        ob.rotation_euler=row['euler']
        ob.empty_display_size=.153
        ob['source']=row['source']
        ob['station']=row['uv']
        ob['interpretation']='Staged autumn. Position and colour are illustrative.'
        ledger[key]['used']+=1
    pad={}
    for key,rec in b['surfaces'].items():
        g=Batch()
        v=rec['points']
        g.add(key,v,[(i,i+1,i+2) for i in range(0,len(v),3)])
        ob=g.build('gulou_library_'+key+'_06',palette,modules)
        pad[key]=mesh_check(ob.data)
    for key,mat in palette.items():
        m=mat.node_tree.nodes.get('Principled BSDF')
        if key.startswith('bicycle_'):
            m.inputs['Metallic'].default_value=.16
            m.inputs['Roughness'].default_value=.323
        if key in ('basket','rim_bright','alloy','clamp','footplate'):
            m.inputs['Metallic'].default_value=.623
            m.inputs['Roughness'].default_value=.396
    return dict(units=ledger,ground=pad)


def audit(sc,root):
    inventory=load(root/'stands.json')
    expected=load(root/'street.json')['stands']
    group=sc.objects['gulou_paving_06'].instance_collection
    objects=group.children['G06_through_lane'].objects
    if len(objects)!=len(inventory['objects'])+2:raise ValueError('Furniture count')
    seen={}
    ref=inventory['contacts']
    reach=[]
    for i,record in enumerate(inventory['objects']):
        ob=objects[f'gulou_stop_{i:03}_06']
        key=record['type']
        if ob.instance_collection.name!='G06_stand_'+key or (
                np.max(np.abs(np.array(ob.location)-record['at']))>.00008):
            raise ValueError((ob.name,'wrong station or module'))
        if key not in seen:
            mesh=ob.instance_collection.objects[0].data
            if mesh_check(mesh)!=expected['units'][key]['triangles']:raise ValueError(key)
            seen[key]=0
        seen[key]+=1
        if key.startswith('cycle'):
            m=np.array(ob.matrix_world)
            for x in (-.535,.535):reach.append((m@np.array([x,0.,0.,1.]))[:3])
    d=np.array(reach)-ref
    if abs(d[:,2]).max()>.0008 or np.linalg.norm(d[:,:2],axis=1).max()>.0017:
        raise ValueError(('Wheel footprints',abs(d).max(0)))
    for key,q in expected['units'].items():
        if seen[key]!=q['used']:raise ValueError('Instance count')
    for key,n in expected['ground'].items():
        if mesh_check(objects['gulou_library_'+key+'_06'].data)!=n:raise ValueError(key)
    return dict(**expected,offset=np.round(abs(d).max(0),7).tolist(),layout=inventory['report'])


def build(src,marks,out,shared):
    b=load(marks/'stands.json')
    if sha(src/'metric.json')!=b['source'] or sha(src/'garden.json')!=b['garden']:
        raise ValueError('Assembly or street revision changed')
    if (src/'stands.json').exists():raise ValueError('Already applied')
    test=support(src,marks,b)
    ledger=load(src/'street.json')
    out.mkdir(parents=True,exist_ok=False)
    def copy(here,f):
        if not (here/f).is_file() or (here/f).is_symlink():raise FileNotFoundError(f)
        if shared:os.link(here/f,out/f)
        else:shutil.copy2(here/f,out/f)
    for key in (*HEROES,'campus','district','context','public'):copy(src,key+'.blend')
    for k in (*[h+'-06' for h in HEROES],'district','context','public','garden','beds',
              'contour','court','metric','movement','siting'):copy(src,k+'.json')
    for f in ('cover.npz','grass.npz'):copy(src,f)
    copy(marks,'stands.json')
    sc=open_scene(src/'street.blend')
    fitting=ties(sc,bpy.data.collections['G06_streets'],b)
    ledger['stands']=dict(**fitting,probes=test)
    print('Fittings',fitting,flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'street.blend'),compress=True)
    json_write(out/'street.json',ledger)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for k in ('src','marks','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--link-cache',action='store_true')
    a=cli.parse_args()
    build(a.src.resolve(),a.marks.resolve(),a.out.resolve(),a.link_cache)
