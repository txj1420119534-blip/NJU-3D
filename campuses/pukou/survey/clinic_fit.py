"""Estimate the Pukou clinic from five aerial cubes and the entrance.

The aerial stations stay in the campus solution. Small rotational corrections
are local to these crops and never change orientations elsewhere. The street
camera has a loose eye-height and road prior. Nothing requires the images.
"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import project,camera_matrix
from backcourt_fit import crop
import gables
import upper

# Pose, face, cube side, upper-left crop origin and display scale.
SENSORS=(
    crop(upper.WEST,"left",8448,3584,5120,.74),
    crop(gables.COURTS,"left",8704,1024,4608,.45),
    crop(gables.GYM,"left",8448,2048,4608,.53),
    crop(upper.AIR,"front",8704,0,5120,.60),
    crop(gables.BAMBOO,"back",8704,0,6144,.60),
)
GF=(460.8,460.8,768.)  # 3-08 front, side 5120, crop (1024,1024), 30%
NAMES=("3-05 L","3-11 L","3 L","3-13 F","2-17 B","3-08 F")
_=None
# South block (se/ne, step/end at the setback), north block (n...),
# stair tower (t...), raised frame (f...), footbridge and entrance.
MARKS={
    "se":((419,471),(235,184),(341,226),(409,409),(517,509)),
    "ne":((555,489),(391,191),(492,234),(631,356),(594,418)),
    "nse":((736,556),_,_,(862,345),(671,358)),
    "nne":((844,566),_,_,(970,311),(695,309)),
    "nnw":((884,382),_,(911,186),(510,260),_,(134,256)),
    "nfront":((719,419),_,(726,211),(443,326),_),
    "tes":((556,338),(589,85),(548,127),(239,284),_),
    "ten":((663,345),_,(657,127),(396,245),_,(617,201)),
    "twn":(_,_,(670,121),(359,241),_,(634,175)),
    "tws":((568,315),_,(571,115),(165,275),_),
    "tkn":((619,319),_,(626,115),(250,256),_),
    "fse":((411,417),(302,145),(355,188),(253,392),(342,551)),
    "fne":((510,427),(422,151),(460,193),(416,345),_),
    "fsw":((477,318),_,(479,132),_,_),
    "bridge":((722,465),_,(726,253),_,_),
    "west":(_,_,_,_,_,(739,146)),
    "nsw":(_,_,_,_,_,(411,262)),
    "returnFoot":(_,_,_,_,_,(411,488)),
    "westFoot":(_,_,_,_,_,(738,490)),
    "step":((474,474),_,(407,227.5),(498,383),(536,472)),
    "end":((469,482),(282,189),(395,232),(515,386),_),
    "rtn":((776,424),_,(782,210),(508,309),_),
}
HOLD=((0,"twn",684,329),(2,"west",705,140),(4,"tes",65,506),
      (4,"fne",386,468),(5,"lowFoot",134,486))

# Initial positions and weak scale priors in metres. Angle priors in
# degrees. yaw uses the vanishing direction of the west return (3-08).
DIMS=dict(x=(-574.1,3),sx=(-576.2,2),y=(67.7,2),n=(80.9,2),wx=(-622,3),wy=(85.6,2),h=(16.85,.85),
 nx=(-572,2),ny=(97.36,2),nn=(107,2),nw=(-621.9,3),nyw=(94.56,1.6),hn=(13,.85),notch=(-607.2,2),yn=(91.7,2),
 tx=(-604,2),ty=(75.9,2),tn=(86.4,2),tw=(-608.9,2),txw=(-611.39,2),tk=(80.7,2),ht=(21.2,.85),
 fx=(-585.73,2),fy=(64.72,2),fn=(74.5,2),fw=(-621,2),fh=(18.23,.85),
 bx=(-609.,2),by=(91.6,2),bh=(7.85,.85),
 ex=(-655,2.8),ey=(-92.,5.5),ez=(4.29,.13),yaw=(92.3,.51),tilt=(-.85,.7),bank=(.24,.65),edge=(72.96,.65))
N=len(DIMS)


def layout(q):
    x,sx,y,n,wx,wy,h,xe,ny,nn,nw,nyw,hn,notch,yn,tx,ty,tn,tw,txw,tk,ht,fx,fy,fn,fw,fh,bx,by,bh=q[:30]
    return dict(step=(sx,q[36],h),end=(x,q[36],h),rtn=(notch,ny,hn),
          se=(sx,y,h),ne=(x,n,h),west=(wx,wy,h),nse=(xe,ny,hn),nne=(xe,nn,hn),
          nnw=(nw,nn,hn),nsw=(nw,nyw,hn),nfront=(notch,yn,hn),
          tes=(tx,ty,ht),ten=(tx,tn,ht),twn=(tw,tn,ht),tws=(txw,ty,ht),tkn=(txw,tk,ht),
          fse=(fx,fy,fh),fne=(fx,fn,fh),fsw=(fw,fy,fh),bridge=(bx,by,bh),
          lowFoot=(nw,nn,2.68),returnFoot=(nw,nyw,2.68),westFoot=(wx,wy,2.68))


def rig(q,local=True):
    corrected=[]
    for i,(pose,face,sensor) in enumerate(SENSORS):
        p=np.array(pose)
        if local:p[3:]+=q[N+3*i:N+3*i+3]
        corrected.append((p,face,sensor))
    return [*corrected,(q[30:36],"front",GF)]


def initial():
    q=np.r_[[v[0] for v in DIMS.values()],np.zeros(15)]
    sigma=np.r_[[v[1] for v in DIMS.values()],np.tile([.12,.12,.11],5)]
    return q,sigma


def observations():
    groups=[]
    for i in range(6):
        keys=[k for k,r in MARKS.items() if len(r)>i and r[i]]
        obs=np.array([MARKS[k][i] for k in keys])
        def weight(k):
            if i<5:return 5. if k in ("nfront","fsw") else 3.5
            return 2.6 if k.endswith("Foot") else 1.55
        groups.append((keys,obs,np.array([weight(k) for k in keys])[:,None]))
    return groups


def residual(q,groups,local=True):
    points=layout(q)
    for (keys,obs,weight),sensor in zip(groups,rig(q,local)):
        xyz=np.array([points[k] for k in keys])
        yield project(camera_matrix(*sensor),xyz)-obs,weight


def solve():
    q0,sigma=initial()
    groups=observations()
    def err(q):
        return np.hstack([(d/w).ravel() for d,w in residual(q,groups)]+[(q-q0)/sigma])
    fit=least_squares(err,q0,loss="soft_l1",f_scale=3,ftol=1e-8)
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def frozen():
    """Use the same parameter order as the fit for a drift check."""
    import clinic as h
    return np.r_[[h.EAST,h.RETURN,h.SOUTH,h.BACK,h.WEST,h.FRONT_N,h.TOP,
                  h.NE,h.NS,h.NN,h.NW,h.END,h.LOW,h.NOTCH,h.TIP,
                  h.TE,h.TS,h.TN,h.TW,h.ELBOW,h.KNEE,h.HIGH,
                  h.FE,h.FS,h.FN,h.FW,h.FRAME,h.BX,h.BY,h.BRIDGE,
                  *h.EYE,h.STEP],np.array(h.OFFSETS).ravel()]


def report(q):
    sensors=rig(q)
    points=layout(q)
    groups=observations()
    def stats(values):
        return dict(points=len(values),component_rms_px=round(float(np.mean(values**2)**.5),3),
                    max_distance_px=round(float(np.max(np.linalg.norm(values,axis=1))),3))
    def summary(local):
        data=[d for d,_ in residual(q,groups,local)]
        return dict(all=stats(np.vstack(data)),views={k:stats(d) for k,d in zip(NAMES,data)})
    hold=[]
    for i,k,u,v in HOLD:
        pred=project(camera_matrix(*sensors[i]),points[k])
        hold.append(dict(view=NAMES[i],corner=k,pixels=[u,v],expected=pred.round(2).tolist(),
                         distance_px=round(float(np.linalg.norm(pred-(u,v))),3)))
    return dict(max_parameter_drift=float(np.max(np.abs(q-frozen()))),
                values={k:round(v,7) for k,v in zip(DIMS,q)},
                local_angle_offsets_deg=q[N:].reshape(-1,3).round(7).tolist(),
                fixed=summary(False),adjusted=summary(True),withheld=hold)


if __name__=="__main__":
    print(json.dumps(report(solve()),ensure_ascii=False,indent=2))
