"""Rain at the end of the day. The 36 s evening walk plus its 126-frame card.

Original synthesis with no recordings. Four stereo spaces follow the gate,
pavement, portico and retreat from the roof. No attempt to document real
campus acoustics or the existence of any public bells.
"""
from pathlib import Path
import argparse,sys,hashlib,json,subprocess as sp
import numpy as np
from scipy import signal
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score6 import RATE,TAU,axis,frames,step,fade,note,smooth,noise,StageMix,loudness
from travelling6 import digest
from edit6 import CARD,FPS

DURATIONS=dict(south=108,under=72,mirror=96,stacks=96,plane=84,colonnade=84,
               auditorium=96,crest=84,home=144)


def verify(cut):
    camera=cut/'camera.txt'
    data=json.loads((cut/'edit.json').read_text('utf8'))
    t=0
    if (data['fps']!=FPS or data['hash']!=digest(camera)
            or len(data['shots'])!=len(DURATIONS)):raise ValueError('Score edit')
    for s,(name,length) in zip(data['shots'],DURATIONS.items()):
        if (s['name'],s['first'],s['frames'],s['stop'])!=(name,t,length,t+length):
            raise ValueError(('Cue out of sync',name))
        t+=length
    if data['frames']!=t or t!=864:raise ValueError('Camera cadence')
    return data


