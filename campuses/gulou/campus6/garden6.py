"""Install relative streets and garden libraries and replay a site-specific transplant."""
import json
from random import Random
import numpy as np
import bpy
from mathutils import Vector
from assemble6 import link,instance,array,load
from kit import mesh_check

CIVIC_FILES=('public.blend','public.json','street.blend','street.json','garden.json','cover.npz')


def library(here,stock):
    src=here/'street.blend'
    with bpy.data.libraries.load(str(src),link=True) as (available,used):
        used.collections=['G06_streets']
        used.meshes=[row['name'] for row in stock['trees']]
    if not all(used.meshes):raise ValueError('Missing tree asset')
    used.collections[0].library.filepath='//street.blend'
    return used.collections[0],used.meshes


def lamps(scene,data):
    m=scene.objects['gulou_lamps_02'].data
    xyz=array(m).reshape(-1,44,3)
    raw=data['lamps']
    old=np.asarray(raw['before'])
    new=np.asarray(raw['after'])
    if not np.allclose(xyz[:,:6,:2].mean(1),old,atol=.00015,rtol=0):
        raise ValueError('Lamp order changed')
    offset=np.c_[new-old,raw['delta']]
    xyz+=offset[:,None,:].astype('f')
    m.vertices.foreach_set('co',xyz.ravel())
    m.update()


def shade(scene,here,data):
    # Keep animation, UV and topology of all four heritage scatter batches.
    # Affected geometry tucks just below the new pavement in every shape key.
    with np.load(here/'cover.npz') as file:
        for key in file.files:
            ids=file[key]
            if len(ids)!=data['scatter'][key]:raise ValueError('Occlusion index')
            m=scene.objects[key].data
            xyz=array(m)
            xyz[ids,2]-=.306
            m.vertices.foreach_set('co',xyz.ravel())
            if m.shape_keys:
                for block in m.shape_keys.key_blocks:
                    block.data.foreach_get('co',xyz.ravel())
                    xyz[ids,2]-=.306
                    block.data.foreach_set('co',xyz.ravel())
            m.update()


