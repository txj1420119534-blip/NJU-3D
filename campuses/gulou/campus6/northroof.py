"""Inspect the tower without loading the entire landscape."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from district import light,aim,shoot
from kit import Batch,Palette,mesh_check
from north6 import high,window_check,ROOF

def main(source,dest,labels):
    dest.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    with bpy.data.libraries.load(str(source),link=False) as (old,new):
        new.objects=[k for k in old.objects if k.startswith(ROOF)]
    for ob in new.objects:scene.collection.objects.link(ob)
    light(scene)
    g=Batch()
    p=Palette('gulou_heritage06')
    bpy.context.view_layer.update()
    print(high(scene,g,p),flush=True)
    ob=g.build('G06_crest',p,scene.collection)
    bpy.context.view_layer.update()
    print(mesh_check(ob.data),window_check(scene,ob.name),flush=True)
    sun=bpy.data.objects['Late morning']
    for label,eye,look,mm,ray in [
        ('front',(0,-63.67,26.346),(0,-6.69,29.85),176,(.39,.912,-.57)),
        ('high',(6.357,-15.344,32.973),(.528,-7.692,29.16),40,(.136,.857,-.47)),
        ('metal',(-.273,-17.645,29.747),(-.03,-9.321,27.875),62,(.412,.857,-.22)),
        ('carving',(3.817,-10.53,30.766),(1.894,-6.604,30.247),54,(.603,.833,-.561))]:
        if label not in labels:continue
        sun.rotation_euler=Vector(ray).to_track_quat('-Z','Y').to_euler()
        aim(scene,eye,look,mm)
        shoot(scene,dest/(label+'.png'),660,412,4)

if __name__=='__main__':main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3:])
