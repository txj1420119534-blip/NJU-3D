"""Constrained 90° architectural view near VR08, plus a turn down the garden.

The controls below are approximate readings on the unscaled 768 px cube
face, using pixel centres. All are in the garden frame (metres). This is a
test of the model, not a bundle adjustment of the campus. The public
photograph is not an input texture. Do not silently tune the lens or send
these coordinates back into the campus survey.
"""
from pathlib import Path
import argparse,json,math,sys,os,subprocess,hashlib,time
import numpy as np
from scipy.optimize import least_squares
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from courtyard6 import AXIS,z,BASIS
from travelling6 import digest
from develop6 import garden
from stills6 import common

CONTROL={
    'runner':(1.74,-745.235,-11.581,216,517,477,509),
    'threshold':(1.744,-739.689,-10.664,285,422,419,420),
    'balustrade':(2.607,-741.651,-5.899,241,158,460,165),
    'eave':(7.286,-739.838,-2.819,220,99,759,121,117.696)
}
HELD={
    'lamps_original':(1.165,-741.425,-8.812,270,315,434,315),
    'balcony_soffit':(2.54,-741.552,-7.316,246,248,456,251),
    'stair':(1.409,-743.5,-11.568,264,482,441,479),
}


def pair(v):
    dx,y,h,u,s,w,t,*axis=v
    x=axis[0] if axis else AXIS
    return np.array([[x-dx,y,h],[x+dx,y,h]]),np.array([[u,s],[w,t]])


def project(p,xyz):
    x,y,h,a,b=p
    d=xyz-[x,y,z(x,y)+h]
    f=np.array([-math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)])
    r=np.array([math.cos(a),math.sin(a),0.])
    u=np.cross(r,f)
    return 383.5+384.*np.stack([d@r,-d@u],axis=1)/(d@f)[:,None]


def error(p,knots):
    return {k:(project(p,x)-uv) for k,v in knots.items() for x,uv in [pair(v)]}


def survey(calibrated=False):
    controls,held=CONTROL,HELD
    if calibrated:
        from rabehouse6 import W,E,A,P,S,B,FL,DOOR,PARAPET,ORB,ROOF,STAIR,MAT,LSTEP,LAMP
        controls={
            'runner':(1.74,MAT-.021,z(A,MAT)+.016,*CONTROL['runner'][3:7],A),
            'threshold':(DOOR,P-.094,B+FL,*CONTROL['threshold'][3:7],A),
            'balustrade':(2.334,P-.221,B+PARAPET+1.43,*CONTROL['balustrade'][3:7],A),
            'eave':((E-W)*.5+.566,S-.566,B+ROOF,*CONTROL['eave'][3:7],(W+E)*.5)
        }
        held={
            'lamps':(LAMP,LSTEP+.111,B+ORB,*HELD['lamps_original'][3:],A),
            'balcony_soffit':(2.167,P-.124,B+PARAPET-.295,*HELD['balcony_soffit'][3:],A),
            'stair':(1.392,STAIR,B+.027,*HELD['stair'][3:],A)
        }
    def residual(p):
        offset=np.concatenate(list(error(p,controls).values()))
        return np.r_[offset.ravel()/7.,(p[2]-1.61)/.18,p[4]/.067]
    opt=least_squares(residual,[115.8,-750.5,1.6,-.084,0],
                      bounds=([113,-754.,1.21,-.52,-.21],[119,-748.,2.15,.52,.21]),
                      loss='soft_l1',max_nfev=250)
    if not opt.success:raise ValueError(opt.message)
    p=opt.x
    residuals=error(p,controls)
    independent=error(p,held)
    rms=float(np.sqrt(np.sum(np.concatenate(list(residuals.values()))**2)/8.))
    def wrap(h):return {k:v.round(2).tolist() for k,v in h.items()}
    return dict(local=p.tolist(),mode='768 x 768, 90 degree rectilinear',control=wrap(residuals),
                held=wrap(independent),rms_px=rms)


def pose(p,ev=.438):
    x,y,h,a,b=p
    w=BASIS.T@[x,y,h+z(x,y)]
    angle=math.atan2(BASIS[0,1],BASIS[0,0])+a
    row=[*w,math.degrees(angle),math.degrees(b),18.,math.hypot(AXIS-x,-739.69-y),
         7.4,ev,.207,.954,1960./24,1.,1.,1.]
    return ' '.join('%.9f'%u for u in row)+' 19'


def capture(o):
    src,stamp=common(o)
    stamp['renderer']=digest(o.renderer)
    stamp['courtyard']=garden(o.garden,stamp['scene'],stamp['cameras'])
    obs=survey((o.garden/'replace.txt').is_file())
    p=np.asarray(obs['local'])
    views=[]
    for code,a in (('front',0.),('gate',-math.pi/2.),('niche',math.pi/2.)):
        pp=p.copy();pp[3]+=a
        views.append((code,pose(pp)))
    if o.only:views=[(k,t) for k,t in views if k in o.only]
    if not views or o.side%8 or o.side<256 or o.side>4096 or not 1<=o.passes<=96:
        raise ValueError('Garden exposure')
    if o.side<1536 or o.passes<8:
        if not o.proof:raise ValueError('Proof only')
    o.out.mkdir(parents=True,exist_ok=False)
    print(json.dumps(obs),flush=True)
    txt=o.out/'lenses.txt'
    txt.write_text(''.join(p+'\n' for k,p in views),encoding='ascii')
    cmd=[o.renderer.resolve(),src['scene'],o.maps,txt,str(o.side),str(o.side),str(o.passes),
         o.field,src['irradiance'],'0',str(len(views)),'0',o.garden.resolve()]
    env={k:v for k,v in os.environ.items() if not k.startswith('NJU_')}
    with (o.out/'plates.log').open('x') as log,subprocess.Popen(
            cmd,env=env,stdout=subprocess.PIPE,stderr=log) as proc:
        for key,view in views:
            tick=time.monotonic()
            rgb=proc.stdout.read(o.side*o.side*3)
            if len(rgb)!=o.side*o.side*3:raise ValueError('Short plate')
            im=Image.frombytes('RGB',(o.side,o.side),rgb)
            f=o.out/(key+'.png')
            with f.open('xb') as fp:im.save(fp,format='PNG',compress_level=3)
            with Image.open(f) as check:
                if check.tobytes()!=rgb:raise ValueError('Raster mismatch')
            rec=dict(camera=view,survey=obs,source=stamp,side=o.side,samples=o.passes,
                     sha256=digest(f),rgb=hashlib.sha256(rgb).hexdigest(),proof=o.proof)
            with f.with_suffix('.json').open('x') as fp:json.dump(rec,fp,indent=2,allow_nan=False)
            print(key,f.stat().st_size,rec['sha256'],round(time.monotonic()-tick,2),flush=True)
        if proc.stdout.read(1) or proc.wait():raise ValueError('Camera stream')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','maps','field','take','renderer','garden','out'):p.add_argument(k,type=Path)
    p.add_argument('--side',type=int,default=2160)
    p.add_argument('--passes',type=int,default=16)
    p.add_argument('--only',nargs='+',choices=['front','gate','niche'])
    p.add_argument('--proof',action='store_true')
    capture(p.parse_args())
