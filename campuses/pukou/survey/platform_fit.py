"""Joint camera solution for the teaching block and stepped plaza.

Local X north, Y west. Origin at the axis of the outer colonnade, level
with the foot of its main stairs. Distances in metres are estimates.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fields_fit import axes

# Cameras face west. The central avenue 'left' and the plaza 'left'
# are used as the principal views of their respective cubes.
VIEWS=((640,384,640),(528,144,528),(656,400,656),(528,528,528),(640,384,640))
NAMES=("gx gy gz gh gp gr fx fy fz fh fp fr ax ay az ah ap ar "
       "pitch outer pillar width lower upper beam roof foot go rise stair "
       "tile first upper_end lower_start lower_end bottom walk edge").split()
START=(.1,31.,1.62,1.25,-1.4,0., -1.2,33.,23.2,-5.8,.2,0.,
       -.2,82.,22.,-3.3,.5,0.,
       6.77,15.83,.8,7.06,4.69,6.61,8.4,13.55,10.18,.33,.145,7.04,
       1.99,.5,30.1,31.99,43.0,45.9,.142,9.7)
LOW=(-3,20,1.31,-8,-7,-6, -10,21,16,-15,-6,-5, -14,58,13,-14,-6,-5,
     4,11,.43,4,3,4.,6.1,9.7,6.1,.22,.101,4.9,
     1.63,-.65,22,24,31,34,.1,6.6)
HIGH=(3,44,1.93,9,8,5, 10,50,33,2,5,5, 12,110,33,7,7,5,
      9.,22,1.2,9,7.2,9.,12.5,18.,15.,.42,.18,10.1,
      2.35,2.64,38,41,54,57,.18,13.)
# Noses on central verticals, ordered uphill.
MAIN=(412.,407.3,402.5,397.8,393.2,388.85,384.64,380.28,376.4,372.4,
      368.5,364.53,360.9,357.6,354.4)


def basis(camera,face="front"):
    e,r,f,u=axes(camera,False)
    return {"front":(e,r,f,u),"right":(e,-f,r,u),"back":(e,-r,-f,u),
            "left":(e,f,-r,u),"under":(e,-f,-u,r),"floor":(e,r,-u,f)}[face]


def camera_matrix(camera,face,v):
    e,r,f,u=basis(camera,face)
    x,y,a=v
    mat=np.stack([a*r+x*f,y*f-a*u,f])
    return np.column_stack((mat,-mat@e))


def project(matrix,xyz):
    q=np.asarray(xyz)
    b=q@matrix[:,:3].T+matrix[:,3]
    return b[...,:2]/b[...,2,None]


def backproject(camera,face,v,uv,axis,offset):
    e,r,f,u=basis(camera,face)
    x,y,a=v
    d=(np.asarray(uv)-(x,y))/a
    ray=f+d[...,0,None]*r-d[...,1,None]*u
    return e+ray*((offset-e[axis])/ray[...,axis,None])


def demands(v):
    g,b,a=v[:6],v[6:12],v[12:18]
    cams=[camera_matrix(w,side,dims) for (w,side),dims in zip(
        [(g,"front"),(b,"front"),(a,"front"),(b,"under"),(g,"right")],VIEWS)]
    (pitch,outer,col,bay,low,top,beam,h,foot,go,rise,wide,unit,start,
     upper,mid,end,bottom,dz,edge)=v[18:]
    rows=[]
    def add(key,d,s=1.,hold=False):
        for n,val in enumerate(np.asarray(d,float).ravel()):
            if np.isfinite(val):rows.append((key+"."+str(n),float(val),s,hold))
    def pts(k,j,q,obs,s=1.,hold=False):
        add(k,project(cams[j],q)-np.array(obs,float),s,hold)
    def line(k,j,q1,q2,axis,ref,obs,s=1.,hold=False):
        t,u=project(cams[j],q1),project(cams[j],q2)
        ix=1-axis
        d=t[...,axis]+(u[...,axis]-t[...,axis])*(ref-t[...,ix])/(u[...,ix]-t[...,ix])
        add(k,d-obs,s,hold)
    n=None
    deck=15*rise
    tb=-foot+14*go
    # Four internal columns. Separate the jamb edge from the end-wall face.
    xz=[(-outer,0,beam),(-1.5*pitch,0,beam),(-.5*pitch,0,beam),
        (.5*pitch,0,beam),(1.5*pitch,0,beam),(outer,0,beam)]
    pts("eye.open",0,xz,[(294,229),(416,228),(558,228),(699,228),(838,228),(960,228)],1.3)
    pts("float.open",1,xz,[(314,383),(408,388),(520,394),(635,399),(758,404),(870,410)],1.7)
    pts("high.open",2,xz,[(568,491),(614,491),(665,492),(719,492),(770,493),(817,493)],1.65)
    # The roof/plinth corners are independent of the measured openings.
    for idx,lhs,rhs in ((0,(282,122),(965,123)),(1,(312,298),(876,317)),
                        (2,(566,451),(821,453))):
        pts("roof"+str(idx),idx,[(-outer,0,h),(outer,0,h)],[(n,lhs[1]),(n,rhs[1])],1.8)
    posts=[(-pitch*.5-col/2,0,deck),(-pitch*.5+col/2,0,deck),
           (pitch*.5-col/2,0,deck),(pitch*.5+col/2,0,deck)]
    pts("eye.posts",0,posts,[(549,n),(567,n),(690,n),(708,n)],.94)
    pts("float.posts",1,posts,[(512,499),(527,501),(627,506),(643,508)],1.55)
    pts("high.posts",2,posts,[(662,544),(669,544),(715,544),(722,544)],1.22)
    ends=[(x,0,z) for x in (-outer,outer) for z in (low,top)]
    for j,ys in enumerate(([305,264,305,264],[444,407,477,440],[520,504,522,506])):
        pts("balcony"+str(j),j,ends,[(n,y) for y in ys],1.54)
    # Wall cap at the rear of the wings, left out from the objective.
    pts("hold.sill",0,[(-outer+bay,0,deck),(outer-bay,0,deck)],[(408,n),(847,n)],4.,True)
    add("prior.endgap",bay-(outer-1.5*pitch-col/2),.04)
    for j,readings in enumerate(([(n,418),(n,418),(457,355),(807,354.5)],
                                  [(n,n),(n,n),(434,589),(730,613)],
                                  [(635,578),(757,578),(640,553),(750,553)])):
        q=[(x,y,z) for y,z in ((-foot,0),(tb,deck)) for x in (-wide,wide)]
        pts("nose"+str(j),j,q,readings,[1.7,2.5,1.65][j])
    levels=[(-foot+i*go,(i+1)*rise) for i in range(15)]
    line("eye.main",0,[(-wide,y,z) for y,z in levels],[(wide,y,z) for y,z in levels],
         1,626.,MAIN,.72)
    line("float.main",1,[(-wide,y,z) for y,z in levels[-9:]],[(wide,y,z) for y,z in levels[-9:]],
         1,493.,[665,655,646,637,628,618,610,601,593],2.1,True)
    pts("plan.steps",3,[(-wide,-foot,0),(wide,-foot,0)],[(43,640),(75,327)],3.8)
    # Upper pavement intersections. i counts east from the first dark joint.
    def y(i):return -foot-start-unit*i
    def x(i):return (3.5-i)*unit
    # Project lines on a fixed pixel row/column, so perspective cannot change
    # the assumed point along them. Occluded joints are left out.
    for k,row,values in (
        ("1",528,[58,101,145,188,231,274,317,362,405,449,489,532,577,622,663,708]),
        ("2",450,[n,109,154,198,241,282,325,n,n,456,497,540,588,628,670,715]),
        ("3",689,[n,n,n,n,n,258,301,346,387,430,473,516,561,604,646,n])):
        line("grid.e"+k,3,[(-7,y(i),0) for i in range(16)],[(8,y(i),0) for i in range(16)],
             0,row,np.array(values,float),1.36,k=="3")
    for colref,vals in [(132,[338,381,424,469,510,553,598,n,684,727,768]),
                        (440,[369,412,455,499,541,n,629,672,715,756]),
                        (643,[390,n,477,519,560,605,647,n,n,775,820])]:
        line("grid.n"+str(colref),3,[(x(i),-45,0) for i in range(len(vals))],
             [(x(i),-10,0) for i in range(len(vals))],1,colref,np.array(vals,float),1.6,colref==643)
    line("eye.grid",0,[(-7,y(i),0) for i in range(1,9)],[(8,y(i),0) for i in range(1,9)],
         1,610.,[422,428,435,444,457,475,505,550],1.27)
    line("high.grid",2,[(-7,y(i),0) for i in range(16)],[(8,y(i),0) for i in range(16)],
         1,708.,[578,582,587,592,597,603,609,615,621,628,636,644,653,662,672,682],1.33)
    line("eye.rays",0,[(x(i),-27,0) for i in range(10)],[(x(i),-12,0) for i in range(10)],
         0,438.,np.array([n,n,769,674,590,498,407,317,226,140],float),2.)
    # Perspective at the side opening is uncertain. The stair projects into
    # a gap in the coping. Keep this reading separate from the solved grid.
    line("side.check",4,[(edge,-42.,0)],[(edge,-13.,0)],1,620.,np.array([475.]),3.,True)
    joints=[(x(j),y(i),0) for i in (10,11) for j in (4,3)]
    add("eyes.down",project(camera_matrix(g,"floor",(320,320,320)),joints)
        -np.array([(89,85),(550,81),(86,536),(552,535)]),7.8)
    back=[(0,y(i),0) for i in range(12,16)]
    check=project(camera_matrix(g,"back",VIEWS[0]),back)
    add("rear.check",check[:,1]-[653,529,475,446],5.,True)
    pts("drop",3,[(edge,y(i),0) for i in (8.77,12.25)],[(453,366),(604,380)],2.64)
    # Two flights toward the avenue. Use a common rise initially.
    for key,yy,zz,ref,ys in (
        ("mid",np.linspace(-foot-upper,-foot-mid,6),[0-i*dz for i in range(6)],638,
         [683,687,691,695,699,703]),
        ("bottom",np.linspace(-foot-end,-foot-bottom,9),[-(6+i)*dz for i in range(9)],638,
         [800,806,812,818,824.7,831.5,838.7,845.6,852.4])):
        count=len(ys)
        line(key,2,list(zip([-10]*count,yy,zz)),list(zip([9]*count,yy,zz)),1,ref,np.asarray(ys),1.13)
    pts("plan.nose",3,[(edge,-foot-upper,0),(edge,-foot-mid,-6*dz),
                       (edge,-foot-end,-6*dz),(edge,-foot-bottom,-15*dz)],
        [(724,397),(755,402),(983,422),(1008,441)],4.7)
    add("prior.stride",[(mid-upper)/5-.33,(bottom-end)/8-.33],.039)
    add("prior.rise",[rise-.15,dz-.15],.014)
    add("prior.depth",go-.34,.034)
    add("prior.eye",g[2]-1.615,.082)
    add("prior.tiles",unit-2.,.063)
    add("prior.columns",pitch-6.6,.67)
    add("prior.parapet",edge-3.63*unit,.52)
    return rows


def solve():
    def obj(t):
        return [d/s for _,d,s,hold in demands(t) if not hold]
    fit=least_squares(obj,START,bounds=(LOW,HIGH),loss="soft_l1",x_scale="jac",max_nfev=130)
    data=demands(fit.x)
    if not fit.success:raise RuntimeError(fit.message)
    groups={}
    for name,d,s,held in data:groups.setdefault(name.rsplit(".",1)[0],[]).append(d)
    return {"solution":dict(zip(NAMES,np.round(fit.x,6).tolist())),
            "cost":float(fit.cost),"evaluations":fit.nfev,
            "opposed_faces":diagnostic(),
            "bound":[n for n,t in zip(NAMES,fit.active_mask) if t],
            "rms":{k:round(float(np.sqrt(np.mean(np.square(vals)))),3) for k,vals in groups.items()},
            "rows":data}


def diagnostic():
    """Extrapolate the horizon on opposing faces from equal grid intervals.

    For a single plane with equal spacing, successive intersections on one
    line have coordinates A+B/(j+C) by perspective division. The opposite
    vanishing directions should have complementary rows. This illustrative
    fit is sensitive to the few far joints. It cannot separate a grade
    change from stitching, radial distortion or a missed joint.
    """
    result={}
    for k,readings in (("front",[550,505,475,457,444,435,428,422]),
                       ("back",[653,529,475,446])):
        x=np.arange(len(readings))
        fit=least_squares(lambda p:p[0]+p[1]/(p[2]+x)-readings,(360,500,2.))
        result[k]=dict(vp=float(fit.x[0]),rms=float(np.sqrt(np.mean(fit.fun**2))))
    result["discrepancy_px"]=result["front"]["vp"]+result["back"]["vp"]-768.
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    info=solve()
    ap.parse_args().output.open("x").write(json.dumps(info,indent=1)+"\n")
    for k,v in info.items():
        if k!="rows":print(k,v)
