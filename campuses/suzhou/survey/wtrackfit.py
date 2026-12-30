"""#32 high masts, eighth lane and 110 m straight. V272.70 and V125.
The feet disappear behind the canopy or plants. Use the head centres instead.
"""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply
from civic import xyz
from geometry import GRID,rotate,read_model
from photogates import command
from twofit import metrics
from west_track_frame import BEACON
from courtfit import image
from stand_frame import DX,AIR,FIELD
from west_court_frame import FLIGHT
from scipy.optimize import least_squares

V272=np.array([(1377.64,1044.4),(894.4,286.),(2868.76,929.8),(2242.7,174.85)])
V125=np.array([(1519.9,452.6),(1660.4,258.8),(2054.8,460.1),(2156.9,266.0)])


def field_air(p):
    return image(AIR,np.array(p)+[DX,0.,0.])


def poles(q):
    w,e,a,b,c,d,h=q
    return np.array([(w,a,h),(w,b,h),(e,c,h),(e,d,h)])

def dif(q):
    xyz=poles(q)
    return image(FLIGHT,xyz)-V272,field_air(xyz)-V125

def calibrate():
    base=np.array([-51.,48.,-70.,75.,-70.,75.,29.8])
    def err(q):
        f,v=dif(q)
        f=np.delete(f,1,axis=0)
        v=np.delete(v,2,axis=0)
        return np.r_[(q-base)/[7,7,10,10,10,10,4],f.ravel()/4.,v.ravel()/4.,
                     (q[2]-q[4])/4.,(q[3]-q[5])/5.]
    return least_squares(err,base).x


def geometry(meta,read):
    items={p['key']:p for p in meta['parts']}
    m,_,_,rows=read(items['oval_west_light'])
    # First two rings of the support tube, not the bounding box of its fittings.
    centre=m[16:32].mean(0)
    a,b=rotate(1.,0.,-GRID)
    basis=np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])
    placed=np.array([apply(centre[None],t)[0] for t in rows])
    loc=(placed-xyz(FIELD,0.,0.,0.))@basis
    assert np.linalg.norm(loc-poles(BEACON),axis=1).max()<.00025
    g,f,mat,t=read(items['oval_west_stripe'])
    assert len(t)==1 and np.linalg.norm(t[0][:3]-xyz(FIELD,0.,0.,0.))<.0002
    assert abs(t[0][3]-GRID)<.00001 and t[0][4]==1.
    # Each lane boundary consists of an inner and outer line. Recover
    # radii and tangency stations directly from the stripe mesh.
    lanes=g[:9*386*4].reshape(9,386,4,3)
    inner=lanes[:,:,3,:2]
    outer=lanes[:,:,0,:2]
    tangents=inner[:,[0,192,193,-1],1]
    straight=np.ptp(tangents,axis=1)
    shift=np.sign(inner[:,:,1])*straight[:,None]*.5
    def radius(p):
        return np.hypot(p[:,:,0],p[:,:,1]-shift)
    r=radius(inner)
    assert (np.ptp(r,axis=1)<.0001).all()
    assert max(abs(straight-84.39))<.0001
    assert max(abs(np.diff(r.mean(1))-1.22))<.0001
    assert abs(radius(outer)-r-.05).max()<.0001
    cross=[]
    for y in (-41.708,68.292):
        points=g[(abs(g[:,0]+41.403)<4.912)&(abs(g[:,1]-y)<.026)]
        assert len(points)>=8
        cross.append(float((points[:,1].min()+points[:,1].max())*.5))
    assert abs(cross[1]-cross[0]-110.)<.0001
    return loc,dict(inner=r.mean(1).round(4).tolist(),straight_m=float(straight[0]),
                    nominal_lane1_m=float(2*float(straight[0])+2*np.pi*(float(r[0].mean())+.3)),
                    sprint_m=cross[1]-cross[0])


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    fit=calibrate()
    assert max(abs(fit-BEACON))<.00005
    heads,lanes=geometry(meta,read)
    before=[(x,y,21.05) for x in (-36.83,36.83) for y in (-69.73,69.73)]
    def errors(p):
        return metrics(np.vstack([image(FLIGHT,p)-V272,field_air(p)-V125]),[1,6])
    report=dict(axes=fit.tolist(),original=errors(before),actual=errors(heads),track=lanes)
    print('western masts',report,flush=True)
    assert abs(lanes['nominal_lane1_m']-400.)<.004
    assert report['actual']['fit']<7. and report['actual']['held']<6.6
    return report


if __name__=='__main__':
    command(run)
