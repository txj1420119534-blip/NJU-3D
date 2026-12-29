"""Cycles inspection of individual street trees and the canopy spacing."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
import bpy
from kit import Batch,Palette,mesh_check
from district import light,aim,shoot
from platanus import specimen

def study(dest,seed,count,w,spp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    dest.mkdir(parents=True,exist_ok=False)
    light(sc)
    stock=[]
    palette=Palette()
    for i in range(count):
        ob=specimen(seed+i).build('Plane %02d'%i,palette,sc.collection)
        print('Triangles',mesh_check(ob.data),flush=True)
        stock.append(ob)
        sc.collection.objects.unlink(ob)
    g=Batch()
    g.box('moss',0,0,-.21,124,175,.344)
    g.box('basalt',0,0,-.098,11.84,174,.161)
    for sign in (-1,1):
        g.box('granite',5.961*sign,0,.031,.136,174,.17)
        g.box('concrete',10.65*sign,0,-.081,3.6,172,.16)
        for j in range(-1,7):
            tree=stock[(j*3+sign)%count].copy()
            tree.location=sign*7.463,j*9.17,0
            tree.rotation_euler.z=j*1.79+sign
            sc.collection.objects.link(tree)
    g.build('Study ground',palette,sc.collection)
    for label,eye,look,mm in [('cross',(1.77,-12.,1.629),(.013,9.,4.219),24),
            ('trunk',(6.636,-3.682,1.639),(7.535,.148,2.12),24),
            ('crown',(3.764,-2.222,3.52),(7.642,2.793,11.8),24)]:
        aim(sc,eye,look,mm)
        shoot(sc,dest/(label+'.png'),w,round(w*.675),spp)

if __name__=='__main__':
    study(Path(sys.argv[1]).resolve(),*(int(v) for v in sys.argv[2:]))
