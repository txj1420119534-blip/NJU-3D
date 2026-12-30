"""Triangulate the century stone and the offset junction. See notes/lion.md."""
from pathlib import Path
import json
import argparse
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import octagon as o
from platform_fit import camera_matrix,project,backproject

D=(870.4,1689.6,1689.6)
# 2-07 down 4224px (1024,0) 80 percent, 2-01 front 5120 crop(1536,2560) at 50 percent,
# left crop(2560,2048) at 55 percent
F=(512.,0.,1280.)
L=(0.,281.6,1408.)
TOP=[(902,553),(764,538),(624,520),(483,499),(342,480),(197,458)]
BACK=[(907,507),(768,492),(629,474),(487,455),(345,432),(201,422)]
FRONT=[(274,569),(351,372)]
LEFT=[(793,642),(1218,656),(421,464),(651,471),(289,393),(455,395),(231,356),(354,357)]
# Grade, pitch, crossfall and possible taper of the painted row are
# estimates. The errors for the far tips include leaves and deep shade.
INIT=(-167.05,-151.1,-2.71,5.615,.038,.021,2.08,.0,
      -166.29,155.413,-1.12,0.,0.,0.,.0,.0,.0)
SIG=(.81,1.31,.187,.3,.042,.043,.23,.019,1.66,1.66,.24,3.5,1.2,.8,.00083,.018,.011)


def layout(v):
    x0,y0,z0,step,slope,climb,w,cross=v[:8]
    cam=v[8:14]
    def mark(k,r):
        t=step*k
        return np.array([x0-t+(slope+v[15])*r,y0+t*slope+r*(1+v[16]*t),z0+climb*t+v[14]*t*t+cross*r])
    return cam,mark

def observations(v):
    cam,mark=layout(v)
    w=v[6]
    for key,view,arr,points in [
        ('air',camera_matrix(o.AIR,"floor",D),TOP,[mark(k,0) for k in range(len(TOP))]),
        ('far',camera_matrix(o.AIR,"floor",D),BACK,[mark(k,w) for k in range(len(BACK))]),
        ('near',camera_matrix(cam,"front",F),FRONT,[mark(0,d) for d in (0,w)]),
        ('side',camera_matrix(cam,"left",L),LEFT,[mark(k,d) for k in range(1,5) for d in (0,w)])]:
        yield key,project(view,points)-arr

def objective(v):
    errors=[(v-INIT)/SIG]
    for k,e in observations(v):
        errors.append(e.ravel()/(2.2 if k=='air' else 4 if k=='far' else 2.5 if k=='near' else 6.1))
    return np.concatenate(errors)

def solve():
    return least_squares(objective,INIT).x

# Additional independent tie points. Use raw 2-01 front (1536,2048)
# and the higher resolution 8448px 2-07 (3584,0) reduced to 68 percent.
S=(1024.,512.,2560.)
H=(435.2,2872.32,2872.32)
def crossing(cam,front,sky,face="front",img=S,aerial=H):
    def e(v):
        return np.r_[project(camera_matrix(cam,face,img),v)-front,project(camera_matrix(o.AIR,"floor",aerial),v)-sky]
    q=least_squares(e,[-169.,-137.,-1.])
    return q.x,round(np.linalg.norm(q.fun),3)

def report():
    v=solve()
    cam,mark=layout(v)
    controls={}
    for k,front,sky,face,img,aerial in [
            ("plate_upper_left",(331,460),(370,226),"front",S,H),
            ("plate_lower_left",(336,642),(371,280),"front",S,H),
            ("muzzle",(959,71),(577,74),"front",S,H),
            ("lower_left",(415,411),(397,174),"front",S,H),
            ("kiosk_west",(752,420),(589,418),"left",L,D),
            ("kiosk_east",(883,450),(639,422),"left",L,D),
            ("lamp",(57,304),(870,481),"front",F,D)]:
        pos,n=crossing(cam,front,sky,face,img,aerial)
        controls[k]=dict(point=pos.tolist(),combined_px=n)
    metrics={k:dict(n=len(e),rms_px=float(np.sqrt(np.mean((e*e).sum(1))))) for k,e in observations(v)}
    base=backproject(cam,"front",S,[(332,460),(908,453),(1412,478),(1413,645)],1,-136.788)
    # West curb of the northerly leg. 4224px (2048,0), scale 62 percent.
    rim=[(150,382),(184,368),(207,353),(224,334),(236,307),(247,265),
         (263,178),(275,108),(281,36)]
    elevations=[]
    for z in (-2.67,-2.33):
        pts=backproject(o.AIR,"floor",(39.68,1309.44,1309.44),rim,2,z)
        elevations.append(pts.round(4).tolist())
    return dict(solved=v.tolist(),camera=cam.tolist(),residuals=metrics,triangulated=controls,
                row=[mark(i,0).tolist() for i in range(7)],panel=base.tolist(),curb=elevations)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    r=report()
    with args.out.open("x") as f:json.dump(r,f,indent=2)
    print(r["residuals"])
    for name,entry in r["triangulated"].items():
        print(name,np.round(entry["point"],3),entry["combined_px"])
