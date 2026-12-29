"""Original cue for Gulou VI. Chamber instruments, foliage and footsteps.

All voices are synthesized here. No samples, reference audio, street
recordings or sound libraries. Times refer to the 24 fps camera negative.
The imagined soundscape is part of the film, not a historical record.
"""
from pathlib import Path
from math import pi
from functools import lru_cache
import argparse,json,subprocess as sp,sys,hashlib
import numpy as np
from scipy import signal
sys.path.insert(0,str(Path(__file__).resolve().parent))
from northpath6 import plan

RATE=48_000
TAU=np.float32(2*pi)


def frames(s):return int(round(s*RATE))
def axis(n):return np.arange(n,dtype='f')/RATE


def step(x):
    v=np.clip(x,0,1)
    return v*v*(3.-2.*v)


def fade(x,end):
    n=min(len(x),frames(end))
    x[-n:]*=step(np.linspace(1,0,n,dtype='f')).reshape((-1,)+(1,)*(x.ndim-1))
    return x


def smooth(x,lo,hi):
    bands=[lo,hi] if lo and hi else lo or hi
    kind='bandpass' if lo and hi else ('highpass' if lo else 'lowpass')
    sos=signal.butter(2,bands,btype=kind,fs=RATE,output='sos')
    return signal.sosfilt(sos,x,axis=0).astype('f')


def noise(rng,n,lo,hi):
    v=smooth(rng.standard_normal(n,dtype='f'),lo,hi)
    return v/(max(.0001,float(v.std())))


def note(m):
    # Scientific pitch, sharps as in F#4. Tiny stretch in both registers.
    i=12*(int(m[-1])+1)+dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)[m[0]]+('#' in m)
    return i,440*2**((i-69+.000019*(i-63)**3)/12)


@lru_cache(maxsize=72)
def felt(symbol):
    # Detuned choir of strings. Short bridge decay followed by the
    # soundboard tail, with faster losses in the upper partials.
    key,f=note(symbol)
    rng=np.random.default_rng(4920+key)
    t=axis(frames(6.85 if key<60 else 5.3))
    wave=np.zeros(len(t),'f')
    inharm=.000084+.000039*(2**((key-56)/15))
    harmonics=(1.,.59,.32,.185,.177,.094,.053,.028,.014,.018,.021,.012,.009,.004)
    phase=rng.uniform(0,.14)
    detune=(.205 if key<54 else .438)*2**((key-60)/52)
    for j,amp in enumerate(harmonics,1):
        freq=f*j*np.sqrt((1+inharm*j*j)/(1+inharm))
        if freq>=13500:break
        # Beating of two softly struck unisons and weak coupling to a third.
        shift=detune*j*(.963+rng.uniform(-.076,.076))
        bend=np.float32(.132*j)*np.exp(-21*t)
        omega=np.float32(2*pi*freq)
        v=np.sin(omega*t+phase*j-bend)
        v+=np.float32(.633)*np.sin(np.float32(2*pi*(freq+shift))*t+phase*j-bend*.91)
        colour=amp*min(1.,(1456/freq)**1.48)*rng.uniform(.904,1.08)
        loss=.671+.412*(freq/450)**.7+.066*j
        env=.691*np.exp(np.float32(-loss*1.47)*t)+.309*np.exp(np.float32(-loss*.573)*t)
        wave+=np.float32(colour)*v*env
    wave*=np.float32(.443)*(1-np.exp(-t*302))
    wave+=noise(rng,len(t),315,2200)*np.exp(-t*62)*.041
    wave+=noise(rng,len(t),60,244)*np.exp(-t*31)*.021
    wave*=step(t/.0025)
    return fade(wave,.64)


def velvet(symbol,length,seed):
    # Sul tasto string section. Each player has independent vibrato phase,
    # tuning, bow onset and amplitude. A slow legato breath between chords.
    _,f=note(symbol)
    rng=np.random.default_rng(seed)
    t=axis(frames(length))
    voice=np.zeros(len(t),'f')
    for j in range(4):
        vibrato=rng.uniform(4.47,5.1)
        arc=rng.uniform(0,pi*2)
        pitch=f*2**(rng.uniform(-6,6)/1200)
        phase=TAU*pitch*t+arc+.00067*pitch*np.sin(TAU*vibrato*t+arc)
        phase+=.0017*pitch*np.sin(TAU*rng.uniform(.37,.81)*t+arc)
        timbre=np.sin(phase)+.358*np.sin(2*phase+.72)+.196*np.sin(3*phase)
        timbre+=.079*np.sin(4*phase+1.113)+.037*np.sin(5*phase)+.018*np.sin(7*phase)
        voice+=timbre*step((t-.051*j)/.893)*(.231+.059*np.sin(t*4.8+arc))
    breath=np.sin(pi*t/length).clip(0.,1.)**1.32
    voice+=.016*noise(rng,len(t),181,1130)
    return voice*breath


