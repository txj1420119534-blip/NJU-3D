"""Re-use documented optical settings. The fifth study only changes light and geometry."""
from pathlib import Path
import sys,json,os
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus4'),str(HERE.parent/'campus3'),str(HERE.parent/'campus')]
import bpy,shoot,setlight
from shoot3 import GROUPS
from mathutils import Vector

def autumn(scene):
    for o in scene.objects:
        if o.type=='LIGHT' and o.data.type=='SUN' and not o.library:
            o.rotation_euler=Vector((.54,.828,-.505)).to_track_quat('-Z','Y').to_euler()
            o.data.energy=5.4
            o.data.angle=.049
            o.data.color=(1,.754,.526)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.61
    scene.cycles.max_bounces=9
    scene.cycles.diffuse_bounces=5
    scene.cycles.glossy_bounces=4
    scene.cycles.transparent_max_bounces=12
    scene.view_settings.exposure=-.14

def take(folder,maps,key,subset):
    scene=shoot.load(folder/(key+'.blend'))
    dest=folder/'views'
    dest.mkdir(exist_ok=True)
    scene.render.use_persistent_data=True
    scene.render.use_motion_blur=False
    scene.render.threads_mode='FIXED'
    scene.render.threads=int(os.getenv('STILL_THREADS','2'))
    if key!='campus':
        setlight.light(scene,maps)
        autumn(scene)
    evidence=HERE.parents[2]/'docs/evidence'
    shots=json.loads((evidence/'campus-03/manifest.json').read_text())['views']
    shots.update(json.loads((evidence/'campus-04/manifest.json').read_text())['views'])
    names=GROUPS[key].split()
    if key=='west':names.remove('west_gallery')
    if key=='campus':names=['tower','hankou','doorway','across','grass']+names+['lanterns']
    for k in subset or names:
        if key=='campus':
            back=next(o for o in scene.objects if o.name.startswith('Gulou 04 | distant skyline'))
            back.hide_render=k=='site'
        if k=='lanterns':setlight.twilight(scene)
        rec=shots[k]
        scene.cycles.seed=rec['seed']
        if shoot.pose(scene.objects[k])!=rec['pose']:raise ValueError('Camera drift '+k)
        shoot.render(scene,dest,k,rec['pixels'][0],rec['samples'])
        after=json.loads((dest/(k+'.json')).read_text())
        for f in ('pose','seed','engine','pixels','samples'):
            if rec[f]!=after[f]:raise ValueError((k,f))

if __name__=='__main__':
    take(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],sys.argv[4:])
