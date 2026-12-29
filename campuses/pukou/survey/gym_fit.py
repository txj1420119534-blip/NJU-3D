"""Project the arched roof and entrance onto two NJU cube faces.

Independent of imagery at runtime. All coordinates label survey crops, with
the ground camera extended by a band above its working frame.
"""
import argparse
from pathlib import Path
import sys
import json
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from hall_fit import project
import vault

WALL=vault.WALL  # conditional on the long sides of OSM w89782162
NAMES=("eye_x eye_s eye_z eye_heading eye_pitch eye_roll "
       "air_x air_s air_z air_heading air_pitch air_roll "
       "radius_x crown spring soffit overhang length "
       "core edge top lintel sill wing_inside wing_outside wing_depth wing_height "
       "canopy canopy_depth canopy_height pillar eave_reach inset lip bevel").split()
INITIAL=(12,48,1.65,-22,-1,0, 2,89,53,-5,-1,1,
         26.34,20.02,6.21,1.76,3.1,76.2,
         3.37,16.65,16.2,13.16,9.51,8.9,23.9,6.85,4.27,
         5.91,5.97,4.96,3.51,3.1,3.22,.64,.3)
MIN=(-1,27,.94,-38,-8,-6, -22,37,23,-14,-10,-8,
     22.9,16.2,4.13,.57,.6,59.,
     2.37,13.84,13.4,10.6,7.5,6.21,21.,3.7,3.41,
     3.85,3.65,3.66,2.36,-1.,1.1,-.1,0.)
MAX=(36,83,2.8,7,8,6, 26,131,87,16,10,8,
     30.2,26.5,14.5,4.6,11.02,85.,
     5.2,19.7,20.9,17.4,13.9,13.,29.5,11.06,6.93,
     8.01,10.,7.41,5.77,11.,5.1,2.32,1.9)
# Centre on a 90-degree square face, focal in pixels in the working crop.
VIEWS=[("eye",(384.,384.),960.),("air",(416.,-96.),1056.)]


def curve(w,h,b,x):
    sag=h-b
    r=(w*w+sag*sag)/(2*sag)
    return h+np.sqrt(np.maximum(0,r*r-x*x))-r


