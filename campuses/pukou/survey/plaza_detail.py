"""Additional ray readings at the northern stairwell and the event photo.

Outputs independent of the physical mesh. Use reduced, uncanted square
faces as in platform_fit. All calibration images stay out of the repository.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plaza as s
from platform_fit import camera_matrix,project,backproject,VIEWS


def rms(values):
    return float(np.sqrt(np.mean(np.square(values))))


def northern():
    a=camera_matrix(s.EYE,"right",VIEWS[4])
    b=camera_matrix(s.AIR,"under",VIEWS[3])
    points=[]
    for u,v in [((516,351),(486,57)),((729,350),(632,69)),
                ((759,346),(657,73)),((950,343),(797,89))]:
        sol=least_squares(lambda xyz:np.r_[project(a,xyz)-u,project(b,xyz)-v],
                          [19.82,-32.,2.])
        points.append(dict(uvw_m=sol.x.tolist(),rms_px=rms(sol.fun),
                           residuals_px=sol.fun.tolist()))
    # Contrast troughs averaged across the centre of the rectified
    # short strip at x=533. The extra line at row 288 is ambiguous.
    edge=[368,360,354,349,344,338,333,328,323,318,313,308,303,299,294]
    side=s.SIDEWAY
    q=project(b,[(side.lo+i*side.tread,s.DOCK,side.z1+i*side.rise) for i in range(side.n)])
    pred=q[:,1]-(q[:,0]-533.)*.098
    sill=backproject(s.EYE,"right",VIEWS[4],[(618,427),(618,432),(618,452)],
                     0,s.NORTH_WALL+3.99)
    return dict(soffit=points,mean_u_m=np.mean([p["uvw_m"][0]for p in points]),
                stair_measured_rows=edge,stair_calculated_rows=pred.tolist(),
                stair_rms_px=rms(pred-edge),sill_sensitivity_m=sill.tolist())


def october():
    # Starts at the lowest nosing. Red backdrop text and people excluded.
    delta=[246.,250.,256.,262.,269.,276.,283.,290.,298.,306.,315.,324.,333.,344.,354.][::-1]
    def residual(x):
        v,z,pitch,f=x
        mat=camera_matrix((0.,-v,z,0.,pitch,0.),"front",(414.5,260.,f))
        q=project(mat,[(0.,s.TOE+i*s.GO,(i+1)*s.RISE)for i in range(15)])
        toe=project(mat,[0.,s.TOE,0.])
        cap=project(mat,[s.HALF+.165,s.MAIN.hi,s.DECK+.88])
        return np.r_[q[:,1]-delta,toe[1]-366.8,(cap-[721.,213.])/[4.5,2.51],(z-1.565)/.226]
    sol=least_squares(residual,[-19.53,1.57,0.,538.])
    v,z,pitch,f=sol.x
    grid=[]
    for y in (-1.23,-.11,-2.36,-3.47):
        t=backproject((0.,-v,z,0.,pitch,0.),"front",(414.5,260.,f),
                      [(397,227),(432,201),(432,25)],1,y)
        grid.append(dict(v_m=y,bottom_z_m=t[0,2],width_m=t[1,0]-t[0,0],
                         height_m=(t[2,2]-t[1,2])/7.))
    return dict(v_m=v,viewpoint_z_m=z,pitch_deg=pitch,focal_px=f,
                step_noses_rms_px=rms(sol.fun[:15]),grid=grid)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    result=dict(north=northern(),photo=october())
    with args.output.open("x") as f:json.dump(result,f,indent=2)
    print(result["north"]["mean_u_m"],result["north"]["stair_rms_px"],result["photo"])
