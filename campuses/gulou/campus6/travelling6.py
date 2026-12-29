"""Metric dolly tracks, compact shot tables and native 24 fps camera samples.

One uninterrupted exposure per output frame. Camera and focus target are
separate 3D curves. A track can instead hold a fixed roll-free orientation.
Create a new directory with --out. All audit and render passes read the same
numeric rows, without a second interpolation in screen coordinates.
"""
import sys,json,math,hashlib,argparse
from dataclasses import dataclass
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sight import angle,viewpoints

FPS=24


def digest(path):
    with path.open('rb') as fd:return hashlib.file_digest(fd,'sha256').hexdigest()


def travel(a,b,u):
    return np.asarray(a)*(1-u)+np.asarray(b)*u


def curve(q,t):
    if np.isscalar(q):return float(q)
    a=np.asarray(q,float)
    if len(a)==0 or len(a)>6:raise ValueError('Use one through six controls')
    while len(a)>1:a=travel(a[:-1],a[1:],t)
    return a[0]


def optical(row):
    x,y,z,yaw,pitch,lens=row[:6]
    a,b=map(math.radians,(yaw,pitch))
    right=np.array([math.cos(a),math.sin(a),0])
    forward=np.array([-math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)])
    return np.array([x,y,z]),right,forward,np.cross(right,forward)


def points(q):
    if len(q)==3 and np.isscalar(q[0]):return (q,)
    return q


@dataclass
class Track:
    name:str
    title:str
    seconds:float
    eye:object
    aim:object
    lens:object
    focus:object=None
    aperture:float=3.2
    ev:object=0.
    kelvin:float=.14
    chroma:float=.956
    haze:float=1.
    key:float=1.
    fill:float=1.
    ease:float=.39
    radius:float=.132
    floor:bool=False
    space:str='grid'

    def samples(self,rig,start,idx):
        matrix=np.eye(4) if self.space=='grid' else np.array(rig['frames'][self.space])
        def world(x):return (matrix@np.r_[x,1])[:3]
        n=round(self.seconds*FPS)
        if n<1 or abs(n-self.seconds*FPS)>.00001:raise ValueError(('Frame duration',self.name))
        result=[]
        for i in range(n):
            t=(i+.5)/n
            u=t+self.ease*(t*(1.-t)*(2.*t-1.))
            pos=world(curve(points(self.eye),u))
            target=world(curve(points(self.aim),u))
            focal=curve(self.lens,u)
            orientation=angle(pos,target,focal)
            if result:
                orientation[3]+=round((result[-1][3]-orientation[3])/360)*360
            if self.focus is None:distance=np.linalg.norm(target-pos)
            else:
                # Pull focus uniformly in dioptres. A rack does not alter the
                # centre ray or change the path of the tripod.
                v=t*t*(3-2*t)
                distance=1/curve(1/np.asarray(self.focus,dtype=float),v)
            row=[*orientation,distance,self.aperture,curve(self.ev,u),self.kelvin,self.chroma,
                 (start+i)/FPS,self.haze,self.key,self.fill,idx]
            result.append(row)
        q=np.round(np.array(result,float),8)
        if not np.isfinite(q).all() or np.any(q[:,5:7]<=0):raise ValueError(('Camera',self.name))
        return q


class Reels:
    def __init__(self,src):
        self.src=src
        self.rig=json.loads((src/'rig.json').read_text())
        self.register=viewpoints(src)
        self.tracks=[]

    def add(self,name,title,duration,eye,aim,lens,**opts):
        if any(q.name==name for q in self.tracks):raise ValueError(name)
        self.tracks.append(Track(name,title,duration,eye,aim,lens,**opts))

    def dolly(self,name,title,seconds,base,depth,move,zoom=None,follow=(0,0,0),**opts):
        """Camera motion relative to a known view: right, ahead and up, metres.
        Hold the subject at the centre or let it drift using follow.
        """
        row=self.rig['cameras'][base]['grid'] if isinstance(base,str) else base
        eye,x,y,z=optical(row)
        def vector(q):return x*q[0]+y*q[1]+z*q[2]
        target=eye+y*depth
        pos=[eye+vector(q) for q in points(move)]
        aim=[target+vector(q) for q in points(follow)]
        return self.add(name,title,seconds,pos,aim,zoom or row[5],**opts)

    def save(self,out,selection=None):
        out.mkdir(exist_ok=False,parents=True)
        shots=self.tracks
        if selection:
            by_name={t.name:t for t in self.tracks}
            shots=[by_name[name] for name in selection]
        rows=[];chapters=[]; proof=[]
        at=0
        for i,t in enumerate(shots):
            q=t.samples(self.rig,at,i)
            speed=np.linalg.norm(np.diff(q[:,:3],axis=0),axis=1)*FPS
            rotation=np.linalg.norm(np.diff(q[:,3:5],axis=0),axis=1)*FPS
            dist=speed.sum()/FPS
            span=[0,len(q)//2,len(q)-1]
            proof.extend(q[span])
            chapters.append(dict(name=t.name,title=t.title,first=at,frames=len(q),stop=at+len(q),
                 seconds=t.seconds,distance_m=round(float(dist),5),max_mps=round(float(speed.max()),5),
                 max_degrees_s=round(float(rotation.max()),5),radius=t.radius,floor=t.floor,
                 probes=[at+j for j in span]))
            rows.append(q);at+=len(q)
        poses=np.vstack(rows)
        fmt=['%.8f']*15+['%d']
        np.savetxt(out/'camera.txt',poses,fmt=fmt)
        np.savetxt(out/'proof.txt',np.array(proof),fmt=fmt)
        if not np.array_equal(poses,np.loadtxt(out/'camera.txt')):raise ValueError('Round trip')
        meta=dict(fps=FPS,frames=at,duration=at/FPS,eye_metres=round(sum(t['distance_m'] for t in chapters),4),
                  shots=chapters,hash=digest(out/'camera.txt'),rig=digest(self.src/'rig.json'),
                  format='x y z yaw pitch lens_mm focus_m f_number EV balance chroma seconds air sun lamps cut')
        (out/'edit.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
        print(len(chapters),'shots',at,'frames',at/FPS,'s',meta['eye_metres'],'m',meta['hash'])


def test(a):
    a.dolly('sprig','叶脉',3,'north_tendril',3.12,
            [(-.119,-.266,-.037),(.068,-.031,.032),(.214,.226,.096)],
            follow=[(-.114,0,-.035),(.067,0,.049)],focus=[3.796,3.217,2.867],aperture=3.2,
            ev=-.124,kelvin=.071,chroma=.945)
    a.add('rise','金陵秋色',4,[(-1.916,-96.47,-2.514),(-.621,-93,-2.294),(1.315,-89.252,-2.073)],
          [(0,-9,13.43),(0,-9,13.22)],31.6,space='north',ev=.114,kelvin=.221,
          chroma=.947,haze=1.027,aperture=3.6)
    a.add('avenue','梧桐深处',3,[(-41.146,-285.7,-6.207),(-41.79,-281.33,-6.173)],
          (-63,-146,.29),41.72,ev=.34,kelvin=.312,chroma=.917,haze=1.024,focus=34.,
          floor=True,aperture=2.7)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('scene',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--edit',default='test')
    p.add_argument('--only',nargs='+')
    args=p.parse_args()
    reel=Reels(args.scene)
    if args.edit=='test':test(reel)
    else:
        import takes6
        takes6.edits[args.edit](reel)
    reel.save(args.out,args.only)


if __name__=='__main__':main()
