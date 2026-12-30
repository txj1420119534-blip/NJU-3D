"""North end of the school tour, 3-05_f and 3-11_f, Dec 2026 desk study.

The elevations and the old camera poses stay fixed. Court survey uses
3-05 only. Changes to the second camera would also affect the athletics
field. Its image is only used as a diagnostic, at the original pose.
"""
import argparse
from math import cos,radians,sin
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from backcourt_fit import crop
from platform_fit import camera_matrix,project
from poly_fit import errors
import upper
import gables
import poly_site as a


GRADE=2.33
Z=camera_matrix(*crop(upper.WEST,"front",8448,0,5990,1.))
S=camera_matrix(*crop(gables.COURTS,"front",8704,1640,4760,.4))
# T court (0..5), W wall (boundary index), V court (0..8).
# Coordinates refer to outer court limits. West to east.
FIT={
 ("W",2,0,0):(1078,448),("W",4,0,0):(1836,396),
 ("W",4,0,1):(1979,226),("H",4,0,1):(1978,167),
 ("H",4,0,0):(1838,317),("H",2,0,0):(1076,373),
 ("T",2,-1,1):(1457,177),("T",2,1,1):(1641,168),
 ("T",3,-1,1):(1786,157),("T",3,1,1):(1978,145),
 ("T",3,1,-1):(1816,335),
 ("T",4,-1,1):(2114,137),("T",4,1,1):(2302,126),
 ("T",4,-1,-1):(1974,324),
 ("V",0,-1,1):(143,574),("V",0,1,1):(335,559),
 ("V",3,-1,1):(1043,504),("V",3,1,1):(1232,491),
 ("V",4,-1,1):(1321,485),("V",4,1,1):(1501,472),
 ("V",5,1,1):(1786,451),("V",6,-1,1):(1871,444),
 ("V",6,1,1):(2047,433),("V",7,-1,1):(2161,425),
 ("V",7,1,1):(2332,412),("V",8,-1,1):(2411,406)}
# Partially hidden outer courts. Secondary readings are withheld.
TEST={("T",0,-1,1):(754,231),("T",0,1,1):(902,217),
      ("T",1,1,1):(1290,194),("T",5,-1,-1):(2310,300),
      ("V",1,-1,1):(448,548),("V",1,1,1):(645,536),
      ("V",5,-1,1):(1607,463),("V",8,1,1):(2601,393)}
# East practice wall, fence starts and outer doubles lines.
SOUTH={("W",4,0,0):(1180,184),("W",4,0,1):(1129,147),
       ("W",5,0,0):(1372,174),("W",6,0,0):(1586,164),
       ("W",0,0,0):(216,229),("T",4,1,-1):(1311,159),
       ("T",4,1,1):(1237,117),("T",3,-1,-1):(1017,173),
       ("T",3,1,1):(1073,124),("T",5,1,-1):(1528,151)}
# The second practice wall is the origin for the fitted block.
# Tennis centre setback, wall length and bay step are separate.
# First and last fence setbacks are provisional, outside the markings.
INIT=np.array([-82.65,23.94,-.54,19.38,19.82,18.7,-115.43,18.09,14.04,4.145,3.01])
SD=np.array([.56,.65,.47,.31,.61,.87,.55,.61,.21,.41,.594])


def point(p,name):
    kind,i,x,y=name
    u,v,rot,w,d,l,b,c,g,h,west=p
    if kind=="T":du,dv=(i-3.5)*w+x*5.485-(west if i==0 else 0.),d+11.885*y
    if kind in ("W","H"):du,dv=(i-4)*w-(west+.95 if i==0 else 0.)+(2.157 if i==6 else 0.),l*y
    if kind=="V":u,v,du,dv=b,c,(i-3)*g+4.5*x,9.*(y-1.)
    r=radians(rot)
    return a.world(u+cos(r)*du-sin(r)*dv,v+sin(r)*du+cos(r)*dv,GRADE+(h if kind=="H" else 0.))


def residual(p,cam,marks):
    return project(cam,np.array([point(p,name) for name in marks]))-list(marks.values())


# Persistent maxima through 25 m profiles. First five centres from the
# central stripe. Last bay partly hidden, no constraint there.
MIDS=[(-154.,44.938),(-131.50,44.594),(-111.938,44.313),(-92.438,44.032),(-73.,43.844)]


def axes(v):
    a0,b,theta,w,d,*_=v
    c,s=cos(radians(theta)),sin(radians(theta))
    return np.array([[a0+x*c-d*s,b+x*s+d*c] for i in range(len(MIDS))
                     for x in [(i-3.5)*w-(v[-1] if i==0 else 0.)]])


