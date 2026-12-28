"""Create a continuous gate-to-stacks shot and a camera programme for Xianlin.

The timeline is one-based. Raw frame ranges passed to motion are zero-based
and half open. The library guide is supplied in its original coordinates.
"""

import argparse
from math import atan2
from pathlib import Path
import sys
import json

import numpy as np
from scipy.interpolate import CubicSpline

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'campus')]
import actions
import alignment
import reel


FPS=24


def smooth(t):
    x=np.clip(t,0.,1.)
    return x*x*(3.-2.*x)


def track(seconds):
    return np.arange(round(seconds*FPS))/FPS


def vector(eye,aim):
    x,y,z=np.subtract(aim,eye)
    return np.array([atan2(x,y),atan2(z,np.hypot(x,y))])


def camera(eye,yaw,pitch,lens,**look):
    aim=eye+10*np.array([np.cos(pitch)*np.sin(yaw),np.cos(pitch)*np.cos(yaw),np.sin(pitch)])
    return dict(eye=list(eye),aim=aim.tolist(),lens=lens,**look)


def fly(keys):
    t,eye,aim,lens=zip(*keys)
    angle=np.unwrap(np.asarray(list(map(vector,eye,aim))),axis=0)
    samples=track(t[-1])
    values=np.column_stack((eye,angle,lens))
    curve=CubicSpline(t,values,bc_type='clamped')
    return [camera(p[:3],*p[3:]) for p in curve(samples)]


def axis(service):
    # Match position, viewing direction, lens and the zero-speed start of
    # the library team's entrance walk. No edit at the stair transition.
    indoors=[alignment.camera(fr) for fr in service['frames']]
    a=indoors[0]
    exterior=fly([
        (0,  [80.,-468.,-1.75],[72.,-424.,-1.45],33.),
        (5,  [75.,-448.,2.35],[70.,-412.,-1.48],31.),
        (10, [67.,-420.,9.4],[56.,-355.,-.8],28.),
        (16, [56.,-375.,18.8],[30.,-251.,-1.],26.),
        (23, [44.,-318.,26.4],[23.,-191.,1.],27.),
        (31, [33.,-250.,29.5],[11.,-112.,5.],29.),
        (39, [26.,-194.,22.6],[9.,-94.,8.],29.8),
        (46, [22.,-155.,14.2],[9.,-85.,9.],29.),
        (53, [17.,-124.,8.4],[6.,-59.,10.7],27.5),
        (60, [11.,-94.,5.9],[1.,-42.,12.6],26.),
        (66, [6.3,-68.,3.6],[-1.,-29.,11.],24.),
        (72, [1.,-46.,2.],[-2.,-28.,5.75],23.4),
        (78, a['eye'],a['aim'],a['lens']),
    ])
    for f in exterior:
        f.update(mood='day',ev=.443,haze=.87)
    for j,f in enumerate(indoors):
        u=smooth((j/FPS-16.)/8.)
        f.update(mood='day',ev=float(.443+.88*u+.14*smooth((j/FPS-30.)/7.)),
                 haze=.87,indoor=j>=FPS*17)
    return exterior+indoors


class Director:
    def __init__(self,views):
        self.views=views
        self.frames=[]
        self.cuts=[]

    def put(self,name,rows,**more):
        if not rows or any(c['name']==name for c in self.cuts):
            raise ValueError(name)
        cut=len(self.cuts)
        end=len(self.frames)+len(rows)
        self.cuts.append(dict(name=name,start=len(self.frames)+1,end=end))
        for row in rows:
            i=len(self.frames)
            f={key:row[key] for key in ('eye','aim','lens','roll_rad','shift','mood','bearing','elevation',
                                        'day','ev','haze','indoor','aperture','focus','fountain') if key in row}
            f.update(more)
            f.update(cut=cut,frame=i+1,t=i/FPS)
            self.frames.append(f)

    def shot(self,name,seconds,dolly=(0,0,0),pan=(0,0,0),zoom=1.,label=None,*,prime=None,eye_lift=0.,aim_lift=0.,**kwargs):
        # Dolly coordinates are camera right, forward, and vertical in metres.
        src=self.views[name]
        # Keep the dolly rails in the original survey frame when changing
        # the mount height, the composition, or the lens of a moving shot.
        d,r,u=reel.axes(src)
        lens=src['lens'] if prime is None else prime
        if not np.isfinite([lens,eye_lift,aim_lift]).all() or lens<=0:
            raise ValueError('Invalid camera correction for '+name)
        def offset(v):
            return v[0]*r+v[1]*d+np.array([0.,0.,v[2]])
        rows=[]
        for sec in track(seconds):
            t=sec/seconds
            f=(.32*t+.68*smooth(t))-.5
            pos=(np.array(src['eye'])+f*offset(dolly)).tolist()
            aim=(np.array(src['aim'])+f*offset(pan)).tolist()
            pos[2]+=eye_lift
            aim[2]+=aim_lift
            rows.append(dict(src,eye=pos,aim=aim,lens=lens*zoom**f))
        self.put(label or name,rows,**kwargs)

    def approach(self,service):
        self.shot('RailAbove',8,(22,36,-6),(-27,0,0),1.06,actors=True)
        self.shot('RailFly',6,(-13,28,-2),(32,0,0),1.06,actors=True,mood='gold')
        self.shot('RailPlatform',5,(.28,2.2,0),(-3,0,0),1.06,actors=True,mood='gold')
        self.shot('Metro',6,(19,21,-4),(26,0,0),1.,actors=True)
        self.shot('Inscription',8,(3.8,1.8,-.08),(.3,0,0),1.04)
        self.shot('Gold2',5,(.53,.22,0),(-1.16,0,0),1.,focus=7.32,aperture=.012)
        self.put('AxisToLibrary',axis(service))

    def pack(self,path,cache,clips):
        keys,trans=[],[]
        if clips:
            named=reel.read(cache/'stage.json')['actors']
            used=set()
            for clip in clips:
                names,m=actions.matrices(clip,[f['frame'] for f in self.frames])
                if used.intersection(names):
                    raise ValueError('Duplicate actor')
                used.update(names)
                keys.extend([named[k] for k in names])
                trans.append(m)
            if used!=set(named):
                raise ValueError('Missing motion for '+str(set(named)-used))
        reel.write(path.with_suffix('.xl'),self.frames,keys,np.concatenate(trans,axis=1) if trans else None)
        out=dict(fps=FPS,aspect=[16,9],sensor_mm=36,cuts=self.cuts,frames=self.frames)
        with path.open('x',encoding='utf-8') as f:
            json.dump(out,f,ensure_ascii=False,separators=(',',':'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('library',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('views',type=Path,nargs='+')
    p.add_argument('--cache',type=Path)
    p.add_argument('--actions',type=Path,action='append')
    a=p.parse_args()
    views={}
    for path in a.views:
        views.update(reel.read(path))
    edit=Director(views)
    edit.approach(reel.read(a.library/'service.json'))
    edit.pack(a.output,a.cache,a.actions)


if __name__=='__main__':
    main()
