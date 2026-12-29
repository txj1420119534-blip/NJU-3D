"""Fit the two entrances east of the avenue. No imagery is redistributed.

The reference origin, north axis and heights are those of plaza. Use x east,
y north in this file, therefore (u,v) in plaza is (y,-x). All measured
pixels refer to the stated crops. Rims and railing tops are kept apart.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import VIEWS, camera_matrix, project
from platform_site import GATEPIERS, STAR
from aster import AVENUE
import plaza as s

GROUND=s.GROUND
SKY=(528.,272.,528.)
SOUTH=(1088*.44,576*.44,2112*.44)
RETURN=(1600*.36,576*.36,2112*.36)
BAY=[-s.END,-1.5*s.PITCH,-.5*s.PITCH,.5*s.PITCH,1.5*s.PITCH,s.END]
PORTAL=[(0,y,s.BEAM) for y in BAY]
LIP=[(0,y,s.H) for y in BAY[::5]]
FOOT=[(-s.TOE,y,0.) for y in (-s.HALF,s.HALF)]


def convert(camera):
    u,d,z,a,p,r=camera
    return d,-u,z,a-90,p,r


def local(x,y,z):
    u,v=s.local(x,y)
    return (-v,u,z-s.Z)


def grid(camera):
    x,y,z,a,p,r=camera
    i,j,h=local(x,-y,z)
    return i,-j,h,a+s.AZ,p,r


def station(name):
    return (name+'_x '+name+'_s '+name+'_z '+name+'_az '+name+'_tilt '+name+'_bank ').split()


class Observation:
    def __init__(self):
        self.items={}

    def add(self,k,d,w,hold=False):
        a=np.array(d,float).ravel()
        self.items[k]=(a[np.isfinite(a)],w,hold)

    def points(self,k,m,q,obs,w=2.,hold=False):
        self.add(k,project(m,q)-np.array(obs,float),w,hold)

    def obj(self):
        return np.hstack([d/w for d,w,h in self.items.values() if not h])

    def stats(self):
        return {k:{"rms":round(float(np.mean(d*d)**.5),3),"n":len(d),
                   "max":round(float(max(abs(d))),3),"held":h} for k,(d,w,h) in self.items.items()}


MAIN=station("road")+station("sky")+station("park")+(
 "west inner main_top bridge edge south outer low_top rim arch inner_span outer_span "
 "rear eave back end roof anchor elev carpet north_edge south_edge cover long_end").split()
START=[86.9,.36,-.59,-89.25,-1.5,-1.05,162.,.01,18.,4.54,.05,-1.06,
       155.,79.,19.4,-.45,-.9,.11,117.,11.5,22.85,139.,-9.7,142.,-26.,19.7,
       11.72,1.8,3.61,8.1,151.,14.55,178.,191.,11.7,146.7,14.9,-1.94,10.91,-9.12,.32,193.]
LOW=[78,-4,-.92,-96,-7,-5,148.,-7.,14.,-3.,-6.,-5.,134.,62.,14.,-10.,-6.,-6.,
     111.,8.6,19.,132.,-14.,135.,-31.,16.,9.1,.8,2.8,6.8,142.,12.2,164.,181.,9.,140.,12.8,-2.65,8.,-13.,.21,180.]
HIGH=[95,5,.18,-84,7,6,175.,7.,24.,10.,6.,5.,181.,102.,28.,9.,6.,6.,
      124.,15.,26.,145.,-6.,149.,-21.,24.,14.,3.7,4.6,9.9,158.,17.,189.,201.,14.,154.,17.1,-1.5,14.,-6.,.48,205.]


def main_block(t):
    road,sky,park=t[:6],t[6:12],t[12:18]
    (west,inner,top,bridge,edge,south,outer,low,rim,arch,hi,lo,rear,eave,
     back,end,roof,anchor,elev,carpet,nedge,sedge,cover,long_end)=t[18:]
    mid=(inner+edge)*.5
    post=[mid+q for q in (lo,hi,-hi,-lo)]
    arch_pts=[(bridge,y,arch) for y in post]
    base_pts=[(bridge,y,carpet+cover) for y in post]
    c=camera_matrix(road,"back",VIEWS[2])
    a=camera_matrix(convert(s.AXIS),"back",VIEWS[2])
    b=camera_matrix(convert(s.AIR),"back",VIEWS[1])
    p=camera_matrix(convert(s.EYE),"back",VIEWS[0])
    d=camera_matrix(sky,"floor",VIEWS[3])
    l=camera_matrix(sky,"left",SKY)
    r=camera_matrix(sky,"right",SKY)
    f=camera_matrix(sky,"front",SKY)
    e=camera_matrix(sky,"back",SKY)
    h=camera_matrix(park,"front",SOUTH)
    w=camera_matrix(road,"front",VIEWS[2])
    o=Observation()
    add=o.add
    pts=o.points
    n=None
    # Anchor the road cube from across the avenue. Do not fit its return
    # separately. The observation weight allows for the parapet thickness.
    pts("road.portal",w,PORTAL,[(521,313),(570,312),(623,312),(675,311),(728,310),(775,309)],1.67)
    pts("road.roof",w,LIP,[(521,271),(775,266)],2.07)
    pts("road.foot",w,FOOT,[(590,373),(710,372)],2.95,True)
    add("prior.eye",road[2]-GROUND-1.54,.151)
    add("prior.centre",road[0]-86.9,3.12)
    # The corner seen from the sky is above the column edge. Its base
    # projects slightly to the right because of a reveal and bevel.
    corner=[(west,inner,top),(west,inner,carpet)]
    pts("high.corner",a,corner,[(311,298),(318,861)],2.95)
    pts("road.corner",c,corner,[(411,n),(406,439)],4.1)
    unit=camera_matrix(road,"back",(320.,320.,320.))
    pts("road.cornice",unit,[(west,inner,top)],[(204,83)],1.72)
    pts("float.corner",b,corner,[(512,142),(512,296)],8.8)
    pts("hold.eye",p,corner,[(545,172),(545,365)],4.,True)
    flank=[(south,edge,low),(south,outer,low),(south,outer,carpet)]
    pts("high.south",a,flank,[(726,375),(929,375),(929,639)],2.38)
    pts("road.south",c,flank[:2],[(765,177),(958,182)],2.35)
    pts("float.south",b,flank,[(633,152),(720,153),(720,257)],9.5,True)
    pts("hold.south",p,flank,[(692,227),(792,227),(n,n)],7.,True)
    pts("high.open",a,arch_pts,[(492,607),(551,607),(644,606),(702,606)],2.4)
    pts("high.feet",a,base_pts,[(492,655),(551,658),(644,657),(702,652)],3.9)
    pts("road.open",c,arch_pts,[(534,378),(590,379),(681,380),(737,382)],2.24)
    pts("road.feet",c,base_pts,[(534,427),(590,428),(681,429),(737,430)],2.8)
    pts("float.open",b,arch_pts,[(538,245),(561,245),(599,245),(622,245)],7.4,True)
    for k,m,obs in (("high",a,[(462,479),(735,477)]),("road",c,[(506,253),(769,257)])):
        pts(k+".crown",m,[(bridge,y,rim) for y in (inner,edge)],obs,2.5)
    add("prior.apron",carpet-GROUND,.19)
    add("prior.entrance",cover-.295,.043)
    # Yard. Rear screens have two different roof levels. Compare the
    # down-face corners with the opposing cross-sections along both axes.
    lawn=[(x,y,carpet) for y in (nedge,sedge) for x in (rear,back)]
    pts("sky.lawn",d,lawn,[(220,241),(923,184),(255,747),(968,687)],5.6)
    add("prior.lawn",np.array([nedge-inner+.67,sedge-edge-.67]),.41)
    add("prior.court",np.array([rear-bridge-8.25,back-rear-27.18,end-back-13.05]),1.62)
    pts("sky.railing",l,[(rear,y,eave) for y in (edge,inner)],[(78,503),(1040,479)],4.2)
    pts("sky.cover",l,[(anchor,y,elev) for y in (edge,inner)],[(193,440),(904,426)],4.45)
    pts("sky.gallery",l,[(rear,y,rim) for y in (edge,inner)],[(78,620),(1040,580)],5.45)
    pts("sky.east",r,[(back,y,roof) for y in (inner,edge)],[(59,506),(736,478)],4.24)
    pts("sky.far",r,[(end,y,roof+.18) for y in (inner,edge)],[(263,395),(631,381)],5.34)
    def line(label,m,i,j,us,vs,sig=2.9,hold=False):
        p0,p1=project(m,[i,j])
        y=p0[1]+(np.array(us)-p0[0])*(p1[1]-p0[1])/(p1[0]-p0[0])
        add(label,y-vs,sig,hold)
    line("sky.main",f,(west,inner,top),(end,inner,top),[60,585,996],[132,151,163],5.05)
    line("sky.left",l,(west,inner,top),(anchor,inner,top),[654,864,1044],[228,173,140],5.05)
    line("sky.right",r,(end,inner,top),(back,inner,top),[256,186,43],[219,207,177],5.05)
    pts("hold.vision",r,[(end,inner,top)],[(263,219)],4.55,True)
    line("sky.south",e,(south,edge,low),(end,edge,low),[58,571,973],[209,213,217],3.7)
    pts("sky.portal",l,PORTAL,[(445,310),(462,310),(488,310),(510,310),(534,310),(548,310)],3.35)
    pts("sky.work",l,LIP,[(445,295),(547,294)],3.9)
    pts("sky.hold",l,FOOT,[(474,335),(521,335)],3.9,True)
    pts("high.eave",a,[(anchor,y,elev) for y in (inner,edge)],[(474,442),(724,440)],4.95)
    pts("road.eave",c,[(anchor,y,elev) for y in (inner,edge)],[(518,235),(762,241)],4.33)
    # Independent south-facing elevation from the southeast park. The far
    # eastern corner is approximate where the service core hides the edge.
    pts("park.high",h,[(west,inner,top),(long_end,inner,top),(west,inner,carpet)],
        [(216,261),(982,263),(216,508)],3.35)
    pts("park.low",h,[(south,outer,low),(end,outer,low),(south,outer,carpet),(end,outer,carpet)],
        [(396,312),(1157,317),(396,n),(1158,n)],4.7)
    pts("hold.foot",h,[(south,outer,carpet),(end,outer,carpet)],[(396,701),(1158,703)],11.,True)
    add("prior.park",park[3],2.)
    add("prior.height",np.array([top-carpet-25.1,low-carpet-21.56]),.85)
    add("prior.eave",elev-eave-.51,.216)
    return o

# In the 1-23 entry image a central crop from level 4 starts at x=1705,
# y=2295. Sample several columns on both sides of each handrail. The
# uppermost bright edge is much fainter than the lower group.
NOSES=(196.,183.5,171.,159.,147.,135.,124.,113.,102.,92.,81.,71.,61.,51.,40.)
LAB=station("lab")+("face bottom top beam upper center start going rise span "
                     "north block high tower tower_top grade").split()
SEED=[90.,-44.,-.55,87.,-3.8,-.8,122.8,30.5,59.,3.4,12.5,44.7,118.,.31,.146,11.46,
      93.,121.,17.9,28.75,26.9,-2.02]
MIN=[82.,-53.,-1.,81.,-9.,-4.,118.,27.,52.,1.7,10.,39.,111.,.22,.107,9.55,
     86.,115.,14.1,26.,24.,-2.43]
MAX=[96.,-35.,.15,94.,2.,3.,129.,35.,65.,5.1,16.,51.,123.,.408,.184,14.32,
     103.,126.,20.8,34.,30.,-1.6]


def laboratory(t,main,shift=False):
    road=t[:6]
    (x,b,a,h,z,c,foot,run,rise,half,north,block,high,tower,toit,g)=t[6:22]
    correction=t[-1] if shift else 0.
    west,inner,top=main[18:21]
    e=camera_matrix(road,"front",(640,384+correction,640))
    side=[camera_matrix(road,j,(640,384+correction,640)) for j in ("right","left")]
    m=camera_matrix(convert(s.AIR),"back",VIEWS[1])
    r=camera_matrix(grid(AVENUE),"back",RETURN)
    o=Observation()
    pts=o.points
    add=o.add
    na=None
    # 1-23. Keep a single pose on all the faces of its cube.
    q=[(x,y,k) for k in (z,h) for y in (a,b)]
    pts("door.girder",e,q,[(395,88),(970,81),(399,268),(968,267)],1.8)
    pts("float.girder",m,q,[(248,202),(400,201),(248,254),(400,254)],3.1)
    # The return from the star is independent, the northern wing partly masks the sign.
    pts("hold.return",r,q,[(na,218),(384,217),(na,302),(384,287)],12.,True)
    upper=g+15*rise
    lip=foot+14*run
    pts("door.columns",e,[(x,c+k*.125*(a-b),w) for k in (1,-1) for w in (h,upper)],
        [(606,na),(605,326),(747,na),(748,326)],2.38)
    pts("door.width",e,[(x1,c+k*half,h1) for x1,h1 in ((foot,g),(lip,upper)) for k in (1,-1)],
        [(418,370),(956,370),(453,326),(917,326)],4.2)
    pts("door.rails",e,[(x1,c+k*half*.3333,h1) for x1,h1 in ((foot,g),(lip,upper)) for k in (1,-1)],
        [(590,na),(774,na),(600,na),(759,na)],5.8,True)
    legs=[(foot+run*i,c,g+rise*(i+1)) for i in range(15)]
    # Evaluate at the observed centre line x=685.4 in the half-size crop.
    uv=[project(e,[(x1,c+side*half,z1) for x1,_,z1 in legs]) for side in (-1,1)]
    rows=uv[0][:,1]+(uv[1][:,1]-uv[0][:,1])*(685.4-uv[0][:,0])/(uv[1][:,0]-uv[0][:,0])
    add("door.noses",rows*4-384*4+265-np.array(NOSES),1.15)
    add("prior.centre",c-.5*(a+b),.149)
    add("prior.landing",lip-x+.67,.62)
    add("prior.tread",run-.308,.027)
    add("prior.rise",rise-.146,.0096)
    add("prior.grade",g-GROUND,.141)
    add("prior.eye",road[2]-g-1.62,.141)
    # Keep the offset between sighting the gate and the solar monument
    # separate from the error of fitting a common vertical shift.
    for k,v,targets,obs in (("gate",0,GATEPIERS,[(641,305),(641,348),(722,305),(722,348)]),
                            ("star",1,STAR,[(649,352),(649,289)])):
        pts("cross."+k,side[v],[local(*d) for d in targets],obs,4.,not shift)
    if not shift:
        add("prior.position",np.array([road[0]-90.07,road[1]+44.72]),2.04)
        add("prior.bearing",road[3]-87.13,.97)
    add("prior.north",north-93.,3.21)
    add("prior.depth",x-block-2.46,.93)
    add("prior.link",b-tower-.22,.62)
    add("prior.tower",tower-inner-18.71,.93)
    add("prior.width",a-b-28.46,1.65)
    pts("float.north",m,[(block,y,j) for y in (north,a) for j in (high,g)],
        [(68,185),(68,280),(236,185),(236,293)],4.65)
    pts("float.tall",m,[(west,tower,toit),(west,tower,g),(west,tower-4.02,top)],
        [(400,125),(400,294),(425,141)],4.6)
    roadfront=camera_matrix(main[:6],"back",(320.,320.,320.))
    pts("road.tower",roadfront,[(west,tower,toit),(west,tower-4.02,toit),
                                 (west,tower-4.02,top)],[(19,50),(62,51),(64,78)],1.95)
    halfsize=camera_matrix(road,"front",(320.,320.+correction*.5,320.))
    pts("hold.side",halfsize,[(block,a,high),(block,a,g)],[(171,105),(176,313)],6.55,True)
    pts("return.north",r,[(block,north,high),(block,north,g),(block,a,high),
                          (west,tower,toit),(west,tower,g)],
        [(57,153),(57,504),(320,182),(364,112),(364,314)],7.,True)
    return o


def fit(fn,names,seed,lo,hi):
    result=least_squares(lambda v:fn(v).obj(),seed,bounds=(lo,hi),loss="soft_l1",x_scale="jac")
    if not result.success:raise RuntimeError(result.message)
    t=result.x
    if np.any((np.array(hi)-t<1e-5)|(t-np.array(lo)<1e-5)):
        raise ValueError("Inspect active bounds "+str([(k,d) for k,d in zip(names,result.active_mask) if d]))
    return t,dict(cost=round(float(result.cost),4),values=dict(zip(names,np.round(t,6).tolist())),
                  observations=fn(t).stats())


def ridge(t,main,lab):
    # 1-07_b. Recover one checking station from the two eaves on both
    # sides and the gate. Square return elevations remain approximate.
    m=camera_matrix(t,"back",SOUTH)
    west,top,end=main[18],main[20],main[-1]
    north,block,high,tower,toit=lab[16:21]
    o=Observation()
    o.points("north.roof",m,[(block,north,high),(end,north,high+2.69)],[(1016,618),(404,595)],2.41)
    o.points("north.top",m,[(end,tower,top+2.36),(west,tower,top+2.36)],[(434,436),(837,439)],4.8)
    o.points("north.gate",m,[local(*v) for v in GATEPIERS[::2]],[(733,399),(794,401)],4.)
    o.points("hold.tower",m,[(164.,tower,toit+2.55),(149.,tower,toit+2.55)],[(596,421),(676,421)],7.,True)
    o.add("prior.roll",t[5],.32)
    o.add("prior.pitch",t[4],.87)
    return o


def solution():
    main,report=fit(main_block,MAIN,START,LOW,HIGH)
    lab,flat=fit(lambda x:laboratory(x,main),LAB,SEED,MIN,MAX)
    _,common=fit(lambda x:laboratory(x,main,True),LAB+["image_shift"],
                 SEED[:4]+[.05,-.35]+SEED[6:]+[-42.],MIN+[-72.],MAX+[52.])
    _,hill=fit(lambda x:ridge(x,main,lab),station("hill"),[184.,-203.,58.,-.35,-.33,.1],
               [152.,-232.,41.,-12.,-5.,-5.],[203.,-156.,78.,12.,5.,5.])
    return dict(entrance=report,laboratory=flat,common=common,ridge=hill)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("path",type=Path)
    a=p.parse_args()
    result=solution()
    with a.path.open("x") as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    for k,r in result.items():print(k,r["values"])
