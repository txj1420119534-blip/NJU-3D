"""Independent 4:3 resection at the north lawn (W47, 960 x 720).

Fit two ridge ends, finial and two eave tips. Reserve two star observations
for the check. Three assumed lens heights show the projective ambiguity.
Only these small observations are needed. No photograph is loaded.
"""
from pathlib import Path
import argparse,csv,json,sys,math
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from crest6 import VR59,cast
from travelling6 import digest

# Observations are pixel centres picked on the full, uncropped original.
W47={'west':[220,380],'east':[781,376],'finial':[499,224],
     'west_eave':[422,255],'east_eave':[579,254]}
CHECK={'red_center':[499,255],'red_tip':[499,240]}
REF=Path(__file__).resolve().parent/'photographs6.csv'


def geometry(s,label):
    i,=[i for i,r in enumerate(s.parts) if r['name']==label]
    inst,=s.users[i]
    tr=s.instances[inst]
    v,t,_=s.geo[i]
    return v@tr[:,:3].T+tr[:,3],t,tr[:,:3]


def local_ground(s):
    v,t,_=geometry(s,'gulou_ground_court_06')
    # Only a small patch of path is under consideration. Retain its
    # actual slopes and the upper envelope at joins.
    inside=(v[:,0]>=-15)&(v[:,0]<39)&(v[:,1]>-101)&(v[:,1]<-53)
    points=v[t[inside[t].any(1)]]
    lo=points[:,:,:2].min(1)
    hi=points[:,:,:2].max(1)
    def grade(eye):
        a=eye[:2]
        candidates=points[(lo<=a).all(1)&(hi>=a).all(1)]
        heights=[]
        for triangle in candidates:
            m=np.vstack((triangle[:,:2].T,np.ones(3)))
            if abs(np.linalg.det(m))<1.e-9:continue
            w=np.linalg.solve(m,(*a,1.))
            if w.min()>=-.000001:heights.append(float(w@triangle[:,2]))
        if not heights:raise ValueError(('No grade under camera',eye))
        return max(heights)
    return grade


def solve(s):
    red,_,to_world=geometry(s,'TowerRoof_S_red')
    grade=local_ground(s)
    tower_heading=math.atan2(to_world[1,0],to_world[0,0])
    markers=dict((name,point) for name,point,_,_ in VR59)
    X=np.array([markers[k] for k in W47])
    uv=np.array(list(W47.values()))
    local=red@to_world
    top=local[local[:,2].argmax()]
    star=np.stack([(local.min(0)+local.max(0))*.5,top])
    frame=(960,720)
    def project(par,points=X):
        return cast([*par[:5],0.,par[5]],frame,points)
    def world(p):
        return np.r_[to_world@p[:3],np.degrees([tower_heading-p[3],p[4]]),p[5]]
    def residual(p,height):
        xyz=world(p)[:3]
        return np.r_[((project(p)-uv)/5.).ravel(),(p[2]-grade(xyz)-height)/.13]
    result=[]
    for tag,height in [('low',.64),('eye',1.51),('high',2.05)]:
        fit=least_squares(residual,[-.82,-78,-3.,-.014,.305,31.],args=(height,),
               bounds=([-6,-95,-7,-.214,.03,16],[7,-57,3,.212,.45,57]),max_nfev=260)
        if not fit.success:raise ValueError(fit.message)
        p=fit.x
        global_pose=world(p)
        space=grade(global_pose[:3])
        check=project(p,star)-list(CHECK.values())
        err=project(p)-uv
        distance=float(np.linalg.norm(p[:3]-star[0]))
        row=[*global_pose,distance,5.6,.079,.191,.974,10.25,1.18,1.,1.,2]
        if not (.42<p[2]-space<2.35 and abs(err).max()<8 and abs(check).max()<6):
            raise ValueError(('Check independent red star or floor',tag,err,check,p[2]-space))
        result.append(dict(id=tag,pose=' '.join([f'{x:.8f}' for x in row[:15]]+['2']),
            height=p[2]-space,ground=space,nominal=height,rmse_px=float(np.sqrt(np.sum(err**2)/len(X))),
            controls=dict(zip(W47,err.round(3).tolist())),reserved=dict(zip(CHECK,check.round(3).tolist()))))
    return result


def write(src,target):
    s=Stage(src)
    solutions=solve(s)
    with REF.open(encoding='utf8') as f:source,=[a for a in csv.DictReader(f) if a['ref']=='W47']
    record=dict(reference=source['sha256'],scene=digest(src/'survey.geo'),controls=W47,held_out=CHECK,
                assumption='Rectilinear, roll 0, centred principal point. Heights are hypotheses.',solutions=solutions)
    target.mkdir(parents=True,exist_ok=False)
    with (target/'fit.json').open('x',encoding='utf8') as out:
        json.dump(record,out,allow_nan=False,indent=2)
    with (target/'w47.csv').open('x',encoding='utf8',newline='') as out:
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(['ref','pose','note'])
        for row in solutions:
            tag=row['id']
            print(tag,row['pose'][:94],'RMS',round(row['rmse_px'],3),'check',row['reserved'])
            writer.writerow(['W47_'+tag,row['pose'],'北大楼南面'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=Path)
    parser.add_argument('target',type=Path)
    o=parser.parse_args()
    write(o.stage,o.target)
