"""Position of the north gate, guide map vs VR, in avenue coordinates.

All references are numeric readings. The source photograph and the PDF
are not packaged with this script. No land title information is inferred.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from backcourt_fit import crop
from banks_fit import stats
from platform_fit import project,camera_matrix,backproject
from frame import dump,shapes
from district import context,LOCAL
import upper
import gables as g
import banks
import fields as f
import vault as v
import lanshan as north

# September 2024 PDF rendered 5040 pixels high. x0=1130, y0=1110.
# Field, gymnasium, fitness mat, dormitories 11, 10, 9, 8. The four
# grass edges are normalized against the assumed pitch as a diagnostic.
PDF=np.array([(724,572),(370,435),(343,782),(166,917),(164,1022),
              (165,1140),(527,1120),(724,392),(724,752),(610,572),(839,572)])
XYZ=np.array([(f.X,f.Y),v.place(*v.PIVOT[:2]),banks.PAD[:2],
              *[g.world(i,19.89,5.6) for i in (11,10,9)],g.world(8,31.1,5.3),
              f.oval(0,50.),f.oval(0,-50.),f.oval(-34.,0),f.oval(34.,0)])
NORTH=(989,96)
PREVIOUS=(-246.,311.)
# One blue directional sign at the far curb of the divided road.
# Normalize residuals to 1024 px cube faces with five fixed poses.
SIGN=[
    (crop(upper.WEST,"front",8448,6144,6144,1.),(895.5,165.6)),
    (crop(g.WINTER,"front",8704,4608+984/.61,4608+121/.61,.61*1.56),(569,261)),
    (crop(g.COURTS,"right",8704,1024,4608,.63),(468.1,80.3)),
    (crop(g.GYM,"front",8448,7168,4608+275/.88,.88*.87),(751.5,80.)),
    (crop(upper.AIR,"front",8704,6656+172/.58,4608+207/.58,.58*.97),(560,94))]
# Cross-check the street and wall using 3-05 front. These controls informed
# the shape of the road. Crown levels are estimates, not stereo solutions.
ROAD=crop(upper.WEST,"front",8448,3072,5632,.48)
POINTS=[(1828,500),(1736,503),(1455,471),(1242,477),(804,462),(672,471),(491,477)]
WALL=[(356,65),(450,177),(575,324),(705,491)]
LINE=[(476,26),(696,227),(949,466),(1325,922)]


def match(n):
    source=PDF[:,0]-1j*PDF[:,1]
    target=XYZ[:,0]+1j*XYZ[:,1]
    m=np.column_stack([source,np.ones(len(source))])
    a,b=np.linalg.lstsq(m[:n],target[:n],rcond=None)[0]
    gate=complex(NORTH[0],-NORTH[1])*a+b
    prediction=[gate.real,gate.imag]
    err=abs(target-a*source-b)
    return dict(n=n,m_per_px=abs(a),rotation_deg=np.degrees(np.angle(a)),
                old_error_m=float(np.linalg.norm(np.subtract(prediction,PREVIOUS))),
                new_error_m=float(np.linalg.norm(np.subtract(prediction,north.LIP))),
                estimate=prediction,fit=stats(err[:n]),
                other=stats(err[n:]) if n<len(err) else None)


def sight(ways):
    def pixels(pt):
        return np.array([(project(camera_matrix(*cam),pt)-uv)*512./cam[2][2]
                         for cam,uv in SIGN]).ravel()
    sign=least_squares(pixels,[-203.,365.,9.])
    if not sign.success:raise ValueError(sign.message)
    marker=sh.Point(*sign.x[:2])
    divided=sh.line_merge(sh.union_all([ways[k] for k in (884840076,884840080)]))
    def line(cam,pts,z,geom):
        a=backproject(*cam,pts,2,np.asarray(z)[...,None])[:,:2]
        return stats(sh.distance(sh.points(a),geom))
    road=sh.LineString(north.LANE)
    return dict(sign_xyz=sign.x.tolist(),residuals_px=sign.fun.reshape(-1,2).tolist(),
                sign_px=stats(sign.fun),distance_to_east_centre_m=marker.distance(ways[884840080]),
                approach_m=line(ROAD,POINTS,[3.38,3.36,3.24,3.,2.71,2.61,2.51],road),
                wall_m=line(SIGN[0][0],WALL,4.36,sh.LineString(north.SIDE)),
                divider_to_closest_lane_axis_m=line(SIGN[0][0],LINE,3.55,divided))


def report():
    orig=shapes()[89782182][1]
    shape=north.perimeter(orig)
    ways={k:q for k,t,q in context() if k in (884840076,884840080,582799600)}
    coords=list(shape.exterior.coords)
    wall=sh.union_all([sh.LineString([a,b]) for a,b in zip(coords,coords[1:])
                       if north.north_segment(a,b)])
    offset={str(k):q.distance(wall)-.5*LOCAL["侨康路" if k==582799600 else "兰山路"]
            for k,q in ways.items()}
    if min(offset.values())<.49:raise ValueError(("Wall on street",offset))
    fits=[match(n) for n in (3,7,11)]
    vr=sight(ways)
    if max(row["new_error_m"] for row in fits)>5. or vr["approach_m"]["rms"]>2.2:
        raise ValueError(("Check the gate",fits,vr))
    return dict(old_m2=orig.area,visual_extent_m2=shape.area,clearance_m=offset,
                map=fits,photos=vr,old=PREVIOUS,model=north.LIP)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    result=report()
    print(result)
    dump(args.report,result)
