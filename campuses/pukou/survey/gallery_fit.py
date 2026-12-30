"""North face of the notice gallery at station 2-01. See notes/lion.md."""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
import lion_site as t
WL=(1280.,512.,1280.)
WB=(0.,512.,1280.)
COLS=[(293,569),(460,563),(574,556),(666,552),(735,549),(792,547),(834,544)]
TOPS=[(59,352),(292,382),(462,409),(574,426),(667,440),(735,448),(792,457),(834,462)]
PRI=(-179.506,-169.289,4.027,-.023,-2.056,2.778,.006,.398)
ERR=(.61,.885,.242,.038,.15,.143,.014,.157)


def readings(v):
    a,b,p,skew,z,h,g,lip=v
    def q(j,f,d=0):
        x=j*p
        return [a-x,b+skew*x+d,z-g*x+f]
    eye=camera_matrix(t.CAM,"left",WL)
    lower=project(eye,[q(i+.5,0) for i in range(1,8)])-COLS
    top=project(eye,[q(i+.5,h,lip) for i in range(8)])
    # Top edge is continuous. Compare the roof line vertically.
    upper=top[:,1]-np.interp(top[:,0],*[np.array(TOPS)[:,i] for i in [0,1]])
    end=project(camera_matrix(t.CAM,"back",WB),[q(0,0),q(0,h,lip)])-[(1125,578),(1169,337)]
    return lower,upper,end


def wallobj(v):
    a,b,c=readings(v)
    return np.r_[a.ravel()/2.6,b/5.3,c.ravel()/10.,(v-PRI)/ERR]


# Read separately from the lower edge of the retaining wall, left face.
# Distortion at the panorama seam and the assumed line of the curb are
# both significant here. Values describe a profile, not a measured section.
TOES=[(4,677),(295,636),(498,605),(620,589),(728,568),(794,564),
      (831,553),(895,550)]


def fit():
    w=least_squares(wallobj,PRI).x
    a,b,p,skew,z,h,g,lip=w
    lower,upper,end=readings(w)
    v=-2.923
    q=backproject(t.CAM,"left",WL,TOES,1,b-v)
    for _ in range(5):
        q=backproject(t.CAM,"left",WL,TOES,1,(b+skew*(a-q[:,0])-v)[:,None])
    profile=np.c_[a-q[:,0],z-g*(a-q[:,0])-q[:,2]]
    return dict(parameters=w.tolist(),
                rms_px=[float(np.sqrt(np.sum(e**2)/len(e))) for e in (lower,upper,end)],
                west_run_and_drop_m=profile.tolist())


if __name__=="__main__":
    print(json.dumps(fit(),indent=2))
