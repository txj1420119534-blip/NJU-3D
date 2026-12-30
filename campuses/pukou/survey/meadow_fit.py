"""Flower centres as tie points between the hill and the two lawns.

All coordinates are hand measurements. Poses carry distance south in
their second field, points in campus space carry north in their second.
"""
from pathlib import Path
import argparse
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project,basis
from yuhui_fit import Observation,fit,station
from orchard_fit import HILL
from frame import dump
import orchard as o

# 2_d 8448, NW paving from (512,3584) at 52%, oval from
# (4096,5120) at 49%, topiary from (2560,4608) at 66%.
# 2-04 4224, floor from (1536,2560) at 43% and (0,0) at 39%,
# right (1536,3072) 39%, back (0,3072) 41%, front (2048,3072) 57%.
# 2-17 left 8704, NW (3072,7168) and S (3072,6144), both at 71%.
DD=(o.GARDEN,"floor",((4224.-512)*.52,(4224.-3584)*.52,4224.*.52))
NN=(o.ORCHARD,"floor",((2112.-1536)*.43,(2112.-2560)*.43,2112.*.43))
RR=(o.ORCHARD,"right",((2112.-1536)*.39,(2112.-3072)*.39,2112.*.39))
BB=(o.ORCHARD,"back",(2112.*.41,(2112.-3072)*.41,2112.*.41))
FF=(o.ORCHARD,"front",((2112.-2048)*.57,(2112.-3072)*.57,2112.*.57))
ROOT=(o.GARDEN,"floor",((4224.-4096)*.49,(4224.-5120)*.49,4224.*.49))
CREST=(o.GARDEN,"floor",((4224.-2560)*.66,(4224.-4608)*.66,4224.*.66))
WEST_ROSES=[(412,393),(597,350),(554,455),(511,561),(765,420),(721,526),(677,630),(904,482),(862,588),(817,692)]
SOUTH_ROSES=[(309,260),(286,345),(262,431),(491,304),(468,391),(445,476),(661,348),(639,436),(615,519),(845,394),(823,482),(801,566)]
ROUND_ROSES=[(192,338),(310,262),(476,243),(643,237),(803,297),(993,381),(1194,518),(297,486),(509,633),(254,626)]
EAST_WAY=[(484,77),(551,131),(627,195),(719,279),(822,389),(863,448)]
SOUTH_WAY=[(366,451),(380,352),(403,299),(469,265),(569,241),(674,219),(749,193),(762,127)]
WN=(HILL,"left",((4352.-3072)*.71,(4352.-7168)*.71,4352*.71))
SN=(HILL,"left",((4352.-3072)*.71,(4352.-6144)*.71,4352*.71))
WW=[(729,721),(640,652),(708,636),(777,623),(619,556),(686,544),(753,531),(602,483),(669,472),(733,459)]
RD=[(377,354),(493,281),(639,274),(786,285),(875,361),(952,452),(991,562),
    (427,489),(525,586),(377,568),(792,154)]
RF=ROUND_ROSES+[(574,143)]
SC=(o.ORCHARD,"floor",(2112.*.39,2112.*.39,2112.*.39))
NF=[(1296,28),(1442,66),(1567,178),(1596,8)]
RN=[(643,634),(763,678),(864,773),(890,640)]
W_PLAZA=[(339,468),(362,367),(429,300),(548,266),(651,250),(758,272),
         (852,301),(942,350),(1009,423),(1078,497),(1129,605),(1040,712),
         (921,784),(792,838),(728,793),(562,718),(459,643),(380,557)]
W_FLOWER=[(593,258),(638,256),(727,264),(786,284),(876,323),(937,358),(1010,426),(1045,465),(1114,544)]
W_PAVERS=[(1297,282),(1227,430),(1153,549),(1041,663),(914,763),(761,826),
          (615,864),(467,863),(301,842),(162,805)]
