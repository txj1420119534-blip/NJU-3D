"""Pair the isolated roof shots only after testing the whole mounted assembly."""
import json
import argparse
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from porchbook6 import publish,sha

CAPTIONS={
    'gable':('塔顶','彩屏与十字脊','从红星往上看，斜脊上的瓦当和横脊的镂空会分别接住侧光。',.58,.452),
    'fold':('折面','红星的漆面','从背光的折面拖到右侧亮面，观察靠近棱边的旧漆与受光面。',.66,.32),
    'cap':('瓦当','盘龙与金格栅','看盘龙边缘、金色斜框和脊兽的白眼。题材参考档案馆，纹饰轮廓为推定。',.49,.492),
    'courses':('搭接','筒瓦与沟瓦','沿一列瓦由左上向右下看，注意釉色随搭接处改变，灰尘积在背光面。',.464,.562),
    'spirelet':('脊饰','卷尾与镂空','从卷尾的亮边看到后方的镂空脊，在背光处比较陶土颜色。',.344,.27)}
STOPS=dict(gable=7.1,fold=7.1,cap=8.5,courses=7.1,spirelet=9.5)


def pair(args):
    doc=json.loads(args.rig.read_bytes())
    ready=doc['inspection']
    schema=ready['cameras']
    spans={}
    for r in ready['courses'].values():
        for k,n in r['units'].items():spans[k]=spans.get(k,0)+n
    if (spans!={'gable':448,'roll':1372,'pan':1372} or len(ready['mounts'])!=5
            or ready['star_corners']!=60):raise ValueError('Stale roof')
    def take(folder,control):
        path=folder/'proof.json'
        rec=json.loads(path.read_bytes())
        if (not rec['roof'] or rec['control']!=control or rec['sun'] is not None or
             rec['standoff']!=ready['stand'] or rec['pitch']!=ready['pitch'] or
             set(rec['photos'])!=set(CAPTIONS) or len(rec['geometry'])!=27 or
             rec['sha256']!=(doc['inputs']['Gulou-Corner'] if control else doc['sha256'])):
            raise ValueError(('Wrong series',path))
        shots={}
        for k,v in rec['photos'].items():
            cam=schema[k]
            matrix=np.array(v['matrix'])
            if (not np.allclose(cam['matrix'],matrix,atol=1.e-5,rtol=0) or cam['lens']!=v['lens']):
                raise ValueError(('Perspective',k))
            photo=folder/(k+'.jpg')
            if sha(photo)!=v['sha256'] or photo.stat().st_size!=v['bytes']:raise ValueError(k)
            shots[k]=(photo,v['sha256'])
        return rec,shots,[(rec['width'],rec['samples'],sha(path))]
    a,left,controls=take(args.original,True)
    b,right,finishes=take(args.treated,False)
    if a['geometry']!=b['geometry'] or a['lighting']!=b['lighting']:
        raise ValueError(('Geometry or lighting changed',
                [k for k,v in a['geometry'].items() if b['geometry'].get(k)!=v]))
    views={}
    for k in CAPTIONS:
        if a['photos'][k]['focus']!=b['photos'][k]['focus']:raise ValueError('Focus shifted')
        views[k]=dict(**schema[k],focus=b['photos'][k]['focus'],fstop=STOPS[k])
    inventory=dict(meshes=a['geometry'],lights=a['lighting'],courses=spans,angle=ready['pitch'],
                   shift=ready['stand'],north=doc['inputs']['Gulou-Corner'],roof=doc['sha256'])
    publish(args,views,CAPTIONS,left,right,controls,finishes,inventory,'crown','北大楼塔顶')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('file','rig','original','treated'):p.add_argument(k,type=Path)
    p.add_argument('--width',type=int)
    pair(p.parse_args())
