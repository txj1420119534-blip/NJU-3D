"""South Gate guardhouse controls from three station poses and an archival view.

All metrics here are estimates. X is east, local Y is north of the towers.
Use the original A and B camera solutions with the assumed 24 m tower pitch.
No image file is required. See notes/gatehouses.md.
"""
from pathlib import Path
import json
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from entrance import corners,project
from platform_fit import camera_matrix,project as pix
import stations as s
import gate_house as g


# Each upright is observed at the neck under the capital, then at the foot.
# A: two portions of the 4864 square front, observations in source pixels.
FA=np.array([[113.,156.],[791.,185.],[169.,128.],[878.,149.]])+np.repeat([[480.,1867.],[3490.,1991.]],2,axis=0)
NA=np.array([[115.,254.],[328.,264.],[544.,268.],[777.,283.],
             [181.,232.],[394.,238.],[612.,241.],[832.,245.]])+np.repeat([[480.,1867.],[3490.,1991.]],4,axis=0)
DA=np.array([[113.,481.],[325.,487.],[549.,495.],[776.,503.],
             [165.,450.],[388.,459.],[608.,463.],[806.,469.]])+np.repeat([[480.,1867.],[3490.,1991.]],4,axis=0)
# The western outer roof is partly hidden by foliage. Its horizontal
# coordinate gets very little weight. The far eastern edge is excluded.
RA=np.array([[991.,230.]])+[480.,1867.]

# B: 2560 square left and right faces, then the rear tips in the front face.
LEFT=camera_matrix(s.B,"left",(1280.-1922.,1280.-912.,1280.))
RIGHT=camera_matrix(s.B,"right",(1280.,1280.-912.,1280.))
FRONT=camera_matrix(s.B,"front",(1280.,1280.-1024.,1280.))
NB=np.array([[-11.,258.],[82.,247.],[196.,231.],[354.,211.],
             [96.,217.],[276.,243.],[406.,261.],[503.,276.]])
DB=np.array([[-12.,405.],[80.,412.],[194.,421.],[351.,433.],
             [91.,455.],[273.,444.],[404.,434.],[502.,426.]])
FB=np.array([[352.,103.],[102.,99.],[530.,207.]])
RB=np.array([[183.,29.],[2221.,56.]])

# VR station C. Resolve only the camera from the towers. Do not use the
# guardhouses in this step. Positions read at 43.75% of level 3.
CTOWERS=[
    np.array([[164,159],[251,92],[351,169],[164,274],[251,234],[351,274],
              [208,203],[301,204],[253,587],[342,570]]),
    np.array([[440,198],[526,140],[610,205],[441,306],[526,263],[609,308],
              [484,237],[566,238],[526,587],[444,579]])]
# Necks of two inboard rear pillars on each building. Some are under trees.
CPOSTS=np.array([[451.,457.],[491.,467.],[346.,473.],[310.,481.]])

# Archival photograph, 1774 x 1174. Observations are in the full source
# image. Only towers, island and monument determine this camera.
CAPS=np.array([[560.,484.],[637.,483.],[1047.,485.],[1120.,486.]])
STONE=np.array([[532.,702.],[920.,710.],[971.,709.],[1046.,710.],[1234.,698.],[989.,710.],
                [516.,797.],[894.,946.],[956.,944.],[1089.,951.],[1252.,794.],[993.,944.]])
PLATE=np.array([[598.,522.],[1084.,523.]])
FH=np.array([[111.,155.],[383.,156.],[1290.,154.],[1532.,154.]])+[0.,452.]
HH=np.array([[122.,196.],[207.,196.],[288.,196.],[374.,198.],
             [1296.,196.],[1377.,195.],[1453.,194.],[1525.,194.]])+[0.,452.]
RH=np.array([[458.,170.],[1210.,170.]])+[0.,452.]
OLD=np.array([31.17,1.845,15.23,9.23,6.48,3.975,1.25,5.031,.26])


def house(q):
    """Symmetric roofs, four posts, and inboard rear tips."""
    x,y,w,d,h,space,step,b,z=q
    roof=np.array([(j*x+k*w/2,y,h) for j in (-1,1) for k in (-1,1)])
    col=np.array([(j*x+(i-1.5)*space,y+step,b) for j in (-1,1) for i in range(4)])
    base=col.copy()
    base[:,2]=z
    back=np.array([(j*(x-w/2),y+d,h) for j in (-1,1)])
    return roof,col,base,back


def errors(q):
    f,c,b,r=house(q)
    def first(a):return project(s.A,a)*7.6
    def sides(v):
        j=len(v)//2
        return np.vstack((pix(LEFT,v[:j]),pix(RIGHT,v[j:])))
    a=[first(f)-FA,first(c)-NA,first(b)-DA,first(r[:1])-RA]
    b=np.concatenate([sides(f)[1:]-FB,sides(c)-NB,sides(b)-DB,pix(FRONT,r)-RB])
    return np.concatenate(a),b


def cost(q):
    x,y,w,d,h,pt,step,b,z=q
    margin=(w-3*pt)*.5
    a,b=errors(q)
    return np.r_[a[0]*[.045,.227],(a[1:4]/[6.4,6.7]).ravel(),(a[4:12]/[7.,11.]).ravel(),
                 (a[12:20]/[9.,11.]).ravel(),a[20]/[7.,9.],(b/[7.,6.]).ravel(),
                 (q-OLD)/[6.,10.,4,2.,1.42,1.,.68,1.36,.059],
                 (margin-.539)/.064,(step-.587)/.094]


