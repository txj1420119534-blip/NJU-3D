"""Register the inner court without assuming stairs through the middle wall."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import project,camera_matrix,VIEWS

NAMES=("cx cv cz ch cp cr inside rear narrow roof lawn monument position dais "
       "lip canopy offset post bridge rail balcony "
       "window spacing w_top w_low side1 side2").split()
START=(-.44,18.3,2.86,-.7,-.3,0., 17.8,62.,11.7,15.2,1.09,7.45,39.8,3.25,
       12.,5.38,3.61,.59,4.6,5.05,7.22,
       5.36,7.26,4.86,2.73,16.9,16.42)
LOW=(-2,13.1,2.11,-6,-4,-3,15,53,9.6,13,.28,6,30,2.6,
     8,4.21,2.88,.35,2.83,4.2,6.,
     4.35,6.32,3.78,1.64,15.,15.)
HIGH=(2,23.,3.94,5.,3.,3., 21.,72,14.,17.,1.86,9.77,49.,5.36,
      16,6.39,4.31,.97,7.1,6.83,8.1,
      6.94,8.18,5.9,3.87,20.,20.)


def measures(v,t):
    cx,cv,cz,ch,cp,cr=v[:6]
    cam=(cx,-cv,cz,ch,cp,cr)
    g,b,a=t[:6],t[6:12],t[12:18]
    deck=t[28]*15
    (inside,rear,narrow,roof,lawn,h,pos,dais,lip,canopy,offset,post,bridge,
     rail,cap,w,pitch,high,low,left,right)=v[6:]
    front=camera_matrix(cam,"front",VIEWS[0])
    back=camera_matrix(cam,"back",(640,640,640))
    sou,nor=[camera_matrix(cam,k,VIEWS[0]) for k in ("left","right")]
    ground,air,far=[camera_matrix(c,"front",p) for c,p in zip((g,b,a),VIEWS)]
    rows=[]
    def read(name,d,s,check=False):
        for i,x in enumerate(np.array(d,float).ravel()):
            if np.isfinite(x):rows.append((name+"."+str(i),float(x),s,check))
    def pts(name,m,xyz,uv,s,check=False):
        read(name,project(m,xyz)-np.asarray(uv,float),s,check)
    n=None
    statue=[(0,pos,z) for z in (h,dais,lawn)]
    pts("centre",front,statue,[(665,231),(665,332),(665,430)],1.5)
    pts("east",ground,statue,[(630,323.5),(630,351),(n,n)],1.48)
    # Before/after the narrow central body there are two covered alleys.
    wide=[(x,rear,z) for x in (-inside,inside) for z in (roof-.50,lawn)]
    pts("outer",front,wide,[(411,212),(411,396),(923,211),(924,400)],2.68)
    body=[(x,rear,z) for x in (-narrow,narrow) for z in (roof,lawn)]
    pts("body",front,body,[(495,205),(495,397),(835,205),(835,399)],1.65)
    pts("far",far,wide,[(604,433),(n,n),(750,435),(n,n)],2.94)
    pts("air",air,wide,[(487,199),(n,n),(675,200),(n,n)],2.68)
    # Lines read at the top and bottom of each window. Keep intermediate
    # floors and the outer columns independent of corner measurements.
    q=[(i*pitch+k*w/2,rear,z)for i in (-1,0,1)for k,z in ((-1,high),(1,low))]
    pts("west.windows",front,q,[(513,343),(593,374),(623,343),(706,374),(734,343),(816,375)],2.3)
    pts("west.next",front,[(x,y,z+3.95)for x,y,z in q],
        [(513,287),(593,314),(623,287),(706,314),(734,287),(816,315)],3.5,True)
    # First full bays near the portico. The return windows some distance
    # away are narrower pairs. Do not infer structural posts from every pair.
    for iv,(m,t0,side) in enumerate(((sou,left,-1.),(nor,right,1.))):
        q=[(inside*side,t0+i*pitch+k*w/2,z)for i in range(3)for k,z in ((-1,high),(1,low))]
        refs=([(447,174),(665,239),(706,169),(929,233),(976,164),(1201,230)],
              [(849,183),(660,245),(621,184),(405,244),(368,184),(156,243)])
        pts("wing"+str(iv),m,[(x,y,z+3.95)for x,y,z in q],refs[iv],8.1)
        # Direct floor line read at the centre of both faces.
        pts("yard"+str(iv),m,[(side*inside,cv,lawn+.112)],[(n,435 if not iv else 439)],4.3)
    def corners(xx,half,y,z1,z2):
        return [(x,y,t) for x in (xx+half,xx-half,-xx+half,-xx-half)for t in (z1,z2)]
    pillars=corners(offset,post/2,lip,deck,canopy)
    pts("posts",back,pillars,[(269,n),(269,435),(326,n),(326,435),(1002,n),(1002,422),(1062,n),(1062,422)],2.73)
    pts("porch",back,[(x,lip,z)for x in (offset,0.,-offset)for z in (deck,lawn)],
        [(n,701),(n,801),(n,700),(n,800),(n,698),(n,801)],2.7)
    # Tile soffit tapers into a recessed clerestory, above a deep fascia.
    pts("arms",back,[(x,lip+.38,canopy+1.17)for x in (offset,0.,-offset)],[(n,309),(n,304),(n,300)],12.,True)
    # Second row of columns and opening onto the stair landing.
    pts("middle",back,[(x,bridge,deck)for x in (offset,-offset)],[(494,n),(831,n)],3.8)
    pts("opening",back,[(x,0,deck)for x in (t[18]*.5,-t[18]*.5)],[(548,676),(773,676)],4.)
    pts("balcony",back,[(x,bridge,z)for x in (offset,0.,-offset)for z in (rail,cap)],
        [(n,565),(n,467),(n,563),(n,464),(n,558),(n,460)],3.7)
    pts("roofline",back,[(x,lip-5.37,t[25]) for x in (11.7,-11.7)],[(n,52),(n,18)],22.,True)
    for m,uv,k in ((sou,[(278,437),(278,257)],-1.),(nor,[(1040,425),(1040,267)],1.)):
        pts("return"+str(int(k)),m,[(3*k*offset,lip,z)for z in (deck,canopy)],uv,7.8)
    read("prior.eye",cz-lawn-1.61,.11)
    read("prior.lintel",canopy-5.14,.32)
    read("prior.struct",np.array([pitch,2*offset])-t[18],.45)
    read("prior.window",w-5.47,.33)
    read("prior.front",lip-12.4,1.51)
    read("prior.floor",roof-lawn-14.,.78)
    read("prior.lawn",lawn-1.34,.34)
    return rows


def solve(t):
    def obj(v):return [x/s for _,x,s,h in measures(v,t) if not h]
    fit=least_squares(obj,START,bounds=(LOW,HIGH),x_scale="jac",loss="soft_l1")
    if not fit.success:raise RuntimeError(fit.message)
    rows=measures(fit.x,t)
    groups={}
    for n,x,s,h in rows:groups.setdefault(n.rsplit(".",1)[0],[]).append(x)
    return {"solution":dict(zip(NAMES,np.round(fit.x,6).tolist())),
            "rms":{n:round(float(np.sqrt(np.mean(np.square(d)))),3)for n,d in groups.items()},
            "bound":[n for n,t in zip(NAMES,fit.active_mask) if t],
            "cost":fit.cost,"rows":rows}


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("output",type=Path)
    ap.add_argument("platform",type=Path)
    a=ap.parse_args()
    report=solve(list(json.loads(a.platform.read_text())["solution"].values()))
    a.output.open("x").write(json.dumps(report,indent=1)+"\n")
    for k,d in report.items():
        if k!="rows":print(k,d)
