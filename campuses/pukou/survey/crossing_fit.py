"""Additional visual controls for the road and stone flights.

Use the painted lines on 2_d as ground constraints. The first station
is the 2-09 panorama. The second station is 2-08, looking south over
the shop roof to the countable flight. No reference imagery needed.
"""
import argparse
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import backproject,camera_matrix,basis,project
from yuhui_fit import Observation,fit,station
from frame import dump
import century_fit as t
import century as ct
import orchard as o


# 2_d 8448, origin (4096,2048), 46%. Street 2-09_f 2560,
# origin (512,1024), 62%. The down face is 520 square.
HILL_REF=np.array([-295.780917,-219.80286,11.777804,18.56772,15.063415,1.606181,2.361334,.109484])
ROAD_PIX=(58.88,1000.96,1943.04)
TRAFFIC=(476.16,158.72,793.6)
# Selected D centres and approach markers.
road_obs=[(556,411),(612,520),(638,573),(688,683),(710,739),(801,596),(780,630),(596,757)]
actual=[(272,422),(510,547),(507,395),(521,302),(531,278),(92,321),(200,304),(836,294)]
DR=(o.GARDEN,'floor',ROAD_PIX)


def terr(cam,face,cp,uv,h,slope,ref=None):
    p=backproject(cam,face,cp,uv,2,h)
    if ref is None:ref=(-337.,-195.)
    for _ in range(3):
        z=h+slope*((p[...,0]-ref[0])*.643-(p[...,1]-ref[1])*.766)
        p=backproject_cam(cam,face,cp,uv,z)
    return p


def backproject_cam(cam,face,cp,uv,offset):
    e,r,fwd,u=basis(cam,face)
    dx,dy,k=cp
    q=(np.asarray(uv)-[dx,dy])/k
    ray=fwd+q[...,0,None]*r-q[...,1,None]*u
    return e+ray*((offset-e[2])/ray[...,2])[...,None]


def refine(v):
    a=Observation()
    cam=v[:6]
    deck,grade=v[6:]
    p=terr(o.GARDEN,'floor',ROAD_PIX,road_obs,deck,grade)
    mat=camera_matrix(cam,'front',TRAFFIC)
    a.points("dash.f",mat,p[1:5],actual[1:5],7.9)
    a.points("dash.d",camera_matrix(cam,"floor",(260.,)*3),p[:1],actual[:1],8.)
    a.points("cover",mat,p[[6]],actual[6:7],8.)
    a.points("bin",mat,p[5:6],actual[5:6],17.,True)
    a.points("lamp.foot",mat,p[7:8],actual[7:8],19.,True)
    a.points("lamp.first",mat,terr(*DR,[(610,752)],deck,grade),actual[7:8],19.,True)
    q=t.supports(HILL_REF)
    m=camera_matrix(cam,'front',t.STREET)
    a.points("cap",m,q[:2],[(336,108),(372,140)],5.)
    a.points("deck",m,q[[2,3]],[(305,414),(439,426)],5.)
    a.points("head",m,q[[10,11]],[(305,258),(439,267)],5.)
    a.points("held",m,q[[9,17]],[(228,401),(228,274)],5.,True)
    a.add("eye",cam[2]-deck-1.63,.133)
    a.add("slope",grade,.039)
    a.add("street",deck-6.47,1.6)
    a.add("pitch",cam[4],1.63)
    a.add("roll",cam[5],.59)
    return a

def street():
    v=np.array([*ct.ROAD,7.,0.])
    d=np.array([5.,5.,4.,7.,4.,3.,4.,.17])
    return fit(refine,station("street")+["datum","slope"],v,v-d,v+d)


# 2-08_b wide 4224, trim row 2048 then reduce to width 1380.
# For FRONT12 and ARTS at 53%, origins in that reduced image.
TALL=(87.04,-609.28-316.,2872.32) # 2-08_b origin (4096,5120) at 68%, trim 316
WIDE=(690.,64.*1380/4224,690.)
FRONT12=(2112*.53-1649,64.*.53-182,2112*.53)
ARTS=(2112*.53-1120,64.*.53-182,2112*.53)
# Start with the roofs. Project the landmarks farther south separately.