def residuals(v):
    (w,h,b,depth,over,length,core,edge,top,lintel,sill,xi,xo,
     orth,z,can,reach,level,pillar,eave,inset,lip,bevel)=v[12:]
    out=[]
    def read(key,points,ground,air,sigma=3.3,hold=False):
        for (name,centre,lens),cam,target in zip(VIEWS,(v[:6],v[6:12]),(ground,air)):
            if target is None:continue
            u=(project(cam,points)-320.)*(lens/320)+centre
            t=np.asarray(target,dtype=float)
            if t.shape!=u.shape:raise ValueError(key)
            diff=(u-t).ravel()
            for j,a in enumerate(diff):
                if np.isfinite(a):out.append((name+"."+key+"."+str(j),float(a),sigma,hold))
    read("eave",[(-w,-eave,b),(w,-eave,b)],[(None,None),(919,175)],[(172,444),(815,461)],3.1)
    read("inner",[(-w+inset,-eave+bevel,b-lip),(w-inset,-eave+bevel,b-lip)],
         [(None,None),(840,194)],[(218,450),(764,462)],4.3)
    read("base",[(-WALL,0,4.38),(WALL,0,4.38)],
        [(None,None),(857,None)],[(219,None),(763,None)],4.2)
    for key,pairs,dt in (
            ("upper",[
                [(255,96),(294,57),(333,30),(372,11),(411,-3),(450,-13),
                 (489,-17),(528,-18),(567,-16),(606,-10),(645,0),(684,14),
                 (723,30),(762,50),(801,76),(840,104),(879,140),(907,169)],
                [(177,435),(203,405),(246,374),(300,349),(363,328),
                 (422,316),(485,311),(541,315),(599,326),(670,346),
                 (724,374),(771,406),(800,439)]],0.),
            ("soffit",[
                [(292,119),(334,90),(395,66),(449,51),(506,45),
                 (566,48),(625,58),(679,78),(734,105),(795,150),(837,194)],
                [(211,450),(274,395),(354,363),(417,350),(481,344),(562,351),
                 (637,373),(714,409),(767,462)]],depth),
            ("north",[[],[(330,167),(365,137),(423,114),(466,106),(515,110),(570,125),(612,148)]],0.)):
        # Measure each apparent contour at the same image abscissa. Both
        # sides of the open roof are on the same circular directrix.
        span=w-inset if dt else w
        xs=np.linspace(-span,span,321)
        section=curve(span,h-dt,b-lip if dt else b,xs)
        reach0=over+(eave-over)*(xs/span)**2-(bevel if dt else 0)
        xyz=np.column_stack((xs,length-2*over+reach0 if key=="north" else -reach0,section))
        for (name,centre,lens),cam,pts in zip(VIEWS,(v[:6],v[6:12]),pairs):
            if not pts:continue
            uv=(project(cam,xyz)-320.)*(lens/320)+centre
            if key!="soffit":
                # A point at X=0 does not project to the highest pixel in
                # perspective. Interpolate around the apparent apex.
                j=np.argmin(uv[:,1])
                if j==0 or j==len(xs)-1:raise ValueError("cropped apex")
                a,b0,c=np.polyfit(*uv[j-1:j+2].T,2)
                u=-b0/(2*a)
                tx,ty=((472,106) if key=="north" else
                       (515,-19) if name=="eye" else (487,311))
                for axis,diff in enumerate((u-tx,a*u*u+b0*u+c-ty)):
                    out.append((name+"."+key+"_apex."+str(axis),float(diff),7.,True))
            for j,(u,t) in enumerate(pts):
                if (key=="upper" and abs(u-tx)<63) or (key=="north" and abs(u-tx)<50):
                    continue
                d=np.interp(u,uv[:,0],uv[:,1])-t
                out.append((name+"."+key+"."+str(j),float(d),
                            3.04 if key=="upper" else 5.1,False))
    read("core",[(q*core,-.19,top) for q in (-1,1)]+[(q*core,-.19,sill-2.17) for q in (-1,1)],
         [(445,148),(535,136),(445,256),(535,250)],
         [(445,357),(533,359),(445,460),(533,463)])
    read("piers",[(q*core,-.2,.414)for q in (-1,1)],[(None,None)]*2,
         [(442,None),(534,None)],3.9,True)
    read("windows",[(x,-.13,z0)for z0 in (lintel,sill)for x in (-edge,-core-.64,core+.64,edge)],
         [(303,192),(432,177),(544,166),(725,148),(303,234),(432,224),(544,215),(725,202)],
         [(298,390),(438,393),(540,397),(681,400),(298,429),(438,434),(540,435),(681,438)])
    read("mullions",[(q*(edge+core+.64)/2,-.23,lintel)for q in (-1,1)],
         [(363,185),(629,159)],[(369,392),(610,398)],3.4,True)
    read("doors",[(q*x,-orth,h0) for h0 in (z,0)for q,x in ((-1,xo),(-1,xi),(1,xi),(1,xo))],
         [(None,None),(331,299),(600,291),(966,273),(None,None),(333,367),(602,375),(967,379)],
         [(None,None),(365,522),(613,536),(850,545),(None,None),(365,593),(613,601),(850,609)],4.5)
    read("wings",[(q*xi,-.13,z)for q in (-1,1)],
         [(366,302),(None,None)],[(372,491),(606,501)],4.)
    read("canopy",[(q*can,-reach,level) for q in (-1,1)],
         [(375,289),(526,285)],[(419,531),(558,535)],3.7)
    read("pillars",[(q*pillar,-reach+vault.PILLAR_OFFSET,vault.FLOOR)for q in (-1,1)],
         [(405,366),(519,368)],[(440,577),(538,581)],3.3)
    return out


def solve(fixed=None):
    def cost(x):
        v=x if fixed is None else np.r_[x,fixed]
        rows=[d/s for k,d,s,test in residuals(v) if not test]
        priors=[(v[2]-1.64)/.17,v[5]/.85,v[11]/1.5,v[10]/2.5,
                (v[12]-26.28)/1.75,(v[16]-4.5)/3.1,(v[17]-76.5)/4.8,
                (v[25]-6.7)/2.33,(v[26]-4.5)/1.2,(v[27]-5.38)/.87,
                (v[31]-v[16])/1.5,(v[32]-3.4)/1.03,(v[33]-.64)/.58,v[34]/.88]
        return np.r_[rows,priors]
    n=len(INITIAL) if fixed is None else 12
    s=least_squares(cost,INITIAL[:n],bounds=(MIN[:n],MAX[:n]),loss="soft_l1",f_scale=2,max_nfev=500)
    if not s.success:raise ValueError(s.message)
    return s.x if fixed is None else np.r_[s.x,fixed]


def describe(v):
    values={k:round(float(z),6) for k,z in zip(NAMES,v)}
    report=dict(values=values)
    residual=residuals(v)
    for key,hold in (("eye",False),("air",False),("eye",True),("air",True)):
        errors={k:round(d,3) for k,d,s,test in residual if test==hold and k.startswith(key+".")}
        report[key+("_test" if hold else "")]=dict(rms=round(float(np.mean(np.square(list(errors.values())))**.5),3),
                                                   n=len(errors),px=errors)
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    options=parser.parse_args()
    data=dict(free=describe(solve()),
              model=describe(np.array([*vault.EYE,*vault.AIR,*vault.measures()])))
    for inner in (False,True):
        x,y,z=np.array([vault.arc(u,inner) for u in np.linspace(-1,1,51)]).T
        w,h,b=abs(x[0]),z[25],z[0]
        np.testing.assert_allclose(curve(w,h,b,x),z,atol=1e-8)
    with options.out.open("x") as f:json.dump(data,f,indent=2)
    for k,r in data.items():print(k,*[(j,p["rms"]) for j,p in r.items() if j!="values"])
