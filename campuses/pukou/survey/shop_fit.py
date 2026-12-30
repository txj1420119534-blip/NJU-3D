"""Independent flights at the east storefront of Shuangtingyuan.

2-02_l from 2624 pixels. Readings in a 148% enlargement of a detail
from (1590,1202). 2-08_d uses the same crop and pose as twin_fit.
"""
from pathlib import Path
import sys
import argparse
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
from frame import dump
from yuhui_fit import fit,Observation
import twin as t
import century as c
import twin_fit as tf
SHOP=(c.COMMERCIAL,"floor",tf.NADIR)
GROUND=(t.EYE,"left",((1312-1024-566)*1.48,(1312-1202)*1.48,1312*1.48))
ROWS=[([181.,375.],np.array([[299.,278.,259.,239.],[312.,291.,271.,251.]])),
      ([401.,555.],np.array([[222.,205.,190.,175.,160.,145.,132.,118.,106.,93.,81.,69.,57.,46.],
                           [np.nan]*6+[136.,122.,108.,94.,82.,69.,58.,47.]]))]
AIR=[[(928,1103),(1079,1131),(1068,1163),(917,1136)],
     [(934,1203),(1054,1227),(1036,1374),(905,1350)]]


def shop_fit(v):
    x,w,ystart,run,first,y2,w2,run2,summit,z0=v
    obs=Observation()
    for i,((xs,seen),dset) in enumerate(zip(ROWS,AIR)):
        n=seen.shape[1]
        j=np.arange(n)
        z=z0+(first-z0)*(j+1)/n if not i else first+(summit-first)*(j+1)/n
        y=ystart-run*j if not i else y2-run2*j
        ends=[np.c_[np.full(n,x+k*(w2 if i else w)/2),y,z] for k in (1,-1)]
        l,r=[project(camera_matrix(*GROUND),p) for p in ends]
        for idx,xc in enumerate(xs):
            res=l[:,1]+(xc-l[:,0])*(r[:,1]-l[:,1])/(r[:,0]-l[:,0])-seen[idx]
            obs.add("nose"+str(i)+str(idx),res,2.7 if i==0 else 1.64,idx==1)
        corners=[ends[1][0],ends[0][0],ends[0][-1],ends[1][-1]]
        obs.add("roof"+str(i),project(camera_matrix(*SHOP),np.array(corners))-dset,4.62)
        obs.add("edge"+str(i),[l[0,0]-(81 if not i else 288),l[-1,0]-(139 if not i else 446)],14.7)
    obs.add("prior",[(z0-t.Z)/.19,(summit-t.DECK)/.178,(first-4.783)/.187,
                     (run-.31)/.038,(run2-.284)/.037],1.)
    return obs


def shop():
    return fit(shop_fit,"x width bottom tread forecourt second width2 tread2 upper base".split(),
        [-286.64,4.42,-142.18,.31,4.783,-145.23,3.97,.284,6.61,4.22],
        [-288.,3.,-144.,.16,4.22,-147.,2.9,.15,6.13,3.74],
        [-285.,6.,-140.,.5,5.33,-143.,5.15,.411,7.1,4.79])



def paving():
    # Spatial frequencies on a plane rectified with TOP at PAD. The
    # two diagonal modes form the black/white alternation of a square.
    K=np.array([[1.35781,1.38603],[1.37325,-1.35472]])
    phase=np.array([-.0255921481,.665418375])
    size=2**-.5/np.linalg.norm(K,axis=1)
    angle=np.arctan2(K[:,1],K[:,0])-np.array([1.,-1.])*np.pi/4
    centre=-np.linalg.solve(K,phase)/2.
    return dict(directions_m=size.tolist(),tile_m=float(size.mean()),
                radians=float(angle.mean()),centre=centre.tolist())


def modes(grey):
    """Optional repeat. 2-08_d 8448 side, grey[3072:,3072:]."""
    from scipy import ndimage
    from scipy.optimize import minimize
    y,x=np.mgrid[1.55:6.45:.012,-7.25:7.25:.012]
    xyz=np.c_[*t.place(x.ravel(),y.ravel()),np.full(x.size,t.PAD)]
    i,j=project(tf.TOP,xyz).T/.38
    q=ndimage.map_coordinates(grey.astype(float),[j,i],order=1).reshape(x.shape)
    sub=np.s_[::5,::5]
    u,v=x[sub],y[sub]
    samples=(q-ndimage.gaussian_filter(q,17))[sub]
    def four(k):
        return np.mean(np.exp(-2j*np.pi*(k[0]*u+k[1]*v))*samples)
    ks=np.array([minimize(lambda k:-abs(four(k)),guess).x
                 for guess in ([1.37,1.37],[1.37,-1.37])])
    return ks,np.array([np.angle(four(k))/np.pi for k in ks])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    v,report=shop()
    report["grid"]=paving()
    print(report["values"],report["grid"])
    dump(parser.parse_args().out,report)
