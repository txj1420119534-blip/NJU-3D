"""Write a compact rig for direct cylindrical rays, independent of any panorama pixels."""
import argparse
import sys
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"survey")]
from align import write_cases
from section import pose
from frame import dump
from panorama_fit import SIZE,solve,ray,CONTROL,cylinder


def write(source,out,width):
    if not 256<=width<=8192:raise ValueError("Check the panorama size")
    v,fit=solve()
    height=round(width*SIZE[1]/SIZE[0])
    ratio=v[7]/v[6]*(height/SIZE[1])/(width/SIZE[0])
    cy=v[8]/SIZE[1]
    case,roll=pose("xqfj2018",v[:7],width=SIZE[0])
    # Reconstruct the same orthogonal basis and single-precision optics
    # the renderer will read from the rig. Test the original 19 rays.
    eye,target,lens=case[2:]
    f=np.asarray(target,np.float32)-np.asarray(eye,np.float32)
    f/=np.linalg.norm(f)
    r=np.cross(f,[0.,0.,1.])
    r/=np.linalg.norm(r)
    u=np.cross(r,f)
    a=np.float32(roll)
    r,u=r*np.cos(a)+u*np.sin(a),u*np.cos(a)-r*np.sin(a)
    errors=[]
    for xy in cylinder(CONTROL,v):
        _,expected=ray(v,xy)
        x,y=xy*np.array([width,height])/SIZE
        footprint=36./np.float32(lens)/width
        angle=(x-.5*width)*footprint
        d=f*np.cos(angle)+r*np.sin(angle)+u*((cy*height-y)*footprint/ratio)
        errors.append(float(np.linalg.norm(d-expected)))
    if max(errors)>3e-6:raise ValueError("Baked rig changes bearing")
    out.mkdir(parents=True,exist_ok=False)
    write_cases(source,out/"rig.pkv",[case],[roll],compact=True)
    dump(out/"rig.json",dict(size=[width,height],camera=case,roll_radians=roll,
                            cylinder=[cy,ratio],max_ray_delta=max(errors),fit=fit))
    print(width,height,cy,ratio)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--width",type=int,default=3208)
    opt=ap.parse_args()
    write(opt.source,opt.out,opt.width)
