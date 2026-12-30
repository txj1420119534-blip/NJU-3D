"""Gabled residential blocks, 1–11. Photographic estimates in metres.

Oblique views share camera centres with their other cube faces. Corners
are the two southern eave ends followed by the two ridge ends of each
wing, west to east. Readings in cropped pixels. Omitted points include
crops, hidden corners and features without reliable correspondences.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import shapes,dump
from platform_fit import camera_matrix,project
from backcourt_fit import crop
from orchard_fit import HILL
import orchard
import century
import gables
import siyuan

# Index of each VR pose in the fit and original crop. Last two numbers
# describe additional trims in the resized image.
VIEWS={
    "A":(0,"front",4224,0,2048,.44,0,0),
    "C":(0,"left",8448,4096,6144,.52,0,0),
    "R":(0,"right",8448,0,4096,.4,0,300),
    "N":(0,"front",8448,0,4096,.34,0,0),
    "B":(1,"front",4224,1024,2048,.55,0,0),
    "K":(1,"front",8448,0,4096,.36,0,125),
    "H":(2,"back",8704,3584,4608,.43,508,604),
    "T":(2,"back",8704,512,4096,.46,0,0),
    "D":(3,"floor",4352,0,0,.32,0,0),
    "F":(3,"front",4352,0,2560,.48,0,0),
    "L":(3,"left",4352,512,3072,.47,0,0),
    "U":(3,"front",8704,0,4096,.31,0,285),
    "W":(3,"left",8704,3584,4096,.35,0,0),
    "P":(4,"front",8448,0,3584,.29,0,260),
}
VR=("2-08","2","2-17","3-12","2-07")
SIGMA=dict(A=2.4,B=1.6,R=3.,C=4.,N=2.,K=1.7,H=2.3,T=2.1,D=2.4,F=2.7,L=2.4,W=2.5,U=2.55,P=2.2)


def rig(key,cameras):
    j,face,size,x,y,scale,left,top=VIEWS[key]
    pose,_,(u,t,f)=crop(cameras[j],face,size,x,y,scale)
    return pose,face,(u-left,t-top,f)


# D is the winter nadir. Zero means unobserved.
POINTS=(
    {"A":[(1683,530),0,(1649,480)],
     "B":[(1504,447),(1686,457),(1484,422),(1665,432),(1716,461)],
     "R":[0,(285,577),0,(199,533),(360,540),(719,383),(275,499),(646,346)],
     "D":[(1078,966),(1310,1035),(1104,915),(1344,991),(1353,1049)],
     "H":[(1419,267),(1504,236),(1374,242),(1458,208),(1512,229),(1590,198),(1468,205),(1542,176)],
     "P":[(638,254),(781,259),(662,234),(802,239),(806,260),(954,264),(823,240),(967,245)]},
    {"A":[(949,624),(1329,683),(964,553),(1318,604),(1402,701),(1866,776),(1378,617),(1812,678)],
     "B":[(1164,482),(1353,498),(1155,455),(1337,469),(1382,497),(1584,515),(1363,473),(1558,487)],
     "D":[(456,1064),(689,1133),(467,1016),(708,1087),(730,1146),(961,1215),(748,1102),(986,1175)],
     "H":[(1441,473),(1538,425),(1385,435),(1483,390),(1554,416),(1644,372),(1496,383),(1582,341)],
     "P":[(161,295),(314,300),(199,270),(351,276),(341,302),(498,307),(374,279),(527,284)]},
    {"A":[(1040,353),(1245,371),(1048,326),(1241,345),(1279,378),(1505,398),(1271,345),(1486,364)],
     "B":[(1087,374),(1228,382),(1081,355),(1222,365),(1249,381),(1395,390),(1239,364),(1382,374)],
     "D":[(620,530),(853,597),(634,469),(875,536),(892,607),(1123,676),(910,552),(1150,620)],
     "H":[(992,262),(1091,227),(955,237),(1051,204),(1102,226),(1197,192),(1066,198),(1157,168)],
     "P":[(448,205),(567,209),(466,188),(584,192),(588,211),(711,214),(605,194),(729,196)]},
    {"B":[(421,558),(608,577),(438,524),(615,542),(637,581),(841,601),(646,546),(841,563)],
     "L":[(405,141),(253,267),(443,134),(300,261),(215,289),0,(271,284)],
     "C":[0,(1149,177),0,(1332,144),(1177,236),(1433,783),(1365,206),(1719,752)]},
    {"A":[0,(70,496),0,(141,442),(107,501),(351,536),(182,446),(409,479)],
     "B":[(506,426),(658,437),(518,404),(662,415),(681,440),(842,452),(686,418),(842,427)],
     "H":[(957,734),(1105,658),(907,675),(1044,614),(1124,646),(1253,581),(1069,602),(1193,535)],
     "L":[(689,159),(589,304),(737,151),(648,295),(571,332),(392,594),(628,325),(470,587)]},
    {"A":[(311,300),(461,313),(349,274),(487,286),(488,314),(654,327),(517,288),(677,300),
          (683,330),(870,347),(709,303),(881,317)],
     "B":[(568,344),(689,351),(574,327),(694,334),(709,352),(836,359),(711,336),(837,343),
          (856,362),(990,369),(857,344),(985,351)],
     "D":[0,0,0,0,0,(106,492),0,(108,438),(146,507),(394,581),(148,445),(403,516)],
     "H":[(578,463),(714,418),(544,425),(678,380),(736,407),(859,362),(699,371),(821,327),
          (877,356),(992,313),(840,318),(952,283)],
     "P":[0,(32,193),0,(66,177),(50,194),(165,197),(82,177),(195,180),(185,198),(307,202),(213,182),(330,186)],
     "L":[(1110,214),(1117,393),(1169,206),(1191,387),(1118,432),0,(1196,425)]},
    {"F":[(329,718),(583,801),(396,641),(635,712),(650,788),0,(695,701),(983,779)],
     "H":[(420,229),(530,196),(397,204),(507,174),(537,186),(638,159),(514,161),(610,138),
          (647,146),(738,126),(626,123),(711,100)]},
    {"F":[(564,269),(716,292),(592,242),(740,262),(740,328),(909,355),(760,296),(926,320),
          (930,407),(1124,438),(945,365),(1134,398)],
     "H":[(77,73),(187,51),(61,56),(170,31),(202,69),(307,47),(188,50),(287,29),
          (328,69),(427,49),(307,49),(406,30)],
     "N":[(1120,257),(1257,266),(1138,244),(1268,251),(1279,292),(1421,300),(1292,279),(1430,286)]},
    {"T":[(1278,1166),(1453,1129),(1265,1134),(1445,1097),(1476,1120),(1638,1087),(1468,1089),(1622,1061)],
     "N":[(429,236),(541,239),(461,220),(569,224),(559,240),(677,243),(591,225),(701,229)],
     "K":[(1074,170),(1170,173),(1087,156),(1181,160),(1185,174),(1285,177),(1200,161),(1298,165)],
     "W":[(1596,574),(1716,635),(1650,562),(1777,627),(1741,654)],
     "U":[0,0,0,0,0,(91,332),0,(148,298)]},
    {"T":[(1217,1033),(1370,1003),(1205,1007),(1363,977),(1390,997),(1541,971),(1380,973),(1529,948)],
     "N":[(621,207),(720,209),(644,196),(742,198),(736,211),(839,214),(757,200),(858,202)],
     "K":[(1157,144),(1242,146),(1168,134),(1255,136),(1256,148),(1345,150),(1271,138),(1357,139)],
     "U":[(186,185),(302,200),(226,163),(341,178),(318,202),(442,217),(357,176),(477,193)]},
    {"T":[(1173,928),(1312,907),(1168,903),(1304,884),(1332,904),(1463,881),(1324,880),(1454,860)],
     "N":[(776,190),(867,191),0,0,(877,192),(972,194)],
     "K":[(1231,126),(1311,128),0,0,(1321,128),(1402,130)],
     "U":[(462,122),(565,132),(494,105),(594,116),(580,134),(687,145),(613,116),(715,127)]},
)

# First solve in a local frame. Tie the horizontal frame independently
# afterwards. Z has no surveyed benchmark. The reference is local grade.
PRIOR=np.array([*century.COMMERCIAL,*orchard.GARDEN,*HILL,
    -311.,53.,71.4,-16.7,-.72,1.3,-177.,211.,54.,-6.,0.,0.,
    -277.09,-61.79,21.,-317.65,-82.2,21.,-318.,-42.,21.8,
    -389.6,-113.96,19.81,-389.7,-84.,22.56,-391.,-51.,23.41,
    -367.7,-4.6,19.2,-388.7,37.4,25.4,-485.5,26.2,25.7,
    -486.,59.,25.9,-485.7,93.5,25.3,
    17.86,2.82,4.16,1.17,1.,2.46,2.4,0.,-1.7,-3.03,-3.13])
STEP=(.92,.92,1.82,1.12,.814,.814)
SCATTER=np.array([*STEP,*STEP,3.,3.,4.5,1.,1.,1.,3.51,3.,3.8,2.,1.,1.2,15.,19.,10.,7.,2.,2.,
    9.,6.,2.5,5.,6.,2.23,6.,6.,2.5,.75,.66,.946,3.29,4.1,2.5,3.4,6.,2.5,
    6.,6.,2.2,6.,7.,2.7,6.5,6.,2.7,6.5,6.,2.7,6.5,6.,2.7,
    .64,.233,.43,.32,1.4,1.75,1.78,1.7,1.67,1.5,1.5])

WAYS=(89782125,89782180,89782145,89782153,89782172,89782154,
      89782148,89782142,89782147,89782156,89782134)
HOLD=(2,6,10)
PIVOT=np.array([-370.,-110.,2.38])


def group(v,i):
    """South eave and upper edge of each southern tile plane in a single block."""
    x,y,z=v[27+3*i:30+3*i]
    w,g,dep,dz,angle=v[63:68]
    theta=np.radians(angle)
    j=np.arange(12 if 6<=i<=8 else 8)
    u=(j//4)*(w+g)+(j%2)*w
    q=(j%4//2)*dep
    h=z+(j%4//2)*dz
    if i==7:q+=np.r_[0.,np.cumsum(v[68:70])][j//4]
    if i==8:
        q+=np.r_[0.,np.cumsum(v[70:72])][j//4]
        h+=np.r_[0.,np.cumsum(v[72:74])][j//4]
    return np.c_[x+u*np.cos(theta)-q*np.sin(theta),y+u*np.sin(theta)+q*np.cos(theta),h]


def readings():
    ids=[]
    for i,data in enumerate(POINTS,1):
        for key,pts in data.items():
            for j,pt in enumerate(pts):
                if pt:ids.append((key,i,j,pt))
    return ids


IDS=readings()
TAGS,NUMBERS,CORNERS,UV=zip(*IDS)
CAMS=np.array([list(VIEWS).index(k) for k in TAGS])
INDEX=np.array([0,0,8,16,24,32,40,52,64,76,84,92])[list(NUMBERS)]+np.array(CORNERS)
WEIGHTS=np.array([SIGMA[k] for k in TAGS])[:,None]
EXCLUDED=(np.array(CORNERS)+2*np.array(NUMBERS)+3*CAMS)%7==0


def errors(v):
    poses=v[:30].reshape(-1,6)
    mats=np.array([camera_matrix(*rig(key,poses)) for key in VIEWS])
    xyz=np.concatenate([group(v,i) for i in range(1,12)],axis=0)
    z=(mats[CAMS]@np.c_[xyz,np.ones(len(xyz))][INDEX,:,None])[:,:,0]
    if np.min(z[:,2])<=0:raise ValueError("Camera facing away")
    return z[:,:2]/z[:,2,None]-UV


def residual(v):
    return np.r_[(errors(v)[~EXCLUDED]/WEIGHTS[~EXCLUDED]).ravel(),(v-PRIOR)/SCATTER]


def shift(q,t):
    dx,dy,deg,scale=t
    r=np.radians(deg)
    c,s=np.cos(r),np.sin(r)
    matrix=np.array([[c,s,0],[-s,c,0],[0,0,1.]])
    return (np.asarray(q)-PIVOT)@matrix*scale+PIVOT+[dx,dy,0.]


def move(camera,t):
    x,s,z,h,p,r=camera
    a,b,c=shift([x,-s,z],t)
    return a,-b,c,h-t[2],p,r


def targets(v):
    db=shapes()
    old=np.array([db[k][1].centroid.coords[0] for k in WAYS])
    # The projection midway between the two roof edges is south of
    # the footprint centre by about 3.1 m. No scale inferred from heights.
    curr=np.array([group(v,i).mean(axis=0)+[-.05,3.12,0.] for i in range(1,12)])
    return curr,old


def register(v):
    curr,old=targets(v)
    train=~np.isin(np.arange(1,12),HOLD)
    res=least_squares(lambda t:(shift(curr,t)[train,:2]-old[train]).ravel(),
                      [12.,-2.,-1.,1.05],x_scale="jac")
    if not res.success:raise ValueError(res.message)
    return res.x


def solve():
    # Start with the quadratic loss so a distant corner keeps its leverage.
    seed=least_squares(residual,PRIOR,x_scale="jac",max_nfev=25)
    fit=least_squares(residual,seed.x,x_scale="jac",loss="soft_l1",max_nfev=105)
    if not fit.success:raise ValueError(fit.message)
    return fit.x,register(fit.x)


def stats(rows):
    d=np.linalg.norm(rows,axis=1)
    return dict(n=len(d),rms=float(np.sqrt(np.mean(d*d))),median=float(np.median(d)),max=float(d.max()))


def seam(v,t):
    """A separate neighbourhood fit cannot silently stand for the whole campus."""
    from platform_fit import basis
    # Turn the 3-12 right face back to the front of its cube.
    east=siyuan.campus(siyuan.DORM)
    _,r,f,u=basis(east)
    angles=np.rad2deg([np.arctan2(-r[0],-r[1]),np.arcsin(-r[2]),np.arctan2(f[2],u[2])])
    cam=(*east[:3],*angles)
    rotation=np.max(np.abs(np.array(basis(cam,"right"))-basis(east)))
    if rotation>1e-7:raise ValueError(rotation)
    e=siyuan
    h=e.RISE*((e.FRONT-e.FOOT)/e.GO+.5)
    lib=np.array([e.world(*p) for p in [(0.,0.,e.H),(0.,e.DEPTH,e.H),
                 (-e.EAST,0.,e.LINTEL),(-e.EAST,0.,0.),*((x,e.FRONT,h) for x in e.POSTS)]])
    measure=[[1090.,168.],[718.,131.],[1064.,245.],[1064.,360.],
             [1033.5,375.],[1004.,419.],[968.5,469.5]]
    other=[(*orchard.world(12,x,y),orchard.BLOCKS[12][2]) for x,y in orchard.outline(12)][:6]
    twelve=[(1888,145),(1369,128),(1353,116),(1326,111),(1310,96),(1847,127)]
    out={"orientation_max":float(rotation)}
    for key,q in (("library",cam),("local",v[18:24]),("registered",move(v[18:24],t))):
        a=camera_matrix(*crop(q,"right",2176,0,1280,1.))
        b=camera_matrix(*crop(q,"back",8704,3584,5120,.43))
        out[key]=dict(library_px=stats(project(a,lib)-measure),block12_px=stats(project(b,other)-twelve))
    return out


def report(v,t):
    curr,old=targets(v)
    survey=shift(curr,t)[:,:2]-old
    keep=np.isin(np.arange(1,12),HOLD)
    delta=errors(v)
    poses=[move(q,t) for q in v[:30].reshape(-1,6)]
    # Cross-check the full transform, including camera heading and the
    # signed south coordinate, without refitting a second regional pose.
    xyz=np.stack([group(v,i)[j] for name,i,j,pt in IDS])
    mapped=shift(xyz,t)
    direct=np.empty_like(delta)
    for key in VIEWS:
        where=np.array(TAGS)==key
        direct[where]=project(camera_matrix(*rig(key,poses)),mapped[where])
    limit=np.max(np.abs(direct-UV-delta))
    if limit>1.e-7:raise ValueError(limit)
    peak=max(np.max(np.abs(shift(group(v,i),t)-gables.planes(i))) for i in range(1,12))
    deviation=np.max(np.abs(np.array(poses)-gables.POSES))
    if peak>.00005 or deviation>.00005 or gables.WAYS!=WAYS:
        raise ValueError(("Update or review frozen registration",peak,deviation))
    result=dict(local=v.tolist(),datum=t.tolist(),poses=dict(zip(VR,poses)),
                seam=seam(v,t),frozen_m=float(peak),pose_deviation=float(deviation),
                train_px=stats(delta[~EXCLUDED]),held_px=stats(delta[EXCLUDED]),
                train_m=stats(survey[~keep]),held_m=stats(survey[keep]),
                max_change_px=float(limit),old_m=stats(curr[:,:2]-old),shift_m=survey.tolist(),
                by_block={i:stats(delta[np.array(NUMBERS)==i]) for i in range(1,12)},
                pixel_errors=[(key,i,j,bool(b),d.tolist()) for (key,i,j,_),b,d in zip(IDS,EXCLUDED,delta)])
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    local,datum=solve()
    result=report(local,datum)
    dump(args.output,result)
    for key in ("train_px","held_px","train_m","held_m","datum"):print(key,result[key])
    print("3-12 control comparison",result["seam"])
