"""Fit only the 05 marble portal to the school's VR34 view at 90 degrees.
Units in the table are pixels on the 1024x1024 crop, top-left (1536,1536)
of the original 5376 px face, downsampled two to one. No source photo needed.
"""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crest6 import cast

FR=-10.695
SHAPE=(5376,5376)
CAMERA=(1.67365889,-21.84490208,1.38819073,-.0358710148,.0001902827,.0001707038,18.)
SILHOUETTES={'left':(36,523,147,737),'right':(677,516,771,724)}
# Sill, corners of the marble portal, the transom and the gilded fascia.
PORTAL=[
    ('sillL',(-.986,FR-.232,.54),(301,690)),
    ('sillR',(.986,FR-.232,.54),(541,686)),
    ('transomL',(-1.01,FR-.232,3.108),(297,357)),
    ('transomR',(1.01,FR-.232,3.108),(537,358)),
    ('doorL',(-1.01,FR-.232,3.91),(294,263)),
    ('doorR',(1.01,FR-.232,3.91),(540,263)),
    ('outerL',(-2.69,FR-.70,3.91),(78,254)),
    ('outerR',(2.69,FR-.70,3.91),(744,254)),
    ('outerTopL',(-2.69,FR-.70,4.49),(78,177)),
    ('outerTopR',(2.69,FR-.70,4.49),(744,176)),
    ('baseL',(-.98,FR-.444,.54),(296,694)),
    ('baseR',(.98,FR-.444,.54),(543,692)),
]
TRIAL={
    'lions':[(79,737),(729,724)],'crowns':[(81,523),(721,516)],
    'first':[(66,793),(715,781)],'landing':[(81,761),(707,748)],
    'porch':[(298,713),(542,710)],'center':[(255,388),(574,386)],
    'lettering':[(244,210),(582,210)],'finials':[(225,17),(610,18)],
    'roll':[(24,95),(791,96)]}


def project(cam,xyz):
    return (cast(cam,SHAPE,xyz)-1536.)*.5


def fit():
    from scipy.optimize import least_squares
    names,points,obs=zip(*PORTAL)
    def err(p):return project([*p,18.],points)-obs
    # VR panoramas are levelled. Constrain estimated pitch and roll.
    def score(p):return np.r_[err(p).ravel()/6.,p[4]/.005,p[5]/.006]
    p=least_squares(score,[.8,-22.04,1.54,-.036,0.,0.],loss='soft_l1',
         bounds=[[-3.,-24.,1.13,-.297,-.041,-.036],[4.,-19.,2.02,.25,.04,.031]])
    if not p.success:raise ValueError(p.message)
    return [*p.x,18.],dict(zip(names,err(p.x).round(2).tolist()))


def calibrate():
    cam,errors=fit()
    if not np.allclose(cam,CAMERA,rtol=.00005,atol=.00012):raise ValueError('VR34 fit drifted')
    rms=float(np.mean(np.sum(np.square(list(errors.values())),axis=1))**.5)
    out=dict(camera=cam,portal_rms_px=rms,errors_px=errors)
    for y in (-11.395,-11.923,-12.234,-12.567,-12.888,-13.163,-13.45,-13.872):
        from scipy.optimize import least_squares
        row={}
        for k,marks in TRIAL.items():
            def err(xz):
                a,b,z=xz
                return (project(cam,[(a,y,z),(b,y,z)])-marks).ravel()
            opt=least_squares(err,[-2.6,2.6,.3])
            row[k]=[opt.x.round(4).tolist(),round(float(np.linalg.norm(opt.fun)),3)]
        out[str(y)]=row
    return out


if __name__=='__main__':
    out=calibrate()
    with open(sys.argv[1],'x') as f:json.dump(out,f,indent=2)
    print('Camera',np.array(out['camera']).round(5),'rms',round(out['portal_rms_px'],3),'px',flush=True)
    for k,data in list(out.items())[3:]:
        print(k,' '.join(f'{name}={data[name][0]}' for name in ('lions','crowns','first','landing','porch')))
