"""Canteen 18. Compare the map outline and a shifted-lens view.

G11 is the gallery view, read after reduction to 774 x 395 pixels. The
metadata gives 17 mm. Sensor crop, lens shift and camera eye are estimated,
so this is an internal consistency check. No image bytes are distributed.
"""
from pathlib import Path
from math import pi,cos,sin
import argparse,json,subprocess,sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'campus'))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'film'))
from geometry import GRID,SCALE,read_model,rotate,uv
from frame import prepare

# M1 reading of the dark roof edge on the full 3308 x 3544 school map.
M1=(980,1110,1076,1225)
W,H=774,395
FX=17*W/36
CX,CY=381,305
D,EYE=64.48,1.62
# Corners denote the tangent silhouette including the curved returns.
READINGS=[
    (-31.15,-24.18,25.44,94.,87.),(31.15,-24.18,25.44,667.,87.),
    (-27.66,-24.63,16.94,127.,164.),(27.66,-24.63,16.94,635.,164.),
    (3.26,-24.63,20.19,411.,133.),
    (-9.14,-24.04,14.06,295.,195.),(9.14,-24.04,14.06,467.,195.),
    (-9.14,-24.04,.03,294.,320.),(9.14,-24.04,.03,469.,320.),
]


def check(model,tool=None,out=None,spp=3):
    meta,data=read_model(model)
    p=next(a for a in meta['parts'] if a['key']=='canteen_wave')
    vertices,_,_,poses=data(p)
    x,y,z,t,k=map(float,poses[0])
    assert k==1
    a,b=cos(t-GRID),sin(t-GRID)
    xy=vertices[:,:2]@np.array([[a,b],[-b,a]])
    model_span=np.ptp(xy,axis=0)
    l,n,r,s=np.array(M1)*1500/3308
    expected=np.array([r-l,s-n])*SCALE
    dx,dy=rotate(.0,-D,t)
    eye=[x+dx,y+dy,z+EYE]
    target=[x,y,z+EYE]
    obs=np.array(READINGS)
    proj=np.array([CX,CY])+(obs[:,[0,2]]-[0,EYE])*[FX,-FX]/(D+obs[:,1:2])
    # Hand-tied silhouettes need not coincide with a mesh vertex. Ensure
    # the proxy locations stay close to the sampled building after edits.
    mesh=np.concatenate([data(part)[0] for part in meta['parts']
                         if part['key'] in ('canteen_18','canteen_wave')])
    nearest=[float(np.linalg.norm(mesh-q[:3],axis=1).min()) for q in obs]
    if max(nearest)>.84:raise ValueError(('control detached',nearest))
    delta=np.linalg.norm(proj-obs[:,3:],axis=1)
    xpos,ypos=uv(x,y)
    report=dict(width_px=W,height_px=H,nominal_mm=17,fx_px=FX,principal_px=[CX,CY],
                centre_uv=[xpos,ypos],centre_map_uv=[(l+r)*.5,(n+s)*.5],
                camera_uv=uv(*eye[:2]),angle_deg=round(180*(t-GRID)/pi,3),
                map_axis_m=expected.round(3).tolist(),roof_axis_m=model_span.round(3).tolist(),
                span_delta_m=(model_span-expected).round(3).tolist(),
                span_rms_m=round(float(np.mean((model_span-expected)**2)**.5),3),
                max_vertex_distance_m=round(max(nearest),3),
                point_rms_px=round(float(np.mean(delta**2)**.5),3),
                projected=proj.round(1).tolist(),point_errors_px=delta.round(2).tolist())
    if report['point_rms_px']>6:raise ValueError(report)
    if tool:
        # Same ray tracer. Generate a larger symmetric field at the required
        # physical scale, then select the shifted film gate. No warping.
        out.mkdir(parents=True,exist_ok=False)
        layout=out/'layout.txt'
        prepare(model,layout,meta)
        w,h=2*max(CX,W-CX),2*max(CY,H-CY)
        cam=out/'camera.txt'
        with cam.open('x') as dst:print(*eye,*target,36*FX/w,0,file=dst)
        with (out/'renderer.log').open('x') as log:
            proc=subprocess.run([tool,model/'mesh.bin',layout,cam,str(w),str(h),str(spp),
                                 '1','1','1','1'],stdout=subprocess.PIPE,stderr=log,check=True)
        img=Image.frombytes('RGB',(w,h),proc.stdout)
        u,v=w//2-CX,h//2-CY
        img.crop((u,v,u+W,v+H)).save(out/'DiningShift.png')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('--tool',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--report',type=Path)
    parser.add_argument('-s','--samples',type=int,default=3)
    args=parser.parse_args()
    if bool(args.tool)!=bool(args.out):parser.error('--tool and --out work together')
    report=json.dumps(check(args.model,args.tool,args.out,args.samples),indent=2,ensure_ascii=False)
    if args.report:
        with args.report.open('x') as dst:dst.write(report+'\n')
    print(report)
