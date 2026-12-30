"""A short original bicycle cue. Lock both pedals, chain and tyre to the 3D route.

No recordings. The bell, birds and patch in the road are dramatic choices.
Distinguish the 24-second camera clock from the separate three-second tail.
"""
from pathlib import Path
import argparse,sys,subprocess as sp,json,hashlib
import numpy as np
from scipy import signal
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score6 import StageMix,noise,axis,step,frames,fade,RATE,TAU,loudness
from lane6 import rd,sha,load_rig,FPS,CUTS,FIRST

TAIL=72
STOP=576


def timing(cut,route,rider):
    q=rd(cut/'edit.json')
    r=rd(route)
    camera=cut/'camera.txt'
    m,*_,bones=load_rig(rider)
    if (q['frames']!=STOP or q['fps']!=FPS or q['hash']!=sha(camera)
        or q['route']!=sha(route) or q['rider']!=sha(rider) or m['rider']!=q['rider']
        or q['source']!=m['track'] or q['source']!=r['track'] or q['clock_start']!=FIRST
        or len(q['shots'])!=len(CUTS)):raise ValueError('Source or timebase')
    i=0
    for (name,title,length),s in zip(CUTS,q['shots']):
        if (s['name'],s['first'],s['stop'],s['frames'])!=(name,i,i+length,length):
            raise ValueError('Edit moved')
        i+=length
    poses=np.loadtxt(camera)
    orders=np.array(r['frames'])-FIRST
    if orders.tolist()!=list(range(83,414)) or not np.allclose(poses[orders,11]*FPS,orders+FIRST):
        raise ValueError('Animation alignment')
    # Recover the pedal centre from the left shoe in chassis coordinates.
    # It traverses the same 163 mm radius circle used to build the crank.
    f=bones[:,m['parts'].index('frame')].astype(float)
    shoe=bones[:,m['parts'].index('shoe_l')].astype(float)
    world=shoe@np.array([0.,0.,-.094,1.])
    local=np.einsum('kij,ki->kj',f[:,:,:3],world-f[:,:,3])
    x,z=local[:,0]+.094,local[:,2]-.294
    angle=np.unwrap(np.arctan2(-z,x))
    path=np.array(r['metres'])
    if (np.max(abs(np.hypot(x,z)-.163))>.0001 or not (np.diff(angle)>0).all()
        or np.max(abs(angle-angle[0]-path/.331*20./39.))>.00027):
        raise ValueError('Pedal phase')
    # Centre microphone follows the camera. Leave a little stereo space
    # for the road at the edges. Bridge edits over a single film frame.
    a=poses[orders,3]*np.pi/180
    vector=f@np.array([-.094,0,.294,1.])-poses[orders,:3]
    d=np.linalg.norm(vector,axis=1)
    pan=.846*(vector[:,0]*np.cos(a)+vector[:,1]*np.sin(a))/d
    att=(2.18/np.maximum(1.8,d))**.704
    return q,dict(t=orders/FPS,distance=d,pan=pan,level=att,travel=path,angle=angle)


