"""Render the exact previous gate, lens, orientation, seed, dimensions and sample count."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus2'),str(HERE.parent/'campus')]
import bpy,shoot

GROUPS={
 'north':'portal lobby',
 'hall':'gate stalls balcony',
 'west':'west_hero west_front west_reverse west_detail west_lobby west_gallery',
 'east':'east_hero east_inside east_detail',
 'museum':'museum_hero museum_inside museum_detail',
 'quads':'sw_hero sw_attic se_above se_lecture jia_above jia_inside bing_hero bing_room wu_hero wu_inside xin_hero xin_inside',
 'campus':'courts archive west_quad east_quad south_quad residence site library track',
}

def take(folder,key,subset):
    scene=shoot.load(folder/(key+'.blend'))
    dest=folder/'views'
    dest.mkdir(exist_ok=True)
    scene.render.use_persistent_data=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=3
    shots=json.loads((HERE.parents[2]/'docs/evidence/campus-02/manifest.json').read_text())['views']
    extra={'hankou':(1170,7),'grass':(1152,7),'doorway':(928,6),'across':(968,5),'tower':(1280,8)}
    names=GROUPS[key].split()
    if key=='campus': names=['hankou','grass']+names+['doorway','across','tower']
    for k in subset or names:
        if k=='tower':
            # Retain 'grass' as a separate tight shot. Allow sky above the tower.
            c=scene.objects['grass'].copy()
            c.data=c.data.copy()
            c.name='tower'
            scene.collection.objects.link(c)
            c.data.lens=27.5
            c.data.shift_y=.018
            c['aspect']=1.59
            bpy.context.view_layer.update()
        if k in extra:
            shoot.render(scene,dest,k,*extra[k])
            continue
        rec=shots[k]
        scene.cycles.seed=rec['seed']
        cam=scene.objects[k]
        if shoot.pose(cam)!=rec['pose']:
            raise ValueError('Camera drift '+k)
        shoot.render(scene,dest,k,rec['pixels'][0],rec['samples'])
        after=json.loads((dest/(k+'.json')).read_text())
        for f in ('pose','seed','engine','pixels','samples'):
            if rec[f]!=after[f]:raise ValueError((k,f))

if __name__=='__main__':
    take(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3:])
