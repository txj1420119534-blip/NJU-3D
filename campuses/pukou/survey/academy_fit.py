"""East elevation. Photo 198-2 is approximately planar and uncalibrated.

Keep the planar solve and a second fit with four setback corners. Compare
both with the more recent VR and constrain masonry with the overhead fit.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
from scipy.optimize import least_squares
import plaza
PTS=[
(19.415,56.82,8.136,261,814),(40.8,56.82,8.136,596,826),(47.88,56.82,8.136,716,829),
(69.08,56.82,8.136,1174,843),(75.74,56.82,8.136,1336,856),(90.176,56.194,8.136,1727,873),
(19.415,56.82,2.419,264,933),(26.5,56.82,2.419,370,940),(33.821,56.82,2.419,482,950),
(40.8,56.82,2.419,596,957),(47.88,56.82,2.419,715,965),(69.08,56.82,2.419,1174,996),
(75.74,56.82,2.419,1331,1005),(83.11,56.65,2.419,1526,1018),(90.176,56.194,2.419,1724,1035),
(19.415,56.82,-1.338,269,997),(40.8,56.82,-1.338,598,1037),
(69.08,56.82,-1.338,1175,1090),(75.74,56.82,-1.338,1332,1101),(90.176,56.194,-1.338,1726,1133)]


def fit(obs):
 a=np.array(obs)[:,0:3]*[1.,-1.,1.]
 b=np.array(obs)[:,3:5]
 def err(q):
    m=camera_matrix(q[:6],"front",(1038,741.5,q[6]))
    return (project(m,a)-b).ravel()
 sol=least_squares(err,[81,128,17.,-17.,-6.,-.67,1722.],bounds=([34,68,5.,-62.,-24.,-8.,640],[157,236,39.,34.,12.,8.,4000.]),loss="soft_l1",f_scale=7.)
 return sol.x,err(sol.x).reshape((-1,2))


def ground(v,ps,h=-2.109):
 return backproject(v[:6],"front",(1038,741.5,v[6]),ps,2,h)[:,:2]*[1.,-1.]

HIPS=[
 (40.90,48.49,8.136,692,809),(47.87,48.49,8.136,824,803),
 (69.08,48.48,8.136,1224,826),(75.76,48.48,8.136,1377,830)]
xy=[(3,1146),(193,1189),(376,1193),(542,1267),(825,1287),(965,1261),(1190,1283),(1357,1357),(1493,1361),(1632,1213),(1901,1232),(1219,1182),(1160,1116),(699,1123)]


def slope(t,v="back",h=plaza.GROUND):
 d=(1098.24 if v=="back" else -232.96,-232.96,1098.24)
 return backproject(plaza.AIR,v,d,t,2,h)[:,:2]*[1.,-1.]
lane=[(501,791),(626,604),(725,451),(755,390),(718,784),(811,604),(884,450),(969,789),(1040,484),(741,485),(764,472),(818,456),(843,463),(714,527),(771,621)]


VENTS=[(176,596),(534,627),(319,475),(672,436),(426,373),(281,289),(505,301)]
SHAFTS=[(115,413),(116,467),(178,262)]
# Corners of the two-storey raised hall. Near west corner partly
# hidden by the white tower at (120,463). Use the visible eaves.
# Pixels on the right face of 2-07 measured after crop and resize.
W_FRAME=(640*.63*.61,(-1408*.63-415)*.61,4224*.63*.61)
W_EAVE=[(438,345),(1211,399),(441,219),(1114,255)]
S_EAVE=[(318,373),(216,467),(391,376)]
UPPER=[(389,320),(245,319),(125,318),(409,316)]
SMALL=[(563,409),(607,412),(715,422),(764,424),(873,435),(923,438),(1035,445),(1085,447),
       (563,480),(1084,524),(447,535),(1212,602),(507,611)]


def high():
    import octagon_fit as of
    cam=of.report()["after"]
    def h(v,level):
        return of.local(cam,W_FRAME,v,level,"right")
    def a(v,level):
        return backproject(plaza.AIR,"right",(528,272,528),v,2,level)[:,:2]
    def residual(x):
        u,b,l,t,z=x
        fit=np.array([[b,t],[u,t],[b,l],[u,l]])
        return np.r_[((h(W_EAVE,z)-fit)/.545).ravel(),
                      ((a(S_EAVE,z)-fit[[0,3,2]])/.779).ravel(),
                      (u-34.31)/.313]
    sol=least_squares(residual,[34.31,69.08,-7.775,2.203,10.67])
    u,b,l,t,z=sol.x
    sensor=np.array([*plaza.local(cam[0],-cam[1]),cam[2]-plaza.Z])
    d=np.c_[h(SMALL,z),np.full(len(SMALL),z)]-sensor
    p=sensor+d*((t-sensor[1])/d[:,1])[:,None]
    return dict(u0=u,u1=b,v0=l,v1=t,h=z,west_corner_uv=h(W_EAVE,z).tolist(),
                south_corner_uv=a(S_EAVE,z).tolist(),west_window_floor_uvh=p.tolist(),
                high_corner_uv_at_17_92=a(UPPER,17.92).tolist(),
                round_caps_1_11=slope(VENTS,"right",8.063).tolist(),
                ducts_1_11=slope(SHAFTS,"right",7.88).tolist())


def report():
    out=[]
    for points in [PTS,PTS+HIPS]:
        v,r=fit(points)
        out.append(dict(uv_height_orientation_f=v.tolist(),photo_plane=len(PTS),
                    roof_controls=len(points)-len(PTS),
                    rms_px=np.sqrt(np.sum(r*r)/len(points)),peak_px=np.linalg.norm(r,axis=1).max(),
                    projected_hedges_u_e=ground(v,xy).tolist(),campus_pose=list(plaza.campus(v[:6]))))
    return dict(photo=out,upper_gallery=high(),modern_lane_u_e=slope(lane).tolist(),
                southeast_corner_u_e=slope([(358,475)],h=8.136)[0].tolist(),
                return_corners_u_e=slope([(461,168),(557,241),(346,239),(275,166)],"right",8.136).tolist())


if __name__=="__main__":
    q=argparse.ArgumentParser()
    q.add_argument("out",type=Path)
    a=q.parse_args()
    with a.out.open("x") as file:json.dump(report(),file,indent=2)
