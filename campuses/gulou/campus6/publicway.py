"""Author edition 06 street layers separately from the protected ground mesh."""
from pathlib import Path
import argparse,json,sys
from random import Random
from math import hypot,cos,sin,tau
import numpy as np
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus5')]
from kit import Batch,Palette,COLOURS,json_write,mesh_check
from season import _boughs
from district import light,aim
from platanus import specimen,palmate

COLOURS.update(road_asphalt='494849',service_asphalt='635d5a',walk_apron='b3a99c',
     lawn_strip='637736',chalk_cross='eeeadb',
     kerb_sand='cdc9ba',kerb_cloud='c6c5bb',kerb_stone='b8b7b0',kerb_lime='dedacb',
     kerb_edge='989688',kerb_soil='a6a298',drain='383b39',storm='27292b',cast_iron='595851',
     yellow_leaf='c79036',pale_leaf='cba054',umber_leaf='975422',brown_leaf='a15d28',
     plane_turf0='42532a',plane_turf1='839239',plane_turf2='4b692b',plane_turf3='707d34')


def street_lip(b,key,p,q,width,rise,base):
    a,c=p[:2],q[:2]
    dx,dy=c[0]-a[0],c[1]-a[1]
    length=hypot(dx,dy)
    nx,ny=-dy/length*width*.5,dx/length*width*.5
    skin=[(x+nx*sign,y+ny*sign,z+h) for h in (base,rise)
          for (x,y,z),sign in ((p,-1),(q,-1),(q,1),(p,1))]
    b.add(key,skin,[(0,3,2,1),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7),(4,5,6,7)])


def layers(data):
    for k,label in (('asphalt','road_asphalt'),('service','service_asphalt'),('apron','walk_apron'),
                    ('crossing','chalk_cross'),('strip','lawn_strip')):
        P=data['surfaces'][k]['points']
        g=Batch()
        g.add(label,P,[(i,i+1,i+2) for i in range(0,len(P),3)])
        yield 'surface_'+k,g
    for k,w,top in [('street',.144,.132),('slow',.09,.103),('garden',.077,.038)]:
        g=Batch()
        rng=Random(1915)
        for e in data['kerbs'][k]:
            a,b=np.asarray(e[:3]),np.asarray(e[3:])
            color=rng.choice(('kerb_cloud','kerb_sand','kerb_lime','kerb_stone')) if k!='garden' else rng.choice(('kerb_edge','kerb_soil'))
            # A 6 mm joint between blocks. Embed the toe to accommodate grade.
            gap=(b-a)*.003/np.linalg.norm(b-a)
            street_lip(g,color,a+gap,b-gap,w,top,-.113)
        yield 'edge_'+k,g
    if 'grates' in data:
        grates=Batch()
        for x,y,z,a,gx,gy in data['grates']:
            g=Batch()
            g.box('storm',0,0,-.017,.754,.375,.034)
            for j in range(-6,7):g.box('cast_iron',j*.055,0,.003,.031,.341,.008)
            for s in (-1,1):
                g.box('drain',0,.181*s,.003,.767,.032,.011)
                g.box('drain',s*.366,0,.003,.034,.36,.011)
            grates.append(g,x,y,z,a)
            for j in range(len(grates.v)-len(g.v),len(grates.v)):
                u,v,h=grates.v[j]
                grates.v[j]=(u,v,h+gx*(u-x)+gy*(v-y))
        yield 'grates',grates
    if 'litter' in data:
        twigs=Batch()
        rng=Random(118)
        for x,y,z in data['litter']:
            palmate(twigs,Vector((x,y,z)),
                    rng.uniform(0,tau),rng.uniform(.033,.092),rng.uniform(-.018,.105),
                    rng.uniform(-.065,.084),rng.choice(('yellow_leaf','pale_leaf','umber_leaf','brown_leaf')))
        yield 'leaf_litter',twigs
    if 'tufts' in data:
        grass=Batch()
        rng=Random(175)
        u=rng.uniform
        for x,y,z in data['tufts']:
            for j in range(5):
                a=u(0,tau)
                h=u(.047,.148)
                start=(x+u(-.027,.027),y+u(-.024,.024),z-.006)
                dx,dy=cos(a),sin(a)
                tip=(start[0]+dx*h*.71,start[1]+dy*h*.71,z+h*.82)
                side=(-dy*.005,dx*.005)
                grass.face('plane_turf'+str(rng.randrange(4)),
                     [(start[0]-side[0],start[1]-side[1],start[2]),(tip[0]-side[0],tip[1]-side[1],z+h*.636),tip,
                      (start[0]+side[0],start[1]+side[1],z+.012)])
        yield 'island_grasses',grass


def avenues(folder,count):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.
    data=json.loads((folder/'garden.json').read_text())
    stats={}
    palette=Palette('gulou_way06')
    street=bpy.data.collections.new('G06_streets')
    sc.collection.children.link(street)
    for k,g in layers(data):
        ob=g.build('gulou_way_'+k,palette,street)
        stats[k]=mesh_check(ob.data)
        print(k,stats[k],flush=True)
    grove=bpy.data.collections.new('G06_platanus')
    sc.collection.children.link(grove)
    trees=[]
    for i in range(count):
        t=specimen(i*3%8).build('gulou_veg_grove5_tree_06_plane_%02d'%i,palette,grove)
        t.location=(95+i*21,-242,0)
        nt=mesh_check(t.data)
        _boughs(t,105+i,np.arange(9,8914,8))
        trees.append(dict(name=t.data.name,triangles=nt))
        print(t.data.name,nt,flush=True)
    light(sc)
    aim(sc,(-49.,-221.,176.),(-47.,-212.,0),46)
    sc.frame_end=8905
    sc.frame_set(1)
    if (folder/'street.blend').exists():raise FileExistsError('street.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'street.blend'),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(folder/'street.blend'),load_ui=False,use_scripts=False)
    for rec in trees:
        m=bpy.data.meshes[rec['name']]
        if mesh_check(m)!=rec['triangles'] or len(m.shape_keys.key_blocks)!=3:
            raise ValueError(rec)
    out=dict(street=stats,trees=trees,metres=True)
    json_write(folder/'street.json',out)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('--count',type=int,default=6)
    a=p.parse_args()
    avenues(a.folder.resolve(),a.count)
