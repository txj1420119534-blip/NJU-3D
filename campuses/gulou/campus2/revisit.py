"""Render five matching supplementary cameras in either master. Does not save edits."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from world import EXTRAS, cameras, group
import shoot

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('blend',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('views',nargs='*',default=list(EXTRAS)[:5])
    ap.add_argument('--width',type=int,default=704)
    ap.add_argument('--samples',type=int,default=3)
    args=ap.parse_args()
    scene=shoot.load(args.blend)
    group('Supplementary cameras')
    cameras({k:EXTRAS[k] for k in args.views if k not in scene.objects})
    scene.render.use_persistent_data=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=3
    args.dest.mkdir(exist_ok=True,parents=True)
    for k in args.views:
        w,spp={'site':(1474,5),'courts':(1280,6),'track':(880,4),'library':(880,4)}.get(k,(args.width,args.samples))
        shoot.render(scene,args.dest,k,w,spp)
