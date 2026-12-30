"""Reconcile the Shuangtingyuan forecourt with the independent 2-08 station.

Uses numeric readings from 2-02_f and 2-08_d only. Local positive Y
walks into the gatehouse, positive X is the visitor's right (northwest).
Station tuples use the survey convention of distance south in field 2.
"""
from pathlib import Path
from math import sin,cos,radians
import sys
import argparse
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project,backproject
from yuhui_fit import fit,Observation
import century as c
# Original side 5184 from (512,1024), scale .37. 8448 from (3072,3072) at .38.
LENS=(769.6,580.16,959.04)
NADIR=(437.76,437.76,1605.12)
TOP=camera_matrix(c.COMMERCIAL,"floor",NADIR)
PIERS=np.array([-3.,-2.,-1.,1.,2.,3.])
EDGES_F=[(102,21),(326,30),(552,41),(992,57),(1203,65),(1415,74)]
EDGES_D=[(742,1489),(657,1349),(570,1208),(401,933),(316,798),(227,663)]
# Aerial corners in order from the lower nosing left to the upper left.
START=[(897,812),(758,590),(732,613),(869,833)]
MID=[(722,951),(578,715),(506,778),(647,1009)]
# Negative vertical derivatives on three short vertical strips per flight.
# Account for camera roll by computing the row at a specific image column.
LOW={279.:[930.9,860.6,803.3,754.8,711.5],
     752.:[934.2,866.5,810.3,762.9,718.9],
     1232.:[939.1,871.,816.2,768.9,725.6]}
HIGH={571.:[633.4,619.8,607.2,594.2,582.,570.5,559.8,549.5,539.5,529.8,521.,511.3],
      782.:[639.7,626.4,613.8,600.5,588.3,577.2,566.1,555.7,545.4,535.4,526.9,516.9],
      965.:[644.9,631.6,619.,605.7,593.5,582.4,571.3,560.9,550.6,540.6,531.7,521.7]}
INNER={737.:[436.2,442.1,447.7,453.2,459.2,465.1,471.4,477.7,484.,490.6,497.3,504.3,511.3],
       782.:[437.3,443.3,448.8,454.4,460.3,466.2,472.9,478.8,np.nan,491.7,498.4,505.8,512.5]}

NAMES=("x y z rotation camera_x setback eye azimuth tilt roll "
       "lower_centre lower_w lower_t lower_r main_y main_w main_t main_r "
       "facade pitch pier soffit sill lintel crown "
       "inside_y inside_w inside_t inside_r").split()
SEED=np.array([-294.31,-131.99,3.51,135.,-.331,4.21,1.587,.017,-.12,1.151,
               .0,7.354,.30,.141,6.512,7.75,.278,.143,
               12.72,3.582,.513,2.62,4.193,5.947,7.91,17.31,3.47,.292,.154])
SCALE=np.array([1.61,1.61,1.78,3.96,.697,.88,.091,1.573,.631,.584,
                .286,.849,.058,.023,1.127,.89,.046,.018,
                1.55,.431,.129,.285,.429,.449,.768,1.86,.479,.034,.015])


def world(v,u,y,z=0.):
    a=radians(v[3])
    c,s=cos(a),sin(a)
    u,y,z=np.broadcast_arrays(u,y,z)
    return np.stack((v[0]+c*u-s*y,v[1]+s*u+c*y,v[2]+z),axis=-1)


def station(v):
    x,y,z=world(v,v[4],-v[5],v[6])
    return [x,-y,z,v[7]-v[3],v[8],v[9]]


def rungs(n,first,z,w,t,r,centre=0.):
    j=np.arange(n)
    return np.stack([np.c_[np.full(n,centre+sgn*w/2),first+j*t,z+(j+1)*r] for sgn in (-1,1)])


