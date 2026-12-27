"""Reopen and verify all measured interiors of the four multi-court footprints."""
from pathlib import Path
import sys
import json

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'approaches'),str(HERE.parent/'landmarks')]
from check import verify
import review

VIEWS={
    'relations':('relations',(77,217,44),(0,17,5.2),56),
    'hospital':('hospital',(-49,-56,2.21),(-4,-16,4.06),29),
    'dispatch':('dispatch',(21,-41,2.83),(1,-11,4.86),28),
    'courts':('hospital',(37,-61,56),(0,0,2),32),
    'quantum':('quantum',(-42,-59,10),(0,0,3),41),
    'glasshouse':('glasshouse',(47,-45,14),(0,0,1.8),31),
    'research':('northwest',(121,-157,82),(17,-4,8.76),30),
    'service':('service1',(78,-60,32),(-2,-43,4.),34),
    'front':('relations',(-71,115,47),(-4,4,3.01),36),
}


def audit(src,index,dest):
    data=json.loads(index.read_text(encoding='utf8'))
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),use_scripts=False,load_ui=False)
    sc=bpy.context.scene
    if sc['source_sha256']!=data['index']['source_sha256']:
        raise ValueError('Vector version')
    checks=verify(sc,dict(index=dict(**data['index'],absolute=[])))
    dg=bpy.context.evaluated_depsgraph_get()
    checks['courts']=[]
    for info in data['index']['groups']:
        key=info['key']
        row=data['plates'][key]
        col=sc.collection.children[info['collection']]
        if col['ids']!=row['id']:
            raise ValueError('Unexpected footprint')
        for ids in row['loops'][1:]:
            center=np.asarray(row['vertices'])[ids].mean(axis=0)
            hit,xyz,_,_,obj,_=sc.ray_cast(dg,(*center,40),(0,0,-1),distance=41.93)
            if hit:
                raise ValueError(('Roof encroached on court',key,obj.name,xyz))
            checks['courts'].append((key,center.tolist()))
    if len(checks['courts'])!=8:
        raise ValueError('Unexpected court count')
    print(checks,flush=True)
    dest.mkdir(exist_ok=False,parents=True)
    with (dest/'audit.json').open('x') as f:
        json.dump(checks,f,indent=2)


if __name__=='__main__':
    src,index,manifest,dest=map(Path,sys.argv[1:5])
    audit(src,index,dest)
    if len(sys.argv)>5:
        width,samples,*names=sys.argv[5:]
        review.CAMERAS.update(VIEWS)
        review.run(src,manifest,dest,int(width),int(samples),names or list(VIEWS))
