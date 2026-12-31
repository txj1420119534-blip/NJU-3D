"""Camera and object motion exchange. Positions are ENU metres, lenses are mm."""
from __future__ import annotations

import argparse
import json
from math import cos, sin, radians
from pathlib import Path
import struct

import numpy as np

PRESETS = {
    'day': (0.,144.,48.,.31),
    'gold': (1.,243.,19.2,.37),
    'dusk': (2.,250.,6.2,.67),
    'blue': (3.,262.,4.4,.87),
}


def unit(v):
    a=np.asarray(v,dtype=float)
    if np.linalg.norm(a)<1.e-8:
        raise ValueError('Degenerate vector')
    return a/np.linalg.norm(a)


def axes(view):
    d=unit(np.subtract(view['aim'],view['eye']))
    r=unit(np.cross(d,[0.,0.,1.]))
    v=unit(np.cross(r,d))
    angle=view.get('roll_rad',0.)
    return d,r*cos(angle)-v*sin(angle),v*cos(angle)+r*sin(angle)


def weather_flags(frame,day,altitude):
    """Pack optional Scope studies above the original camera bits 0 to 21."""
    model=frame.get('sky_model')
    flags=0
    if model is not None:
        if (model not in ('clear','overcast') or frame.get('rain') or frame.get('indoor')
                or not 0 <= day <= 1 or not 0 < altitude <= radians(90)):
            raise ValueError('Analytic sky requires exterior daylight and positive solar altitude')
        flags |= (1 if model=='clear' else 2) << 22
    for key,bit in (('dormant',24),('washed',25)):
        active=frame.get(key,False)
        if not isinstance(active,bool):
            raise ValueError(f'{key} must be true or false')
        if active:
            if frame.get('indoor'):
                raise ValueError(f'{key} requires an exterior view')
            flags |= 1 << bit
    return flags


def encode(frame,index):
    d,r,v=axes(frame)
    eye=frame['eye']
    x,y=frame.get('shift',(0.,0.))
    sky,az,el,ev=PRESETS[frame.get('mood','day')]
    az=radians(frame.get('bearing',az))
    el=radians(frame.get('elevation',el))
    flags=frame.get('cut',index)
    if flags<0 or flags>65535:
        raise ValueError('Invalid shot index')
    flags |= 65536 if frame.get('indoor') else 0
    flags |= 131072 if frame.get('actors') else 0
    flags |= 262144 if frame.get('fountain') else 0
    flags |= 524288 if frame.get('damp') else 0
    flags |= 1048576 if frame.get('skylight') else 0
    flags |= 2097152 if frame.get('rain') else 0
    flags |= weather_flags(frame,frame.get('day',sky),el)
    row=[*eye,*d,*r,*v,frame['lens']/36.,x,y,frame.get('ev',ev),frame.get('t',index/24.),
         frame.get('day',sky),az,el,frame.get('haze',1.),frame.get('focus',20.),frame.get('aperture',0.)]
    if not np.isfinite(row).all() or not .0<row[12]<60. or not 0<=row[17]<=3:
        raise ValueError(f'Invalid view {index}')
    return struct.pack('<23fI',*row,flags)


def write(path,frames,models=(),poses=None):
    if not frames:
        raise ValueError('No frames')
    with path.open('xb') as out:
        out.write(struct.pack('<8sII',b'XLreel01',len(frames),len(models)))
        for i,frame in enumerate(frames):
            out.write(encode(frame,i))
        if models:
            np.array(models,dtype='<u4').tofile(out)
            transforms=np.asarray(poses,dtype='<f4')
            if transforms.shape!=(len(frames),len(models),3,4) or not np.isfinite(transforms).all():
                raise ValueError('One world transform required per actor per frame')
            transforms.tofile(out)
    print('Views',len(frames),'moving meshes',len(models))


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('names',nargs='*')
    p.add_argument('--interval',type=int,default=1)
    args=p.parse_args()
    d=read(args.source)
    if 'frames' in d:
        v=[dict({'cut':0},**f) for f in d['frames'][::args.interval]]
    else:
        v=[d[k] for k in (args.names or list(d))]
    write(args.output,v)
