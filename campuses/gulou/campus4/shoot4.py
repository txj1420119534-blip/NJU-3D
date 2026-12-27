"""Render matched stills and separate lighting studies from the fourth master."""
from pathlib import Path
import sys,json,os
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus3'),str(HERE.parent/'campus')]
import bpy,shoot,setlight
from shoot3 import GROUPS

def take(folder,maps,key,subset):
    scene=shoot.load(folder/(key+'.blend'))
    dest=folder/'views'
    dest.mkdir(exist_ok=True)
    scene.render.use_persistent_data=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=int(os.getenv('STILL_THREADS','2'))
    if key!='campus':setlight.light(scene,maps)
    shots=json.loads((HERE.parents[2]/'docs/evidence/campus-03/manifest.json').read_text())['views']
    names=GROUPS[key].split()
    if key=='west':names.remove('west_gallery')
    if key=='campus':names=['tower','hankou','doorway','across','grass']+names+['lanterns']
    for k in subset or names:
        if key=='campus':
            # A context ring far beyond the site is visible at eye level.
            # Exclude it from the inventory plan, keep camera and map unchanged.
            back=next(o for o in scene.objects if o.name.startswith('Gulou 04 | distant skyline'))
            back.hide_render=k=='site'
        if k=='lanterns':
            setlight.twilight(scene)
            shoot.render(scene,dest,k,1248,12)
            continue
        rec=shots[k]
        scene.cycles.seed=rec['seed']
        cam=scene.objects[k]
        if k=='hankou':
            # Preserve the camera in gate-local metres as the ground has moved.
            import copy
            rec=copy.deepcopy(rec)
            gate_z=json.loads((folder/'gate.json').read_text())['z']
            if abs(cam.location.z-gate_z-1.72)>1e-5:raise ValueError('Gate-local drift')
            rec['pose']['matrix'][2][3]=cam.location.z
        if k=='hankou':
            delta=max(abs(a-b) for aa,bb in zip(shoot.pose(cam)['matrix'],rec['pose']['matrix']) for a,b in zip(aa,bb))
            if delta>2e-6:raise ValueError('Gate rotation drift')
            rec['pose']=shoot.pose(cam)
        if shoot.pose(cam)!=rec['pose']:
            raise ValueError('Camera drift '+k)
        shoot.render(scene,dest,k,rec['pixels'][0],rec['samples'])
        after=json.loads((dest/(k+'.json')).read_text())
        for f in ('pose','seed','engine','pixels','samples'):
            if rec[f]!=after[f]:raise ValueError((k,f))

if __name__=='__main__':
    take(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],sys.argv[4:])
