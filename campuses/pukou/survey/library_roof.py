"""Cross-check the two front elevations against the back of the roof.

Angles and distances are tied through the 3-05 pose of the sports survey.
A third 3-12 camera shares the roof corners with that station. Optical
control points here are numeric position readings in pixels and metres.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
import library_fit as fit
from fields_fit import axes
from fields import MUSIC

# 3-05_b, 3-05_d, 3-05_r at half 4224, upper left of the measured crops.
CROPS={"b":(0.,1536.),"d":(1024.,1536.),"r":(1280.,1536.)}
MUSE=[(232.5,154.5),(322,168.5),(400,181),(503,196.5),(607,212.5),
      (674,222),(709,231),(744,245),(769,270),(786,293),(798,322),
      (804,351),(805,378),(803,411),(797,444)]
# 3-12_r, half 4352, upper left (0,1280). Fine samples at native
# size from (1460,2820). The 16 additional points continue west.
SLITS=[730.+x/2 for x in (667,657,647,636,625,614,602,590,578,565,552,538,524,510,
       494,477,460,443,425,404,384,364,342,319,295,270,242,211,176,135,89,39)]
SLITS.extend([720.,691.,656.,620.,586.,546.,505.,462.,418.,371.,325.,283.,243.,203.,165.,128.])
JAMBS=[(0,215.,None),(4,239.,263.),(7,258.5,284.5),(12,296.,325.),(14,313.5,343.5),
       (19,364.,399.5),(21,387.5,423.),(26,455.,495.5),(30,522.,567.5),(32,556.5,605.),
       (35,605.,658.5),(37,639.5,689.5),(39,666.,716.),(41,688.5,738.),(43,701.,751.),
       (45,704.,755.5),(47,701.,751.)]
TURN=[(1090,168),(1052,205.5),(1030,228.5),(966,298),(862,410.5),(798,473.5),
      (753,505.5),(686,543.5),(605,577.5),(539,601.5),(442,629.),(351,648.5),
      (248,659),(161,658),(106,655.5)]
NAMES=fit.NAMES+"x y z yaw width dx ds dz dh dp dr".split()


def pose05(face):
    e,r,f,u=axes(MUSIC,face=="d")
    if face=="b":r,f=-r,-f
    if face=="r":r,f=-f,r
    return e,r,f,u


def image05(face,points):
    e,r,f,u=pose05(face)
    t=np.asarray(points)-e
    return 1056.-np.array(CROPS[face])+1056.*np.column_stack((t@r,-t@u))/(t@f)[:,None]


def oblique(cam,p):
    return (fit.project(cam,p)-320.)*(1088./320.)+np.array([1088.,-192.])


def global_xyz(placement,q):
    x,y,z,yaw,*_=placement
    a=np.radians(yaw)
    c,s=np.cos(a),np.sin(a)
    return np.asarray(q)@np.array([[c,s,0],[-s,c,0],[0,0,1.]])+[x,y,z]


def nearest(edge,points):
    # Signed perpendicular distance to the nearest chord of the eave.
    chord=np.diff(edge,axis=0)
    d=np.array(points)[:,None,:]-edge[None,:-1,:]
    u=np.einsum("ijk,jk->ij",d,chord)/(chord**2).sum(axis=1)
    delta=d-chord*np.clip(u,0.,1.)[:,:,None]
    k=np.einsum("ijk,ijk->ij",delta,delta).argmin(axis=1)
    xy=delta[np.arange(len(k)),k]
    side=np.sign(chord[k,0]*xy[:,1]-chord[k,1]*xy[:,0])
    return np.where(side==0.,1.,side)*np.linalg.norm(xy,axis=1)


def observations(v):
    data=fit.controls(v[:36])
    (east,high,lintel,depth,letters,topchar,spacing,offset,gap,front,r,wall,wy,
     lip,step,low,top,bend,radius,foot,run,rise,pause1,pause2)=v[12:36]
    x,y,z,angle,width=v[36:41]
    cam=v[41:47]
    def register(name,residuals,sigma,hold=False):
        for j,d in enumerate(np.ravel(residuals)):
            if np.isfinite(d):data.append((name+"."+str(j),float(d),sigma,hold))
    def target(face,pts):return image05(face,global_xyz(v[36:],pts))
    def drone(pts):return oblique(cam,pts)
    corners=[(0.,0.,high),(0.,depth,high),(-width,depth,high)]
    for j,(face,x0,y0) in enumerate([("b",232.5,154.),("r",527.5,257.5),("d",369.,377.)]):
        register("music.corner"+str(j),target(face,[corners[j]])-[x0,y0],3.86)
    register("music.foot",target("d",[(-width,depth,0)])-[296.,189.],9.3,True)
    register("dorm.corner",drone(corners[:2])-[(1090.,168.),(718.,131.)],3.1)
    register("dorm.sign",drone([(-east,0,lintel),(-east,0,0)])-[(1064.,245.),(1064.,360.)],4.2)
    post=[-east-offset-j*gap for j in range(3)]
    footz=rise*((front-foot)/run+.5)
    register("dorm.centre",drone([(xx,front,footz) for xx in post])-
             [(1033.5,375.),(1004.,419.),(968.5,469.5)],3.6)
    s=lip+step*np.arange(len(SLITS))
    u,w=fit.facade(s,east,bend,radius)
    q=drone(np.c_[u,w,np.full_like(s,(low+top)/2)])
    for j,d in enumerate(q[:,0]-np.array(SLITS)):
        register("dorm.slit"+str(j),[d],1.7 if j<32 else 3.1,j%6==2)
    for j,a,b in JAMBS:
        levels=drone([(u[j],w[j],h)for h in (top,low)])[:,1]
        register("dorm.jamb"+str(j),levels-np.array([a,b],float),3.11,j in (4,14,26,37,45))
    # Measure the photographed parapet by distance to a continuous curve.
    s=np.linspace(-east,bend+radius*np.pi*.5,256)
    u,w=fit.facade(s,east,bend,radius)
    roof=np.c_[u,w,np.full_like(w,high)]
    for label,points,q in (("music",MUSE,target("b",roof)),("dorm",TURN,drone(roof))):
        for j,d in enumerate(nearest(q,points)):
            if j:register(label+".arc"+str(j),[d],3.34,j%5==3)
    for label,a,b,sigma in (("east_x",x,-134.49,4.1),("east_y",y,-4.72,5.4),
                             ("level",z,-.94,2.23),("turn",angle,0.,1.23),
                             ("span",width,110.29,4.65),("spring",east+bend+radius,width-1.,2.3)):
        data.append(("scale."+label,float(a-b),sigma,False))
    return data


def solve():
    def residual(v):return [d/s for _,d,s,hold in observations(v) if not hold]
    initial=list(fit.solve())+[-133,-11,-.6,-.25,111.4,-159,47,78,74,-.48,.16]
    low=(*fit.LOW,-149,-25,-7.8,-5,96,-188,24,52,56,-8,-5)
    high=(*fit.HIGH,-118,7,5.,5,133,-120,71,111,99,6,5)
    res=least_squares(residual,initial,bounds=(low,high),x_scale="jac",
                      loss="soft_l1",max_nfev=140)
    if not res.success:raise ValueError(res.message)
    return res.x


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    opt=ap.parse_args()
    v=solve()
    report=fit.report(v,observations(v),NAMES)
    from siyuan import VALUES
    actual=np.array(VALUES)
    report["as_drawn"]=fit.report(actual,observations(actual),NAMES)
    with opt.output.open("x") as f:json.dump(report,f,indent=2)
    print(report["params"])
    print(report["stats"])
