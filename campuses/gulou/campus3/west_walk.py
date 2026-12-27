"""Alternate West entrance photo study, not an edit to the campus path network."""
from pathlib import Path
from random import Random
import sys,json
import bpy

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus2'),str(HERE.parent/'campus')]
from west_photos import fit
from shoot import load, render, pose
from fabric import Parts

def run(base,output):
    before=json.loads((base/'views/west_photo_entry.json').read_text())
    output.mkdir(parents=True,exist_ok=False)
    scene=load(base/'west.blend')
    fit(scene,'west_photo_entry')
    cam=scene.objects['west_photo_entry']
    if pose(cam)!=before['pose']:raise ValueError('West entrance camera drift')
    cam.name='west_walk'
    scale=scene['conversion']
    stone=next(m for m in bpy.data.materials if 'mat_west_stone_' in m.name)
    g=Parts()
    start=16.90*scale
    width=5.104*scale
    # Slightly darker joints and four longitudinal rows like the existing forecourt.
    g.box(0,start+15.6,0,-.021,31.2,width+.025,.038)
    for i in range(24):
        for j in range(4):
            g.box(1,start+.65+1.3*i,(j-1.5)*width/4,.002,1.289,width/4-.009,.009)
    g.emit('West entrance | paving study',{0:next(m for m in bpy.data.materials if 'mat_west_granite_' in m.name),1:stone})
    rng=Random(10651)
    example=next(o for o in scene.objects if o.name.startswith('Garden_West_Return'))
    for side in (-1,1):
        g=Parts()
        g.box(0,start+15.6,side*(width/2+.41),.395,31.2,.78,.866)
        g.emit('West entrance | clipped boxwood',{0:next(m for m in bpy.data.materials if 'mat_west_hedge_' in m.name)})
        for i in range(42):
            ob=example.copy()
            scene.collection.objects.link(ob)
            ob.location=(start+.42+.73*i,side*(width/2+rng.uniform(.38,.45)),rng.uniform(.13,.195))
            ob.rotation_euler.z=rng.uniform(-.2,.2)
            ob.scale=(rng.uniform(.88,1.11),rng.uniform(.87,1.06),rng.uniform(.96,1.22))
    bpy.context.view_layer.update()
    scene.cycles.seed=before['seed']
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    render(scene,output,'west_walk',before['pixels'][0],before['samples'])
    after=json.loads((output/'west_walk.json').read_text())
    for k in ('pose','pixels','engine','samples','seed'):
        if after[k]!=before[k]:raise ValueError(k)
    print('Photo-only study. Same pose and exposure settings. Width m',width)

if __name__=='__main__':
    run(*[Path(name).resolve()for name in sys.argv[1:]])