class StageMix:
    def __init__(self,edit,duration):
        self.edit=edit
        self.t={k['name']:k['first']/24 for k in edit['shots']}
        self.duration=duration
        self.n=frames(duration)
        self.music=np.zeros((self.n,2),'f')
        self.air=np.zeros_like(self.music)
        self.fx=np.zeros_like(self.music)
        self.events=[]
        self.rng=np.random.default_rng(19210917)

    def put(self,bus,s,m,level,pan=0.):
        i=frames(s)
        if i>=self.n or i<0:return
        # Equal-power pan with a small interaural delay for point sources.
        for ch,side in enumerate([-1,1]):
            k=i+round(max(0,-pan*side)*26)
            size=min(self.n-k,len(m))
            if size>0:
                bus[k:k+size,ch]+=m[:size]*np.float32(level*np.sqrt(.5+.5*pan*side))

    def strike(self,s,symbol,gain):
        if s>=self.duration:return
        k,_=note(symbol)
        pan=.418*np.clip((k-59)/30.,-1,1)
        self.put(self.music,s,felt(symbol),gain,pan)
        self.events.append([round(s,5),'felt',symbol,round(gain,4)])

    def phrase(self,on,end,bass,song,level=1.,strings=1.):
        # Each bass entry spans one bar. Melodic offsets are in quarter notes.
        if on>=self.duration:return
        beat=(end-on)/len(bass)/4
        for j,chord in enumerate(bass):
            start=on+4*beat*j
            if start>=self.duration:break
            if not chord:continue
            v=chord.split()
            self.strike(start,v[0],level*.181)
            if len(v)>1:self.strike(start+.247*beat,v[1],level*.113)
            if len(v)>2:self.strike(start+1.54*beat,v[2],level*.084)
            if len(v)>3:self.strike(start+2.613*beat,v[3],level*.067)
            if strings>0:
                for i,st in enumerate(v[:2]):
                    stamp=max(.05,start-.912+.177*i)
                    if stamp>=self.duration:continue
                    q=velvet(st,4*beat+2.083,81731+frames(stamp))
                    self.put(self.music,stamp,q,level*strings*(.063 if i==0 else .039),
                             -.414 if i==0 else .461)
                    self.events.append([round(stamp,5),'bow',st])
        for row in song:
            off,sym,*volume=row
            timing=on+off*beat
            amt=volume[0] if volume else 1.
            self.strike(timing,sym,.206*level*amt)

    def play(self):
        # 梧桐深处 · six sections, with a quieter reprise under the long walk.
        p=self.phrase
        p(.714,13.,['D3 A3 E4','B2 F#3 D4','G2 D3 B3 A3','A2 E3 B3'],[
            (.68,'A4',.81),(2.146,'E5',.66),(3.053,'F#5',.89),
            (5.576,'D5',.91),(7.23,'A4',.58),(8.07,'B4'),
            (9.99,'A4',.87),(11.18,'F#4',.716),(13.64,'E4',.677),(14.62,'A4',.52)],.91,.81)
        p(13.,36.25,['D2 A2 F#3 E4','G2 D3 A3 B3','D3 A3 F#4','A2 E3 B3 C#4',
            'B2 F#3 D4','F#2 C#3 A3','G2 D3 B3','A2 E3 B3'],[
            (0,'D5',1.06),(.093,'A4',.68),(2.75,'F#4',.61),(4.3,'E4',.76),
            (6.13,'B4'),(8.35,'A4'),(10.,'F#4',.69),(11.57,'D4',.53),
            (12.,'E4',.9),(14.52,'A4',.72),(16.05,'F#4'),(18.6,'B4'),
            (19.56,'D5',.64),(20.056,'E5'),(21.33,'F#5',.741),(23.47,'A5',.651),
            (24.01,'F#5',.884),(26.056,'D5'),(27.55,'B4',.736),(29.08,'A4'),
            (31.01,'E4',.78)],1.,1.11)
        p(36.25,55.25,['G2 D3 B3','D3 A3','E3 B3 F#4','B2 F#3 D4','G2 D3 A3','A2 E3 B3'],[
            (.72,'D4'),(2.056,'A4',.53),(2.59,'B4',.76),(4.079,'A4',.97),
            (7.22,'E5',.67),(8.43,'F#5',.83),(10.88,'E5',.72),(11.46,'D5'),
            (13.63,'B4'),(14.54,'F#4',.721),(16.17,'E4'),(17.5,'B4',.674),
            (20.,'A4'),(21.528,'F#4',.62),(22.612,'E4',.73)],.899,.9)
        p(55.25,67.25,['B2 F#3','D3 A3','G2 D3','A2 E3'],[
            (1.02,'D4'),(3.012,'A3'),(5.5,'F#4'),(6.51,'A4',.674),
            (7.08,'B4'),(10.07,'E4',.61),(10.9,'F#4',.75),(12.81,'E4'),
            (14.57,'A4',.69)],.774,.41)
        p(67.25,91.,['D2 A2 E3 F#3','F#2 C#3 A3','G2 D3 B3 D4','A2 E3 B3',
                 'G2 B3 D4','D3 A3 E4','E3 B3 G4','A2 E3 C#4'],[
            (.077,'D5'),(1.19,'A4',.55),(3.095,'E5',.687),(4.034,'F#5'),
            (7.27,'B4',.517),(8.201,'D5'),(10.41,'B4'),(11.62,'G4',.73),
            (13.04,'A4'),(15.1,'E4',.61),(16.27,'B4'),(18.06,'E5',.74),
            (20.026,'A4'),(22.138,'F#4',.71),(23.56,'D4',.6),(24.142,'E4'),
            (26.16,'G4',.723),(27.204,'B4'),(29.009,'A4'),(31.012,'E5',.7)],.952,1.16)
        p(91.,112.5,['B2 F#3 D4','A2 E3 B3','G2 D3 B3','D3 A3 F#4',
                 'G2 D3 E4','A2 E3 C#4','B2 F#3 A3'],[
            (.16,'F#5'),(1.03,'D5',.615),(2.74,'B4'),(5.45,'A4',.93),(6.48,'E5',.82),
            (7.48,'F#5',.66),(8.07,'D5'),(10.498,'A4'),(11.164,'B4',.81),(12.05,'F#4'),
            (14.571,'D4',.68),(16.29,'B4'),(18.61,'A4',.84),(19.27,'G4',.623),
            (21.131,'E4'),(23.048,'A4'),(24.57,'B4',.81),(26.26,'F#4',.706)],.937,.921)
        p(112.5,127.5,['F#2 C#3 A3','G2 D3 B3','D3 A3 E4','E3 B3 G4','A2 E3 B3'],[
            (.041,'E4'),(2.5,'B3'),(4.26,'D4',.812),(5.057,'E4',.641),
            (6.94,'B4',.85),(9.331,'A4'),(11.,'F#4',.66),(12.057,'E4'),
            (14.5,'D4',.64),(16.,'E4'),(18.517,'C#4',.727)],.765,.59)
        p(127.5,157.75,['D2 A2 D3','B2 F#3 D4','G2 D3 E4','A2 E3 A3',
                 'D3 A3 F#4','G2 D3 A3','A2 E3 G3','B2 F#3 A3','E3 B3 D4','A2 E3 C#4'],[
            (1.4,'A4',.91),(2.56,'E5',.723),(3.49,'F#5',.796),(5.62,'D5'),
            (7.012,'B4',.665),(8.074,'G4'),(9.952,'B4'),(11.467,'D5',.802),
            (12.722,'E5'),(15.591,'A4',.777),(16.052,'D5'),(19.236,'F#4',.742),
            (21.34,'G4',.93),(22.498,'A4',.8),(23.578,'B4',.638),(24.058,'E5'),
            (25.403,'D5',.779),(26.729,'C#5',.616),(27.526,'A4'),(29.,'F#4'),
            (30.699,'D4',.821),(32.36,'E4',.851),(34.82,'B3',.719),
            (36.071,'C#4',.71),(37.88,'A3',.66)],.92,1.08)
        # Leave the memorial still. The last note in the museum register
        # decays over the cut. No bell, chatter or rhythmic effects here.
        p(157.75,166.,['B2 F#3','G2 D3'],[(1.401,'D4',.68),(5.11,'B3',.57)],.62,1.3)
        p(166.,187.,['G2 D3 A3','D3 A3 F#4','E3 B3 G4','B2 F#3',
                 'D3 A3 E4','G2 D3 B3','A2 E3 B3'],[
            (.114,'G4'),(1.592,'D5'),(3.01,'E5',.628),(4.111,'F#5'),
            (7.62,'A4'),(8.296,'B4',.799),(9.15,'D5',.727),(10.399,'E5'),
            (12.85,'D5'),(15.639,'B4',.57),(16.092,'A4'),(17.219,'D4',.63),
            (19.305,'F#4',.768),(21.5,'E4',.821),(24.25,'B3',.621),
            (25.537,'E4',.793),(26.731,'A4',.902)],.86,1.131)
        p(187.,190.5,['D3 A3'],[(.215,'D4',.87)],.76,.76)
        p(190.5,220.,['G2 D3','B2 F#3','D3 A3','A2 E3','G2 B3',
                 'D3 A3','E3 B3','B2 F#3','A2 E3'],[
            (.716,'A4',.71),(2.051,'E5',.619),(3.042,'F#5',.916),
            (6.111,'D5',.92),(8.398,'A4',.803),(9.62,'F#4',.724),
            (11.014,'D4'),(14.058,'E4',.92),(16.694,'B4',.81),
            (18.197,'A4'),(20.116,'F#4',.873),(22.09,'D4',.81),
            (24.06,'G4'),(26.29,'B4',.807),(27.447,'A4',.733),
            (29.144,'F#4'),(30.93,'D4',.676),(32.194,'E4',.91),
            (34.618,'A4',.837)],.664,.984)
        p(220.,232.75,['B2 F#3 D4','G2 D3 A3','E3 B3 G4','A2 E3 C#4'],[
            (.094,'D5'),(2.018,'A4',.623),(3.67,'E5',.846),(4.324,'F#5'),
            (6.239,'B4',.808),(8.15,'E5'),(10.155,'D5',.83),
            (12.215,'A4'),(14.595,'E5',.862)],.935,1.)
        p(232.75,238.37,['D2 A2 D3','D3 A3'],[
            (0,'F#5',.89),(.092,'A4',.692),(1.311,'E5',.719),(3.51,'D5'),
            (3.681,'F#4',.48),(3.76,'A4',.62)],.985,1.37)
        if self.duration>240:
            # Resolve to a single open fifth beneath the plan. Give it room
            # to die away naturally after the last image of the tower.
            self.strike(239.38,'D3',.117)
            self.strike(239.529,'A4',.084)
            self.strike(240.372,'D4',.132)
        # A shared stereo room, early reflections, dark late tail.
        for side in range(2):
            rng=np.random.default_rng(188811+side)
            t=axis(frames(2.9))
            ir=noise(rng,len(t),97,7300)*np.exp(-t*2.934)*step((t-.023)/.061)
            ir*=np.float32(.0027)
            for ms,level in [(23.+11*side,.069),(66.-13*side,.081),(112.+7*side,.048)]:
                ir[frames(.001*ms)]+=level
            self.music[:,side]+=signal.oaconvolve(self.music.mean(1),ir,mode='full')[:self.n]
        self.music=smooth(self.music,42,11400)
        felt.cache_clear()

    def air_bed(self):
        # Gain envelopes at exterior / interior cuts. Begin the change a
        # little before the image cut so the room sounds connected.
        levels={'sprig':.93,'star':.614,'north':.871,'aerial':.363,'gate':1.,
                'arch':1.11,'canopy':1.18,'avenue':1.145,'lineage':.972,
                'history':.395,'timber':.29,'archive':.27,'meng':.747,'library':.98,
                'stadium':.53,'observatory':.66,'redmaple':1.12,'basket':1.,
                'bottle':.38,'office':.83,'steps':.913,'sunlight':.419,'chalk':.385,
                'east':.97,'lecture':.373,'west':.982,'tiles':.782,'math':.449,
                'memorial':.681,'hall':.774,'foyer':.333,'stalls':.258,'balcony':.215,
                'date':.931,'threshold':1.128,'corridor':.37,'reading':.299,
                'frominside':.563,'depart':1.002}
        k=[0.]
        g=[levels['sprig']]
        for t in self.edit['shots']:
            s=t['first']/24
            if s>self.duration+1:break
            if t['name'] in levels and s>0:
                k.extend([s-.445,s+.536])
                g.extend([g[-1],levels[t['name']]])
            if t['name']=='threshold':
                q=plan(t['seconds'])
                k.extend([s+np.interp(y,q['y'],q['t']) for y in (-20.,-14.56,-11.84,-9.68)])
                g.extend([.921,.772,.518,.318])
        # Interpolate at 200 Hz. Smooth the gain before expanding.
        rng=np.random.default_rng(19210923)
        a=np.arange(0,self.duration+.01,.005,dtype='f')
        g=np.interp(a,k,g).astype('f')
        breeze=.767+.109*np.sin(a*.72)+.172*np.sin(a*.274)+.105*np.sin(a*1.693)
        for start in range(0,self.n,frames(10)):
            n=min(frames(11),self.n-start)
            t=axis(n)+start/RATE
            blend=np.ones(n,'f') if start==0 else np.sqrt(step(t-start/RATE))
            if n==frames(11):blend*=np.sqrt(step(start/RATE+11.-t))
            gust=np.interp(t,a,breeze*g).astype('f')
            ground=noise(rng,n,83,286)
            wind=noise(rng,n,180,835)
            for side in range(2):
                leaves=noise(rng,n,1400,5220)
                treble=noise(rng,n,680,2130)
                wash=noise(rng,n,54,172)
                sweep=.8+.17*np.sin(4.77*t+2.113*side)+.213*np.sin(3.429*t-.22*side)
                field=(.0079*ground+.0043*wash+.0049*wind)*(.247+gust)
                field+=sweep*gust*(.0029*leaves+.00325*treble)
                self.air[start:start+n,side]+=field*blend

    def birdsong(self,s,pan,f,level,count=3):
        # Short phrases with pitch bends, harmonic edge and distinct echoes.
        if s>=self.duration:return
        for j in range(count):
            interval=[1.,1.213,.973,.765][j%4]
            length=self.rng.uniform(.104,.199)
            u=axis(frames(length))
            z=u/length
            hz=f*interval*(1+.142*np.sin(z*4.52-.81)-.26*z**3+.051*np.sin(17.6*z))
            phase=TAU*np.cumsum(hz/RATE)
            m=(np.sin(phase)+.118*np.sin(phase*2)+.074*np.sin(phase*3))
            m*=np.sin(pi*z).clip(0,1)**1.55
            self.put(self.fx,s,m,level,pan)
            self.put(self.fx,s+.061,m,level*.159,-pan/3)
            s+=length+self.rng.uniform(.045,.234)
        self.events.append([round(s,4),'bird phrase',count])

    def chime(self,s,hz,gain,pan,cycle=False):
        if s>=self.duration:return
        modes=((1.,1.,.57),(1.057,.68,.64),(2.201,.33,.187),(3.708,.201,.121)) if cycle else (
            (.497,.25,3.43),(1.,.619,2.67),(1.192,.331,2.33),(1.512,.28,1.98),
            (1.991,.46,1.543),(2.654,.139,.811),(3.723,.053,.716))
        t=axis(frames(2.1 if cycle else 7.))
        v=np.zeros(len(t),'f')
        for f,amp,tau in modes:v+=amp*np.sin(TAU*hz*f*t)*np.exp(-t/tau)
        v*=step(t/(.002 if cycle else .022))
        fade(v,.53)
        for delta,g,loc in [(0,1.,pan),(.116,.272,-pan*.65),(.244,.113,pan*.5)]:
            self.put(self.fx,s+delta,v,gain*g,loc)
        self.events.append([s,'bicycle' if cycle else 'bell',hz])

    def leaf_burst(self,s,dest,depth):
        if s>=self.duration:return
        rng=self.rng
        for j in range(69):
            at=s+j*.017+rng.uniform(0,.083)
            t=axis(frames(rng.uniform(.021,.125)))
            v=noise(rng,len(t),rng.uniform(380,2706),rng.uniform(3600,7801))
            m=np.sin(pi*t*RATE/len(t)).clip(0,1)**1.85
            amp=(.32+.68*np.sin(pi*j/69))*rng.uniform(.0007,.0051)*depth
            self.put(self.fx,at,m*v,amp,dest*(j/34.-1.))
        self.events.append([s,'foliage',depth])

    def tread(self,s,index,y,level):
        if s>=self.duration:return
        rng=self.rng
        steps=(-23.806<y<-20.98 or -14.605<y<-12.686)
        inner=y>=-12.686
        t=axis(frames(.411))
        # Heel impact, then a smaller toe impact. The relative strength of the
        # early reflections changes after the second flight enters the hall.
        weight=level*rng.uniform(.829,1.14)
        f=rng.uniform(59.,85.)+(23 if steps else 0.)
        drop=rng.uniform(.096,.141)
        heel=np.sin(TAU*f*t+1.7*(1-np.exp(-t*61)))*np.exp(-t*24.74)
        heel+=.39*np.sin(TAU*f*1.651*t)*np.exp(-t*45.)
        toe=np.maximum(0,t-drop)
        impact=noise(rng,len(t),58.,426.)*(np.exp(-t*24.)+.29*np.exp(-toe*23.)*step(toe/.014))
        scuff=noise(rng,len(t),613 if steps else 431,3631)
        scuff*=np.exp(-t*51.)+.91*np.exp(-toe*23.)*step(toe/.021)
        foot=step(t/.007)*(heel*.77+.79*impact+scuff*(.287 if steps else .185))
        pan=.182 if index%2 else -.182
        self.put(self.fx,s,foot,weight,pan)
        for k,(time,amt) in enumerate([(.031,.27),(.058,.212),(.097,.139),(.198,.073)]):
            self.put(self.fx,s+time,foot,weight*amt*(1 if inner else .318),-pan*(k%2+1))
        self.events.append([round(s,5),'step',index,'inside' if inner else 'riser' if steps else 'path'])

    def foley(self):
        for args in [(.167,-.71,2477,.024,3),(6.739,.564,3123,.012,2),
                     (10.389,-.616,2189,.021,2),(25.41,.724,2173,.019,3),
                     (28.48,-.816,2639,.027,2),(35.057,.602,2483,.017,3),
                     (46.629,.29,2918,.021,2),(75.722,-.628,1983,.016,3),
                     (89.135,-.443,2257,.026,3),(99.52,.65,2350,.014,2),
                     (110.93,.837,2618,.02,2),(124.16,-.698,2499,.023,2),
                     (141.382,.723,2226,.014,2),(156.31,-.47,2716,.013,2),
                     (169.26,.77,2595,.018,2),(192.41,.37,2284,.021,3),
                     (197.13,-.76,2416,.017,2),(204.588,.819,2850,.012,3),
                     (232.57,.59,1937,.019,2),(235.91,-.54,2649,.018,4)]:self.birdsong(*args)
        for s,pan,g in [(.549,.721,.737),(8.927,.573,.69),(22.93,-.63,.8),
                        (27.88,.76,1.56),(31.183,.82,.923),(33.76,.79,1.24),
                        (36.847,-.473,.732),(75.633,-.66,.53),(88.203,-.738,1.27),
                        (101.473,.83,.84),(111.09,-.723,.82),(120.69,.78,.72),
                        (135.31,-.716,.83),(148.474,.705,.77),(164.119,.642,.47),
                        (188.42,-.683,.763),(193.54,.682,1.11),(204.6,.454,.67),
                        (231.417,-.539,1.02),(236.13,.793,.922)]:self.leaf_burst(s,pan,g)
        self.chime(39.716,440,.041,-.338)
        self.chime(105.121,1474,.034,.621,True)
        self.chime(105.322,1477,.024,.45,True)
        self.chime(127.31,659.25,.018,-.473)
        for start in (59.618,60.256,60.892,61.517,62.118):
            self.tread(start,round(start*1.604),-4.,.013)
        if self.duration>self.t['foyer']:
            # Projector startup and a restrained reel texture.
            t=axis(frames(15.38))
            speed=step(t/.611)
            phase=TAU*24*(t-.257*(1-np.exp(-4*t)))
            tick=(np.clip(np.sin(phase)-.78,0,1)/.22)**2
            r=noise(self.rng,len(t),223,3220)
            v=(.0021*noise(self.rng,len(t),76,453)+.0029*r*tick+.0026*np.sin(phase*4))
            fade(v,.746)
            self.put(self.fx,171.41,v*speed,.82,.365)
            for s in [171.7,180.232,180.731]:
                t=axis(frames(.204))
                self.put(self.fx,s,noise(self.rng,len(t),213,2830)*np.exp(-t*54)*step(t/.002),.017,.193)
        if self.duration>self.t['threshold']:
            q=plan(29.5)
            for i in range(1,56):
                y=np.interp(i,q['index'],q['y'])
                at=self.t['threshold']+np.interp(i,q['index'],q['t'])
                self.tread(at,i,y,.0389 if y<-14.6 else .0344)
        for i,start in enumerate([220.304,220.89,221.438,222.021,222.64,223.219]):
            self.tread(start,i,-3.,.016)

    def master(self):
        self.air_bed()
        self.foley()
        print('Ambience',len(self.events),'events',flush=True)
        self.play()
        print('Music',len(self.events),'total events',flush=True)
        # Retain headroom for AAC. Deliberately leave quiet passages quiet.
        db={}
        for name,v in (('air',self.air),('effects',self.fx),('music',self.music)):
            db[name]=round(float(20*np.log10(np.sqrt(np.mean(v*v)))),3)
        mix=self.music+.895*self.air+.942*self.fx
        mix=smooth(mix,32,None)
        mix[:frames(.563)]*=step(axis(frames(.563))/.563)[:,None]
        fade(mix,2.517 if self.duration>40 else 1.294)
        if not np.isfinite(mix).all():raise RuntimeError('Mix value')
        return mix,db