class Spokes(StageMix):
    def __init__(self,book,sync,keys,chain):
        super().__init__(book,(STOP+TAIL)/FPS)
        self.rng=np.random.default_rng(19201108)
        self.sync=sync
        self.keys=keys
        self.chain=chain

    def air_bed(self):
        t=axis(self.n)
        q=np.interp(t,[0,2.9,3.5,6.45,6.59,9.95,10.07,12.93,13.28,17.01,18.31,19.81,21.37,24,26],
                    [.66,.75,.43,.4,.67,.64,.83,.79,.69,.63,.36,.52,.72,.54,.041]).astype('f')
        mid=noise(self.rng,self.n,74,461)
        for c in [0,1]:
            wind=noise(self.rng,self.n,110,516)
            scatter=noise(self.rng,self.n,672,3771)
            m=np.interp(t,np.arange(0,self.duration+1,.54),
                       self.rng.uniform(.3,1.5,len(np.arange(0,self.duration+1,.54)))).astype('f')
            self.air[:,c]=q*(.0064*mid+.0096*wind+.0053*m*scatter)

    def rolling(self):
        # 20 teeth at the rear, 39 at the crank. Individual link impacts
        # at the integrated travelled distance, with two accents per turn.
        r=self.sync
        def at(k,s):return float(np.interp(s,r['t'],r[k]))
        t0=r['t'][0]
        t1=r['t'][-1]
        v=axis(frames(t1-t0))+t0
        def line(k):return np.interp(v,r['t'],r[k]).astype('f')
        env=step((v-t0)/.17)*step((t1-v)/.531)
        phase=line('angle')
        tyre=.0098*noise(self.rng,len(v),84,473)+.0117*noise(self.rng,len(v),532,2774)
        tread=line('travel')/.331
        tyre*=.963+.052*np.sin(tread)+.032*np.sin(3*tread+.81)+.046*np.sin(phase*2.0)
        road=tyre*line('level')*env
        for c in [0,1]:
            self.fx[frames(t0):frames(t1),c]+=road*np.sqrt(.5+(c-.5)*line('pan'))
        link=2*np.pi*.331/20.
        teeth=np.arange(link,r['travel'][-1],link)
        for j,s in enumerate(np.interp(teeth,r['travel'],r['t'])):
            p=at('pan',s)
            m=at('level',s)*self.chain*min(1.,(s-t0)*6,(t1-s)*4.)
            u=axis(frames(.027))
            attack=step(u/.00056)
            click=.48*noise(self.rng,len(u),1121,5217)*np.exp(-u*311)
            click+=.39*np.sin(TAU*u*self.rng.uniform(1862,2111))*np.exp(-u*143)
            power=.81+.17*np.cos(2*at('angle',s))
            self.put(self.fx,s,attack*click,m*.0132*power*self.rng.uniform(.62,1.22),p)
        ride=r['angle']
        turns=np.arange(np.ceil(ride[0]/np.pi),ride[-1]/np.pi)*np.pi
        for j,s in enumerate(np.interp(turns,ride,r['t'])):
            gain=at('level',s)*self.chain
            v=axis(frames(.121))
            sound=(.52*noise(self.rng,len(v),380,1350)*np.exp(-v*60)+
                   .53*np.sin(TAU*v*(173.+2.1*j))*np.exp(-v*48))*step(v/.002)
            self.put(self.fx,s,sound,.026*gain,at('pan',s))
            self.events.append([round(float(s),5),'pedal',int(round(turns[j]/np.pi))%2])
        self.events.append([float(t0),'links',len(teeth)])
        # One shallow pavement joint heard twice, separated by wheelbase.
        for at_m in [4.226,18.901,29.302]:
            for k in [0,1]:
                s=float(np.interp(at_m+1.07*k,r['travel'],r['t']))
                z=axis(frames(.18))
                impact=.53*noise(self.rng,len(z),96,390)*np.exp(-z*67)
                impact+=.55*np.sin(TAU*z*116)*np.exp(-z*36)
                self.put(self.fx,s,impact*step(z/.0018),(.039+.007*k)*at('level',s),at('pan',s))
                self.events.append([round(s,5),'tyre',k])

    def foley(self):
        self.rolling()
        self.birdsong(.741,-.61,2316,.0118,3)
        self.birdsong(1.81,.569,1814,.0082,2)
        for s in [7.61,7.821]:
            self.chime(s,1580.,.027 if s<7.7 else .019,float(np.interp(
                s,self.sync['t'],self.sync['pan'])),True)
        self.leaf_burst(2.83,-.67,.526)
        self.leaf_burst(10.41,.89,.946)
        self.birdsong(14.03,-.61,2170,.0119,2)
        self.leaf_burst(16.88,-.854,1.272)
        self.leaf_burst(18.52,.834,1.081)
        self.chime(20.096,292.48,.0381,-.313)

    def play(self):
        # Pairs of short notes answer the bell. Lose the left hand at
        # the ivy cut so the last chord can bloom on the clock tower.
        self.phrase(.62,6.53,['D3 A3 E4','G2 D3 B3'],[
             (.32,'A4'),(1.33,'B4',.76),(1.86,'F#4',.82),
             (3.39,'D4',.68),(4.42,'A4'),(6.43,'G4',.77)],.783,.47)
        self.phrase(6.56,17.234,['B2 F#3 D4','A2 E3 B3','G2 D3 B3','A2 E3 D4'],[
             (.24,'F#4'),(2.97,'D5',.74),(3.47,'A4',.83),(4.44,'E5',.87),
             (5.96,'B4',.77),(6.47,'A4',.81),(7.51,'E4',.75),
             (8.41,'D4'),(9.96,'G4',.78),(10.48,'D5',.84),
             (11.46,'B4',.84),(12.41,'A4'),(14.24,'F#4',.76)],.916,.81)
        self.strike(18.691,'E4',.106)
        self.strike(19.244,'A4',.098)
        self.phrase(19.972,25.07,['D3 A3 E4 F#4'],[
             (.341,'D5',.87),(1.317,'A4',.76),(2.391,'F#4',.823),(3.24,'D4')],.841,.783)
        self.strike(24.116,'D5',.072)
        dry=self.music.copy()
        for c in [0,1]:
            t=axis(frames(3.17))
            impulse=noise(self.rng,len(t),170,4120)*np.exp(-t*2.54)*step((t-.052)/.094)
            impulse*=.216/np.sqrt((impulse**2).sum())
            self.music[:,c]+=signal.oaconvolve(dry[:,c]*.8+dry[:,1-c]*.39,impulse)[:self.n]
        self.music*=self.keys


