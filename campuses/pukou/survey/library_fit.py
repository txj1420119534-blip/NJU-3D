"""Register two panorama stations and the stepped approach to Siyuan.

Camera coordinates are relative to the east end of the south elevation.
Only measurements enter the fit. The survey photographs are not distributed.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hall_fit import project

# 1-19_f at quarter size with first 128 rows removed, 1-09_f at quarter
# size with the top 896 removed. Left faces share orientation and roll.
VIEWS=(("street",(608.,480.),608.),("air",(1056.,160.),1056.))
# Left crops start at (1536,0) and (3072,2048) on faces 2560 and 4224.
LEFT=(((1280-1536)*686/1024,1280*1029/1536,1280*1029/1536),
      ((2112-3072)*772/1152,(2112-2048)*1029/1536,2112*1029/1536))
SLITS=([827,783,739,695,651,606,562,517,472,426,381,335,289,242,193,145,95,45],
       [537,478,421,364,307,251,196,143,90,37])
ROUND=([680,615,558,509,467,430,396,366,337,312,294,278,267,258],
       [752,689,632,580,526,481,439,401,366,334,305,277,250,227,205,183,163,144,130,119,111])
FLIGHTS=(
    ([496,492.5,489,485.75,482.5,479.5,476.5,473.75,471,468.25,465.5,462.75,460.25,457.75,455.25],
     [904.25,891.8,879.2,867.8,855.8,844.5,833.5,822.8,812,801.5,791.5,781.5,772,762.5,753.7]),
    ([451.75,449.5,447.25,445,443,440.75,439,436.75,434.5,433],
     [721.5,713,704.8,696.5,688.5,681,673.2,665.5,658,650.8]),
    ([],[623.4,616.8,610,603.8,597.2,591,584.8,578.5,572.5,566.5]))
NAMES=("gx gs gz gyaw gpitch groll ax ay az ayaw apitch aroll "
       "east high lintel depth lettering tilt interval "
       "post_offset gap front r wall wall_y "
       "slit_offset step low top bend radius "
       "foot run rise pause1 pause2").split()
START=(-24,26.2,1.61,4.,-1.9,0, 9.,35.7,25.1,-6.42,0.,.05,
       11.9,23.2,17.4,64.,5.76,20.18,2.63,
       4.6,9.5,1.5,.802,.77,5.31,
       .58,2.,18.1,21.36,36,59,
       -.3,.36,.139,1.68,1.41)
LOW=(-31,19,1.18,-7,-9,-3, 3,27,17,-13,-4,-4,
     9,17,12.2,51.,3.28,14.,1.87,
     2.,6.45,-2,.46,.43,1.54,
     -.72,1.3,12.51,15,15,18,
     -4,.22,.102,.56,.56)
HIGH=(-14,39,1.94,14,6,3, 19.,45,35,1,3,3,
      17.6,29,21.3,76.,9.49,25.,3.76,
      8.,12.5,5,1.23,1.356,9.73,
      1.54,2.64,21.55,27,60,240,
      2.01,.51,.182,3.5,3.5)


def uv(i,cam,points,left=False):
    _,center,f=VIEWS[i]
    d=(project(cam,points)-320.)/320.
    if not left:return d*f+center
    # Project the very same ray onto the adjoining cube face.
    x,y,w=LEFT[i]
    return (x,y)-w*np.column_stack((np.ones(len(d)),d[:,1]))/d[:,0,None]


def facade(u,east,bend,radius):
    """Arc-length parametrisation from the inside corner. West turns north."""
    t=np.maximum(0.,u-bend)/radius
    return -east-np.minimum(u,bend)-radius*np.sin(t),radius*(1-np.cos(t))


def controls(v):
    (east,high,lintel,depth,letters,topchar,spacing,offset,gap,front,r,wall,wy,
     lip,step,low,top,bend,radius,foot,run,rise,pause1,pause2)=v[12:]
    cams=(v[:6],v[6:12])
    result=[]
    def series(name,a,b,sig,hold=False):
        for k,val in enumerate(np.ravel(a)-np.ravel(np.asarray(b,float))):
            if np.isfinite(val):result.append((name+"."+str(k),float(val),sig,hold))
    def point(name,points,g,a,sig=2.6,hold=False):
        for i,target in enumerate((g,a)):
            if target is None:continue
            series(VIEWS[i][0]+"."+name,uv(i,cams[i],points),target,sig,hold)
    point("edge",[(0,0,high),(-east,0,lintel),(0,0,0)],
          [(1087,29),(837,154),(None,None)],[(909,218),(550,403),(906,912)],2.4)
    point("corner",[(0,0,high*.5)],[(1087,None)],[(907,None)],2.4)
    point("far",[(0,depth,high)],None,[(1080,185)],3.3)
    point("gold",[(-letters,-.088,topchar-spacing*j) for j in range(5)],
          [(965,k)for k in (88,144,202,260,316)],
          [(728,k)for k in (308,393,478,560,644)],3.35)
    poles=-east-offset-np.arange(3)*gap
    # Only the street view sees the join to the soffit. The upper
    # ends are hidden behind the lintel as viewed from the air.
    theta=np.linspace(-np.pi,np.pi,161)
    x=poles[:,None]+r*np.cos(theta)
    y=np.broadcast_to(front+r*np.sin(theta),x.shape)
    base=rise*((y-foot)/run+.5)
    for i,c in enumerate(cams):
        def rings(z):
            points=np.stack([x,y,np.broadcast_to(z,x.shape)],axis=-1).reshape(-1,3)
            return uv(i,c,points).reshape(len(poles),len(theta),2)
        xy=rings(lintel*.5)[:,:,0]
        prefix=VIEWS[i][0]+"."
        series(prefix+"diameter",np.ptp(xy,axis=1),
               ([31,32,34] if not i else [49,52,None]),1.73,True)
        series(prefix+"centre",(xy.min(axis=1)+xy.max(axis=1))/2,
               ([715,508,297] if not i else [450,190,None]),2.2)
        series(prefix+"base",rings(base)[:,:,1].max(axis=1),
               ([468,465,463] if not i else [797,780,None]),3.6)
        if not i:
            series("street.join",rings(lintel)[:,:,1].min(axis=1),[170,165,161],2.9)
    point("fins",[(u+d*wall,wy,15*rise) for u in poles for d in (-.5,.5)],None,
          [(491,725),(512,725),(248,709),(268,709),(16,692),(36,692)],2.8)
    for i,c in enumerate(cams):
        for left,readings in enumerate((SLITS[i],ROUND[i])):
            a=0 if not left else len(SLITS[i])
            lengths=lip+step*np.arange(a,a+len(readings))
            x,y=facade(lengths,east,bend,radius)
            q=uv(i,c,np.c_[x,y,np.full_like(y,(low+top)*.5)],left)
            series(VIEWS[i][0]+(".left" if left else ".slot"),q[:,0],readings,
                   2.45 if left else 1.81)
        # Use the apparent point of tangency of the roof edge directly
        # so sub-metre changes have continuous derivatives.
        dx,dy=c[0]+east+bend,c[1]+radius
        limit=np.arccos(radius/np.hypot(dx,dy))-np.arctan2(dx,dy)
        u=np.array([bend+radius*limit])
        x,y=facade(u,east,bend,radius)
        for key,h,t in (("roof",high,[(251,543),(109,70)]),
                        ("lintel",lintel,[(251,620),(109,180)])):
            q=uv(i,c,np.c_[x,y,np.full_like(x,h)],True)
            j=q[:,0].argmin()
            series(VIEWS[i][0]+".turn_"+key,q[j],t[i],4.73,key=="lintel")
        # Sill and head samples beside the bend check the spacing independently.
        seen=[(1,301,390),(3,374,450),(7,473,531),(11,529,588)] if not i else [
              (1,184,293),(3,164,268),(7,149,229),(11,128,196),(15,120,178)]
        for j,a,b in seen:
            u=lip+step*(len(SLITS[i])+j)
            x,y=facade(u,east,bend,radius)
            q=uv(i,c,[(x,y,top),(x,y,low)],True)
            series(VIEWS[i][0]+".sill_"+str(j),q[:,1],[a,b],3.1,True)
    indices=(0,9,17)
    point("slit",[(-east-lip-step*j,0,h)for j in indices for h in (top,low)],
          [(None,k) for k in (71,134,62,127,52,120)],
          [(None,k) for k in (283,375,274,360,None,None)],2.25)
    # Intersect each projected riser with a fixed vertical scanline.
    # Store the middle of each dark riser band, not an inferred 3D edge.
    base=0
    for j,fl in enumerate(FLIGHTS):
        ii=np.arange(len(fl[1]))+base
        y=foot+run*ii+(pause1 if j>=1 else 0.)+(pause2 if j>=2 else 0.)
        z=rise*(ii+.5)
        lines=np.array([(u,a,b)for a,b in zip(y,z)for u in (-50.,-10.)])
        for i,(samples,x,c) in enumerate(zip(fl,(574,373),cams)):
            if not samples:continue
            p,q=uv(i,c,lines).reshape(-1,2,2).transpose(1,0,2)
            pred=p[:,1]+(q[:,1]-p[:,1])*(x-p[:,0])/(q[:,0]-p[:,0])
            series(VIEWS[i][0]+".treads"+str(j),pred,samples,1.14 if not i else 1.75)
        base+=len(ii)
    for name,a,b,sigma in (("foot",foot,0.,1.),("east_depth",depth,64.2,2.04),
                           ("walking_height",v[2],1.63,.125),("tread",run,.356,.038),
                           ("riser",rise,.144,.013),("blade",wall,.716,.118),
                           ("post_pitch",gap,9.15,1.26)):
        result.append(("scale."+name,float(a-b),sigma,False))
    return result


def solve():
    def residual(v):return [e/s for _,e,s,h in controls(v)if not h]
    res=least_squares(residual,START,bounds=(LOW,HIGH),x_scale="jac",loss="soft_l1",max_nfev=200)
    if not res.success:raise ValueError(res.message)
    return res.x


def report(v,reads,names=NAMES):
    out={"params":dict(zip(names,np.round(v,6))),"stats":{},"priors":{},"pixels":{}}
    for name,e,s,h in reads:
        if name.startswith("scale."):
            out["priors"][name]=round(e,6)
            continue
        key=name.split(".")[0]+("_review" if h else "_fit")
        out["pixels"].setdefault(key,{})[name]=round(e,5)
    for k,row in out["pixels"].items():
        a=np.array(list(row.values()))
        out["stats"][k]=dict(n=len(a),rms=round(float(np.sqrt((a*a).mean())),4),
                              peak=round(float(max(abs(a))),4),worst=max(row,key=lambda p:abs(row[p])))
    return out


if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("output",type=Path)
    opt=cmd.parse_args()
    v=solve()
    doc=report(v,controls(v))
    with opt.output.open("x") as f:json.dump(doc,f,indent=2)
    print(doc["stats"])
