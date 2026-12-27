"""Independent soft fill study for the north-facing museum facade.

Do not replace the matched series. The area source is a studio bounce card,
not a claim about the solar path or fixtures on campus.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from shoot5 import bpy,shoot,setlight,autumn,Vector

def study(folder,maps,out):
    out.mkdir()
    scene=shoot.load(folder/'museum.blend')
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    scene.render.use_persistent_data=True
    setlight.light(scene,maps)
    autumn(scene)
    key=bpy.data.lights.new('Facade study | Soft bounce','AREA')
    key.energy=23500
    key.shape='DISK'
    key.size=17
    key.color=(.94,.976,1)
    ob=bpy.data.objects.new(key.name,key)
    scene.collection.objects.link(ob)
    ob.location=(-11,32,19)
    ob.rotation_euler=(Vector((0,11,7))-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.view_settings.exposure=.36
    for name in ('museum_detail','museum_hero'):
        shoot.render(scene,out,name,1120,8)
if __name__=='__main__':study(*(Path(a).resolve()for a in sys.argv[1:]))