class Shower(StageMix):
    def __init__(self,edit,duration,level,roof):
        super().__init__(edit,duration)
        self.rng=np.random.default_rng(19151003)
        self.level=level
        self.roof=roof

    def curve(self,t,keys):
        return np.interp(t,[k[0] for k in keys],[k[1] for k in keys]).astype('f')

    def air_bed(self):
        # Wind changes direction with the camera. The air near the tiles
        # has less broadband noise but a little more low frequency buildup.
        rng=self.rng
        t=axis(self.n)
        sweep=self.curve(t,[(0,.66),(4,.53),(5,.68),(7.1,.65),(8,.43),
                           (15.2,.57),(18.94,.95),(21,.35),(23,.59),(26.2,.61),
                           (27,.88),(29.1,1.),(30.8,.65),(36,.46),(40,.13)])
        shower=self.curve(t,[(0,.76),(4.48,.82),(4.71,.4),(7.44,.35),(7.68,.95),
                             (11.7,.71),(14.32,.38),(16,.31),(18,.41),(19.27,.17),
                             (22.1,.19),(23.53,.36),(26.5,.23),(30,.16),(37,.1)])
        common=noise(rng,self.n,75,278)
        road=noise(rng,self.n,310,1450)
        for c in range(2):
            wind=noise(rng,self.n,167,790)
            gust=self.curve(t,[(a,rng.uniform(.45,1.15)) for a in np.arange(0,self.duration+2,.79)])
            hiss=noise(rng,self.n,1453,7743)
            v=.0078*common+.0086*wind*gust+.00285*noise(rng,self.n,734,1860)
            scatter=self.curve(t,[(a,rng.uniform(.72,1.17)) for a in np.arange(0,self.duration+1,.247)])
            spray=(.0041*hiss+.0089*noise(rng,self.n,490,2306))*(.38+.62*scatter)+.0049*road
            self.air[:,c]=v*sweep+spray*shower
        # A single distant tyre wash on Hankou Road. No horn or dialogue.
        t=axis(frames(4.33))
        x=-4.12+2.09*t
        u=.47*np.arctan(x)
        distant=(.0059*noise(rng,len(t),150,371)+.0047*noise(rng,len(t),743,3481))
        distant*=step(t/.97)*step((t[-1]-t)/1.47)/np.sqrt(1+.45*x*x)
        for c in [0,1]:
            self.air[:len(t),c]+=distant*np.sqrt(.5+u*(c-.5))
        self.events.append([1.971,'road'])

    def drip(self,s,pan,gain,size=1.,water=True):
        # An impact, then the short rising resonance of a bubble.
        rng=self.rng
        t=axis(frames(.116*size))
        dry=np.exp(-t*133/size)
        wet=np.exp(-t*72/size)
        f=float(rng.uniform(758.,2084.))/size
        v=.421*noise(rng,len(t),1650,7331)*dry+.296*noise(rng,len(t),325,1604)*wet
        if water:
            v+=.512*np.sin(TAU*f*(t+2.14*t*t))*wet*step(t/.0035)
        v*=step(t/.00068)
        fade(v,.028)
        self.put(self.fx,s,v,gain,pan)
        self.put(self.fx,s+.042,v,gain*.161,-pan*.613)

    def foley(self):
        rng=self.rng
        # Sparse discrete hits land on stone and foliage. Keep clear spaces
        # before the last two lines of melody.
        for a,b,rate,lev in [(0.,4.521,51,.0054),(4.521,7.5,19,.0032),
                             (7.5,11.5,47,.0071),(11.5,15.5,31,.0053),
                             (15.5,19.,24,.0043),(19.,22.5,28,.00373),
                             (22.5,26.5,18,.00327),(26.5,30.,11,.0032),(30.,35.,6.,.00272)]:
            stamps=np.sort(rng.uniform(a,b,rng.poisson(rate*(b-a))))
            for s in stamps:
                self.drip(s,rng.uniform(-.967,.967),lev*rng.uniform(.31,1.53),
                          rng.uniform(.51,1.14),bool(rng.random()>.81))
            self.events.append([a,'small impacts',len(stamps)])
        for s,p,d,v in [(1.24,-.66,.89,.027),(3.621,.53,.82,.0226),
                (4.773,.433,1.28,.0275),(7.864,.071,1.28,.0321),(8.49,-.267,1.26,.0371),
                (9.811,.31,1.4,.0374),(10.521,-.18,1.28,.028),
                (11.363,-.511,1.11,.029),(13.78,-.731,1.01,.0218),
                (17.47,.618,1.13,.0236),(19.62,-.47,1.16,.0314),
                (19.984,-.5,.784,.021),(21.25,-.13,1.32,.0326),
                (23.764,.44,1.28,.0224),(27.9,.675,.756,.0174),(35.41,.193,1.27,.0173)]:
            self.drip(s,p,1.54*v,d)
            self.events.append([s,'eaves',p])
        # Two short, pedestrian-height segments have shoe sounds. Heel
        # strike, sole roll and tiny contact splash are discrete envelopes.
        for i,s in enumerate((4.746,5.314,5.89,6.415,7.038,19.251,19.849,20.441,21.09,21.728,22.322)):
            t=axis(frames(.217))
            side=(-1)**i*.168
            w=.597*np.exp(-57*t)*noise(rng,len(t),69,202)
            w+=.174*noise(rng,len(t),463,1834)*np.exp(-35*t)
            w+=.218*np.exp(-((t-.073)*23)**2)*noise(rng,len(t),141,552)
            w+=.106*np.exp(-((t-.104)*35)**2)*noise(rng,len(t),930,5482)
            w*=step(t/.005)
            fade(w,.041)
            self.put(self.fx,s,w,.052,side)
            self.put(self.fx,s+.061,w,.014,-side)
            self.events.append([s,'foot on stone',i])
        self.chime(26.639,293.66,.0418*self.roof,-.224)
        self.chime(31.856,293.66,.0327*self.roof,.134)

    def play(self):
        # A quiet D pedal returns in the last chord. A short space for
        # the reflections at 7.5 s separates the first two entries.
        cue=[
           (.713,'D3',.112),(.967,'A3',.09),(1.785,'E4',.108),(2.846,'F#4',.147),
           (4.537,'B4',.112),(5.377,'A4',.136),(6.721,'E4',.061),
           (9.828,'F#4',.107),(10.648,'E4',.087),(11.466,'G2',.118),
           (11.731,'D3',.084),(12.554,'A3',.09),(13.367,'B3',.11),
           (14.954,'D4',.082),(15.61,'A4',.102),(16.739,'E5',.116),(17.36,'D5',.113),
           (18.22,'A4',.11),(19.751,'E4',.079),(21.011,'G4',.081),
           (22.392,'B2',.133),(22.597,'F#3',.091),(23.763,'A3',.075),(24.331,'B3',.083),
           (25.619,'D4',.136),(26.817,'A4',.083),(28.546,'G4',.081),(29.204,'E4',.08),
           (30.343,'D3',.116),(30.576,'A3',.093),(31.398,'F#4',.111),
           (32.446,'A4',.133),(33.744,'D5',.108),(34.82,'B4',.074),(35.402,'A4',.107),
           (36.651,'D4',.095),(36.947,'E4',.039)]
        for s,sym,v in cue:self.strike(s,sym,v)
        # Bowed glass in fifths. Each onset grows from the rain noise.
        for j,(s,n,a,b,p) in enumerate([(1.81,7.14,'D3','A3',.023),
                (10.83,7.41,'G3','D4',.0251),(15.71,6.72,'A3','E4',.0177),
                (20.52,8.16,'B2','F#3',.0261),(26.598,7.7,'G3','A3',.0188),
                (30.553,9.63,'D3','A3',.0264)]):
            t=axis(frames(n))
            breath=np.sin(np.pi*t/n).clip(0,1)**1.41
            for idx,symbol in enumerate((a,b)):
                _,freq=note(symbol)
                v=np.zeros_like(t)
                for cents in [-3.17,2.32]:
                    theta=TAU*freq*2**(cents/1200.)*t+self.rng.uniform(0,6.)
                    theta+=.278*np.sin(TAU*(4.076-.134*idx+.0263*j)*t)
                    v+=.59*np.sin(theta)+.103*np.sin(2*theta+.54)+.049*np.sin(3*theta+.163)
                v+=.041*noise(self.rng,len(t),370,1831)
                self.put(self.music,s,v*breath,p*(1-.29*idx),[-.54,.69][idx])
                self.events.append([s,'bowed glass',symbol])
        # Brief early reflections and a stereo diffuse tail, all synthesized.
        dry=self.music.copy()
        for c in range(2):
            t=axis(frames(2.93))
            impulse=noise(self.rng,len(t),162,3734)*np.exp(-2.87*t)*step((t-.042)/.127)
            impulse*=.243/np.sqrt(np.sum(impulse**2))
            wet=signal.oaconvolve(dry[:,c]*.72+dry[:,1-c]*.52,impulse)
            self.music[:,c]+=wet[:self.n]
        self.music*=self.level


