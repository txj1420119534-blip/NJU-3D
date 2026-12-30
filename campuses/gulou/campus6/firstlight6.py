"""First lights on the north lawn. A 10 s stereo piece for northlight6.

The soundscape is fictional. Every voice is generated in this process.
The visible lamps provide a cue to the music, not a recorded bell time.
"""
from pathlib import Path
import argparse,sys,hashlib,json,subprocess as sp
import numpy as np
from scipy import signal
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score6 import RATE,TAU,axis,frames,step,fade,note,noise,velvet,StageMix,loudness
from rainmusic6 import Shower
from edit6 import rd,digest,FPS
from develop6 import store


def timing(cut):
    doc=rd(cut/'edit.json')
    camera=cut/'camera.txt'
    if (digest(camera)!=doc['hash'] or digest(cut/'rays.csv')!=doc['check']['rays']
            or doc['fps']!=FPS or doc['frames']!=240 or doc['shots'][0]['name']!='northlight'):
        raise ValueError('A verified ten second camera roll is required')
    t=np.loadtxt(camera)
    if t.shape!=(240,16) or np.max(abs(t[:,12]-np.linspace(0,1,240)))>1.e-6:
        raise ValueError('Different light progression')
    # Same rise as Change6::at. First frame at or above half output.
    lamps=step((t[:,12]-.364)/.129)
    cue=int(np.where(lamps>=.5)[0][0])
    return doc,t,cue


class Garden(StageMix):
    def __init__(self,doc,camera,cue,wet,metal):
        super().__init__(doc,doc['frames']/FPS)
        self.rng=np.random.default_rng(191909)
        self.heights=camera[:,2]
        self.cue=cue/FPS
        self.wet=wet
        self.metal=metal

    def air_bed(self):
        rng=self.rng
        t=axis(self.n)
        z=np.interp(t,np.arange(len(self.heights))/FPS,self.heights)
        walk=step((z-z.min())/(z.max()-z.min()))
        garden=.66+.34*np.sin(t*1.466-.885)
        road=noise(rng,len(t),77,252)
        hedge=noise(rng,len(t),390,1790)
        for c in range(2):
            wind=.0043*noise(rng,len(t),143,671)+.0027*road
            leaves=.0022*hedge+.0028*noise(rng,len(t),754,3463)
            roll=np.interp(t,np.arange(0.,12.,.4),rng.uniform(.54,1.1,30))
            air=.00145*noise(rng,len(t),630,7091)*roll
            self.air[:,c]=wind*(1-.4*walk)+leaves*garden*(1-.78*walk)+air
        self.events.append([0.,'air',round(float(z[0]),3),round(float(z[-1]),3)])

    def foley(self):
        for s,pan,gain,scale in [(.247,-.52,.0089,.69),(.42,-.4,.012,.95),
                (.878,.66,.017,1.171),(1.776,-.68,.0082,.77),(1.894,-.72,.0112,1.),
                (2.228,.47,.013,1.058),(3.529,.08,.0095,1.172),(5.48,-.53,.0062,.822)]:
            Shower.drip(self,s,pan,gain*self.wet,scale)
            self.events.append([s,'leaf drip',pan])
        self.leaf_burst(1.918,.76,.462)
        self.leaf_burst(5.884,-.64,.288)
        self.chime(self.cue,note('A4')[1],self.metal*.022,-.162)

    def play(self):
        t0=self.cue
        for s,p,g in [(.384,'D3',.088),(.502,'A3',.052),(.891,'E4',.09),(1.74,'D4',.062),
                      (2.441,'A3',.044),(t0-.633,'G3',.046),(t0,'D3',.083),
                      (t0+.227,'A3',.046),(t0+.713,'A4',.071),(t0+1.822,'E4',.054),
                      (t0+2.65,'D4',.086),(t0+3.091,'F#4',.032)]:
            self.strike(s,p,g)
        for i,(s,d,p,pan,g) in enumerate([(.378,5.831,'D3',-.559,.022),
                (1.615,6.002,'A3',.428,.026),(2.81,6.659,'G3',-.327,.014),
                (4.854,5.137,'D3',.571,.018),(5.314,4.35,'A4',-.375,.008)]):
            self.put(self.music,s,velvet(p,d,5119+i),g,pan)
            self.events.append([s,'arco',p])
        dry=self.music.copy()
        # A gentle diffuse return behind the otherwise close felt piano.
        for c in range(2):
            t=axis(frames(3.256))
            v=noise(self.rng,len(t),181,3381)*np.exp(-2.432*t)*step((t-.038)/.085)
            v*=.211/np.sqrt(np.sum(v*v))
            self.music[:,c]+=signal.oaconvolve(dry[:,c]*.88+dry[:,1-c]*.39,v)[:self.n]


def stereo(path):
    raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','1','-i',path,
                         '-map','0:a:0','-f','f32le','-ac','2','-ar',str(RATE),'-'])
    return np.frombuffer(raw,dtype='<f4').reshape(-1,2)


def record(o,cast=Garden,insert=None):
    doc,camera,cue=timing(o.cut)
    path=o.out
    if (path.suffix!='.flac' or path.exists() or path.with_suffix('.json').exists()
            or not (.1<=o.wet<=2 and .1<=o.metal<=2)):
        raise ValueError('Levels or file name')
    stage=cast(doc,camera,cue,o.wet,o.metal)
    x,buses=stage.master()
    v=loudness(x)
    gain=min(-18.5-v['lufs'],-2.44-v['true_peak_dbtp'])
    x*=np.float32(10**(.05*gain))
    path.parent.mkdir(parents=True,exist_ok=True)
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-xerror','-f','f32le','-ar',str(RATE),'-ac','2',
            '-i','-','-threads','1','-c:a','flac','-sample_fmt','s32',path],check=True,
            input=memoryview(np.ascontiguousarray(x,dtype='<f4')).cast('B'))
    y=stereo(path)
    err=float(np.max(np.abs(y-x)))
    post=loudness(y)
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries',
        'stream=sample_rate,duration_ts,time_base,channels,bits_per_raw_sample','-of','json',path]))['streams'][0]
    if (stream['time_base']!='1/48000' or stream['duration_ts']!=len(x) or stream['channels']!=2
            or stream['bits_per_raw_sample']!='24' or err>2.5e-7 or post['true_peak_dbtp']>-2.
            or abs(post['lufs']+18.5)>1.):
        raise ValueError((err,post,stream))
    report=dict(title=doc['title'],hash=digest(path),camera=doc['hash'],edit=digest(o.cut/'edit.json'),
                source='Original synthesis. Imagined garden, drops, strings, felt piano and bell.',
                half_light_frame=cue,wet=o.wet,metal=o.metal,events=sorted(stage.events),stream=stream,
                before_mix_dbfs=buses,gain=gain,ebu_r128=post,roundtrip_max=err,
                pcm_sha256=hashlib.sha256(y).hexdigest())
    if insert:
        report['title']=insert['title']
        report['insert']=insert
        report['source']+=' Miniature glass and wooden piano tines.'
    store(path.with_suffix('.json'),report)
    print(str(path),cue,len(stage.events),buses,post,err,report['hash'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cut',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--wet',type=float,default=1.)
    p.add_argument('--metal',type=float,default=1.)
    record(p.parse_args())
