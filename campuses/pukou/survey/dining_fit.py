"""Three Pukou dining hall surveys, with a shared metric model.

The local origin is on the axis of the west facade, at the grade of
Jinling Avenue. X points east. The second parameter of a *camera* is
distance south as in fields_fit. A camera has the same pose on all faces.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,backproject
from yuhui_fit import Observation,station,fit

EYE=(704.,448.,704.)
SKY=(528.,144.,528.)
DOWN=(288.,544.,1056.)
BAMBOO=(-288.,864.,1632.)
# 2-03_f, 5632 face with origin at (2380,2662). Central flight,
# uphill. Radius of the paint edge and wear add about a pixel.
STAIRS=np.array([254.,236.5,219.5,202.8,186.5,171.,156.,141.,127.,112.])
# Deliberately separate the fins over the side wings from the flat
# roof below, and the front projecting hood from the steel sub-frame.
NAMES=station("eye")+station("sky")+station("bamboo")+(
    "half wall depth pitch end column grille lattice crown "
    "flight toe going rise jaw gate face visor span hood "
    "floor2 floor3 cabin cabin_half cabin_low cabin_top "
    "side_x side_y side_end side_z back_x back_y back_z cap").split()
START=[
    -33.,0.,1.63,90.,-1.47,.69, -34.,-2.4,38.,-2.72,-.3,.36,
    91.,21.,131.,204.,-.3,.1,
    27.,15.75,54.,9.,21.3,-.65,23.7,-2.6,19.42,
    5.52,-8.6,.37,.147,14.,14.37,-.95,-5.6,9.6,6.2,
    5.71,10.63,.49,12.86,16.82,18.5,
    5.3,27.14,48.,19.1,53.11,9.51,20.04,13.81]
LOW=[
    -42.,-4.,1.31,81.,-7.,-5., -42.,-6.,29.,-8.,-7.,-5.,
    65.,-53.,89.,193.,-10.,-10.,
    22.,11.7,41.,6.5,17.,-6.,18.,-7.,15.5,
    3.1,-16.,.27,.117,10.,10.,-7.,-11.,6.,4.4,
    3.9,7.62,-3.,9.,12.13,14.45,
    -2.,22.,35.,14.,39.,6.,15.,10.]
HIGH=[
    -25.,4.,1.97,98.,4.,5., -23.,6.,47.,5.,5.,6.,
    144.,60.,173.,214.,9.,9.,
    33.,20.,67.,12.,26.5,2.,29.,2.,24.2,
    7.,-3.,.465,.182,18.3,18.4,3.,-1.,12.97,9.6,
    8.75,14.3,7.,17.81,21.,23.5,
    14.,33.,61.,24.,66.,13.,25.,18.]


def ends(x,span,z):
    return [(x,span,z),(x,-span,z)]


def readings(t):
    g,a,b=t[:6],t[6:12],t[12:18]
    (half,wall,depth,pitch,end,column,grille,lattice,crown,
     flight,toe,going,rise,jaw,gate,face,visor,span,hood,
     second,third,cabin,cabin_half,cabin_low,cabin_top,
     side_x,side_y,side_end,side_z,back_x,back_y,back_z,cap)=t[18:]
    ground=camera_matrix(g,"front",EYE)
    sky=camera_matrix(a,"right",SKY)
    down=camera_matrix(a,"floor",DOWN)
    high=camera_matrix(b,"floor",BAMBOO)
    q=Observation()
    add=q.add
    pt=q.points
    n=np.nan
    landing=10*rise
    # Upper corners of closed end blocks, leading outside edge of the
    # roof lattice, steel supports. Left of the image is north here.
    for k,c,p,w in (("eye",ground,[(133,129.5),(1280,145.)],1.41),
                    ("float",sky,[(175,474),(1055,489)],2.15),
                    ("high",high,[(1237,1025),(870,259)],3.37)):
        pt(k+".ends",c,ends(0,half,wall),p,w)
    for k,c,p,w in (("eye",ground,[(178,16),(1249,32.5)],1.44),
                    ("float",sky,[(211,512),(1035,528)],2.24),
                    ("high",high,[(1308,900),(1017,297)],3.06)):
        pt(k+".crown",c,ends(lattice,grille,crown),p,w)
    pt("eye.portal",ground,ends(face,gate,cap),[(401,146),(1032,155)],2.48)
    pt("sky.portal",sky,ends(face,gate,cap),[(372,596),(858,605)],3.56)
    pt("roof.portal",down,ends(face,gate-.397,landing+.81),[(1138,307),(1125,1042)],4.3,True)
    posts=(end,1.5*pitch,.5*pitch,-.5*pitch,-1.5*pitch,-end)
    for k,c,obs in (("eye",ground,[253,422,620,818,1012,1171]),
                    ("float",sky,[262,385,532,684,835,963])):
        pt(k+".posts",c,[(column,y,crown-.73) for y in posts],[(x,n) for x in obs],1.78)
    # Canopy post-to-roof junctions are also visible through the glass.
    pt("down.posts",down,ends(column,.5*pitch,hood-.16),[(1262,556),(1257,838)],3.82)
    for k,z,y0,y1 in (("second",second,328.,333.),("third",third,224.,230.)):
        pt("eye."+k,ground,ends(column+.27,end-.35,z),[(n,y0),(n,y1)],1.54)
    pt("eye.visor",ground,ends(visor,span,hood),[(495,321),(945,323)],1.27)
    pt("down.visor",down,ends(visor,span,hood),[(1155,410),(1138,970)],2.23)
    # Noses of the three flights. Use planter inner faces as limits
    # and the outer edges of the projecting bottom slab independently.
    head=toe+going*9.
    nos=np.array([ends(toe+going*j,flight,(j+1)*rise) for j in range(10)])
    xy=project(ground,nos)
    y=xy[:,0,1]+(xy[:,1,1]-xy[:,0,1])*(715.-xy[:,0,0])/(xy[:,1,0]-xy[:,0,0])
    add("stairs.fullres",4*y-1638-STAIRS,.97)
    pt("eye.steps",ground,ends(toe,jaw,0.)+ends(head,jaw,landing),
       [(397,473),(1041,477),(433,435),(1004,438)],2.32)
    pt("down.steps",down,ends(toe,jaw,0.)+ends(head,jaw,landing),
       [(1008,338),(985,1004),(1124,330),(1101,1017)],2.26)
    pt("down.lower",down,ends(toe,flight,rise)+ends(head,flight,landing),
       [(1001,564),(995,771),(1112,570),(1106,790)],2.43)
    pt("eye.lower",ground,ends(toe,flight,rise)+ends(head,flight,landing),
       [(621,473),(819,475),(626,436),(811,437)],1.9)
    # The head house, higher grille and side rows are separable on 2-17_d.
    pt("high.back",high,ends(depth,half,wall),[(559,1352),(192,585)],5.)
    pt("float.loft",sky,ends(cabin,cabin_half,cabin_top),[(394,457),(806,463)],2.2)
    pt("high.loft",high,ends(cabin,cabin_half,cabin_top),[(1205,800),(1036,439)],3.1)
    pt("eye.loft",ground,ends(cabin,cabin_half,cabin_low),[(438,112),(991,121)],2.08)
    for k,c,ob,w in (("float",sky,[(211,395),(994,403),(366,281),(781,281)],2.01),
                     ("high",high,[(1174,1112),(771,266),(678,1350),(274,506)],3.45)):
        pt(k+".side",c,ends(side_x,side_y,side_z)+ends(side_end,side_y,side_z),ob,w)
    pt("high.shed",high,ends(back_x,back_y,back_z),[(411,1114),(295,871)],3.19)
    pt("float.shed",sky,ends(back_x,back_y,back_z),[(511,276),(630,277)],2.3)
    # Neither a new pose nor a new horizontal scale is estimated for
    # pavement covers. These points could be hidden in other years.
    grates=backproject(a,"floor",DOWN,[(619,644),(601,717),(497,687),(565,718)],2,0.)
    pt("hold.covers",ground,grates,[(728.5,522.3),(886.5,527.5),(898.,570.75),(919.,537.625)],3.,True)
    # The first circular cover is occluded by the roof on 2-17_d.
    # The visible white ring is the one immediately adjacent to a grille.
    southern=backproject(a,"floor",DOWN,[(517,888),(564,961),(492,1011)],2,0.)
    pt("hold.far_covers",high,np.vstack((grates[1:],southern)),
       [(1131,517),(1180.5,506.5),(1144,507.5),(1128,425),(1092,404),(1111,367)],7.,True)
    # Pitch priors and an approximate metric scale. These are contextual
    # assumptions, not construction drawings or exif data.
    for key,value,w in (("eye",g[2]-1.61,.095),("width",2*half-56.14,3.84),
                        ("depth",depth-54.7,4.5),("lift",rise-.147,.012),
                        ("going",going-.361,.035),("ratio",2*rise+going-.635,.042),
                        ("span",grille-end-2.56,.61),("pitch",pitch-9.,.69),
                        ("flat",side_z-crown+.37,.62),("axis",a[4],.71),
                        ("bank",a[5],1.65),("crop",b[4],2.21),("roll",b[5],1.12)):
        add("prior."+key,value,w)
    return q


def solve():
    t,r=fit(readings,NAMES,START,LOW,HIGH)
    g,a=t[:6],t[6:12]
    # Compare several flat pavement levels while keeping cameras fixed.
    # Keep the covers out of the solve, including when evaluating a grade.
    pts=[(619,644),(601,717),(497,687),(565,718)]
    obs=np.array([(728.5,522.3),(886.5,527.5),(898.,570.75),(919.,537.625)])
    r["pavement_trial"]=[]
    for z in (0.,.03,-.038,-.083):
        xyz=backproject(a,"floor",DOWN,pts,2,z)
        err=project(camera_matrix(g,"front",EYE),xyz)-obs
        r["pavement_trial"].append(dict(z_m=z,rms_xy=np.round(np.mean(err**2,axis=0)**.5,3).tolist()))
    # Under a common scale change the image is identical. Report the
    # range for two alternative assumptions on the roadside tripod.
    r["scale"]=[]
    for height in (1.5,g[2],1.7):
        k=height/g[2]
        r["scale"].append(dict(eye_m=round(float(height),5),
            main_width_m=round(float(k*t[18]*2),5),rise_m=round(float(k*t[30]),5),
            going_m=round(float(k*t[29]),5)))
    return r


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=solve()
    with args.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(result["values"])
    print(result["scale"])
