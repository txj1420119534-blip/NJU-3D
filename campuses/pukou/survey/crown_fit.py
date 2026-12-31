"""Hall roof and the two service elevations. See notes/crown.md.

Numeric readings only. Report both the free and the flush stage wall,
and a different panorama used to test the two rooflines. The fitting
assumes the existing P18 shell, so it cannot verify that datum itself.
"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import gables
import siyuan
import upper
import yu
from fields import MUSIC
from forecourt import GLASS,HEIGHT,OFFSET,SOFFIT
from platform_fit import backproject,camera_matrix,project


# Left crop, top crop, scale. Each station is a cubeface with f=width/2.
def image(n,u,v,scale):
    return np.array((n*.5-u,n*.5-v,n*.5))*scale


KG=image(8448,5632,5632,.52)    # 1-07_l
KD=image(8448,1600,5512,.69)    # 1-07_f, end of the low wing
KA=image(8448,0,5120,.51)       # 1-07_f, two roof levels and the east doors
KB=image(8704,3072,4608,.58)    # 3-12_r
KW=image(8448,512,3584,.41)     # 1-09_r
KM=image(8448,5542,5443,.70)    # 3-05_r
KT=image(8704,3686,4801,.72)    # 3-13_r, withheld
KL=image(8448,6144,6144,.61)    # 1-07_l, recess at the south end
KJ=image(8448,782,6444,.98)     # 1-07_f, gallery and door walk
EW,EE,SS,NN,TOP,LED=-17.2,33.4,-OFFSET,82.6,HEIGHT,SOFFIT


def points(v):
    wl,el,sl,nl,zl,wh,eh,sh,nh,zh=v
    return dict(SW=(EW,SS,TOP),SE=(EE,SS,TOP),NW=(EW,NN,TOP),NE=(EE,NN,TOP),
                GW=(-GLASS,SS,TOP),GE=(GLASS,SS,TOP),
                bw=(EW,SS,LED),be=(EE,SS,LED),
                lw=(wl,sl,zl),le=(el,sl,zl),rw=(wl,nl,zl),re=(el,nl,zl),
                hw=(wh,sh,zh),he=(eh,sh,zh),bw2=(wh,nh,zh),be2=(eh,nh,zh))


# G, D and A share one camera. The points bw and be denote the two
# outside corners of the soffit. The glass edges have their own return.
SURVEYS={
 "G":(0,"left",KG,{"SW":(245,195),"GW":(319,268),"GE":(504,450),"SE":(987,918),
 "bw":(244,405),"be":(987,1277),"lw":(628,187),"le":(1297,642)}),
 "D":(0,"front",KD,{"NE":(391,201),"be2":(196,36)}),
 "A":(0,"front",KA,{"hw":(143,367),"he":(702,369),"bw2":(494,227),"be2":(961,225),"re":(840,380)}),
 "B":(1,"right",KB,{"SW":(1077,409),"GW":(1093,397),"GE":(1111,369),"SE":(1143,329),
 "NW":(379,370),"lw":(949,360),"le":(1010,305),"hw":(581,308),"he":(661,270),
 "rw":(518,335),"bw2":(399,297),"be2":(491,261)}),
 "W":(2,"right",KW,{"SW":(1224,416),"GW":(1255,410),"GE":(1312,388),"SE":(1377,368),
 "lw":(1035,353),"le":(1191,334),"hw":(474,317),"he":(705,306),"bw2":(185,313)})
 }
SURVEYS["M"]=(3,"right",KM,{"SW":(1367,414),"NW":(298,327),"SE":(1071,196),
                "lw":(1106,315),"le":(925,173),"hw":(521,229),"he":(436,124),
                "rw":(446,264),"bw2":(241,210),"be2":(188,107)})
C0=np.array([yu.campus(yu.HILL),gables.WINTER,siyuan.campus(siyuan.AIR),MUSIC])
L0=np.array([-7.,22.,11.,61.,17.4,-6.,21.,56.,79.,20.8])
WEIGHTS=np.array([(13,13,6,9,2.1,2.1),(24,24,10,10,2.2,2.2),
                  (18,18,6,9,3,3),(24,24,12,10,2.2,2.2)])
SIGMA=dict(G=5,D=6,A=4,B=3,W=4,M=4)
# The P68 parapet had one level only. Compare the overall extent on
# the held-out face, without inventing corners for an absent riser.
PREVIOUS=(-6.975,21.855,10.91,69.61,17.147)


def offsets(pose,face,k,data,read):
    return (project(camera_matrix(pose,face,k),[data[j] for j in read])
            -np.array(list(read.values())))


def rms(values):
    return round(float(np.sqrt(np.mean(values**2))),5)


def errors(table):
    return {"rms_component_px":rms(np.concatenate(list(table.values()))),
            "views":{s:{"points":len(r),"rms_px":rms(r),
                        "xy":{k:v.round(4).tolist() for k,v in zip(SURVEYS[s][-1],r)}}
                     for s,r in table.items()}}


def solve(flush=False):
    def evaluate(v):
        c=v[:24].reshape(4,6)
        p=points(v[24:])
        return {s:offsets(c[i],face,k,p,d) for s,(i,face,k,d) in SURVEYS.items()}

    def residual(v):
        c=v[:24].reshape(4,6)
        r=[((c-C0)/WEIGHTS).ravel(),(v[24:]-L0)/(6,6,5,10,3,7,7,10,7,4)]
        if flush:r.append(np.array([(v[-2]-NN)/.02]))
        for s,t in evaluate(v).items():r.append((t/SIGMA[s]).ravel())
        return np.concatenate(r)

    fit=least_squares(residual,np.r_[C0.ravel(),L0],loss="soft_l1",x_scale="jac")
    if not fit.success:raise ValueError(fit.message)
    v=fit.x
    return v[:24].reshape(4,6),v[24:],errors(evaluate(v))


# Only points on the unchanged outer envelope enter the 3-13 solve.
FRAME={"SW":(883,190),"SE":(942,132),"NW":(227,163),"GW":(895,181),"GE":(914,161)}
PROFILE={"lw":(762,146),"le":(814,108),"bw2":(235,98),"be2":(309,71)}
BREAK={"rw":(351,129),"hw":(412,103),"he":(477,75)}


def validation(new):
    def err(v,pts,data):
        return offsets(v,"right",KT,pts,data)

    def residual(v):
        return np.r_[(v-upper.AIR)/[18.,18.,7.,5.,1.7,1.7],err(v,points(L0),FRAME).ravel()/2.6]

    fit=least_squares(residual,upper.AIR,x_scale="jac",loss="soft_l1")
    if not fit.success:raise ValueError(fit.message)
    v=fit.x
    old,q=points(PREVIOUS*2),points(new)
    result={}
    for label,corners,obs in (("envelope",q,FRAME),("old",old,PROFILE),
                              ("current",q,PROFILE),("break",q,BREAK)):
        t=err(v,corners,obs)
        result[label]=dict(rms_component_px=rms(t),length_px=np.linalg.norm(t,axis=1).round(3).tolist(),
                           residuals={j:xy.round(4).tolist() for j,xy in zip(obs,t)})
    return v,result


# Additional positions read on the wing planes. Some marks are shared
# between crops at one station. Those readings do not add independent
# baselines to the roof solve.
EAST_A=[(600,850),(649,807),(696,771),(786,695),(824,665),(859,635),
        (894,605),(926,579),(991,526),(1022,496)]
EAST_D=[(14,625),(59,585),(105,550),(149,511),(238,439),(280,402),(323,369)]
WEST_M=[(836,444),(793,439),(760,432),(607,419),(570,415),(532,409),
        (451,401),(407,396),(371,392)]
MARKS={
    "teeth":(0,"left",KG,[(394,269),(426,294),(455,326),(493,355),
                (525,391),(568,428),(607,459),(648,502),(696,548),(749,593),
                (804,641),(864,697)],2,13.54),
    "slot_A":(0,"front",KA,EAST_A,0,EE),
    "slot_D":(0,"front",KD,EAST_D,0,EE),
    "slot_M":(3,"right",KM,WEST_M,0,EW),
    "south_left":(0,"left",KL,[(1048,967),(1286,970),(1048,1153),(1286,1160)],0,EE),
    "south_right":(2,"right",KW,[(1057,494),(1147,495),(925,490),(975,490)],0,EW),
    "west_width":(2,"right",KW,[(694,414),(833,416)],0,EW),
    "west_bay":(1,"right",KB,[(755,394),(843,401)],0,EW),
    "east_bay":(0,"front",KA,[(350,998),(544,856),(547,760)],0,EE),
    "threshold":(0,"front",image(8448,7,7040,.85),
                 [(582,481),(891,188),(839,242),(191,703),(191,478)],0,EE),
    "door":(0,"front",KJ,[(878,214),(911,179),(834,383),(968,209)],2,0.),
}
# A short, heavily foreshortened stair seen obliquely from above. Keep
# the outer two ends separate and report different plausible counts.
PIXELS=image(8448,7,7040,.85)
FRONT=np.array([(846,261),(888,265),(934,133),(976,133)])
STEPS=np.array([261,245,232,218,205,191,176,162,147,133.])
STATIONS=("1-07","3-12","1-09","3-05","3-13")


def wing(c):
    rows={}
    for tag,(index,f,k,uv,axis,z) in MARKS.items():
        data=backproject(c[index],f,k,uv,axis,z)
        rows[tag]=np.delete(data,axis,axis=1).round(5).tolist()
    mean=np.array([rows["slot_A"][i] for i in range(4)]+rows["slot_D"])
    mean[4:-1]=(mean[4:-1]+np.array(rows["slot_A"][4:]))*.5
    rows["centres"]=mean.round(5).tolist()
    return rows


def approach(cam,count):
    matrix=camera_matrix(cam,"front",PIXELS)
    def predicted(v):
        x,w,y,t,r=v
        ends=np.array([(x+side*w,y+t*i,r*(i+1))
                       for i in [0,count-1] for side in [0,1]])
        return project(matrix,ends)

    def residual(v):
        return np.r_[((predicted(v)-FRONT)/4).ravel(),
                     (v-[34.21,1.08,32.36,.28,.155])/[.31,.23,.28,.032,.012]]

    fit=least_squares(residual,[34.21,1.08,32.36,.28,.155],x_scale="jac")
    x,w,y,t,r=fit.x
    p=project(matrix,[(x+w*.5,y+i*t,(i+1)*r) for i in range(count)])[:,1]
    summary=dict(tread=fit.x.round(7).tolist(),rows=p.round(3).tolist(),
                 end_rms_px=rms(predicted(fit.x)-FRONT))
    if count==len(STEPS):summary["row_rms_px"]=rms(p-STEPS)
    return summary


# Independent reading of the September 2024 campus diagram. Rectangles
# on the printed sheet, converted to 114 dpi and offset by (1827,1460).
# These are measurements, not a reproduction of the original map.
PLAN_LOBBY=(393.527,534.891,391.815,467.449)
PLAN_WINGS=(396.162,532.289,236.931,391.814)
PLAN_PROFILE=((413.38,515.174,277.751,421.385),(423.634,504.762,228.557,294.903))


def plan_scale():
    a,b,c,d=PLAN_LOBBY
    p,q,s,t=PLAN_WINGS
    return ((b-a)/(EE-EW),(q-p)/(EE-EW),(d-s)/NN)


def check_plan(v):
    # Scale from the outside of the building only. Leave both raised
    # parts out of the fit. A schematic plan has no vertical control.
    a,b,c,d=PLAN_LOBBY
    w,l,f=plan_scale()
    r={"pixels_per_m":dict(front=w,back=l,length=f),"roof_units":"m"}
    for i,(p,q,s,t) in enumerate(PLAN_PROFILE):
        left,right,base,end,height=v[5*i:5*i+5]
        r[("hall","stage")[i]]=dict(
             plan_width_range=[(q-p)/w,(q-p)/l],model_width=right-left,
             plan_length=(t-s)/f,model_length=end-base,
             plan_northing=(d-s)/f,model_northing=end)
    return r


def report():
    cameras,q,fit=solve()
    _,tied,alternate=solve(flush=True)
    camera,check=validation(q)
    return dict(roof=q.round(7).tolist(),cameras=dict(zip(STATIONS,np.vstack((cameras,camera)).round(7).tolist())),
                fit=fit,flush=dict(roof=tied.round(7).tolist(),fit=alternate),
                withheld=check,independent_map=check_plan(q),wing=wing(cameras),
                steps={str(i):approach(cameras[0],i) for i in (9,10,11)})


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
