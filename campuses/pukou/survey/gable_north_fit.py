"""Cross-measure the two roof slopes north of each repeated dwelling.
The northern eave is measured from the SOUTH tile edge. Roof sections
on the sides of the staircase are staggered along the north direction.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gables as g
import gables_fit as gf
import vault
from frame import dump
from platform_fit import camera_matrix,project

# North tiles in nadir. Every pair is west, east. Side, stair, side.
nr2=[(473,946),(532,965),(564,945),(665,977),(685,1009),(740,1026),(746,1028),(804,1046),(834,1027),(936,1057),(951,1089),(1012,1106)]
sr2=[(454,995),(514,1011),(539,1025),(642,1054),(670,1058),(730,1075),(731,1077),(790,1094),(818,1110),(924,1141),(948,1144),(1006,1157)]
nr3=[(635,414),(693,430),(725,411),(827,442),(847,479),(905,494),(907,496),(964,511),(995,494),(1096,524),(1117,559),(1171,572)]
sr3=[(620,451),(679,469),(704,476),(811,505),(833,516),(894,534),(897,536),(954,549),(985,557),(1088,585),(1111,599),(1168,615)]
nr6=[(162,386),(197,395),(222,361),(337,394),(384,453),(446,470)]
sr6=[(139,425),(166,431),(178,428),(298,460),(368,493),(428,512)]
nr1=[(1094,849),(1151,864),(1186,847),(1287,875),(1306,913),(1362,928)]
sr1=[(1088,894),(1147,908),(1178,923),(1285,952),(1306,957),(1361,972)]

# 3-11 back face 4352 cropped at (0,2048), scale .44, remove 156 columns.
# West to east in world coordinates, reversed in this view.
PHOTO=(957.44-156,56.32,957.44)
REAR11=[(1301,246),(1216,244),(1182,248),(1043,246),(998,236),(924,234),
        (916,234),(847,233),(804,240),(674,236),(648,224),(581,222)]
REAR10=[(1163,162),(1115,161),(1090,162),(1008,161),(981,158),(936,158),
        (935,157),(889,157),(862,158),(785,157),(766,155),(721,154)]
BASE11=[(1300,592),(1214,586),None,None,(1002,580),(925,575),
        (919,573),(843,567),None,None,(650,551),(581,548)]
PEAK11=[(1280,221),(1200,219),(1167,205),(1031,203),(995,214),(927,211),
        (918,211),(850,210),(816,197),(691,196),(664,203),(600,200)]
# 3 back face 4224, origin (0,2048) and scale .39
GYM=(823.68,24.96,823.68)
REAR8=[(658,266),(617,266),(590,232),(514,232),(505,266),(463,265),
       (462,296),(418,295),(393,299),(317,299),(311,295),(270,294),
       None,(240,316),(210,320),(143,320),(140,313),(98,313)]
# Higher resolution in the same cube places the first two points
# on the last roof of wing 1. The central tower hides the next edge.
def zoom(points):
    return [None if p is None else (np.array(p)+[176,435])*(.39/.98) for p in points]


REAR7=zoom([(1060,130),(990,129),(974,137),(904,137),(855,144),(735,143),
            (717,135),(647,135),(625,141),(553,140),(501,150),(375,149),(373,143),(297,142)])
RIDGE7=zoom([(1082,104),(1011,104),(998,109),(929,110),(900,97),(778,97),
             (749,107),(679,107),(656,115),(592,115),(558,103),(436,103),(405,115),(337,114)])
TOWER8=[(338,130),(306,129),(282,100),(225,99),(222,129),(191,129)]
REAR9=[(1546,247),(1505,247),(1494,248),(1426,248),(1397,246),(1353,246),
       (1349,246),(1307,245),(1303,248),(1228,247),(1203,243),(1163,243)]
# read half-visible roofs as held checks only
X=([-1.43,3.18,5.22,13.42,15.55,20.26,8.98,11.02,5.47,5.46,
    .08,.06,1.27,1.51,4.36,19.63])
W=[.28,.35,.38,.38,.35,.28,.4,.41,.32,.39,.39,.42,.38,.38,.63,.5]
START=np.array([*X,-452.,-169.,36.5,2.,0.,0.,*vault.campus(vault.AIR,legacy=True)])
SCALE=np.array([*W,8.,6.,5.,6.,1.5,1.5,6.,6.,4.,3.,1.7,1.3])


def strips(v,i,j,edge="low"):
    middle=[0,0,1,1,0,0]
    step=4 if edge=="high" else 0
    add=(i,j) in ((6,2),(8,0))
    return [g.place(i,j,v[n],v[6+(step//2)+k],
             v[10+step//2+k]+(v[14] if add and k else 0.)-(v[15] if edge=="base" else 0.))
             for n,k in enumerate(middle)]


def parts(v,i,kind="low"):
    return [p for j in range(g.count(i)) for p in strips(v,i,j,kind)]


def measures(v):
    m=camera_matrix(*gf.rig("D",g.POSES))
    rear=camera_matrix(v[16:22],"back",PHOTO)
    gym=camera_matrix(v[22:28],"back",GYM)
    out=[]
    def compare(key,M,xyz,uv,sigma,test=False):
        pred=project(M,xyz)
        for j,(a,b) in enumerate(zip(pred,uv)):
            if b is not None:out.append((key,j,a-b,sigma,test))
    for i,n,s in ((1,nr1,sr1),(2,nr2,sr2),(3,nr3,sr3),(6,nr6,sr6)):
        j=2 if i==6 else 0
        for k,data in (("low",n),("high",s)):
            p=parts(v,i,k)[6*j:]
            if i==6:data=[None,None,*data[2:]]
            compare(k+str(i),m,p,data,2.7,i==1)
    compare("eleven",rear,parts(v,11),REAR11,2.94)
    compare("ten",rear,parts(v,10),REAR10,3.2)
    compare("ground",rear,parts(v,11,"base"),BASE11,4.2)
    compare("crest",rear,parts(v,11,"high"),PEAK11,3.6,True)
    compare("eight",gym,parts(v,8),REAR8,3.42)
    compare("seven",gym,parts(v,7)[4:],REAR7,3.1,True)
    compare("upper7",gym,parts(v,7,"high")[4:],RIDGE7,3.8)
    compare("tower8",rear,parts(v,8),TOWER8,3.,True)
    compare("nine",gym,parts(v,9),REAR9,3.81)
    for key,i,j,readings in (("A",6,2,[(758,261),(838,267)]),("B",6,2,[(890,315),(949,318)]),
                         ("H",6,2,[(862,262),(911,247)]),("B",8,0,[(706,207),(741,209)]),
                         ("H",8,0,[(85,12),(134,3)]),("N",8,0,[(1177,211),(1235,215)])):
        compare("box"+key+str(i),camera_matrix(*gf.rig(key,g.POSES)),
                strips(v,i,j,"high")[2:4],readings,2.37,key=="B")
    return out


def solve():
    def run(v):
        values=[r/s for key,n,r,s,hold in measures(v) if not hold]
        return np.r_[np.concatenate(values),(v-START)/SCALE]
    fit=least_squares(run,START,loss="soft_l1",x_scale="jac",max_nfev=202)
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def report(v):
    data=measures(v)
    held=np.array([r for k,j,r,s,b in data if b])
    fit=np.array([r for k,j,r,s,b in data if not b])
    max_pos=0.
    for i in range(1,12):
        for j in range(g.count(i)):
            for which in ("low","high"):
                measured=strips(v,i,j,which)
                drawn=[]
                for bay in range(3):
                    x,u,a,b,y,z=g.profile(i,j,bay)
                    for xx in (x,u):
                        drawn.append(g.place(i,j,xx,*((a,b) if which=="high" else (y,z))))
                max_pos=max(max_pos,float(np.max(np.abs(np.array(measured)-drawn))))
    diff=float(np.max(np.abs(v-g.NORTH)))
    if max_pos>.00005 or diff>.00005:raise ValueError((max_pos,diff))
    return dict(held_px=gf.stats(held),fit_px=gf.stats(fit),values=v.tolist(),
                max_translation_m=max_pos,max_deviation=diff,
                by_feature={k:gf.stats(np.array([d for tag,j,d,s,b in data if tag==k]))
                            for k in sorted(set(row[0] for row in data))},
                readings=[(k,j,r.tolist(),s,b) for k,j,r,s,b in data])


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    result=report(solve())
    dump(args.output,result)
    for key in ("fit_px","held_px","max_translation_m"):print(key,result[key])
