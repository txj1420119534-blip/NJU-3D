"""One common 1-24 eye from the four gallery ends and the roof light.

Each room door is on the left while facing away from the centre. Setting
front to the southern link remains an interpretation of 1-24 and 209-1.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import basis,project,camera_matrix

NAMES=("u","v","height","yaw_offset","pitch","roll","ceiling","opening",
       "clip","rail_radius","rail_top","soffit","apex","door_top","door",
       "door_start","south","west","north","east")
INITIAL=[0.,0.,1.55,-5.,-.6,-2.9,3.05,3.43,.15,3.45,5.08,7.92,9.38,2.75,1.7,4.,
         10.6,10.65,11.37,10.69]
# Far door post foot and head, left corner of gallery end, opposite
# internal corner foot and head. Last two points are the bevel underside.
ENDS=[
    ("front",476.16,793.6,[(88,716),(71,334),(310,602),(534,650),(520,348)],
     [(502,170),(583,158)]),
    ("right",448.,448.,[(231,533),(220,325),(355,476),(481,506),(478,337)],
     [(477,235),(520,233)]),
    ("back",476.16,793.6,[(62,620),(79,246),(318,530),(518,599),(532,308)],
     [(537,136),(596,136)]),
    ("left",448.,448.,[(214,574),(222,360),(348,520),(472,561),(475,387)],
     [(466,292),(513,290)])]


def rows(x,readings=None):
    a,b,h,yaw,p,r,low,radius,corner,k,top,lam,apex,span,wide,leaf,*ends=x
    cam=(a,-b,h,-90+yaw,p,r)
    res=[]
    m=3.60755
    def pt(tag,matrix,xyz,obs,sigma):
        px=project(matrix,xyz)
        if readings is not None:
            readings[tag]=(np.asarray(obs)-px).tolist()
        res.extend((np.asarray(obs)-px).ravel()/sigma)
    vec=np.asarray([(-1,0),(0,1),(1,0),(0,-1)])
    for i,(face,cx,f,uv,ceil) in enumerate(ENDS):
        mat=camera_matrix(cam,face,(cx,cx,f))
        def uvh(x,y,z):
            return (*tuple(vec[i]*y+vec[(i+1)%4]*x),z)
        u=-(m-.163)
        pt(face,mat,[uvh(u,leaf+wide,0),uvh(u,leaf+wide,span),uvh(u,ends[i],0),
                     uvh(-.151,2*m+.03,0),uvh(-.151,2*m+.03,low)],uv,5.5 if i==2 else 3.5)
        pt(face+"_under",mat,[uvh(-corner,radius,low),uvh(corner,radius,low)],ceil,4.2)
        if i%2==1:
            pt(face+"_post",mat,[uvh(u,leaf,0),uvh(u,leaf,span)],
               [(155,569),(138,294)] if i==1 else [(125,605),(141,329)],4)
    eye,right,fwd,up=basis(cam)
    mat=np.stack([460.8*(right+up),460.8*(up+fwd),up])
    zenith=np.column_stack((mat,-mat@eye))
    pt("rail",zenith,[(k,0.,top),(0.,k,top)],[(395,27),(866,425)],4.5)
    pt("ceiling",zenith,[(m-.19,0.,lam),(0,m-.19,lam),(-m+.19,0.,lam),(0.,-m+.19,lam)],
       [(415,205),(698,443),(465,741),(162,509)],5)
    pt("cross",zenith,[(0.,0.,apex)],[(438,472)],3.4)
    # Height of the glass apex is weakly conditioned near zenith.
    res.extend([(ends[i]-(3*m-.15))/.33 for i in (0,1,3)])
    res.extend([(top-5.11)/.18,(radius-3.456)/.1,(k-3.54)/.13,(lam-7.97)/.28,
                (apex-9.38)/.33,(h-1.55)/.10,(low-3.05)/.13])
    return np.array(res)


def fit():
    sol=least_squares(rows,INITIAL,loss="soft_l1",f_scale=1.6)
    if not sol.success:
        raise RuntimeError(sol.message)
    delta={}
    rows(sol.x,delta)
    error=np.linalg.norm(np.vstack(list(delta.values())),axis=1)
    return dict(values=dict(zip(NAMES,sol.x,strict=True)),errors=delta,n=len(error),
                rms_px=float(np.sqrt(np.mean(error**2))),max_px=float(error.max()))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    data=fit()
    with args.output.open("x") as f:
        json.dump(data,f,indent=2)
    print(data["values"],data["n"],data["rms_px"],data["max_px"])
