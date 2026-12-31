"""Short-baseline fit for the five bays each side of the east galleries.

2-06_r sees the WEST edge of the roof room. 2-17_d sees its footprint.
3-13_l sees the eastern header and the upper opening. Keep the historical
west entrance calibration and the neighbourhood coordinates unchanged.
All pixel readings are manual estimates. See notes/service.md.
"""
import json
from math import degrees
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dining as d
import clinic
import rear
from platform_fit import backproject,camera_matrix,project


def street(key):
    x,s,z,*rot=rear.EYE[key]
    return x-d.DX,s+d.DY,z,*rot


def lookout():
    x,s,z,h,p,r=list(clinic.sensor_cameras())[-2]
    u,v=d.meal_local(x,-s)
    return u,-v,z-d.Z,h+degrees(d.ANGLE),p,r


NORTH=street("2-12")
SOUTH=street("2-11")
RIDGE=lookout()
# (cx,cy,f) on the cropped and resized cube faces, measured in px.
L=(-1965+3264,3264-4045.5,3264.)
B=(.88*(4352-5633),.88*(4352-4142),.88*4352)
N=(.80*(2560-3080),.80*(2560-1704),2048.)
R=(.88*(2560-2100),.88*(2560-1599),5120*.44)
S=(.84*(2560-888),.84*(2560-1038),5120*.42)
U=(.94*(4352-5001),.94*(4352-3194),.94*4352)
D=(.89*(4352-5945),.89*(4352-5235),.89*4352)
T=(524.8,)*3
W=(528.,144.,528.)
VARS="west east half height lintel width low high post sill head step soffit".split()
START=[43.54,54.68,9.158,19.48,14.23,8.3,16.35,17.62,4.33,11.66,14.563,2.038,5.645,
       *RIDGE,*NORTH,*SOUTH]
DEPTH,WALL,HALF=d.DEPTH,d.WALL,d.HALF


def controls(q):
    west,e,h,z,b,w,l,r,k,s,t,landing,lintel=q[:13]
    ridge,north,south=q[13:19],q[19:25],q[25:31]
    high=camera_matrix(d.HILL,"floor",B)
    reverse=camera_matrix(d.AIR,"right",W)
    top=camera_matrix(ridge,"left",L)
    upper=camera_matrix(north,"right",T)
    ramp=camera_matrix(north,"right",R)
    lower=camera_matrix(south,"left",S)
    errs={}
    def compare(name,mat,space,pixels,weight):
        errs[name]=(project(mat,space)-np.asarray(pixels),weight)
    def frame(x,a,c):
        return [(x,-a,c),(x,a,c)]
    corners=frame(DEPTH,HALF,WALL)
    # Do not confuse the roof of the header box with the main parapet.
    compare("plan",high,frame(e,h,z),[(236,201),(512,773)],4.)
    compare("plan west",high,frame(west,h,z),[(588,29),(862,597)],12.)
    compare("plan posts",high,frame(e,h,.22),[(30,197),(264,676)],5.)
    compare("west loft",reverse,frame(west,h,z),[(630,277),(511,276)],3.2)
    compare("parapet",top,corners,[(164,108),(1105,190)],2.5)
    compare("header",top,frame(e,h,z),[(442,98),(741,122)],2.25)
    compare("soffit",top,frame(e,h-.65,b),[(454,189),(730,214)],2.8)
    compare("strip",top,frame(e,w/2,l)+frame(e,w/2,r),
            [(524,162),(657,173),(524,138),(657,149)],2.3)
    compare("columns",top,frame(e,k,b),[(519,194),(662,207)],3.)
    compare("sills",top,frame(DEPTH,HALF-.8,s)+frame(DEPTH,HALF-.8,t),
            [(176,195),(1092,283),(176,147),(1092,228)],3.2)
    compare("north",upper,[(DEPTH,HALF,WALL),(DEPTH,HALF,.239),(e,h,z),(DEPTH,h,z)],
            [(625,26),(626,576),(493,254),(540,255)],3.5)
    compare("ramp",ramp,[(e,h,.235),(e,h,lintel),(DEPTH,h,lintel),(DEPTH,h,landing)],
            [(265,940),(267,596),(453,596),(449,841)],[[14,11],[14,8],[10,8],[10,8]])
    # The vertical red strip is set back from the high roof pergola.
    # Do not impose the same x coordinate on both. In the southern view
    # the wall crops the left end of the ridge part way along its span.
    compare("south",lower,[(DEPTH,-HALF,WALL),(DEPTH,-HALF,.224),(e,-h,z)],
            [(275,26),(267,1273),(849,392)],[[8,8],[6,8],[23,11]])
    x=backproject(south,"left",S,[[615,388]],1,-h)[0,0]
    errs["south ridge y"]=(project(lower,[x,-h,z])[1:]-[388],12.)
    for name,row,base,scale in (("ridge",ridge,RIDGE,(2.56,2.56,1.51,.48,.45,.45)),
                                ("2-12",north,NORTH,(1.12,1.12,.151,.72,.82,1.17)),
                                ("2-11",south,SOUTH,(1.53,1.53,.157,1.42,2.,1.1))):
        errs["prior "+name]=(row-np.array(base),scale)
    errs["vertical"]=(np.array([landing-1.928,lintel-5.796]),(.242,.356))
    return errs

