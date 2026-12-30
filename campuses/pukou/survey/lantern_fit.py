"""Refine station 3-03 across the three adjacent faces and overhead 3_d.

The lamp ties the immediate right turn to the aerial station. The gym
windows and arch are inherited from the P21 front crop. Only measured
pixel coordinates are used here. No panoramas are needed to reproduce it.
"""

import argparse
from pathlib import Path
import sys
import numpy as np
import shapely as sh
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame import dump
from platform_fit import camera_matrix,project
from backcourt_fit import crop
from banks_fit import stats
import banks
import fieldgarden
import gym_fit
import gables
import vault
import inlet

# Lamp base and centre of the cap in a crop of the 4224 down face.
# 3-03 observations use 640 square faces. For the left edge omit
# both uncertain ends, partly beyond the measured length.
K=camera_matrix(*crop(gables.GYM,"floor",4224,2560,512,.74))
AIR=[(778.8,345.2),(871.8,282.6)]
RIGHT=[(399.7,389.2),(407.,177.2)]
FRONT=[(61,369),(120,384),(194,400),(260,414),(335,430),(390,435),(446,436),
       (501,431),(546,422),(580,406),(581,391),(569,371),(556,355),(541,331)]
LEFT=[(59,354),(132,356),(255,356.4),(337,356.6)]
RETURN=[(134,356),(194,374),(270,388),(399,405),(440,407),(471,396),(482,384),(500,343)]


def prior():
    x,s,z,*a=vault.campus(vault.EYE)
    return np.array((x,s,z+banks.drop(-s),*a,-362.062,167.041,3.775,4.473))


def front(camera,hold):
    x,s,z,h,p,r=camera
    u,v,w=vault.ANCHOR
    k=vault.SCALE
    eye=((x-u)/k,(s+v)/k,(z-w)/k,h,p,r)
    state=np.r_[eye,vault.AIR,vault.measures()]
    return np.array([(e,sigma) for key,e,sigma,test in gym_fit.residuals(state)
                     if key.startswith("eye.") and test==hold]).T


def matrix(eye,face):
    return camera_matrix(*crop(eye,face,640,0,0,1.))


def lamp(vec):
    x,y,h,d=vec[6:]
    pts=[(x,y,h),(x,y,h+d)]
    return np.r_[(project(K,pts)-AIR).ravel(),(project(matrix(vec[:6],"right"),pts)-RIGHT).ravel()]


def kerbs(camera):
    # Independently discretise the two curved returns and the low
    # edge of the island. Heights stop at the road, below the stone.
    def compare(k,xy,height,read):
        xyz=[(x,y,banks.PARK+height+banks.drop(y)) for x,y in xy]
        uv=project(matrix(camera,k),xyz)
        return sh.distance(sh.LineString(uv),sh.points(read))
    p=[(-382.23,194.56-31.27*t) for t in np.linspace(0.,1.,11)]
    p.extend((-379.76-2.47*np.sin(t),163.29-2.47*np.cos(t)) for t in np.linspace(np.pi/2,0,25))
    p.extend((-379.76+12.45*t,160.82) for t in np.linspace(0.,1.,60))
    p.extend((-367.31+2.64*np.sin(t),163.46-2.64*np.cos(t)) for t in np.linspace(0,np.pi/2,51))
    p.extend((-364.67,163.46+31.1*t) for t in np.linspace(0.,1.,42))
    side=[(-363.547,y) for y in (181.4,178.2,176.,173.,171.,168.,167.597)]
    side.extend((-362.569-.978*np.cos(t),167.597-.978*np.sin(t)) for t in np.linspace(0.,np.pi/2,21))
    side.extend([(-360.,166.62),(-358.,166.62),(-354.68,166.62)])
    return (compare("front",[vault.place(x,y) for x,y in p],.076,FRONT),
            compare("left",inlet.WEST,.084,LEFT),compare("right",side,.084,RETURN))


def objective(z):
    eye=z[:6]
    e,sigma=front(eye,False)
    f,l,r=kerbs(eye)
    base=banks.PARK+banks.drop(z[7])+inlet.BED
    return np.r_[e/sigma,(eye-prior()[:6])/[2.,2.,.434,1.5,1.1,.928],
                 lamp(z)/[3.,2.5,4.,3.,1.9,1.8,3.,2.],(z[8]-3.775)/.128,
                 (z[9]-4.12)/.728,(eye[2]-3.706-1.444)/.192,
                 (z[8]-base)/.002,(eye[2]-5.162)/.17,
                 f[::2]/4.,r[[2,4,6]]/5.,l[1:3]/3.,max(0.,-363.16-z[6])/.041]


def describe(z):
    e=z[:6]
    f,l,r=kerbs(e)
    return dict(eye=e.tolist(),xyz_height=z[6:].tolist(),facade=stats(front(e,False)[0]/3.),
                hold_facade=stats(front(e,True)[0]/3.),vertical_over=stats(lamp(z)[:4]),
                vertical_right=stats(lamp(z)[4:]),low_edges=[stats(i) for i in (f,l,r)],
                hold_edges=stats(np.r_[f[1::2],r[[0,1,3,5,7]],l[[0,3]]]))


def solve():
    z=least_squares(objective,prior(),max_nfev=220)
    if not z.success:raise RuntimeError(z.message)
    f=fieldgarden
    actual=np.array([*f.EYE,*f.LAMP,banks.PARK+banks.drop(f.LAMP[1])+inlet.BED,f.HEIGHT])
    if max(abs(actual-z.x))>.002:raise ValueError(("Update optical fit",z.x))
    return dict(earlier=describe(prior()),fitted=describe(z.x),built=describe(actual))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("out",type=Path)
    args=cli.parse_args()
    record=solve()
    print(record)
    dump(args.out,record)