def cross_at(cam):
    a=Observation()
    q=t.supports(HILL_REF)
    m=camera_matrix(cam,"back",TALL)
    a.points("knots",m,q[:2],[(439,73),(373,46)],4.)
    a.points("near.cap",m,q[[2,9,8,7]],[(484,313),(382,298),(383,278),(320,267)],6.1)
    a.points("near.head",m,q[[10,17,16,15]],[(485,225),(381,211),(389,202),(326,193)],12.,True)
    e=np.array([[*o.world(12,u,v),o.BLOCKS[12][2]] for u,v in [(o.LENGTH/2,-o.HALF),
        (o.LENGTH/2,o.RETURNS[12][0]),(o.LENGTH/2-o.ENDS[0],o.RETURNS[12][0]),
        (o.LENGTH/2-o.ENDS[0],o.HALF),(-o.LENGTH/2+o.ENDS[1],o.HALF)]])
    a.points("12",camera_matrix(cam,"back",FRONT12),e[:4],[(92,55),(112,65),(132,67),(155,79)],5.6)
    a.points("12.roof",camera_matrix(cam,"back",FRONT12),
             [(*o.world(12,k,0),22.67) for k in (8.29,-9.12)],[(272,61),(423,67)],6.)
    arts=[[-311.67,-351.82,8.],[-311.67,-379.8,8.],[-254.38,-372.66,8.],[-319.53,-351.75,5.46]]
    a.points("atelier",camera_matrix(cam,"back",ARTS),arts,[(321,37),(312,27),(42,28),(356,77)],8.,True)
    a.points("yard",camera_matrix(cam,"back",WIDE),[(-313.3,-275.9,3.2),(-327.8,-276.2,3.35)],
              [(878,237),(976,255)],3.9,True)
    a.add("tilt",cam[4:],.52)
    return a

def station8():
    x=np.array([-291.,151.,39.,5.,.11,.0])
    r=np.array([27.,32.,23.,19.,4.,4.])
    return fit(cross_at,station("restaurant"),x,x-r,x+r)

# Full 2-08_b at 4224, origin (3399,3198).
STR=(2112.-3399.,64.-1150.,2112.)
DS=[(528,355),(556,411),(613,520),(638,573),(688,683),(710,739)]
BS=[(457,541),(368,489),(220,403),(151,364),(29,288)]

# 2_d 8448, origin (6694,3600), and 2-08_b 8448 with origins
# (5306,6410) and (4116,6230). Lowest step in the north view is occluded.
JOIN=(o.GARDEN,'floor',(-2470.,624.,4224.))
UP_W=(128.-1210,-896.-1290,4224.)
UP_E=(128.-20,-896.-1110,4224.)
JWEST=[(151,171),(154,185),(152,204),(153,223),(151,244),(153,262),(169,282),(177,303),(185,324),(201,344),(211,363),(221,383),(225,405),(229,427),(238,451)]
BWEST=[(335,414),(334,397),(331,378),(323,359),(321,340),(307,319),(282,299),(279,282),(263,266),(259,248),(250,228),(248,211),(237,192),(230,172),(217,147)]


def merged(v):
    a=cross_at(v[:6])
    m=camera_matrix(v[:6],"back",STR)
    xyz=terr(*DR,DS,v[6],v[7])
    a.points("paint",m,xyz[:4],BS[:4],6.4)
    a.points("paint.hold",m,xyz[4:5],BS[4:5],8.,True)
    a.add("street",v[6]-7.24,.43)
    a.add("slope",v[7]+.017,.019)
    a.points("lamp",m,terr(*DR,[(596,757)],v[6],v[7]),[(75,244)],4.3,True)
    return a


def road8():
    cam,res=station8()
    start=np.r_[cam,7.27,-.017]
    delta=np.r_[7,8,5,5,4,3,3.,.107]
    return fit(merged,station("back")+["datum","slope"],start,start-delta,start+delta)


def main():
    _,R=street()
    _,A=station8()
    v,B=road8()
    second=(v[:6],"back",UP_W)
    points=[]
    for uv,xy in zip(JWEST,BWEST):
        p=t.point(JOIN,uv,second,xy)
        diffs=[np.linalg.norm(project(camera_matrix(*cam),p)-mark)
               for cam,mark in [(JOIN,uv),(second,xy)]]
        points.append([*p,*diffs])
    points=np.array(points)
    # Omit the bottom of the flight hidden below the parapet.
    rise=np.polyfit(np.arange(len(points)-1),points[1:,:3],1)[0]
    east_guess=[backproject(v[:6],"back",UP_E,p,2,z).round(4).tolist()
                for p,z in [((177,384),7.63),((256,105),9.78)]]
    return dict(street=R,air_roof=A,air=B,east_provisional=east_guess,
                xyz_and_errors=points.round(4).tolist(),
                step=rise.round(5).tolist(),tread_depth_m=round(float(np.linalg.norm(rise[:2])),4),
                dashes=terr(*DR,DS,*v[6:]).round(5).tolist())


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    args=ap.parse_args()
    report=main()
    dump(args.report,report)
    print(report["street"]["values"],report["air"]["values"])
    print(report["step"],report["tread_depth_m"])
