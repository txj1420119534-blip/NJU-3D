"""Photo estimates in the unchanged P25 street frame. No source images needed."""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import backproject,camera_matrix,project
import dining as d


def view(camera,face,full,x=0,y=0,scale=1.):
    # x,y refer to the unscaled square face before the working crop.
    q=(camera[0]+d.DX,camera[1]-d.DY,*camera[2:])
    return q,face,((full/2-x)*scale,(full/2-y)*scale,full*.5*scale)


def floor(k,uv,z):
    return backproject(*k,uv,2,z)


def boards():
    side=view(d.EYE,"back",5632,2111,2247,.76)
    result={}
    for key,ref,axis,bottom,z,sample in (
        ("single",side,0,[(350,722),(1022,717)],.05,
         [(343,99),(1014,91),(356,212),(361,260),(363,600)]),
        ("north",view(d.AIR,"front",8448,5755,7160,.61),1,
         [(49,332),(216,338),(386,342)],.061,
         [(42,181),(382,186),(225,219),(225,238),(225,310)]),
        ("south",view(d.AIR,"back",8448,2230,6835,.59),1,
         [(356,230),(487,234),(621,237)],.055,
         [(357,96),(619,103),(484,127),(481,142),(481,209)])):
        bases=floor(ref,bottom,z)
        points=backproject(*ref,sample,axis,bases[:,axis].mean())
        result[key]=dict(bases=bases.round(5).tolist(),levels=points[:,2].round(5).tolist())
    return result


def lamps():
    # Pair of horizontal arms seen at both stations. Retain a separate
    # error per cube. Includes the flat-slab assumption for the foot.
    data=[(view(d.AIR,"floor",8448,4760,2110,.63),
          [(213,402),(288,281),(222,267),(374,266)],
          view(d.EYE,"left",2816,0,789,.57),
          [(1166,405),(1166,173),(1120,145),(1215,144)]),
          (view(d.AIR,"floor",8448,4478,6144,.66),
          [(300,575),(364,827),(297,855),(450,862)],
          view(d.EYE,"right",2816,0,789,.57),
          [(512,403),(512,230),(542,211),(476,214)])]
    def targets(q,i):
        x,y=q[2*i:2*i+2]
        stem,head,arm=q[4:]
        return [[x,y,0.],[x,y,stem],[x-arm,y,head],[x+arm,y,head]]
    def residual(q):
        return np.asarray([[project(camera_matrix(*ref),targets(q,i))-pixels
                            for ref,pixels in ((a,b),(c,d0))]
                           for i,(a,b,c,d0) in enumerate(data)])
    guess=[-22.75,15.04,-22.82,-25.06,5.,5.51,.99]
    # 5 px in the high crop corresponds to ~0.07 m on the ground.
    # The low faces are farther from the calibrated facade controls.
    trial=least_squares(lambda q:(residual(q)/np.array([5.,14.])[None,:,None,None]).ravel(),
                        guess,x_scale='jac',loss="soft_l1")
    if not trial.success:raise ValueError(trial.message)
    def rms(q):
        return np.sqrt((residual(q)**2).sum(3).mean(2)).round(3).tolist()
    separate=[]
    for i,(high,hpts,low,lpts) in enumerate(data):
        xy=floor(high,hpts[:1],0.)[0,:2]
        # Solve for the height of the midpoint of the two luminaires.
        def err(z):
            return project(camera_matrix(*high),[[*xy,z[0]]])[0]-np.mean(hpts[2:],axis=0)
        z=least_squares(err,[5.])
        m=backproject(*low,lpts[2:],1,xy[1])
        separate.append(dict(base=xy.round(5).tolist(),high=round(float(z.x[0]),4),
                             low=round(float(m[:,2].mean()),4)))
    return dict(solution=trial.x.round(6).tolist(),rms_high_low_px=rms(trial.x),independent=separate)


def report():
    crowns=view(d.AIR,"floor",2112,scale=.53)
    south=floor(crowns,[(644,998),(762,996),(785,1029),(652,927)],0.)
    north=floor(crowns,[(686,226),(800,257),(811,251),(670,366)],0.)
    west=view(d.EYE,"back",2816,0,722,.58)
    feet=floor(west,[(196,485),(487,485),(680,504),(1065,505),(1261,456)],.05)
    return dict(boards=boards(),lamps=lamps(),islands=np.vstack([south,north]).round(4).tolist(),
                trunks=feet.round(4).tolist())


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
