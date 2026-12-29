import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cycle6 import cycle,seat,bin_unit,Batch
from district import light,aim,shoot,Palette,mesh_check
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
light(sc)
sc.render.threads=1
palette=Palette('gulou_lane06')
out=Path(sys.argv[1])
out.mkdir(exist_ok=False)
for k,o in [('bicycle',cycle(2)),('seat',seat()),('bin',bin_unit()),('teal',cycle(0)),('sport',cycle(7)),('grey',cycle(3))]:
    obj=o.build(k,palette,sc.collection)
    print(k,mesh_check(obj.data),flush=True)
    obj.location={'bicycle':(0,0,0),'seat':(.39,2.96,0),'bin':(-.642,1.875,0),'teal':(0,.938,0),'sport':(2.064,2.694,0),'grey':(0,-5,0)}[k]
g=Batch()
g.box('concrete',0,0,-.062,110,110,.124)
g.build('ground',palette,sc.collection)
for i,(eye,look,f) in enumerate([((1.857,-3.536,1.163),(.02,0,.489),60.),((-.986,-7.43,.764),(0.,-5.,.558),40.),((1.795,.107,1.446),(.106,1.9,.428),28.)],1):
    aim(sc,eye,look,f)
    shoot(sc,out/f'{i:03}.png',716,399,5)