def fit():
    def residual(x):
        return np.concatenate([(r/w).ravel() for r,w in controls(x).values()])
    out=least_squares(residual,START,loss="soft_l1",x_scale="jac",ftol=2e-11)
    if not out.success:raise ValueError(out.message)
    return out.x


def original_views():
    """Check the built corners on the *unchanged* P58 camera poses.

    'roof' is a second crop of 3-13, used here and in the local solve.
    'over' is from 3-05 and has not entered the solve. Preserve the old
    P25 baseline in bamboo_register instead of editing its markers.
    """
    import bamboo_register as b
    import refectory_east as g
    check={}
    for key,i,ref,uv,m,factor,flags in b.Transfer().pieces:
        if key not in ("roof","over"):continue
        errors={}
        for j,(n,tag,*_) in enumerate(b.READINGS[key][1]):
            if n!=15 or tag not in ("BN","BS"):continue
            y=g.SPAN if tag=="BN" else -g.SPAN
            old=d.meal_world(*b.marker(n,tag))
            new=d.meal_world(g.EAST,y,g.CROWN)
            errors[tag]=project(m,[old,new])-uv[j]
        if set(errors)!={"BN","BS"}:raise ValueError((key,errors.keys()))
        points=np.array(list(errors.values()))
        rms=np.sqrt((points**2).mean((0,2)))
        check[key]=dict(order=["P25 geometry at P58 position","current"],
                        residual_xy_px={k:v.round(4).tolist() for k,v in errors.items()},
                        euclidean_px={k:np.linalg.norm(v,axis=1).round(4).tolist()
                                      for k,v in errors.items()},
                        rms_component_px=rms.round(4).tolist())
    return check


def diagnostic():
    q=fit()
    e,h,z=q[1:4]
    b,n,s=q[13:19],q[19:25],q[25:]
    report={"parameters":dict(zip(VARS,q[:13].round(7).tolist())),
            "local_cameras":{i:x.round(7).tolist()
                             for i,x in zip(("3-13","2-12","2-11"),(b,n,s))},
            "residuals":{"model minus observation":{}}}
    for name,(a,unit) in controls(q).items():
        report["residuals"]["model minus observation"][name]={
             "error":a.round(3).tolist(),"scale":unit}
    def points(key,camera,face,lens,uv,axis,offset):
        report[key]=backproject(camera,face,lens,uv,axis,offset).round(4).tolist()
    points("east sashes",b,"left",L,
           [[x,151+.092*(x-165)] for x in (176,208,218,282,293,341,351,401,412,
                             440,786,825,836,899,908,956,970,1030,1040,1091)],0,DEPTH)
    points("toe",n,"right",R,[(359,989),(594,983)],2,.235)
    points("lintel",n,"right",R,[(454,596),(449,841),(309,593),(306,841),(266,492)],1,h)
    points("north flight",n,"right",N,[(435,902),(822,636),(1057,636),(1080,891),
                            (1165,886),(427,777),(817,566),(1050,565)],1,31.57)
    points("north recess",n,"right",N,[(664,164),(734,441),(890,441),(892,163),
                              (732,640)],1,HALF)
    points("south flight",s,"left",S,[(266,1268),(552,1274),(272,1132),(333,1133),
                                     (550,1236),(336,1094),(552,1202)],1,-28.95)
    points("paired steps",d.HILL,"floor",U,[(595,203),(798,104),(827,172),(645,310),
                            (327,551),(368,631),(490,574),(462,503)],2,.2)
    points("grates",d.HILL,"floor",B,[(193,595),(246,715),(287,795),(311,847),(335,886),
                           (362,938),(387,987),(440,992),(450,1122)],2,.245)
    points("upper ramp",d.HILL,"floor",D,[(354,349),(486,513),(565,471),(593,625),
                           (713,565),(477,508),(377,402),(175,158)],2,.314)
    points("east verge",n,"right",T,[(619,600),(559,581),(718,615),(611,583),
                 (677,579),(390,646),(534,633),(96,640),(435,804)],2,.24)
    points("north verge",n,"back",(461.,)*3,[(426,558),(199,567),(352,548),
                 (219,487),(235,486),(542,575),(340,513),(3,645),(128,552)],2,.24)
    # The side of the western grille on 2-06_d follows an almost level
    # line. A flight of stairs would project to a much steeper diagonal.
    P=(.73*(4224-7318),.73*(4224-829),.73*4224)
    points("north west slats",d.AIR,"floor",P,[(641,206),(640,241),(638,277),
              (637,311),(636,347),(635,383),(634,417),(633,451),(631,484),
              (630,517),(629,549)],0,.50)
    points("north west hedge",d.AIR,"floor",P,[(32,554),(558,576),(630,138),
                                                (29,703),(640,174)],2,0.)
    points("bollards",d.AIR,"floor",(.86*(1056-1192),.86*1056,.86*1056),
           [(582,102),(564,211),(536,217),(504,390),(549,543),(273,425),
            (293,57),(304,364)],2,0.)
    G=(.78*(4352-6453),.78*(4352-4742),4352*.78)
    points("curved wall",d.HILL,"floor",G,[(140,808),(222,739),(281,670),
                                             (300,630)],2,.322)
    report["original_views"]=original_views()
    return report


if __name__=="__main__":
    print(json.dumps(diagnostic(),indent=2,allow_nan=False))
