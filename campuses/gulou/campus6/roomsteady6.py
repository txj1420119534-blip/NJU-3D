"""Projected contrast change over consecutive interior exposures.

Evaluate the same points on selected modelling planes in every frame.
The readings include occlusion, specular and subpixel line motion and are
a viewing aid only. No optical-flow warp is applied to camera negatives.
"""
from pathlib import Path
import argparse,json,sys,math
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest
from edit6 import rd


def grid(a,b,c,n=103,m=43):
    x,y=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m))
    return (np.array(a)[None,:]+x.reshape(-1,1)*np.array(b)+y.reshape(-1,1)*np.array(c))


def regions(key):
    if key=='office':
        return {
            'screen':grid((-.25,3.676,1.005),(.50,0.,0.),(0.,0.,.272)),
            'partition':grid((-.62,3.982,1.38),(.33,0.,0.),(0.,0.,.18)),
            'pot':grid((-.526,3.586,.812),(.065,0.,0.),(0.,0.,.098),21,29),
            'red cover':grid((.45,3.302,.847),(.177,0.,0.),(0.,.209,0.),43,31),
        }
    if key=='bottle':
        return {
            'desk':grid((.149,4.084,.747),(1.027,0.,0.),(0.,0.,.05),154,13),
            'notice':grid((1.391,3.46,1.639),(0.,.96,0.),(0.,0.,.25)),
            'pillow':grid((-.931,3.655,.724),(.449,0.,0.),(0.,0.,.061),84,19),
            'book stack':grid((.759,4.403,.821),(.195,0.,0.),(0.,0.,.119),63,22),
        }
    raise ValueError(key)


def run(o):
    file=o.roll/'exposure.json'
    exp=rd(file)
    meta=rd(o.blend.with_suffix('.json'))
    if (exp['sha256']!=digest(o.blend) or meta['sha256']!=exp['sha256'] or
            digest(o.take/'camera.txt')!=exp['track']):raise ValueError('Data')
    T=np.array(meta['local_to_ENU'])
    poses=np.loadtxt(o.take/'camera.txt')
    p=regions(meta['shot'])
    world={k:q@T[:,:3].T+T[:,3] for k,q in p.items()}
    w,h=exp['size']
    readings=[]
    changes={k:[] for k in p}
    prev=None
    for n in range(o.first,o.stop):
        src=o.roll/f'F{n:04d}.png'
        rec=rd(src.with_suffix('.json'))
        if (digest(src)!=rec['sha256'] or rec['exposure']!=digest(file) or rec['frame']!=n):
            raise ValueError(src)
        with Image.open(src) as im:
            y=np.asarray(im.convert('L'),dtype='f')
        v=poses[n]
        u,b=np.radians(v[3:5])
        right=np.array([math.cos(u),math.sin(u),0.])
        front=np.array([-math.sin(u)*math.cos(b),math.cos(u)*math.cos(b),math.sin(b)])
        up=np.cross(right,front)
        curr={}
        for k,xyz in world.items():
            q=xyz-v[:3]
            depth=q@front
            f=v[5]*w/(36.*depth)
            px=.5*(w-1)+f*(q@right)
            py=.5*(h-1)-f*(q@up)
            vals=map_coordinates(y,[py,px],order=1,mode='constant',cval=np.nan)
            vals[depth<=0.]=np.nan
            curr[k]=vals
            if prev is not None:
                last=prev[k]
                ok=np.isfinite(vals)&np.isfinite(last)
                dy=(vals-last)[ok]
                if len(dy)<.55*len(vals):continue
                contrast=.5*(np.std(vals[ok])+np.std(last[ok]))
                changes[k].append(dict(frame=n,visible=len(dy),mean=round(float(dy.mean()),4),
                             abs_mean=round(float(abs(dy).mean()),4),
                             contrast=round(float(contrast),4),
                             rel_mean=round(float(abs(dy).mean()/max(contrast,1.)),4),
                             p95=round(float(np.percentile(abs(dy),95)),4)))
        readings.append(round(float(y.mean()),4))
        prev=curr
    report={'track':exp['track'],'start':o.first,'stop':o.stop,
            'exposure':digest(file),'frame_luminance':readings,'change':changes}
    for k,lines in changes.items():
        if lines:
            print(k,len(lines),'mean abs',round(np.mean([r['abs_mean'] for r in lines]),3),
                  'relative',round(np.mean([r['rel_mean'] for r in lines]),3),
                  'max mean abs',max(r['abs_mean'] for r in lines),'worst p95',max(r['p95'] for r in lines))
    if not any(changes.values()):raise ValueError('No common samples')
    with o.result.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('blend','take','roll','result'):p.add_argument(k,type=Path)
    for k in ('first','stop'):p.add_argument(k,type=int)
    run(p.parse_args())