def nursery(scene):
    """Reuse 05 garden forms as renderable, wind-animated collection instances.

    Store inherited lightweight versions outside the visible scene. They still
    retain the new root coordinates for producing a mobile fallback.
    """
    makers={}
    legacy=bpy.data.collections.new('06 | Parked crown proxies')
    legacy.use_fake_user=True
    counts={}
    repl=[]
    for o in list(scene.objects):
        if o.type!='MESH' or not o.name.startswith('gulou_veg_tree_'):continue
        name=o.data.name
        label=name.removeprefix('gulou_veg_crown_').removeprefix('gulou_veg_grove5_tree_').split('_')[0]
        if label not in ('00','01','02','03','04','05'):continue
        if o.parent or o.constraints or o.modifiers or o.animation_data:raise ValueError(o.name)
        j=int(o.name.rsplit('_',1)[1])
        kind=('camphor','plane','cedar','maple','privet','ginkgo')[int(label)]
        form='gulou_veg_grove5_tree_%s_garden_%d'%(kind,(3*j+j//17)%2)
        if form not in makers:
            sub=bpy.data.collections.new('G06_grove_'+form.split('tree_')[1])
            sample=bpy.data.objects.new('06 Botanical | '+form.split('tree_')[1],bpy.data.meshes[form])
            sub.objects.link(sample)
            makers[form]=sub
        repl.append((o,o.name,makers[form],kind,form))
        counts[kind]=counts.get(kind,0)+1
    if len(repl)<1500:raise ValueError(('Missing low crown meshes',len(repl)))
    for o,name,sub,kind,form in repl:
        owners=list(o.users_collection)
        o.name='Proxy - '+name
        legacy.objects.link(o)
        new=bpy.data.objects.new(name,None)
        for col in owners:
            col.objects.unlink(o)
            col.objects.link(new)
        new.instance_type='COLLECTION'
        new.instance_collection=sub
        new.empty_display_size=.19
        new.location=o.location
        new.rotation_euler=o.rotation_euler
        new.scale=o.scale
        # Avoid brushwork at head level. The high forks have natural
        # variation; cap their extra horizontal spread facing small streets.
        new.scale.x*=1.041
        new.scale.y*=1.044
        new['proxy06']=o.name
        new['form06']=form
    return counts


def install(scene,here,garden):
    data=load(here/'garden.json')
    pub=load(here/'public.json')
    stock=load(here/'street.json')
    owner=bpy.data.collections.new('06 | Campus walks and memorials')
    scene.collection.children.link(owner)
    refs=link(here/'public.blend',[b['collection'] for b in pub.values()])
    for k,b in pub.items():
        ob=instance(owner,'gulou_civic_'+k,refs[b['collection']],b['pose'])
        ob['basis']=b['source']
        ob['title']=b['label']
        ob['accuracy']='image estimate'
    street,trees=library(here,stock)
    instance(owner,'gulou_paving_06',street,(0,0,0,0))
    changes={}
    def specimen(o,j):
        rng=Random(192700+j)
        s=rng.uniform(.848,1.137)
        o.data=trees[(7*j+j//len(trees)*2)%len(trees)]
        o.scale=(s*rng.uniform(.954,1.165),s*rng.uniform(.961,1.145),s*rng.uniform(.913,1.094))
        o.rotation_euler.z=rng.uniform(0,6.28)
        o['plane06']=int(j)
    for key,update in data['transplant'].items():
        obj=scene.objects[key]
        changes[key]=dict(before=list(obj.location),before_data=obj.data.name,after=update['xyz'])
        obj.location=update['xyz']
        if 'plane' in update:specimen(obj,update['plane'])
    for x,y,z,j in data['new_planes']:
        obj=bpy.data.objects.new('gulou_veg_boulevard_06_%03d'%j,trees[0])
        obj.location=(x,y,z)
        owner.objects.link(obj)
        specimen(obj,j)
    lamps(scene,data)
    shade(scene,here,data)
    restored=nursery(scene)
    scene['paths']='metric.json for terrain, garden.json for entrances, transplants and relative garden libraries.'
    return dict(transplants=changes,observations=data['summary'],paving=stock,monuments=list(pub),grove=restored)


def audit(scene,here):
    data=load(here/'garden.json')
    pub=load(here/'public.json')
    stock=load(here/'street.json')
    for k,b in pub.items():
        o=scene.objects['gulou_civic_'+k]
        c=o.instance_collection
        if c.library.filepath!='//public.blend' or c.name!=b['collection']:
            raise ValueError(k)
        if (Vector(b['pose'][:3])-o.location).length>.00012:
            raise ValueError('Placement')
        if sum(mesh_check(q.data) for q in c.objects)!=sum(b['triangles'].values()):
            raise ValueError('Public asset mismatch')
    paving=scene.objects['gulou_paving_06'].instance_collection
    for k,total in stock['street'].items():
        if mesh_check(paving.objects['gulou_way_'+k].data)!=total:raise ValueError(k)
    counts={}
    for ob in scene.objects:
        if 'plane06' in ob:
            if ob.data.library.filepath!='//street.blend':raise ValueError('Street type')
            if len(ob.data.shape_keys.key_blocks)!=3:raise ValueError('Wind')
            counts.setdefault(ob.data.name,[]).append(ob['plane06'])
    if sorted(j for group in counts.values() for j in group)!=list(range(data['summary']['plane_trees'])):
        raise ValueError('Plant numbering')
    for key,edit in data['transplant'].items():
        if (scene.objects[key].location-Vector(edit['xyz'])).length>.00016:raise ValueError(key)
    working=[o for o in scene.objects if 'proxy06' in o]
    if len(working)<1500:raise ValueError('Missing tree references')
    for o in working:
        if o.instance_collection.objects[0].data.name!=o['form06']:raise ValueError(o.name)
        if (bpy.data.objects[o['proxy06']].location-o.location).length>.0001:raise ValueError(o['proxy06'])
    lamp=array(scene.objects['gulou_lamps_02'].data).reshape(-1,44,3)[:,:6,:2].mean(1)
    if not np.allclose(lamp,data['lamps']['after'],atol=.00015,rtol=0):raise ValueError('Lamp movement')
    return dict(planes={k:len(v) for k,v in counts.items()},public=len(pub),
                modified=len(data['transplant']),surfaces=len(stock['street']),trees_refined=len(working))
