"""North arm of Lize. Two oblique cameras and an independent panorama trial.

All positions here are in Research 3 axes. Angles are inferred from the
adjacent buildings. The old film pose and oblique still are retained for
comparison, including G07's poor fit away from the dining room.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import numpy as np
import shapely as sh
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from geometry import SCALE,read_model
from check import apply
from courtfit import image
from three_frame import PARAM as q,BASE,point
from threefit import rot
from lize_frame import daylight,PAN
from stand_frame import AIR,ORIGIN
from auditoriumfit import V125
from hallfront import VS,south,picture
from pufit import hidden
from photogates import command
from arch_frame import TRIAL,PHOTO,VIDEO,LINE,H,BEAM,spline,at,BORE,LIFT,SPRING,WIDTH,HALF
import diningfit as df
import hall_frame as m

# G07 is read at native size starting at (2300,1190), V125 is
# enlarged 1.3 times starting at (2980,1080). The final G07 reading
# falls behind vegetation. Exclude it while adjusting the water path.
G=np.array([(654,331),(630,342),(614,353),(605,362),(608,373),(629,385),(650,393),
            (679,402),(702,410),(713,419),(712,430),(699,440),(676,456)])
V=np.array([(271,167),(310,187),(368,206),(437,221),(502,233),(563,241),(637,245),
            (730,249),(809,254),(869,264),(939,286),(1007,303),(1054,312),(1111,315)])
STONES=np.array([(562.,317.),(585.,327.),(614.,307.),(635.,323.),(652.,327.)])
BRIDGE=np.array([at(-HALF,-WIDTH*.5),at(-BORE,-WIDTH*.5,SPRING),
                 at(0.,-WIDTH*.5,SPRING+LIFT),at(BORE,-WIDTH*.5,SPRING),at(HALF,-WIDTH*.5)])
SEED=np.array([(107.315,213.452),(111.,206.541),(117.4,201.717),(130.,195.25),
               (145.4,191.842),(159.,192.3),(168.,192.),(178.,189.78),
               (192.,181.92),(200.,180.49),(206.,180.47)])
A=np.array([[np.cos(q[2]),-np.sin(q[2])],[np.sin(q[2]),np.cos(q[2])]])
HALL=(np.subtract(m.CENTRE,BASE)*[SCALE,-SCALE])@A


def local(x,y,z):
    return (*(HALL+[x,y]@A),z)


def references():
    a,b=df.refs(df.d.PARAM)
    video=np.c_[a[:,:3],a[:,3:]/1.5+[2790.,1096.]]
    dining=np.c_[b[:,:3],b[:,3:]+[-133.,74.]]
    corner=[local(w*i,d*j,z) for w,d,z in m.PROFILES
            for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
    wing=[local(y,-x,z) for x,y,z in south(m.WING)]
    video=np.r_[video,np.c_[corner,V125.reshape(-1,2)*2],np.c_[wing,VS/1.3+[3000.,817.]]]
    loc=[(836,190),(1054,232),(1438,207),(918,179),(1078,202),(1336,187),
         (1044,164),(1115,176),(1207,169)]
    hall=[(*p,*uv) for p,uv in zip([p for i,p in enumerate(corner) if i%4!=3],loc)]
    for x,y,z,u,v in [(m.WY,-m.WX,m.WZ,851,217),(m.WV,-m.WX,m.WZ,997,249),
                    (m.FY,-m.FX,m.DECK,852,313),(m.FV,-m.FX,m.DECK,996,347),
                    (m.HY,-m.HX,m.DECK,779,308),(m.HV,-m.HX,m.DECK,961,350),
                    (27.621,-16.42,17.201,1135,251),(27.621,16.42,17.201,1381,228),
                    (26.813,-11.519,9.547,1174,315),(26.813,11.519,9.547,1349,299)]:
        hall.append((*local(x,y,z),u,v))
    return dining,np.array(hall),video


def gis(t,p):
    return image(t,p)-[2300.,1190.]


def gate(t,p):
    return (image(t,p)-[2980.,1080.])*1.3


def fixed(p):
    # Fixed auditorium camera in the original (unrotated) roof axes.
    x,y=((np.asarray(p)[:,:2]-HALL)@A.T).T
    return (picture(1,np.c_[-y,x,p[:,2]])/1.3+[20.,-263.])*1.3


def rms(q):
    return float(np.sqrt(np.square(q).sum()/len(q)))


def poses():
    dining,hall,video=references()
    d1=np.array([96.,60.,18.,9.,6.,704.,81.,126.,.022])
    d2=np.array([120.,227.,84.,3.97,3.41,1214.,14.,14.,.002])
    raw=np.r_[(AIR[:2]-np.array(q[:2]))@A,AIR[2],AIR[3]-np.degrees(q[2]),AIR[4:]]
    def pan(t):
        return [gis(t,p[:,:3])-p[:,3:] for p in (dining,hall)]
    def g(t):
        a,b=pan(t)
        return np.r_[a.ravel()/10.,b.ravel()/6.8,(t-PAN)/d1]
    def error(t):return image(t,video[:,:3])-video[:,3:]
    def v(t):return np.r_[(t-raw)/d2,error(t).ravel()/6.]
    a=least_squares(g,PAN,loss='soft_l1',f_scale=1.6,xtol=1e-12).x
    b=least_squares(v,raw,loss='soft_l1',f_scale=1.6).x
    def stat(t):
        e=error(t)
        return [rms(i) for i in (e[:14],e[14:26],e[26:])]
    # Keep the camera on the lake side of x=506 m, above z=74 m.
    # These empirical bounds remove a terrain-occluded family of poses.
    def raised(t):
        return np.r_[g(t),(gis(t,BRIDGE)-STONES).ravel()/4.]
    bounds=([304.,-58.,74.,130.,-23.,1630.,2228.,1034.,-.11],
            [506.,207.,169.,205.,5.,6655.,3545.,1677.,.11])
    c=least_squares(raised,[506.,7.,74.,155.,-6.,3800.,2755.,1351.,-.013],
                    bounds=bounds,loss='soft_l1',f_scale=1.6,xtol=1.e-12,max_nfev=600).x
    info=dict(g07=[[rms(i) for i in pan(t)] for t in (PAN,a,c)],v125=[stat(t) for t in (raw,b)])
    for pose,guide in [(a,TRIAL),(c,PHOTO),(b,VIDEO)]:
        assert np.max(np.abs(image(guide,BRIDGE)-image(pose,BRIDGE)))<.003
    return info


def cross(a,b):
    # Silhouette distances in native pixels. The two ends of the
    # line need not each fall within the earlier oblique crop.
    return sh.distance(sh.LineString(a),sh.points(b))


def solve():
    def control(t):
        points=SEED.copy()
        points[1:-2,1]+=t
        return points
    def cost(t):
        a,_=spline(control(t))
        curve=np.c_[a,np.full(len(a),H)]
        still=cross(gis(TRIAL,curve),G)
        film=cross(gate(VIDEO,curve),V)
        other=cross(fixed(curve),V)
        return np.r_[t/2.12,np.diff(t,2)/1.1,still[:-1]/12.,film/12.,other/21.]
    return control(least_squares(cost,np.zeros(8),loss='soft_l1',f_scale=1.45).x)


def run(model,out=None,tool=None,spp=4):
    from arch_frame import passages
    info=poses()
    line=solve()
    assert np.allclose(line,LINE,atol=.0003,rtol=0.)
    meta,read=read_model(model)
    reeds=read(next(p for p in meta['parts'] if p['key']=='reed'))[-1]
    mask=passages()
    info['reeds_removed']=meta['meta']['stone_arch']['reeds_removed']
    info['min_reed_gap']=float(np.min(sh.distance(mask,sh.points(reeds[:,:2]))))
    assert info['min_reed_gap']>0.
    print('Reeds',info['reeds_removed'],round(info['min_reed_gap'],3))
    def back(key,pts):
        v,_,_,poses=read(next(p for p in meta['parts'] if p['key']==key))
        dist,i=cKDTree(v).query(pts)
        assert len(poses)==1
        assert np.allclose(apply(v[i],poses[0]),[point(*p) for p in v[i]],rtol=0.,atol=.0001)
        return v[i].astype(float),dist
    a,n=spline(LINE)
    edge=np.vstack([np.c_[a+k*n*(BEAM*.5-.122),np.full(len(a),H)] for k in (-1,1)])
    actual,dist=back('lize_bridge_curve',edge)
    assert np.max(dist)<.00003
    left,right=np.split(actual,2)
    curve=(left+right)*.5
    arch,snap=back('lize_bridge',BRIDGE)
    assert max(snap)<.19 and max(snap[1:4])<.00003
    info['deck_snap_m']=float(np.max(dist))
    info['bridge_snap_m']=snap.tolist()
    info['bridge_px']=rms(gis(PHOTO,arch)-STONES)
    info['length']=float(sh.LineString(curve).length)
    info['minimum_inside_m']=float(np.linalg.norm(left-right,axis=1).min())
    info['parameters']=dict(local=LINE,still=PHOTO,video=VIDEO)
    assert sh.LineString(curve).is_simple
    assert abs(info['length']-meta['meta']['stone_arch']['deck'])<.001
    assert abs(info['minimum_inside_m']-(BEAM-.244))<.001
    subset=curve[::20]
    for key,crop,t,pts in [('ArchFlight',(2786.,826.,1054.,592.875),VIDEO,subset),
                          ('ArchPhoto',(2780.,1379.,584.,328.5),PHOTO,np.vstack([arch,subset]))]:
        info[key]=hidden(meta,read,key,daylight(t),ORIGIN,crop,rot(pts,q))
    print('Arch shots',info['ArchPhoto'],info['ArchFlight'])
    info['path']={}
    for key,uv,trace,scale in [('G07_trial',gis(TRIAL,curve),G,1.),('G07',gis(PHOTO,curve),G,1.),
              ('V125',gate(VIDEO,curve),V,1.3),('V125_hall',fixed(curve),V,1.3),
              ('V125_stand',gate(AIR,rot(curve,q)),V,1.3)]:
        d=cross(uv,trace)/scale
        info['path'][key]=dict(px=d.round(3).tolist(),rms=rms(d))
    print('Path',round(info['length'],2),round(info['bridge_px'],2),
          {k:round(v['rms'],2) for k,v in info['path'].items()})
    assert info['path']['V125']['rms']<12 and info['path']['G07']['rms']<22
    return info


if __name__=='__main__':
    command(run)
