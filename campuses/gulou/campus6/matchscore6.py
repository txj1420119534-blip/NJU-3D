"""A new ending for the two-scale shot, timed to its actual 3D camera."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from scipy.signal import oaconvolve
sys.path.insert(0,str(Path(__file__).resolve().parent))
from firstlight6 import Garden,record
from score6 import axis,frames,TAU,step,noise,note,velvet


def cue(path):
    d=json.loads(path.read_text())
    p=d['path']
    if (d['matched']!=12 or d['alignment_px']>.01 or
            [q['frame'] for q in p]!=list(range(229,385)) or not d['sha256']):
        raise ValueError('Missing match')
    # Convert Blender numbering to the zero-based movie.
    first=next(q['frame']-1 for q in p if q['margin']>=0)
    change=int(np.argmax(-np.diff([q['lens'] for q in p])))+229
    if not 250<change<first<383:raise ValueError('Zoom or plate')
    return dict(title='同一颗星',frames=432,match_camera=d['sha256'],overlap=[228,239],
                peak_zoom_step=change,first_full_envelope=first,end_title=384)


def session(markers):
    class Hall(Garden):
        def __init__(self,doc,camera,cue,wet,metal):
            super().__init__(dict(doc,frames=markers['frames']),camera,cue,wet,metal)
            self.enter=sum(markers['overlap'])/48
            self.tilt=markers['peak_zoom_step']/24
            self.framed=markers['first_full_envelope']/24

        def air_bed(self):
            super().air_bed()
            t=axis(self.n)
            w=step((t-self.enter+.30)/.86)
            self.air*=(1.-w[:,None])
            rng=np.random.default_rng(1908131)
            back=.00076*noise(rng,len(t),122,553)
            for k in range(2):
                air=.00042*noise(rng,len(t),874,2617)+.00072*noise(rng,len(t),76,255)
                self.air[:,k]+=w*(air+back)
            self.events.append([self.enter,'gallery air'])

        def glass(self,s,pitch,pan,strength,decay):
            t=axis(frames(3.1))
            tone=np.zeros_like(t)
            freq=note(pitch)[1]
            # Two nearly degenerate flexural modes and high inharmonic partials.
            for ratio,g,d in [(1.,.6,1.32),(1.0043,.47,1.08),(2.673,.121,.516),
                              (5.124,.064,.219),(8.661,.031,.131)]:
                tone+=g*np.exp(-t/(d*decay))*np.sin(TAU*freq*ratio*t)
            tone*=step(t/.004)*step((3.1-t)/.18)
            rng=np.random.default_rng(22000+frames(s))
            tone+=.067*noise(rng,len(t),1785,6994)*np.exp(-t/.007)*step(t/.0008)
            for dt,k,p in [(0,1.,pan),(.013,.213,-.681*pan),(.037,.113,.321*pan),(.072,.066,-.09)]:
                self.put(self.fx,s+dt,tone,k*strength,p)
            self.events.append([s,'glass',pitch,pan])

        def foley(self):
            super().foley()
            self.glass(self.enter,'A5',.047,.0115,1.17)
            self.glass(self.tilt,'E5',-.41,.0076,.72)
            self.glass(self.framed,'D5',.316,.0147,.94)

        def play(self):
            super().play()
            # Keep the original felt motif. Let the high partial carry the
            # color change, then answer the phrase one octave higher.
            p=self.music.copy()
            self.music.fill(0.)
            for t,k,g in [(8.471,'B3',.037),(8.867,'D4',.046),(self.enter-.214,'E4',.03),
                 (self.enter,'A4',.041),(10.483,'D3',.06),(10.779,'F#4',.039),(11.043,'A3',.03),
                 (11.893,'D4',.057),(12.54,'A4',.033),(self.tilt,'E4',.038),
                 (13.066,'B3',.028),(13.625,'G3',.046),(14.096,'E4',.053),
                 (self.framed,'D3',.063),(self.framed+.038,'A3',.043),
                 (self.framed+.453,'D4',.055),(15.94,'D5',.023)]:
                self.strike(t,k,g)
            for i,(s,n,k,a,pan) in enumerate([(8.436,4.68,'A3',.016,-.499),
                    (10.991,5.22,'G3',.011,.478),(13.253,4.51,'D3',.02,-.15)]):
                self.put(self.music,s,velvet(k,n,718+i),a,pan)
                self.events.append([s,'bow',k])
            dry=self.music.copy()
            t=axis(frames(1.433))
            for k in range(2):
                rng=np.random.default_rng(3901+k)
                imp=noise(rng,len(t),287,4780)*step((t-.014)/.039)*np.exp(-5.026*t)
                imp*=.163/np.linalg.norm(imp)
                self.music[:,k]+=oaconvolve(imp,dry[:,k]+.18*dry[:,1-k])[:self.n]
            self.music+=p
    return Hall


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['cut','lens','out']:p.add_argument(k,type=Path)
    p.add_argument('--wet',type=float,default=1.)
    p.add_argument('--metal',type=float,default=1.)
    opt=p.parse_args()
    timing=cue(opt.lens)
    record(opt,session(timing),timing)