def terms(v,seed=SEED,n=15):
    a=Observation()
    look=camera_matrix(station(v),"front",LENS)
    def xyz(q):return world(v,*np.asarray(q).T)
    def towards(q):return project(look,xyz(q))
    def nose(label,steps,rows,flip,hold):
        left,right=map(towards,steps)
        for i,(x,seen) in enumerate(rows.items()):
            yy=left[:,1]+(right[:,1]-left[:,1])*(x-left[:,0])/(right[:,0]-left[:,0])
            if flip:yy=yy[::-1]
            d=yy[:len(seen)]-seen
            if i==len(rows)-1:
                a.add(label+"_other",d,.97,True)
            else:
                a.add(label+str(i),np.delete(d,hold),.91)
                a.add(label+"_skip"+str(i),d[hold],.91,True)
    def top(label,flight,ref):
        ends=flight[[0,1,1,0],[0,0,-1,-1]]
        q=project(TOP,xyz(ends))-ref
        a.add(label,q[:3],4.26)
        a.add(label+"_hold",q[3],4.5,True)
    lower=rungs(5,0.,0.,v[11],v[12],v[13],v[10])
    main=rungs(12,v[14],5*v[13],*v[15:18])
    deck=5*v[13]+12*v[17]
    inside=rungs(n,v[25],deck,*v[26:29])
    nose("apron",lower,LOW,False,[1])
    nose("main",main,HIGH,False,[2,5,9])
    nose("inner",inside,INNER,True,[4,8])
    top("lower_air",lower,START)
    top("main_air",main,MID)
    pp=world(v,PIERS*v[19],v[18],deck+v[24])
    for m,label,pix,err in [(look,"front",EDGES_F,4.5),(TOP,"roof",EDGES_D,4.1)]:
        d=project(m,pp)-pix
        a.add(label,d[[0,2,3,5]],err)
        a.add(label+"_held",d[[1,4]],err,True)
    front=world(v,[-v[19],v[19]],v[18],deck)
    a.add("feet",project(look,front)[:,0]-[543.,982.],4.67)
    for i,(h,obs) in enumerate([(v[21],[(332,354),(1172,378)]),
                 (v[22],[(338,249),(1188,278)]),(v[23],[(342,136),(1191,166)])]):
        u=2.*v[19]-v[20]*.5
        a.points("level_"+str(i),look,world(v,[-u,u],v[18]+.067,deck+h),obs,5.32)
    # Sides of two exposed flights. Verify the lower flare separately.
    a.points("upper",look,xyz(main[:,-1]),[(482,510),(1062,522)],6.13)
    a.points("start",look,xyz(main[:,0]),[(413,628),(1163,648)],7.32,True)
    a.points("apron_edge",look,xyz(lower[0,-1:]),[(97,707)],14.37,True)
    a.points("upper_inner",look,xyz(inside[:,-1]),[(694,435),(830,439)],4.136)
    a.points("inner_check",look,xyz(inside[:,max(n-13,0)]),[(678,512),(849,515)],5.5,True)
    a.add("prior",(v-seed)/SCALE,1.)
    return a


def solve(eye=1.587,n=15):
    seed=SEED.copy()
    seed[6]=eye
    return fit(lambda v:terms(v,seed,n),NAMES,seed,seed-5.*SCALE,seed+5.*SCALE)

HAND=np.array([[(352.,355.),(387.,164.)],[(711.,363.),(672.,173.)]])
TURNS=np.array([[(352.,233.),(326.,217.),(302.,200.),(277.,184.),
                 (251.,169.),(226.,152.),(201.,136.),(176.,120.)],
                [(701.,240.),(727.,226.),(752.,212.),(778.,199.),
                 (804.,183.),(828.,169.),(854.,154.),(877.,139.)]])
# Outer ends of each exposed slab. The fixed two rail heights are
# hypotheses independent of the nose observations, not surveyed heights.
def detail(v,q):
    m=camera_matrix(station(v),"front",LENS)
    return (project(m,world(v,*np.asarray(q).T))/.37-[1382,857])*.78


def rail(v,n):
    deck=5*v[13]+12*v[17]
    z=np.array([deck+.923,deck+n*v[28]+.893])
    y=np.array([v[25],v[25]+(n-1)*v[27]])
    ends=np.array([detail(v,np.c_[np.full(2,s*v[26]/2),y,z]) for s in (-1,1)])
    return dict(projected=ends.round(2).tolist(),rms=round(float(np.mean((ends-HAND)**2)**.5),2))


def returns(v):
    deck=5*v[13]+12*v[17]
    def loss(p):
        t,r,shift,offset=p
        a=Observation()
        for s,name,uv in zip((-1,1),("east","west"),TURNS):
            k=np.arange(1,9)
            y=np.full(8,v[25]+14*v[27]+offset)
            obs=detail(v,np.c_[s*(v[26]*.5+shift+t*k),y,deck+15*v[28]+r*k])-uv
            a.add(name,obs[[0,2,3,5,6]],3.5)
            a.add(name+"_hold",obs[[1,4,7]],3.5,True)
        a.add("join",[shift/.083,offset/.15],1.)
        a.add("prior",[(t-.282)/.026,(r-v[28])/.012],1.)
        return a
    return fit(loss,["tread","rise","side_shift","front_offset"],
               [.282,.161,.0,.0],[.196,.114,-.33,-.48],[.389,.205,.33,.48])


def record():
    choices={}
    for n in range(13,18):
        v,out=solve(n=n)
        choices[n]=dict(cost=out["cost"],rail=rail(v,n),depth=round(float(v[25]-v[18]),3))
        if n==15:
            primary=out
            primary["station"]=np.round(station(v),6).tolist()
            primary["turns"]=returns(v)[1]
    primary["other_counts"]=choices
    primary["sensitivity"]={str(h):solve(h)[1]["values"] for h in (1.487,1.687)}
    return primary


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    report=record()
    dump(parser.parse_args().out,report)
    print(report["station"],report["turns"]["values"])
    print("Rail sensitivity [px]",{k:d["rail"]["rms"] for k,d in report["other_counts"].items()})
