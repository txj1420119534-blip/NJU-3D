"""V271: secondary camera display. Recheck visibility without clearing trees."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE),str(HERE.parent/'film')]
import numpy as np
from geometry import read_model
from check import apply,shaft,tri
from visibility import hits
from photogates import command
from scipy.spatial import cKDTree
from courtfit import image
from scipy.optimize import least_squares
from geometry import SCALE
import hall_frame as m

# Read V271 after cropping to [1300:2960,338:1620] and resizing by 0.8.
# Only the first twelve image points constrain the fixed-eye camera.
GLASS=np.array([[38.,24.],[1229.,30.],[1264.,964.],[68.,987.]])
VIEW=np.array([[277,418],[573,466],[1030,429],
                [388,402],[597,431],[939,408],
                [550,382],[633,393],[768,386],
                [299,454],[498,486],[575,482],
                [176,555],[467,630],[590,621],
                [654,487],[979,461],[724,493],[932,476],[721,582],[934,558]])

def deskew(p=VIEW,ratio=4/3):
    import cv2
    mat=cv2.getPerspectiveTransform(GLASS.astype('f4'),np.array([[0,0],[1200,0],[1200,1200/ratio],[0,1200/ratio]],'f4'))
    q=np.c_[p,np.ones(len(p))]@mat.T
    return q[:,:2]/q[:,2:]

def object_points():
    return np.array([*[(x*w,y*d,z) for w,d,z in m.PROFILES
                          for x,y in [(-.5,-.5),(.5,-.5),(.5,.5)]],
               (m.WY,-m.WX,m.WZ),(m.WV,-m.WX,m.WZ),(m.WV,-20.348,m.WZ),
               (m.HY,-m.HX,m.DECK),(m.HV,-m.HX,m.DECK),(m.HV,-19.94,m.DECK),
               (27.621,-16.42,17.201),(27.621,16.42,17.201),
               (26.813,-11.519,16.866),(26.813,11.519,16.866),
               (26.813,-11.519,9.547),(26.813,11.519,9.547)])
def loc(u,v):return np.subtract([u,v],m.CENTRE)*[SCALE,-SCALE]


def ctrl(t):return m.CENTRE+t[:2]/np.array([SCALE,-SCALE])


def solve(form=0,ratio=4./3.,eye=(951.,828.,46.9)):
    x,y=loc(*eye[:2]);z=eye[2]
    frames=object_points()
    a=np.array([x,y,z,163.,-5.1,3368.,600.,600/ratio,.0])
    scale=np.r_[[.000001]*3 if form==1 else ([163.,210.,12.] if form==0 else [476.,440.,124.]),
                51.,7.,2040.,9.,9.,.039]
    target=deskew(ratio=ratio)
    def cost(t):
        e=(image(t,frames)-target)
        w=np.array([6.,3.6,6.,4.,4.,7.,5.,4.,6.,8.,9.,9.,13.,14.,18.,8.,8.,8.,7.,6.,7.])
        return np.r_[(t-a)/scale,(e[:12]/w[:12,None]).ravel()]
    t=least_squares(cost,a,loss="soft_l1",f_scale=1.49,x_scale=scale,
                    bounds=([82.,-645.,15.,81.,-22.,755.,550.,376.,-.159],
                            [719.,-5.,244.,195.,7.,11964.,660.,532.,.159])).x
    d=image(t,frames)-target
    return t,ctrl(t),np.sqrt(np.mean((d*d).sum(axis=1))),d


def stats(e):
    def rms(x):return float(np.sqrt((x*x).sum()/len(x)))
    return dict(roof_wing=rms(e[:12]),parapet_as_slab=rms(e[12:15]),
                east=rms(e[15:]),window=rms(e[17:]),errors=e.round(3).tolist())


def run(model,out=None,tool=None,spp=4):
    from geometry import Scene
    from forumfit import render
    scene,read=read_model(model)
    parts={p['key']:p for p in scene['parts']}
    def mesh(name):
        v,f,_,inst=read(parts[name])
        assert len(inst)==1
        return apply(v.astype('f8'),inst[0]),f
    actual=[]
    targets=np.array([m.point(*p) for p in object_points()])
    # Do not substitute stair treads, glazing or eaves for one another.
    for key,points in zip(['hall_roof','hall_wings','hall_foyer'],
                          [targets[:9],targets[9:15],targets[15:]]):
        v,_=mesh(key)
        d,j=cKDTree(v).query(points)
        print(key,d.round(3))
        assert d.max()<.024
        actual.extend(v[j])
    v,f=mesh('zhuangli')
    a,b=np.array([m.point(*pose[:3]) for _,_,_,pose in m.PHONES])[:,:2].T
    ground=shaft(v[tri(f)],(min(a)-2,min(b)-2,max(a)+2,max(b)+2))
    # Back-project the measured mesh anchors to the unrotated local axes.
    o=np.array(m.point(0,0,0))
    basis=np.array([m.point(*q) for q in np.eye(3)])-o
    local=(np.array(actual)-o)@basis.T
    info=dict(snap_m=np.linalg.norm(actual-targets,axis=1).tolist(),alternatives=[])
    for form in (0,2):
        t,u,_,e=solve(form)
        info['alternatives'].append(dict(uv=u.tolist(),pose=t.tolist(),**stats(e)))
    s=Scene()
    m.screen_views(s,True)
    for key,_,eye,pose in m.PHONES:
        t,u,_,e=solve(1,eye=eye)
        assert np.max(np.abs(t-pose))<.0004
        camera=s.cameras[key]
        xyz=m.point(*pose[:3])
        assert np.linalg.norm(np.subtract(camera['eye'],xyz))<.0002
        if key in ('High54','High56'):
            q=scene['cameras'][key]
            for k in ('eye','target','offset','lens','roll'):
                assert np.allclose(camera[k],q[k],atol=.000005)
        oc=hits(scene,read,xyz,actual,pad=.36)
        hidden=[(i,d['part'],float(d['foreground_m'])) for i,d in enumerate(oc) if d['blocked']]
        trial=stats(image(t,local)-deskew())
        height=float(xyz[2]-ground(*xyz[:2])[-1])
        # Aspect is uncertain. Refit camera and keep the 5:4 solution separate.
        trial.update(at_anchors=stats(e),alt_ratio=stats(solve(1,1.25,eye)[3]),
                     hidden=hidden,eye_over_terrain_m=height)
        info[key]=trial
        print(key,round(height,2),round(trial['roof_wing'],2),round(trial['east'],2),
              len(hidden),sorted({v[1] for v in hidden}))
        if tool and out:render(tool,model,scene,out,key,camera,800,450,spp)
    assert info['High56']['roof_wing']<9 and info['High56']['window']<7
    return info


if __name__=='__main__':
    command(run)
