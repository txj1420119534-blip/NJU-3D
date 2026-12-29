"""Stored prime lenses for the film camera. Metric poses in the VI grid."""
from pathlib import Path
from math import cos,sin,pi
import sys,json,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sight import angle,viewpoints,transform
from travelling6 import optical


class Finder:
    def __init__(self,scene):
        self.src=scene
        self.rig=json.loads((scene/'rig.json').read_text())
        self.frames={k:np.asarray(m) for k,m in self.rig['frames'].items()}
        self.fixed={k:p['grid'] for k,p in self.rig['cameras'].items() if not p['orthographic']}
        self.fixed.update({'grid_'+k:q for k,q in viewpoints(scene).items()})
        self.still={}

    def at(self,tag,base,focus,f=3.2,ev=.15,temp=.21,dye=.95,mist=1.08,keys=1.,fill=1.,mm=None):
        row=self.fixed[base] if isinstance(base,str) else base
        if tag in self.still:raise KeyError(tag)
        if mm is not None:row=[*row[:5],mm]
        self.still[tag]=[*row,focus,f,ev,temp,dye,0.,mist,keys,fill,len(self.still)]

    def view(self,tag,space,p,q,mm,**photo):
        def point(pos):
            if space=='grid':return np.array(pos)
            return (self.frames[space]@np.r_[pos,1])[:3]
        a,b=point(p),point(q)
        photo.setdefault('focus',np.linalg.norm(b-a))
        self.at(tag,angle(a,b,mm),**photo)

    def first(self):
        self.at('tendril','north_tendril',3.12,1.8,-.13,.08,.95,1.01)
        self.view('facade','north',(0,-93,-2.38),(0,-9,13.4),31.6,focus=85.,f=2.8,ev=.14,temp=.24,mist=1.065)
        self.view('walk','grid',(-41.892,-282,-6.257),(-63,-146,.29),42.,
                  focus=35.,f=1.8,ev=.49,temp=.34,dye=.91,mist=1.19)
        self.view('crest','north',(0,-23,26),(0,-9,28),54.,focus=13.21,f=1.9,ev=-.06,temp=.37,mist=.93)
        self.at('above','grid_axis',332.,4.,.04,.14,.98,.67)
        self.at('velvet','hall_stalls',27.,2.,.91,-.28,.951,.96,mm=28.)

    def changes(self):
        for label,u,v,h,z,mm in [
            ('lawn',-7,-85,-2.116,13.34,29.),('sapling',-4.79,-88,-2.29,13.48,30.41),
            ('frame',-2.99,-95,-2.63,13.875,31.488),('span',3.617,-94,-2.38,14.08,31.61),
            ('eastbank',7.315,-93,-2.052,13.765,30.64),('bend',-7.837,-87,1.84,13.71,30.64),
            ('horizon',-.433,-82.54,28.69,22.83,27.13),('collector',-14.8,-94.,11.8,13.25,29.5),
            ('northwest',-36.,-93,41.6,10.47,33.),('eastbank2',41.,-73,29.,14.136,31.),
            ('flyover',0,-72,32,21.37,25.31),('second',-4.,-69,11.6,17.6,24.41),
            ('mist',-.26,-55.57,8.53,17.53,21.11),('crown',14.67,-32.44,27.05,23.97,41.23)]:
            self.view(label,'north',(u,v,h),(0.,-9.,z),mm,ev=.151,temp=.256,dye=.94,mist=1.282 if z<15 else 1.214)

    def write(self,dest,subset=None):
        seq=list(subset) if subset else list(self.still)
        with dest.open('x') as out,dest.with_suffix('.index').open('x') as labels:
            for k in seq:
                row=self.still[k]
                if len(row)!=16 or not np.isfinite(row).all():raise ValueError(k)
                print(*(f'{u:.8f}' for u in row[:15]),row[15],file=out)
                print(k,file=labels)
        print(len(seq),hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__=='__main__':
    s=Finder(Path(sys.argv[1]))
    s.first()
    s.changes()
    s.write(Path(sys.argv[2]),sys.argv[3:])
