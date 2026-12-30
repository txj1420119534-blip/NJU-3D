"""A two-frame entrance survey and an intermediate view with withheld foreground.

F at 25 fps. Coordinates on a 1060x596 full-frame proxy. The radial
distortion, exact shutter, stabilisation, sensor gate and crop are unknown.
Recover *relative* shape with the pre-existing portal as scale reference.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from photogates import assess,command

N='tianshu_pleats'
B='east_gate'
P='east_arcade'
S='gate_stone'

def pairs(v):
    """Offsets in metres from the axis. Only the rock crest is asymmetric."""
    x,w,h,e,u,r,t,l,d,m,n,b,a,c,k,j,o=v
    return [
        ('crown',N,(-20.3,28.62,23.107),[434,168,749,137],[408,165,745,125],3.),
        ('sill',N,(-20.3,28.62,12.12),[438,223,747,200],[415,224,741,195],3.),
        ('first',P,(-16.91,12.42,9.61),[515,235,656,225],[492,237,647,223],3.),
        ('foot',P,(-16.91,12.42,.0),[516,283,656,278],[493,291,647,282],4.),
        ('mouth',S,(x,w,.09),[450,380,639,376],[422,433,719,419],3.0),
        ('crest',S,(x,.77,h),[560,322],[596,337],3.),
        ('wicket',B,(e,u,r),[308,375,815,370],[188,433,1034,410],3.8),
        ('plinth',B,(e,u,.08),[308,395,815,394],[188,467,1035,453],4.),
        ('tip',B,(e,t,r),[404,374,686,370],[344,428,805,415],4.),
        ('brick',B,(l,d,m),[359,290,767,272],[292,296,878,256],4.),
        ('glass',B,(n,b,a),[317,309,814,286],[224,324,973,270],4.),
        ('kerb',B,(c,k,.078),[375,458,673,464],None,5.5),
        ('road',B,(c+.33,j,.053),[193,464,918,485],None,4.1),
        ('east_light',B,(o,j+.427,.089),[174,457,951,477],None,6.)]

# A different image. Only Tianshu controls the camera, the near objects
# have no effect on the solution for this pose or on any object dimensions.
CHECK=[[421,166,746,132],[424,224,746,197],[505,235,655,222],
       [507,287,654,278],[438,402,670,394],[574,330],
       [257,398,904,387],[257,427,905,419],[377,396,730,389],
       [328,294,814,264],[275,312,880,281],[332,526,755,536],
       [81,539],[49,525]]

PRIOR=np.array([64.4,56.,4.45,187.,-3.,465.,530.,298.,-.06,56.,56.,4.12,184.,-3.,465.,530.,298.,-.07,
                41.75,4.,2.12,46.68,9.31,1.09,5.18,38.43,9.91,3.92,42.,10.,3.76,55.,4.,9.51,52.])
SIG=np.array([7,1.4,1.,5,5,34,12,12,.045,6,1.5,1.1,5,5,34,12,12,.045,
              3.1,.48,.38,3.4,.79,.14,.59,3.2,.73,.26,3.1,.73,.28,3.2,.5,.24,2.5])

def marks(shape,i):
    for q,(label,part,(x,w,z),a,b,err) in enumerate(pairs(shape)):
        reading=[a,b,CHECK[q]][i]
        if reading is None:continue
        sides=[w] if label=='crest' else [-w,w]
        if i==2 and label in ("road","east_light"):sides=sides[:1]
        assert len(reading)==len(sides)*2
        for delta,uv in zip(sides,np.reshape(reading,(-1,2))):
            yield label+('_L' if delta<0 else '_R'),part,(x,57.+delta,z),uv.tolist(),err


def mismatch(pose,rows):
    xyz=[r[2] for r in rows]
    projected=project(pose[:8],xyz,roll=pose[8],trial=True)
    return np.concatenate([(a-r[3])/r[4] for a,r in zip(projected,rows)])


def solve():
    def residuals(p):
        er=[(p-PRIOR)/SIG,[(p[5]-p[14])/5.,(p[22]-p[26]+.46)/.24,
            (p[29]-p[26]-.34)/.28,(p[18]-p[25]-3.15)/1.1,(p[18]-p[28]-.4)/1.08]]
        for i in (0,1):er.append(mismatch(p[9*i:9*i+9],list(marks(p[18:],i))))
        return np.concatenate(er)
    r=least_squares(residuals,PRIOR)
    assert r.success
    p=r.x
    initial=p[:9]*8/17+p[9:18]*9/17
    anchors=list(marks(p[18:],2))[:8]
    def check(q):
        return np.r_[(q-initial)/[.62,.43,.26,1.,1.,3.,6.,6.,.019],mismatch(q,anchors)]
    mid=least_squares(check,initial)
    assert mid.success
    return np.vstack([p[:9],p[9:18],mid.x]).round(6),p[18:].round(6)


def stone(model,shape=None):
    """One like-for-like test also usable on a saved 0feb03f model.

    Use the ends of the cut stone and its highest vertex. Neither the
    gilding nor the uplights should define the silhouette. The earth may
    conceal part of the foot. Keep both projected endpoints in the result.
    """
    from geometry import read_model,AXIS
    from gate_frame import POSES,KEYS
    data,read=read_model(model)
    v,f,m,tr=read(next(p for p in data['parts'] if p['key']==S))
    assert len(tr)==1 and np.allclose(tr[0],(0,0,0,AXIS,1))
    ids=[i for i,row in enumerate(data['materials']) if row[0] in ('sand','limestone')]
    stones=v[np.unique(f[np.isin(m,ids)])]
    front=stones[stones[:,0]>stones[:,0].max()-.001]
    xyz=front[[front[:,1].argmin(),front[:,1].argmax(),front[:,2].argmax()]]
    if shape is None:shape=solve()[1]
    result={}
    for i,pose in enumerate(POSES):
        uv=[r[3] for r in list(marks(shape,i))[8:11]]
        xy=project(pose[:8],xyz,roll=pose[8])
        rms=np.sqrt(np.square(xy-uv).sum(axis=1).mean())
        result[KEYS[i][0]]=dict(xy=xy.round(2).tolist(),rms_px=round(float(rms),3))
    return dict(points=xyz.astype(float).round(4).tolist(),projections=result)


def run(model,out=None,tool=None,spp=6):
    from gate_frame import GATES,POSES
    poses,shape=solve()
    assert np.allclose(poses,POSES,atol=2e-5,rtol=0)
    controls=[list(marks(shape,i)) for i in (0,1,2)]
    # The middle frame has no fitted foreground points.
    extra=[[],[],controls[2][8:]]
    controls[2]=controls[2][:8]
    data=assess(model,GATES,poses[:,:8].ravel(),controls,extra,None,.23,
                rolls=poses[:,8],out=out,tool=tool,spp=spp)
    return dict(poses=poses.tolist(),shape=shape.tolist(),views=data,stone=stone(model,shape))


if __name__=='__main__':command(run)