def save(o):
    q,r=timing(o.cut,o.route,o.rider)
    p=o.out
    if p.exists() or p.suffix!='.flac' or p.with_suffix('.json').exists():raise FileExistsError(p)
    if not (.2<=o.chain<=2 and .2<=o.keys<=2):raise ValueError('Gain')
    m=Spokes(q,r,o.keys,o.chain)
    x,mx=m.master()
    lvl=loudness(x)
    gain=min(-18.31-lvl['lufs'],-2.28-lvl['true_peak_dbtp'])
    x*=np.float32(10**(.05*gain))
    args=['ffmpeg','-nostdin','-xerror','-v','error','-threads','1','-n']
    p.parent.mkdir(parents=True,exist_ok=True)
    sp.run([*args,'-f','f32le','-ar','48000','-ac','2','-i','-','-c:a','flac',
            '-sample_fmt','s32',p],input=x.astype('<f4').tobytes(),check=True)
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',p]))['streams'][0]
    data=sp.check_output([*args,'-i',p,'-f','f32le','-'])
    y=np.frombuffer(data,dtype='<f4').reshape(-1,2)
    delta=float(np.max(abs(x-y)))
    post=loudness(y)
    if (stream['duration_ts']!=1296000 or stream['time_base']!='1/48000'
        or stream['bits_per_raw_sample']!='24' or stream['channels']!=2
        or delta>2.56e-7 or post['true_peak_dbtp']>-2.):raise ValueError('Audio check')
    report=dict(hash=sha(p),edit=q['hash'],title=q['title'],duration=m.duration,
                stream=stream,route=q['route'],rider=q['rider'],events=sorted(m.events),gain=gain,
                chain=o.chain,keys=o.keys,pre_mix_rms_dbfs=mx,ebu_r128=post,round_trip_max=delta,
                pcm_sha256=hashlib.sha256(data).hexdigest(),synchronization={
                    k:[round(float(np.min(v)),6),round(float(np.max(v)),6)] for k,v in r.items()},
                source='Original synthesis. No recordings.')
    with p.with_suffix('.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,
                                                                        indent=1,allow_nan=False)
    print(p,sha(p),mx,post,delta)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('cut','route','rider','out'):p.add_argument(k,type=Path)
    p.add_argument('--chain',type=float,default=1.)
    p.add_argument('--keys',type=float,default=.87)
    save(p.parse_args())