P_PLAZA=[(126,305),(165,182),(232,147),(308,138),(421,181),(493,231),
         (630,265),(756,255),(858,237),(907,265),(934,346),(1011,437),
         (1027,479),(989,631),(916,674),(822,700),(719,655),(635,593),
         (539,550),(377,516),(270,496),(184,426)]
P_REF=[(278,169),(429,197),(481,233),(611,277),(698,278),(820,256)]

SOUTH_MATCH=[1,2,4,5,6,7,8]
SOUTH_EYES=[(1074,493),(1104,486),(1048,455),(1078,449),
            (993,429),(1020,422),(1047,416)]
Z0=np.array([*o.ORCHARD,5.14,.024,.059,1.22,.02,.067,3.817,.014,.023])
# height and slopes at ellipse centre, S plaza centre, NW memorial.
SIGMA=np.array([.83,.718,.46,.39,.134,.171,.399,.032,.035,.539,.043,.031,.155,.021,.019])


def plane(cam,pixel,pad,origin):
    e,r,f,u=basis(cam[0],cam[1])
    x,y,a=cam[2]
    q=(np.asarray(pixel)-[x,y])/a
    ray=f+r*q[:,0,None]-u*q[:,1,None]
    n=np.array([-pad[1],-pad[2],1.])
    scale=(np.r_[origin,pad[0]]-e)@n/(ray@n)
    return e+ray*scale[:,None]


def terms(v):
    a=Observation()
    def pair(key,k,xyz,obs,w,hold):
        mask=np.ones(len(xyz),bool)
        mask[hold]=False
        q=project(camera_matrix(*k),xyz)-obs
        a.add(key,q[mask],w)
        a.add("check_"+key,q[~mask],w,True)
    def field(p):
        return plane(ROOT,p,v[6:9],[-324.,-240.])
    pair("oval",[v[:6],*FF[1:]],field(RD),RF,3.01,[1,4,8])
    pair("bottom",[v[:6],*SC[1:]],field(RN),NF,3.17,[2])
    xyz=plane([v[:6],*NN[1:]],SOUTH_ROSES,v[9:12],[-320.,-282.])
    pair("south",SN,xyz[SOUTH_MATCH],SOUTH_EYES,3.19,[3,6])
    xyz=plane(DD,WEST_ROSES,v[12:],[-377.,-222.])
    pair("west",WN,xyz,WW,4.12,[2,5,9])
    # Use only the Y position of the remote loop where the small flowers
    # cannot be distinguished. The width of the paving is about 20 px.
    yfar=project(camera_matrix(*SN),field(RD))
    a.add("winter",yfar[[0,3,6],1]-[650.,567.,484.],8.46)
    a.add("winter_check",yfar[[1,5,7,9],1]-[638.,509.,619.,613.],8.46,True)
    a.add("prior",(v-Z0)/SIGMA,1.)
    return a


def solve():
    names=station("local")+[key+"_"+axis for key in ("oval","south","west") for axis in ("z","dx","dy")]
    return fit(terms,names,Z0,Z0-6*SIGMA,Z0+6*SIGMA)


def track(v):
    # Separate planes allow changing the assumed local grade without
    # altering the permanent 2-04 station of the dormitory model.
    def sample(k,px,datum,center):
        return plane(k,px,datum,center).round(4).tolist()
    def oval(px):return sample(ROOT,px,v[6:9],[-324.,-240.])
    def south(px):return sample((v[:6],*NN[1:]),px,v[9:12],[-320.,-282.])
    def west(px):return sample(DD,px,v[12:],[-377.,-222.])
    return dict(oval=oval(RD),bottom=oval(RN),west=west(WEST_ROSES),
                west_paving=west(W_PLAZA),west_bed=west(W_FLOWER),west_path=west(W_PAVERS),
                south=south(SOUTH_ROSES),south_paving=south(P_PLAZA),south_bed=south(P_REF),
                utilities=oval([(29,261)]))


def record():
    v,stats=solve()
    stats["before"]=terms(Z0).stats()
    stats["measurements_xyz_m"]=track(v)
    return stats


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    data=record()
    dump(args.output,data)
    print(data["values"])
