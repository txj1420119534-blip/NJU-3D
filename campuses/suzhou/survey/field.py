"""Seven earlier observations, now also checked against the joint pose.

The two diameters constrain both camera offset and lens. The frame origin is
the centre mark. Camera faces due grid west in the rotated school map frame.
No image data is used at rebuild time. All local z are above the field plane.
"""
from math import pi,sin,cos,atan2
import argparse
from pathlib import Path
import json,sys
import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import SCALE,mapxy,read_model
from stadium import FIELD,EYE,TARGET,LENS,vertex
from stand_frame import GRASS,SPAN,DECK,END,BACK,FRONT
from forumfit import project as reproject

# G09 744 x 332 sample. Manual readings from circle and stand, x or y.
OBS=[('circle-near',9.15,0.,0.,1,309),('circle-far',-9.15,0.,0.,1,268),
     ('centre',0.,0.,0.,1,282),('track-side',-47.55,0.,0.,1,255),
     ('rear-post',-59.1,0.,4.68,1,228),('north-end',-47.55,53.53,0.,0,724)]


def project(params,x,y,z):
    d,h,f,pitch=params
    a,b=cos(pitch),sin(pitch)
    depth=(d-x)*a+(z-h)*b
    return 372+y*f/depth,166+f*((d-x)*b-(z-h)*a)/depth


def deviations(params):
    errs=[project(params,x,y,z)[j]-pix for _,x,y,z,j,pix in OBS]
    theta=np.linspace(0,pi,157)
    circle=max(project(params,9.15*np.cos(theta),9.15*np.sin(theta),0)[0])
    return np.array(errs+[circle-582])


def fit(model):
    res=least_squares(lambda p:np.r_[deviations(p),(p[1]-1.65)*5.],[22.,1.62,522.,.12])
    d,h,f,pitch=res.x
    used=((EYE[0]-FIELD[0])*SCALE,EYE[2],LENS*744/36,
          atan2(TARGET[2]-EYE[2],(EYE[0]-TARGET[0])*SCALE))
    def picture(pts):
        return reproject(GRASS[:8],pts,roll=GRASS[8])*744/1470
    points=[a[1:4] for a in OBS[:4]]+[(BACK,0.,DECK+END),(FRONT,SPAN,.01)]
    uv=picture(points)
    theta=np.linspace(0,pi,701)
    curve=picture(np.c_[9.15*np.cos(theta),9.15*np.sin(theta),np.full_like(theta,-.012)])
    errors=np.r_[[uv[i,j]-pix for i,(*_,j,pix) in enumerate(OBS)],curve[:,0].max()-582]
    corners=picture([vertex(k,1.) for k in (-1,0,1)])
    q=dict(controls=len(errors),legacy_d_height_lens_pitch=[round(x,5) for x in (d,h,f*36/744,pitch)],
           legacy_rms_px=round(float(np.mean(np.square(deviations(used)))**.5),4),
           joint_grass_camera=list(GRASS),
           rms_px=round(float((errors**2).mean()**.5),4),
           controls_delta_px=errors.round(2).tolist(),screen_top_xy=corners.round(2).tolist())
    if q['rms_px']>4:raise ValueError(q)
    if model:
        j,_=read_model(model)
        camera=j['cameras']['WestField']
        if np.linalg.norm(np.array(camera['eye'])-(*mapxy(*EYE[:2]),EYE[2]))>.002:
            raise ValueError('camera and construction no longer match')
        posed=j['cameras']['FieldWestPhoto']
        if np.linalg.norm(np.array(posed['eye'])-
                          (*mapxy(FIELD[0]+GRASS[0]/SCALE,FIELD[1]-GRASS[1]/SCALE),GRASS[2]))>.002:
            raise ValueError('joint camera moved')
        q['screen']=j['meta']['west_screen']
        if q['screen']['panels']<1500:raise ValueError(q['screen'])
        q['stand_entries']=j['meta']['west_portals']
    return q


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',type=Path)
    ap.add_argument('--report',type=Path)
    args=ap.parse_args()
    out=json.dumps(fit(args.model),indent=2,ensure_ascii=False)
    if args.report:
        with args.report.open('x') as dst:dst.write(out+'\n')
    print(out)
