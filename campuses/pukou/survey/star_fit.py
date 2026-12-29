"""Cross-check the star, mast and hall using four camera stations.

All image annotations refer to the research crops described in the notes.
No imagery is needed for the fit. The opposite face of 1-18 stays held out.
"""
from pathlib import Path
import sys
import argparse
import json
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from hall_fit import project
from aster import measures,LAWN,DRONE,AVENUE,EAST
from forecourt import PHOTO,VANTAGE,HEIGHT,GLASS,WEST,OFFSET,SOFFIT
LEFT=-GLASS-WEST
RIGHT=LEFT+50.60
CORNICE=[(x,-OFFSET,HEIGHT) for x in (LEFT,-GLASS,GLASS,RIGHT)]
FACADE=CORNICE+[(x,-OFFSET,SOFFIT) for x in (LEFT,-GLASS,GLASS)]+[(u,0,0) for u in (-GLASS,GLASS)]
VAR="ax as az ah ap ar dx ds dz dh dp dr f ex es ez eh ep er bx bs bz bh bp br x south base radius tip collar mast_x mast_y mast_z".split()
INITIAL=[0,112,-1.51,-.9,2.,0, 0,110,20,-2.,-11.,0,981,
         0,134,14,-4.,-1,0, 68,47,37,-90,-2,0, 0,71,-3.09,7.3,13.86,7.2,-21,34,34]
MIN=[-7,89,-3,-8,-7,-5, -24,76,9,-16,-24,-5,520,
     -16,95,4,-21,-12,-6, 43,15,15,-115,-21,-6, -4,49,-6,4,9,4,-44,-16,16]
MAX=[7,152,.82,9,7,5, 24,180,38,16,-4,5,1800,
     17,197,36,17,15,6, 134,91,78,-65,17,6, 4,92,1,11,20,10,-15,121,56]


def predict(v):
    # name, camera, crop pixels per 640-face pixel, top-left in face,
    # hall corners at the cornice then the soffit then the sill,
    # tip, collar, mast tip and visible extents of the circular base.
    # The lawn's outer rim is partly hidden by low vegetation. Do not
    # treat the ends of the visible chord as a diameter.
    a,d,e,b=v[:6],v[6:13],v[13:19],v[19:25]
    x,s,z,r,h,u,tx,ty,tz=v[25:]
    theta=np.arange(0,2*np.pi,.04)
    disk=np.stack((x+r*np.cos(theta),-s+r*np.sin(theta),z+theta*0),axis=1)
    targets=[[x,-s,z+h],[x,-s,z+u],[tx,ty,tz]]
    scene=np.r_[FACADE,targets,disk]
    values={}
    for name,cam,k,origin,fa,p,rim in (
        ("lawn",a,4.8,(271,220.125),
            [(22,316),(138,315),(359,314),(None,None),(None,None),(138,None),(359,None),
             (None,None),(None,None)],
            [(254,49),(254,319),(38,174)],(None,None,None,607)),
        ("drone",d,1,(0,0),
            [(497,193),(573,194),(715,194),(946,195),(501,289),(575,289),(714,289),(575,311),(714,311)],
            [(684,252),(681,437),(498,29)],(506,859,None,694)),
        ("avenue",e,1408/320,(3584*320/4224,3584*320/4224),
            [(207,196),(299,197),(475,198),(None,None),(207,312),(299,313),(475,314),
             (None,None),(None,341)],
            [(389,227),(389,403),(211,3)],(214,566,None,627)),
        ("east",b,4224*.30/320,(2560*320/4224,5120*320/4224),
            [(1063,267),(1106,308),(1212,412),(None,None),(1063,381),(1106,436),(1212,537),
             (1132,464),(None,560)],
            [(272,367),(273,467),(None,None)],(171,368,None,632)),
        ("back",VANTAGE,4,(256,754/4),[(None,None)]*9,
            [(301,81),(306,310),(None,None)],(None,480,None,545))):
        result=(project(cam,scene,reverse=name=="back")-np.array(origin))*k
        measured=np.array([*fa,*p],float)
        err=result[:12]-measured
        xy=result[12:]
        ring=np.array([xy[:,0].min(),xy[:,0].max(),xy[:,1].min(),xy[:,1].max()])-np.array(rim,float)
        for key,t in (("hall",err[:9]),("star",err[9:11]),("tower",err[11]),("base",ring)):
            values[name+"."+key]=t[np.isfinite(t)]
    values["hall.tower"]=np.array([project(PHOTO,[[tx,ty,HEIGHT+2]])[0,0]-365.])
    return values


def fit(fixed=None):
    def cost(v):
        if fixed is not None:v=np.r_[v,fixed]
        weights=dict(lawn=3,drone=2,avenue=2.6,east=3.5,hall=5.)
        residuals=predict(v)
        rows=[row/weights[key.split(".")[0]] for key,row in residuals.items() if not key.startswith("back")]
        x,s,z,r,h,u,tx,ty,tz=v[25:]
        priors=[x/1.75,(s-71)/7,(z+3.10)/.33,(v[2]+1.55)/.21,
                (v[12]-1020)/240,(v[18]-.1)/.8,v[11]/.8,v[5]/.65]
        return np.concatenate([*rows,priors])
    n=len(INITIAL) if fixed is None else 25
    sol=least_squares(cost,INITIAL[:n],bounds=(MIN[:n],MAX[:n]),loss="soft_l1",f_scale=2.,max_nfev=600)
    if not sol.success:raise ValueError(sol.message)
    return sol.x if fixed is None else np.r_[sol.x,fixed]


def report(v):
    errors=predict(v)
    # Scale to a 640 px cube face or the 1280 x 720 official photo.
    scale=dict(lawn=4.8,drone=1.,avenue=4.4,east=3.96,back=4.,hall=1.)
    rms={}
    for name,k in scale.items():
        e=np.concatenate([p for q,p in errors.items() if q.startswith(name+".")])/k
        object_px=np.r_[errors.get(name+".star",[]),errors.get(name+".base",[])]/k
        rms[name]=dict(rms_px=round(float(np.mean(e**2)**.5),4),components=len(e),
                       monument_px=round(float(np.mean(object_px**2)**.5),4) if len(object_px) else None,
                       monument_components=len(object_px),
                       max_component_px=round(float(np.max(np.abs(e))),3),held_out=name=="back")
    return dict(stations=rms,variables=dict(zip(VAR,v.round(5).tolist())),
                errors={k:q.round(2).tolist() for k,q in errors.items() if len(q)})


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    o=ap.parse_args()
    data={"P18_refit":report(fit((0.,71.,-3.14,7.30,13.86,7.215,-38.,33.,34.95))),
          "free":report(fit()),
          "P19":report(np.r_[LAWN,DRONE,AVENUE,EAST,measures()])}
    with o.out.open("x") as f:json.dump(data,f,indent=2)
    for k,row in data.items():
        print(k,{j:r["rms_px"] for j,r in row["stations"].items()})
