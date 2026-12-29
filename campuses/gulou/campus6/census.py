"""Record edition 05 plant positions AFTER its several historic relocations."""
import sys
from pathlib import Path
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from assemble6 import open_scene,array
from kit import json_write


def collect(previous,out):
    scene=open_scene(previous/'campus.blend')
    if scene.get('edition')!='campus-05':raise ValueError('Expected edition 05')
    plants={}
    for o in sorted(scene.objects,key=lambda ob:ob.name):
        if not o.name.startswith(('gulou_veg_hedge_','gulou_veg_tree_','gulou_veg_canopy_',
                                  'gulou_veg_frontborder_','gulou_veg_05_')):continue
        plants[o.name]={'at':list(o.location),'scale':list(o.scale),'height':o.dimensions.z,
                        'width':max(o.dimensions.xy),'mesh':o.data.name}
    mats={}
    for key in ('verges_03','grove4_turf','grove4_fallen','grove5_fallen'):
        name='gulou_veg_'+key
        mats[name]=array(scene.objects[name].data)[:,:2]
    n=sum(k.startswith('gulou_veg_tree_') for k in plants)
    if n!=2029 or len(plants)<2600:raise ValueError(n)
    print(len(plants),'individual assets.',sum(map(len,mats.values())),'combined vertices',flush=True)
    out.mkdir(parents=True,exist_ok=False)
    json_write(out/'plants.json',plants)
    np.savez(out/'scatter.npz',**mats)


if __name__=='__main__':collect(*(Path(s).resolve() for s in sys.argv[1:]))