def record(o):
    d=verify(o.cut)
    path=o.out
    if (path.suffix!='.flac' or path.exists() or path.with_suffix('.json').exists()
        or not .2<=o.keys<=2 or not .2<=o.bell<=2):raise ValueError('Level or output')
    length=(d['frames']+CARD)/FPS
    mix=Shower(d,length,o.keys,o.bell)
    x,meters=mix.master()
    # Stereo integrated LUFS and true-peak headroom for the AAC derivative.
    level=loudness(x)
    gain=min(-18.5-level['lufs'],-2.17-level['true_peak_dbtp'])
    x*=np.float32(10**(.05*gain))
    path.parent.mkdir(parents=True,exist_ok=True)
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-xerror','-f','f32le','-ar',str(RATE),'-ac','2',
            '-i','-','-threads','1','-c:a','flac','-sample_fmt','s32',path],check=True,
            input=memoryview(np.ascontiguousarray(x,dtype='<f4')).cast('B'))
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
          'stream=sample_rate,duration_ts,time_base,channels,bits_per_raw_sample','-of','json',path]))['streams'][0]
    decoded=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',path,
                             '-f','f32le','-ac','2','-ar',str(RATE),'-'])
    y=np.frombuffer(decoded,dtype='<f4').reshape(-1,2)
    err=float(np.max(np.abs(y-x)))
    meter=loudness(y)
    if (probe['duration_ts']!=frames(length) or probe['time_base']!='1/48000' or
            probe['bits_per_raw_sample']!='24' or probe['channels']!=2 or err>2.5e-7
            or meter['true_peak_dbtp']>-2):raise ValueError(('Sound verification',probe,meter,err))
    record=dict(title='雨歇',duration=length,stream=probe,hash=digest(path),edit=d['hash'],
        source='Synthesized score, weather, footsteps, road and bells. No recordings.',
        keys=o.keys,bell=o.bell,events=sorted(mix.events),gain=gain,ebu_r128=meter,
        pre_mix_rms_dbfs=meters,round_trip_max=err,pcm_sha256=hashlib.sha256(decoded).hexdigest())
    with path.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(record,f,indent=1,ensure_ascii=False,allow_nan=False)
    print(path,record['hash'],probe,meters,meter,err)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cut',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--keys',type=float,default=.844)
    p.add_argument('--bell',type=float,default=.92)
    record(p.parse_args())