def loudness(signal):
    # EBU R128 measurement, no dynamic range compression.
    cmd=['ffmpeg','-nostdin','-hide_banner','-nostats','-f','f32le','-ar','48000','-ac','2','-i','-',
         '-af','ebur128=peak=true:framelog=verbose','-f','null','-']
    info=sp.run(cmd,input=memoryview(np.ascontiguousarray(signal,dtype='<f4')).cast('B'),
                stderr=sp.PIPE,check=True).stderr.decode()
    tail=info.split('Summary:')[-1]
    def value(key):return float(tail.split(key)[1].strip().split()[0])
    return dict(lufs=value('I:'),range_lu=value('LRA:'),true_peak_dbtp=value('Peak:'))


def render(opt):
    data=json.loads((opt.cut/'edit.json').read_text('utf8'))
    if (data['frames'],data['fps'])!=(5742,24):
        raise ValueError('Check score synchronization after editing')
    duration=opt.seconds or data['frames']/24+(5.25 if opt.endcard else 0)
    out=opt.out
    if out.exists() or out.with_suffix('.json').exists():raise FileExistsError(out)
    if out.suffix!='.flac' or duration>data['duration']+5.25 or duration<7.5:raise ValueError('FLAC or duration')
    out.parent.mkdir(parents=True,exist_ok=True)
    stage=StageMix(data,duration)
    mix,db=stage.master()
    meter=loudness(mix)
    gain=min(-17.5-meter['lufs'],-1.97-meter['true_peak_dbtp'])
    mix*=np.float32(10**(.05*gain))
    meter=loudness(mix)
    encode=['ffmpeg','-nostdin','-loglevel','error','-xerror','-n','-f','f32le','-ar','48000','-ac','2',
            '-i','-','-threads','1','-c:a','flac','-compression_level','5','-sample_fmt','s32',str(out)]
    sp.run(encode,input=memoryview(np.ascontiguousarray(mix,dtype='<f4')).cast('B'),check=True)
    probe=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','a:0',
        '-show_entries','stream=sample_rate,duration_ts,time_base,channels,bits_per_raw_sample',
        '-of','json',str(out)]))['streams'][0]
    if probe['duration_ts']!=frames(duration) or probe['channels']!=2 or probe['time_base']!='1/48000':
        raise ValueError('Length')
    with out.open('rb') as fd:check=hashlib.file_digest(fd,'sha256').hexdigest()
    with out.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(dict(duration=duration,stream=probe,hash=check,edit=data['hash'],
            title='梧桐深处',source='Original procedural cue. No field recordings.',
            gain=gain,pre_mix_rms_dbfs=db,ebu_r128=meter,events=sorted(stage.events)),f,
            ensure_ascii=False,indent=1,allow_nan=False)
    print('Printed',out,probe,db,meter,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('cut',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--seconds',type=float,help='short intro test')
    p.add_argument('--endcard',action='store_true',help='include the 126-frame credits')
    render(p.parse_args())