def controls(side):
    j=side
    x=12*j
    def cornice(h):
        w=s.EAVE/2
        return [(x-j*w,-w,h),(x-j*w,w,h),(x+j*w,w,h)][::-j]
    q=cornice(s.TOP)+cornice(8.783)
    q+=[(x-j*1.796,0.,10.28),(x,1.796,10.28)][::-j]
    q+=[(x-j*1.93,1.93,0.),(x+j*1.93,1.93,0.)]
    return np.asarray(q)


def third(cam):
    return [camera_matrix(cam,"left",(336.,560.,560.)),
            camera_matrix(cam,"back",(560.,560.,560.))]


def towers(cam):
    return np.concatenate([pix(m,controls(j))-q for j,m,q in zip((-1,1),third(cam),CTOWERS)])


def archive(cam,xyz):
    centre=(project(cam[:6],xyz)-320)/320*cam[6]
    if len(cam)==8:
        # Sensitivity only. No warping is applied to the reference or render.
        centre*=1.+cam[7]*(centre**2).sum(axis=1,keepdims=True)/(cam[6]**2)
    return centre+[887.,587.]


def archive_cost(cam):
    p=lambda v:archive(cam,v)
    roof=[(j*12+k*s.EAVE/2,-s.EAVE/2,s.TOP) for j in (-1,1) for k in (-1,1)]
    east,west=[np.array(corners(s.SLAB,k))-(0,s.SOUTH,0) for k in (0,2)]
    a=np.r_[west[[4,5,7]],east[[4,5,6]],west[[0,1,3]],east[[0,1,2]]]
    t=np.arange(2400)*np.pi/1200
    curb=np.c_[s.RADIUS*np.cos(t),s.RADIUS*np.sin(t)-s.SOUTH,0.*t+.217]
    rim=p(curb)
    road=np.array([rim[:,0].min(),rim[:,0].max()])-[124.,1730.]
    return np.r_[(p(a)-STONE).ravel()/6,(p(roof)-CAPS).ravel()/2.9,road/12,(cam[2]-1.64)/.19]


def rms(v):
    return float(np.sqrt(np.mean(v*v)))


def assess(q,c,h):
    a,b=errors(q)
    f,post,_,rear=house(q)
    x,y,w,d,height,pt,step,neck,z=q
    cc=np.concatenate([pix(m,[(j*(x-i*pt),y+d-step,neck) for i in (1.5,.5)])
                       for j,m in zip((-1,1),third(c))])-CPOSTS
    hh=archive(h,np.concatenate([f,post,rear]))-np.concatenate([FH,HH,RH])
    return dict(A_rms=rms(a),B_rms=rms(b),C_rms=rms(cc),archive_rms=rms(hh),
                C_offsets=cc.round(2).tolist(),archive_offsets=hh.round(2).tolist())


def sensitivity(c,h):
    results=[]
    for curb,scale in ((1.,.03),(0.,.03),(0.,.12)):
        def residual(camera):
            r=archive_cost(camera)
            r[-3:-1]*=curb
            return np.r_[r,camera[7]/scale]
        ext=least_squares(residual,np.r_[h,0.],loss="soft_l1")
        if not ext.success:raise RuntimeError(ext.message)
        camera=ext.x
        results.append(dict(curb=bool(curb),prior=scale,k1=camera[7],
                            curb_error=(archive_cost(camera)[-3:-1]*12).tolist(),
                            old=assess(OLD,c,camera)["archive_rms"],
                            revised=assess(g.HOUSE,c,camera)["archive_rms"]))
    return results


def fit():
    result=least_squares(cost,OLD,loss="soft_l1")
    solved=least_squares(lambda v:np.r_[towers(v).ravel()/3.,(v[2]-1.65)/.16],
                         [0.,-12.,1.66,-40.,-5.,0.],loss="soft_l1")
    archival=least_squares(archive_cost,[-.73,46.,1.664,1.,6.,0.,920.],loss="soft_l1")
    if not all(x.success for x in (result,solved,archival)):raise RuntimeError("Camera fit")
    c,h=solved.x,archival.x
    # A low recovered height at 1-13 makes it an uncertain virtual eye.
    # Repeat with height fixed to 1.60 m to check the direction of the change.
    alt=least_squares(lambda t:towers(np.insert(t,2,1.6)).ravel(),np.delete(c,2))
    if not alt.success:raise RuntimeError(alt.message)
    test=np.insert(alt.x,2,1.6)
    marks=archive(h,[(j*12,-1.8,10.28) for j in (-1,1)])-PLATE
    return dict(station_C=c.tolist(),C_tower_px=rms(towers(c)),fixed_height=test.tolist(),
                lens_tests=sensitivity(c,h),
                archive=h.tolist(),archive_shield_px=rms(marks),guardhouse=result.x.tolist(),
                old=assess(OLD,c,h),revised=assess(g.HOUSE,c,h),
                fixed_old=assess(OLD,test,h)["C_rms"],fixed_revised=assess(g.HOUSE,test,h)["C_rms"])


if __name__=="__main__":print(json.dumps(fit(),indent=2))