def solve(prior=1.):
    def objective(v):
        return np.r_[(v-INIT)/(SD*prior),residual(v,Z,FIT).ravel()/5.0,
                     ((axes(v)-MIDS)/[.148,.225]).ravel()]
    opt=least_squares(objective,INIT,loss="soft_l1",f_scale=1.73)
    if not opt.success:raise ValueError(opt.message)
    return opt.x


# Third viewpoint farther north. Half the scene hides behind tree crowns.
G=camera_matrix(*crop(gables.GYM,"front",8448,1820,5034,1.))
EAST={("H",2,0,1):(201,131),("W",2,0,1):(200,215),
      ("T",2,-1,-1):(244,274),("T",2,1,-1):(487,251),
      ("T",2,-1,1):(335,156),("T",3,-1,-1):(701,245),
      ("T",3,-1,1):(744,131),("T",3,1,1):(966,120)}


def inspect():
    from net_site import SURVEY
    fit=solve()
    if np.max(abs(fit-SURVEY))>1.e-5:raise ValueError(("Recheck north courts",fit))
    out={"parameters":fit.tolist(),"axis_offsets_m":(axes(fit)-MIDS).tolist()}
    out["prior_change_m"]=float(np.linalg.norm(axes(fit)-axes(solve(.5)),axis=1).max())
    for key,cam,marks in (("Z",Z,FIT),("Z_more",Z,TEST),("S",S,SOUTH),("G",G,EAST)):
        r=residual(fit,cam,marks)
        out[key]=errors(r)
        if key in ("S","G"):
            # Subtract the bias of one physical corner, then check
            # remaining points. Do not refit the camera or the mesh.
            out[key+"_relative"]=errors(r[1:]-r[0])
    return out


def stripes(path):
    """Optional check with a lawful JPEG tile copy of the same Z source.

    Concatenate 512 px tiles from rows 12..14 and columns 01..06, inclusive.
    The input must match the 8448 px face, without panorama viewer lens warp.
    """
    import cv2
    from scipy.signal import find_peaks
    rgb=np.vstack([np.hstack([cv2.imread(str(path/f"3-05_l4_f_{j:02}_{i:02}.jpg"))
                              for i in range(1,7)]) for j in range(12,15)])
    if rgb.shape!=(1536,3072,3):raise ValueError("Unexpected face crop")
    s=16
    u,v=np.meshgrid(np.arange(-170,-37,1/s),np.arange(64,25,-1/s))
    c,d=cos(a.ANGLE),sin(a.ANGLE)
    x=a.X+c*u-d*v
    y=a.Y+d*u+c*v
    xyz=np.column_stack([q.ravel() for q in (x,y,np.full_like(y,GRADE))])
    maps=project(Z,xyz).reshape(x.shape+(2,))+[0.,358.]
    direct=cv2.remap(rgb,maps.astype(np.float32),None,cv2.INTER_CUBIC)
    lab=cv2.cvtColor(direct,cv2.COLOR_BGR2LAB)
    lab[:,:,0]=cv2.createCLAHE(clipLimit=3.5,tileGridSize=(12,6)).apply(lab[:,:,0])
    level=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR).astype(np.float32).mean(axis=2)
    high=np.clip(level-cv2.GaussianBlur(level,(0,0),s*.24),-12.,27.)
    def peaks(y,width,distance):
        row=cv2.GaussianBlur(y.reshape(1,-1),(0,0),s*width)[0]
        return row,find_peaks(row,distance=s*distance,height=1.11)[0]
    cross,xp=peaks(high[7*s:32*s].mean(0),.12,.86)
    records=[]
    for approx in (-154.,-131.5,-112.,-92.5,-73.,-53.5):
        near=[j for j in xp if abs(j/s-170-approx)<6.5]
        freqs=sorted(near,key=lambda j:cross[j],reverse=True)[:5]
        ridge=np.sort(freqs)/s-170
        i,j=[round((approx+dm+170)*s) for dm in (-5.3,5.3)]
        long,yp=peaks(high[:,i:j].mean(1),.095,1.45)
        found=[k for k in yp if 31<=64.-k/s<=58.]
        ypicks=sorted(found,key=lambda k:long[k],reverse=True)[:6]
        base=64.-np.sort(ypicks)/s
        records.append(dict(x=ridge.tolist(),y=base.tolist()))
    measured=[[r["x"][2],(r["y"][0]+r["y"][-1])*.5] for r in records[:-1]]
    if np.abs(np.array(measured)-MIDS).max()>.065:raise ValueError(("Check profiles",records))
    return records


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    ap.add_argument("--tiles",type=Path)
    opt=ap.parse_args()
    result=inspect()
    if opt.tiles:result["profiles"]=stripes(opt.tiles)
    print({k:v["rms"] for k,v in result.items() if isinstance(v,dict)})
    dump(opt.out,result)
