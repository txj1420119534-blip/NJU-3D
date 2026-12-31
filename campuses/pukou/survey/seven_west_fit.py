"""Local west stair and south lobby fitted after the block registration.

Leave the 2-10 camera alone. All measurements refer to the cropped
images below. Manually read coordinates on the university VR panoramas.
"""
from pathlib import Path
import argparse
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
from frame import dump
import orchard
import seven as s
import seven_west as w


def stations():
    # 2-18 left. 5632 px side, (4096,1914) at .79.
    # 2-18 front. Same side, (0,2048) at .62.
    # 2-04 front. 8448 px side, (0,4080) at .58.
    # 2-17 floor. 8704 px side, (1644,5211) at .71.
    air=orchard.ORCHARD
    study=(*air[:3],*tuple(np.array(air[3:])+s.ANCHORS[5:8]))
    return {
        10:camera_matrix(s.EYE,"left",((2816-4096)*.79,(2816-1914)*.79,2816*.79)),
        11:camera_matrix(s.EYE,"front",(2816*.62,(2816-2048)*.62,2816*.62)),
        12:camera_matrix(study,"front",(4224*.58,(4224-4080)*.58,4224*.58)),
        14:camera_matrix(s.air()[0],"floor",((4352-1644)*.71,(4352-5211)*.71,4352*.71))}
CAM=stations()


def pix(i,points):
    return project(CAM[i],s.transform(s.MODEL,points))


from scipy.optimize import least_squares
Q0=np.array([18.214,21.203,16.261,18.738,7.779,5.811,-6.793,4.166,8.736,18.974,42.832,21.379,4.264,14.634,11.251,41.753])
SIG=np.array([.177,.17,.38,.41,.19,.164,1.163,.769,.87,.894,1.17,1.61,.927,.926,.759,1.91])
DATA_W={
 10: dict(ow1=(806,467),ow0=(807,770),oj0=(611,743),oj1=(611,509),ow2=(806,556),oj2=(611,580),
          o1r=(812,443),o2r=(706,460),i2r=(989,450),i3=(875,395),i3r=(870,333),
          o3r=(546,351),o3b=(539,369),shade1=(725,147)),
 11:dict(i0=(166,492),i0r=(167,408)),
 12:dict(o3r=(259,443),i3r=(342,443),o1r=(322,510),o2r=(288,510),o4r=(224,445),shade2=(285,386)),
 14:dict(i4=(492,303),o4r=(533,207),shade1=(329,261),shadew=(319,316),shade2=(474,288),shadej=(458,340))}

# Further points used for review, outside the fitted subsets. The
# awning at the shop does not necessarily follow the upper canopy.
HELD={10:dict(i2b=(985.,469.),shadew=(905.,93.)),
      11:dict(i0b=(165.,421.)),
      14:dict(o4=(523.,215.),o1=(184.,221.))}


def differences(q,sites=DATA_W):
    pts=w.survey(q)
    return {i:pix(i,[pts[k] for k in obs])-list(obs.values()) for i,obs in sites.items()}


def loss(q):
    weight={10:9.,11:7.,12:6.1,14:4.9}
    errors=np.concatenate([arr.ravel()/weight[i] for i,arr in differences(q).items()])
    alt=q[4]-s.STEP
    runs=np.array([q[7]-q[6],q[9]-q[8]])*np.pi/180*q[:2].mean()
    return np.r_[errors,(q-Q0)/SIG,(q[5]-s.STEP-alt*.5)/.065,(q[7]-q[12])/.4,(runs[0]-runs[1])/.22]


# The first two mullions have an uncertain pitch near the west stair.
# Only indices 2..16 are used to estimate the regular angular spacing.
# Each row records the column, head ordinate, and transom ordinate.
JOINERY=np.array([[4.,243.,315.],[125.,245.,319.],[252.,247.,321.],[396.,249.,326.],[534.,254.,330.],[676.,259.,335.],[818.,267.,339.],[949.,276.,344.],[1064.,280.,350.],[1165.,288.,355.],[1255.,293.,360.],[1335.,300.,365.],[1401.,304.,369.],[1453.,310.,372.],[1493.,315.,375.],[1525.,321.,378.],[1552.,326.,381.]])
LOBBY=np.array([19.18,-2.691,4.785,6.726,5.88])


def lobby(q):
    radius,start,run,head,beam=q
    xyz=[w.arc(start-i*run,z,radius) for i in range(len(JOINERY)) for z in (head,beam)]
    p=pix(11,xyz).reshape(-1,2,2)
    return np.c_[p[:,0,0],p[:,:,1]]-JOINERY


def cost(q):
    d=lobby(q)[2:]
    return np.r_[d[:,0]/3.421,d[:,1:].ravel()/3.28,(q-LOBBY)/[.78,1.6,.324,.16,.18]]


def check():
    def rms(d):
        return round(float(np.mean(d*d)**.5),5)
    def stats(obs):
        return {str(i):dict(n=len(d),rms_px=rms(d),max_px=round(float(np.linalg.norm(d,axis=1).max()),4))
                for i,d in obs.items()}
    a=least_squares(loss,Q0,loss="soft_l1",f_scale=1.5)
    b=least_squares(cost,LOBBY,loss="soft_l1",f_scale=1.423)
    if not (a.success and b.success):raise ValueError((a.message,b.message))
    gap=max(float(np.max(abs(m.x-data))) for m,data in [(a,w.WEST),(b,w.LOBBY)])
    if gap>.0001:raise ValueError(("Changed solution",gap))
    side=lobby(b.x)
    return dict(curve=a.x.round(9).tolist(),fit=stats(differences(a.x)),
                review=stats(differences(a.x,HELD)),lobby=b.x.round(9).tolist(),
                max_difference=gap,regular_stiles=15,stile_rms_px=rms(side[2:]),
                stile_max_px=round(float(abs(side[2:]).max()),5),
                extrapolated_end_px=side[:2].round(3).tolist())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    result=check()
    dump(args.out,result)
    print(result)
