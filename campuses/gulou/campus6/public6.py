"""Author, save, reopen and test district landmarks as local-metre assets."""
from pathlib import Path
import sys
import argparse
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from kit import Palette, Batch, mesh_check, json_write
from district import light, aim, shoot
import monuments

INSPECT={
    'memorial':[('front',(2.18,-18.68,1.46),(0,-.15,3.027),43),
                ('close',(1.233,-6.659,2.523),(0,-.625,4.276),24),
                ('flight',(9.276,-12.279,8.968),(0,-1.641,2.33),32)],
    'lineage':[('front',(-1.24,-9.422,1.42),(.12,0,1.585),34),
               ('back',(-4.793,7.837,1.56),(.031,.1,1.481),36),
               ('brick',(-1.18,-3.188,1.717),(-.914,-.3,1.561),33)],
    'ding':[('front',(4.326,-9.422,1.135),(.12,0,2.02),37),
            ('casting',(-.19,-5.386,2.175),(0,-.5,2.403),34),
            ('bench',(7.334,-11.782,6.925),(0,0,1.218),28)]
}


def registry():
    return {k:(v,getattr(monuments,k)) for k,v in monuments.STUDIES.items() if hasattr(monuments,k)}


def create(scene,keys):
    assets=registry()
    results={}
    palette=Palette('gulou_civic06')
    for key in keys or assets:
        spec,fn=assets[key]
        group=bpy.data.collections.new('G06_'+key)
        group.use_fake_user=True
        group['title']=spec['label']
        group['basis']=spec['source']
        group['metres']=True
        parts=Batch(),Batch(),Batch()
        observations=fn(*parts)
        stats={}
        for node,b in zip(('body','ornament','planting'),parts):
            if b.f:
                o=b.build(f'gulou_civic_{key}_{node}_06',palette,group)
                stats[node]=mesh_check(o.data)
                o['source']=spec['source']
                o['component']=node
        results[key]=dict(**spec,collection=group.name,triangles=stats,observations=observations)
        print('Prototype',key,stats,flush=True)
    return results


def proof(folder,buildings,views,w,samples):
    bpy.ops.wm.open_mainfile(filepath=str(folder/'public.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    for ob in list(scene.objects):
        if ob.name.startswith("Display "):bpy.data.objects.remove(ob,do_unlink=True)
    for key,b in buildings.items():
        group=bpy.data.collections[b['collection']]
        triangles=sum(mesh_check(o.data) for o in group.objects)
        if triangles!=sum(b['triangles'].values()):raise ValueError(key)
        print('Reopened',key,triangles,flush=True)
        if not views:continue
        scene.collection.children.link(group)
        pavement=Batch()
        pavement.box('moss',0,0,-.333,82,79,.454)
        base=pavement.build('Temporary visual inspection',Palette(),scene.collection)
        sun=bpy.data.objects['Late morning']
        for suffix,eye,look,lens in INSPECT[key]:
            name=key+'-'+suffix
            if not set(views)&{name,key,'all'}:continue
            direction=(.535,.711 if eye[1]<0 else -.711,-.879)
            sun.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
            aim(scene,eye,look,lens)
            shoot(scene,folder/(name+'.png'),w,round(w*.647),samples)
        scene.collection.children.unlink(group)
        bpy.data.objects.remove(base,do_unlink=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('--only',nargs='*')
    p.add_argument('--views',nargs='*')
    p.add_argument('--samples',type=int,default=5)
    p.add_argument('--width',type=int,default=572)
    a=p.parse_args()
    folder=a.folder.resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    records=create(scene,a.only)
    light(scene)
    for i,b in enumerate(records.values()):
        ob=bpy.data.objects.new('Display '+b['label'],None)
        ob.instance_type='COLLECTION'
        ob.instance_collection=bpy.data.collections[b['collection']]
        ob.location=(i*28.,0,0)
        scene.collection.objects.link(ob)
    aim(scene,(8,-32,10),(0,0,2.37),43)
    folder.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'public.blend'),compress=True)
    # Keep only the selected prototype in each local lighting study.
    json_write(folder/'public.json',records)
    proof(folder,records,a.views,a.width,a.samples)


if __name__=='__main__':main()
