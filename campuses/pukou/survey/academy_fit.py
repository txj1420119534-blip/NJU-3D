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


def report():
    out=[]
    for points in [PTS,PTS+HIPS]:
        v,r=fit(points)
        out.append(dict(uv_height_orientation_f=v.tolist(),photo_plane=len(PTS),
                    roof_controls=len(points)-len(PTS),
                    rms_px=np.sqrt(np.sum(r*r)/len(points)),peak_px=np.linalg.norm(r,axis=1).max(),
                    projected_hedges_u_e=ground(v,xy).tolist(),campus_pose=list(plaza.campus(v[:6]))))
    return dict(photo=out,modern_lane_u_e=slope(lane).tolist(),
                southeast_corner_u_e=slope([(358,475)],h=8.136)[0].tolist(),
                return_corners_u_e=slope([(461,168),(557,241),(346,239),(275,166)],"right",8.136).tolist())


if __name__=="__main__":
    q=argparse.ArgumentParser()
    q.add_argument("out",type=Path)
    a=q.parse_args()
    with a.out.open("x") as file:json.dump(report(),file,indent=2)
