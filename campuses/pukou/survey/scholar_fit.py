"""Courtyard controls at 1-02. Distinct held-out overhead observations at 2-07."""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plaza as p
from platform_fit import camera_matrix,project,backproject
import octagon as o

# Left of inner window at (2147,1759) in the full 4864 px front face.
I=camera_matrix(p.campus(p.YARD),'front',(285.,673.,2432.))
# 8448 px rear face from (512,6144), scaled to 35% before reading.
J=camera_matrix(o.AIR,'back',((4224-512)*.35,(4224-6144)*.35,4224*.35))
FRONT=np.array([(378.,93.),(291.,470.),(471.,470.),(280.,483.),(481.,484.),
                (279.,801.),(479.,802.),(137.,817.),(619.,822.),(170.,846.),(587.,850.)])


def pieces(q):
    u,y,span,depth,plinth,sill,w,d,level,tip=q
    def block(a,b,z):return [(u+side*a,y-b,z) for side in (-1,1)]
    return np.array([(u-.023,y-.124,tip)]+block(w-.071,d-.057,level)+block(w,d,level-.087)
                     +block(w,d,p.LAWN+plinth)+block(span,depth,p.LAWN+plinth)
                     +block(span-sill,depth-sill,p.LAWN+.021))


def ground(xyz):
    return np.asarray([p.world(*pt) for pt in xyz])

unit=[.024,.083,.43,.268,.076,.116,.09,.12,.113,.108]
initial=[.01,p.BASE,1.95,1.68,.272,.213,.762,.761,p.DAIS,p.BRONZE]


def objective(q):
    x=project(I,ground(pieces(q)))-FRONT
    return np.r_[(x/[3.1,3.3]).ravel()[:14],(x[7:]/[4.2,6.3]).ravel(),(q-initial)/unit]

# Edges at two cross sections of each path. Only the distance between
# them is used, independently of the camera's absolute position.
EDGES=[(538,368),(575,369),(396,525),(439,527),
       (948,399),(989,401),(874,560),(923,565)]
NEAR=[(238,479),(522,478),(598,480),(878,483),(321,424),(489,423),(625,426),(838,433)]
WINDOW=((4224-512)*.35,(4224-6144)*.35,4224*.35)


def plan(cam,face,window,picks):
    pt=backproject(cam,face,window,picks,2,p.Z+p.LAWN+.016)
    return np.column_stack(p.local(*pt[:,:2].T))


def fit():
    q=least_squares(objective,initial).x
    off=project(I,ground(pieces(q)))-FRONT
    # Brass base centre at y, crown set slightly forward in profile.
    u,y,span,depth,plinth,sill,w,d,level,tip=q
    check=ground([(u-.023,y-.124,tip),(u,y,level)])
    held=project(J,check)-[(644.,445.),(640.,507.)]
    pos=plan(o.AIR,"back",WINDOW,EDGES)
    lines=pos[:,1].reshape((2,2,2))
    lane=plan(p.campus(p.YARD),"front",(537.6,322.56,537.6),NEAR)
    mean=lines.mean(axis=(1,2))
    return dict(plinth=q.tolist(),mean_error_px=np.sqrt((off**2).sum()/len(off)),
                base_residuals_px=off.tolist(),overhead_error_px=held.tolist(),
                near_lane_limits_m=np.mean(lane[:,1].reshape((2,4)),axis=1).tolist(),
                widths_m=np.diff(lines,axis=2).mean(axis=(1,2)).tolist(),
                separation_m=mean[1]-mean[0])


if __name__=="__main__":print(json.dumps(fit(),indent=2))
