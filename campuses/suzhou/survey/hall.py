"""Reproject the auditorium's south eave, screen and exhibition wall.

Manual outline observations, school guide M1 and gallery photograph G02.
Read at 672 x 448. 28 mm is in the image metadata. Full-frame gate, camera
height, lens shift and the relative heights of the facade are inferred.
"""
from pathlib import Path
from math import cos,sin
import argparse,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'campus'))
from geometry import GRID,SCALE,read_model,mapxy,rotate,uv
from shifted import shifted

# South and north endpoints of the main hipped roof, excluding the lower wings.
# Hand readings on the 3308 x 3544 guide.
M1=(1353.3,1594.6,1465.3,1722.0)
CENTRE=(639.,752.3)
W,H=672,448
FX=28*W/36
CX,CY=333,335
D,EYE=91.53,3.32
# A proxy tightly tied to a real corner, then the corresponding pixel.
READINGS=[
    (-28.83,-32.56,22.50,78,165),(28.83,-32.56,22.50,589,166),
    (-20.08,-30.50,20.95,160,184),(20.08,-30.50,20.95,506,185),
    (-14.25,-27.70,20.48,216,194),(14.25,-27.70,20.48,450,195),
    (-14.25,-27.70,11.99,215,264),(14.25,-27.70,11.99,451,264),
    (-11.6,-34.05,6.51,225,306),(11.6,-34.05,6.51,436,306),
    (-11.6,-34.05,1.89,224,348),(11.6,-34.05,1.89,436,348)]


def check(model,tool=None,out=None,spp=3,previous=False):
    meta,data=read_model(model)
    p=next(a for a in meta['parts'] if a['key']=='auditorium')
    v,_,_,ins=data(p)
    x,y,z,t,k=map(float,ins[0])
    assert abs(k-1.)<1.e-7
    x0,y0=mapxy(*CENTRE)
    a,b=rotate(0,-D,GRID)
    eye=[x0+a,y0+b,EYE];target=[x0,y0,EYE]
    a,b=rotate(x-x0,y-y0,-GRID)
    c,s=cos(t-GRID),sin(t-GRID)
    points=v@np.array([[c,s,0],[-s,c,0],[0,0,1]])+np.array([a,b,z])
    obs=np.array(READINGS)
    refs=obs[:,:3]
    if previous:
        # Compare matching corners of the old eave, glazing and plinth. Do
        # not fit the camera again or match to an unrelated nearby surface.
        refs=np.array([(dx*w,y0,h) for w,y0,h in [
              (38.87,-34.18,24.755),(23.225,-29.55,23.205),
              (19.31,-27.21,22.7),(19.31,-27.21,10.43),
              (19.635,-35.87,6.515),(19.635,-35.87,.305)] for dx in (-1,1)])+[a,b,z]
    dist=np.linalg.norm(points[:,None,:]-refs[None,:,:],axis=2)
    sel=points[dist.argmin(0)]
    proj=np.array([CX,CY])+(sel[:,[0,2]]-[0,EYE])*[FX,-FX]/(D+sel[:,1:2])
    delta=np.linalg.norm(proj-obs[:,3:],axis=1)
    l,n,r,w=np.array(M1)*1500/3308
    span=np.array((r-l,w-n))*SCALE
    # Highest part starts above the wings. All four upper corners must exist.
    roof=points[points[:,2]>22.39]
    measured=np.ptp(roof[:,:2],axis=0)
    report=dict(width_px=W,height_px=H,nominal_mm=28,fx_px=FX,principal_px=[CX,CY],
                centre_uv=uv(x,y),guide_uv=[(l+r)*.5,(n+w)*.5],camera_uv=uv(*eye[:2]),
                eye_z=EYE,map_eave_m=span.round(3).tolist(),mesh_eave_m=measured.round(3).tolist(),
                max_vertex_distance_m=round(float(dist.min(0).max()),3),
                point_rms_px=round(float(np.mean(delta**2)**.5),3),previous=previous,
                projected=proj.round(1).tolist(),point_errors_px=delta.round(2).tolist())
    if tool:
        shifted(tool,model,meta,out,'HallShift.png',eye,target,(W,H),(CX,CY),FX,spp)
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--tool',type=Path)
    ap.add_argument('--out',type=Path)
    ap.add_argument('--report',type=Path)
    ap.add_argument('--previous',action='store_true',help='Report the historic geometry with no new tolerance')
    ap.add_argument('-s','--samples',type=int,default=3)
    a=ap.parse_args()
    if bool(a.tool)!=bool(a.out):ap.error('--tool and --out work together')
    result=check(a.model,a.tool,a.out,a.samples,a.previous)
    if a.report:
        with a.report.open('x') as f:json.dump(result,f,indent=2)
    print(result)
    if not a.previous:
        assert result['max_vertex_distance_m']<.16
        assert result['point_rms_px']<4.
        assert max(abs(i-j) for i,j in zip(result['map_eave_m'],result['mesh_eave_m']))<1.2
