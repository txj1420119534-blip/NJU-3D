"""Identical sight lines and pedestrian envelope probes, first 20 for plates."""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from portfolio6 import Finder


def prepare(src,dest):
    q=Finder(src)
    stations=[-53,-48,-42,-35,-31,-28.6,-27.66,-27,-26.5,-26,-25.5,-25,-24.5,-24,-23.8,-23,-22,-21,-19,-17]
    for i,y in enumerate(stations):
        x=np.interp(y,[-54,-27.66,-23.8,-21,-16],[-.59,-.27,-1.4,-1.4,-.4])
        g=np.interp(y,[-53,-35,-27.66,-23.8,-21,-16],[-2.9,-2.15,-1.86,-1.41,0,0])
        q.view('street'+str(i),'north',(x,y,g+1.64),(0,-12,3.48),23.55,ev=.286,temp=.24)
    for dz in [1.6,1.93,2.28,2.64]:
        for k in [0,-.54,.54]:
            for i,y in enumerate(np.linspace(-36,-23.8,123)):
                x=k+np.interp(y,[-53,-27.66,-23.8],[-.59,-.27,-1.4])
                g=np.interp(y,[-53,-35,-27.66,-23.8],[-2.9,-2.15,-1.86,-1.41])
                q.view(f'track{dz}_{k}_{i}','north',(x,y,g+dz),(0,-13,3.05),25.,ev=.26,temp=.24)
    q.write(dest)


def check(source,dest):
    a=np.genfromtxt(source,names=True,delimiter=',',ndmin=1)
    if len(a)!=1496 or not np.array_equal(a['frame'],np.arange(1496)):raise ValueError('Order')
    r=a[20:]
    stats=dict(stations=len(r),shoulder=int(np.sum(r['body_id']>=0)),centre=int(np.sum(r['path_id']>=0)),
               min_ray=float(min(r['clear'])),nearest=float(min(r['front'])))
    print(stats)
    with dest.open('x') as out:json.dump(stats,out,indent=2,allow_nan=False)
    if stats['shoulder'] or stats['centre'] or stats['min_ray']<1.32:raise SystemExit('Inspect planting')


if __name__=='__main__':
    if sys.argv[1]=='--check':check(*map(Path,sys.argv[2:]))
    else:prepare(*map(Path,sys.argv[1:]))
