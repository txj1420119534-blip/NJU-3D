"""G07 at 6338 x 2381 and V125 at 3840 x 2160.
Cross-check the two measured roof outlines against the serialised scene.
Only the western shore of G07 is treated as a local perspective image.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from geometry import read_model
from terrain import Terrain
from forumfit import project
from courtfit import image
from stand_frame import AIR,ORIGIN
from threefit import rot
from three_frame import PARAM as q,point,I,J,N,OFF,RED,DROP
from lize_frame import PAN,PADS,RETURN_D,daylight
from ring_road import ROT,BASE
from civic import xyz
from lize_pavilion import X as PX,Y as PY,FINIAL
from library_frame import CROWN,ROOF,SPAN,CENTER
from platform_frame import SCREENS
from pufit import hidden
from clubfit import stats
from photogates import command


SCALE=2328./1362
UV=np.array([1012.,1110.])
INIT=np.array([503.,66.,47.,157.,-1.,3464.,3169.,1190.5,0.])
WEIGHT=[102.,40.,13.,13.,6.,915.,821.,184.,.014]
UNC=[3,3,3,3,5,10,9,24,24,23,18,18,18,18,18,18,18,18]


def anchor(place,x,y,z):
    return (*((np.array(xyz(place,x,y,0.)[:2])-BASE)@ROT),z)


def observations():
    # Heights of distant screens / visibility of their corners are less certain.
    data=[
     ((I,-OFF,RED),(33,134)),((I,N,RED),(632,134)),
     ((J,-OFF,RED-DROP),(21,155)),((J,N,RED-DROP),(640,156)),
     ((J,N,0.),(637,277)),((PX,PY,FINIAL),(776,252)),((PX,PY,.02),(777,295)),
     (anchor(CENTER,ROOF/2,-SPAN/2,CROWN),(672,38)),
     (anchor(CENTER,ROOF/2,SPAN/2,CROWN),(887,36)),
     (anchor(CENTER,-ROOF/2,-SPAN/2,CROWN),(653,34))]
    for n,qs in [(17,[(678,97),(711,111),(801,110),(768,96)]),
                 (18,[(835,93),(879,106),(983,104),(936,91)])]:
        x,w,y,d,z,b=SCREENS[n]
        data.extend((anchor(CENTER,x+dx,y+dy,z),v) for (dx,dy),v in
                    zip([(0.,0.),(w,0.),(w,d),(0.,d)],qs))
    return np.array([p for p,v in data]),np.array([v for p,v in data])


def pano(camera,pts):
    return (project(camera[:8],pts,roll=camera[8],trial=True)-UV)/SCALE


def camera():
    pts,obs=observations()
    def residual(x):
        d=(pano(x,pts)-obs)/np.array(UNC)[:,None]
        return np.r_[d.ravel(),(x-INIT)/WEIGHT]
    return least_squares(residual,INIT,loss='soft_l1').x


# Priors in metres, then V125 readings (3350,1229 plus resized 490 to 660),
# G07 (1100,1450 at native resolution). Corners from SW counterclockwise.
D_DATA=[
 ((145,26,165,52,14.), [(0,129,510),(1,333,520),(2,327,424),(3,132,417)],[(1,145,65),(2,375,68),(3,402,45)]),
 ((167,34,178,55,12.),[(0,361,498),(1,469,503),(2,464,440),(3,357,436)],[(1,118,97),(2,357,101),(3,372,85)]),
 ((166.8,61,180.2,84.,12.),[(0,358,404),(1,477,411),(2,477,332),(3,356,327)],[(1,458,102),(2,707,107),(3,710,87)]),
 ((156.,87.,178.,97.,12.),[(1,455,323),(2,453,289),(3,228,277)],[(1,739,103),(2,847,103),(3,839,68)]),
 ((144.,97,156.,106.,16.),[(2,228,244),(3,109,238)],[(1,796,36),(2,862,37),(3,859,24)]),
 ((143.,58,155.,83.,13.),[(0,106,392),(1,224,399),(2,228,319),(3,109,313)],[(1,492,63),(2,714,62),(3,711,52)])]


def points(pads,photo):
    verts,obs=[],[]
    for j,(pad,data) in enumerate(zip(pads,D_DATA)):
        x,y,u,v,h=pad
        if j==1 and photo==1:y+=RETURN_D
        pv=[(x,y,h),(u,y,h),(u,v,h),(x,v,h)]
        for i,xx,yy in data[photo]:
            verts.append(pv[i])
            obs.append((xx,yy))
    return np.array(verts),np.array(obs)


def errors(par):
    cam=par[:9]
    pads=par[9:].reshape(-1,5)
    pts,obs=observations()
    pc=pano(cam,pts)-obs
    pts,obs=points(pads,1)
    v=(image(AIR,rot(pts,q))-[3350.,1229.])*660./490.-obs
    pts,obs=points(pads,2)
    g=project(cam[:8],pts,roll=cam[8],trial=True)-[1100.,1450.]-obs
    return pc,v,g


def joint(dep=510.,alt=73.39):
    """x,z are constrained for the rendered sight line. None = unconstrained."""
    a0=np.array([d[0] for d in D_DATA])
    def residual(x):
        pc,v,g=errors(x)
        reg=(x[9:].reshape(-1,5)-a0)/[.98,5.,.99,5.,2.]
        extra=[]
        for j,tx,ty in [(1,358,228),(2,705,235),(3,845,222)]:
            _,_,x2,y2,_=x[9+j*5:14+j*5]
            u=project(x[:8],np.array([(x2,y2,.48)]),roll=x[8],trial=True)
            extra.extend((u[0]-[1100.+tx,1450.+ty])/8.)
        sightline=[] if dep is None else [(x[0]-dep)/.27,(x[2]-alt)/.081]
        return np.r_[sightline,extra,(pc/np.array(UNC)[:,None]).ravel(),
                     (x[:9]-INIT)/WEIGHT,v.ravel()/3.1,g.ravel()/4.1,reg.ravel()]
    r=least_squares(residual,np.r_[camera(),a0.ravel()],loss='soft_l1')
    return r.x


SIGHT=np.array([[178.,32.,.48],[180.,84.,.48],[156.,97.,.48],
                [151.,135.,.08],[116.,153.,0.],[116.,195.,0.],[143.,211.,0.]])

def margins(camera,t):
    x,y,z=camera[:3]
    out=[]
    for a,b,h in SIGHT:
        ray=[]
        for i in range(0,168,5):
            k=i/(x-a)
            u,v=x-i,y+(b-y)*k
            ray.append(z+(h-z)*k-t.ground(*point(u,v,0.)[:2]))
        out.append(min(ray))
    return np.array(out)


def run(model,out=None,tool=None,spp=4):
    r=joint()
    free=joint(None)
    t=Terrain()
    pieces=np.r_[PAN,np.ravel(PADS)]
    print('G07 plan delta',abs(r-pieces).max(),flush=True)
    assert np.allclose(r,pieces,rtol=0.,atol=.006)
    meta,read=read_model(model)
    part=next(p for p in meta['parts'] if p['key']=='research_3_d')
    verts=read(part)[0]
    tree=cKDTree(verts)
    pc,_,_=errors(pieces)
    result=dict(pose=PAN,unconstrained=free[:9].tolist(),
                ridge=margins(PAN,t).tolist(),near=stats(pc[:5]*SCALE),
                old_ridge=margins(free,t).tolist(),far=stats(pc[5:]*SCALE))
    print('G07 ridge cover',min(result['old_ridge']),min(result['ridge']),flush=True)
    assert min(result['ridge'])>12.
    for j,key,crop in [(1,'ThirdFlightD',(2861.,1255.,931.,523.6875)),
                       (2,'LizeProjection',(1100.,1201.,910.,511.875))]:
        pts,obs=points(PADS,j)
        dist,idx=tree.query(pts)
        actual=rot(verts[idx],q)
        pose=AIR if j==1 else daylight()
        target=np.array([3350.,1229.])+obs*490./660. if j==1 else [1100.,1450.]+obs
        err=stats(image(pose,actual)-target)
        occluded=hidden(meta,read,key,pose,ORIGIN,crop,actual)
        print(key,err['n'],err['rms'],dist.max(),occluded,flush=True)
        assert dist.max()<.0001 and err['rms']<(3.1 if j==1 else 5.6)
        assert not any(k[1].startswith('leaf_grove') for k in occluded)
        result[key]=dict(nearest=dist.tolist(),residual=err,occluded=occluded)
    return result


if __name__=='__main__':
    command(run)
