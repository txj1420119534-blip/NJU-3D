"""Joint viewing rays for V125 and G09. See notes/screen-01.md.

V125 uses the native 3840 x 2160 frame. G09 measurements use a crop
beginning at original row 884, scaled to 1470 wide. All parameters in
metres relative to the playing field or gym, or full sensor pixels.
"""
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply
from geometry import SCALE,read_model
from gym_frame import BOX
from forumfit import project

DIST=SCALE*113.
CUT=884*1470/4485
W,E,N,H=BOX
# Use the same guide point for #30 and #32 throughout the fit.
AERIAL=[[W,-N,H],[E,-N,H],[E,N,H],[W,N,H],[W,-N,11.312],[E,-N,11.312]]
GABLE=np.array([(47,285),(622,297),(838,46),(282,22),(50,411),(625,428)])/1.8+[945,281]
SCREEN=np.array([(884,292),(1057,65),(886,423)])/1.8+[945,281]
FIELD=[(0.,0.,-.025),(-9.15,0.,-.012),(9.15,0.,-.012),(-34.,52.5,0.),(-34.,-52.5,0.),
       (34.,52.5,0.),(34.,-52.5,0.),(0.,52.5,2.51),(0.,-52.5,2.51)]
MARK=np.array([(654.,252.6),(585.7,251.6),(722,254),(463.38,151.87),(341.21,341.74),
               (953.2,167.5),(855.12,359.86),(709.2,140.),(598,334.)])/1.4+[1410,338]
CORNERS=np.array([(274,791),(420,801),(760,126),(907,147)])*258/980+[1412,343]
GRAY=np.array([[335,19],[1124,18.84],[729.5,26.56]])
# Five selected horizontal joints at both ends of the straight portions.
SEAMS=(np.r_[1033,1153,1248,1343,1367,1032,1152,1247,1342,1366]-884)*1470/4485
# Initial camera poses, then screen x, half span, bottom/top z,
# canopy front/back, half span, top z, stand limits, terrace levels,
# tunnel centres, portal width, headroom, setback, end parapet.
PRIOR=np.array([362.,-1612.,408.,98.,-17.8,8423.,1920.,1080.,0.,
                19.,0.,1.72,180.,0.,787.,735.,CUT+190.,0.,
                -77.,51.3,6.33,23.143,-55.64,-64.41,63.,7.225,-47.55,-59.1,
                59.,3.54,22.,39.4,12.4,2.4,3.65,.93])
SIGMA=np.array([75.,201.,66.,7.,5.,1100.,8.,8.,.009,
                3.52,.35,.26,1.,.67,199.,14.,104.,.004,
                4.6,3.5,1.51,1.73,3.71,2.53,6.,1.32,.061,1.,5.7,.67,3.1,4.6,.657,.183,.84,.16])
# Preserve the original ramp at x=-47.55. The stand front is held at the
# axis of the first riser, and the screen anchor remains in this frame.
PRIOR[26]=-47.55
ANGLE=np.linspace(0.,2*np.pi,1401)
CIRCLE=np.c_[9.15*np.cos(ANGLE),9.15*np.sin(ANGLE),np.full_like(ANGLE,-.012)]


def g09(c,p):
    return project(c[9:17],p,roll=c[17])-[0.,CUT]


def v125(c,p):
    return project(c[:8],np.array(p)+[DIST,0.,0.],roll=c[8])


def veil(c,t,f,old=False):
    x,L,l,h=c[18:22]
    y=L*t
    d=np.exp(-((y/9.17)**2))
    if old:
        return (x-(2.19+2.47*f)*d+.27*np.sin(f*np.pi)*np.cos(t*np.pi),
                y*(1.-.181*d*(.41+.59*f)),l+(h-l)*f-.553*d*f*f)
    return (x-(1.84+2.67*f)*d+.104*np.sin(f*np.pi)*np.cos(t*np.pi),
            y*(1.-.043*d*(.41+.59*f)),l+(h-l)*f-.063*d*f*f)


def predictions(c,old=False):
    x,w,z,h,X,U,L,Z,F,D,S,T,P,Q,M,head,depth,cap=c[18:]
    hs=[veil(c,j,1.,old) for j in (-1,1,0)]
    circ=g09(c,CIRCLE)
    tops=[(k,j*L,Z) for j in (-1,1) for k in (U,X)]
    stairs=[(F,-S,.01),(F,S,.01),(D,-S,T+cap),(D,S,T+cap)]
    centre=g09(c,[(F,-M/2,.01),(F,M/2,.01),(F,0.,head)])
    joints=g09(c,[veil(c,t,1.-j/18.,old) for t in (-.53,.59) for j in (4,9,13,17,18)])
    outer=g09(c,[(F-u,y,h) for u,h in [(0.,.021),(depth,head)] for y in (-Q,-P,P,Q)])
    # Group, prediction, observation, scale, indices withheld. Each row
    # represents a scalar or a full point. No withheld value in objective.
    yield 'V_gym',project(c[:8],AERIAL,roll=c[8]),GABLE,2.55,[3,5]
    yield 'V_pitch',v125(c,FIELD),MARK,2.77,[2,3,6]
    end=0. if old else 4./18
    yield 'V_screen',v125(c,hs[:2]+[veil(c,-1,end,old)]),SCREEN,2.92,[2]
    yield 'V_cover',v125(c,tops),CORNERS,4.1,[3]
    yield 'G_screen',g09(c,hs),GRAY,1.04,[2]
    yield 'G_ring',np.r_[circ.min(0),circ.max(0)],np.array([304.,237.5,1146.8,320.4]),1.08,[1]
    yield 'G_front',g09(c,stairs),np.array([[33,212],[1428,211],[118,159.1],[1341,159.1]]),[4.,1.81],[3]
    yield 'G_cover',g09(c,tops)[[1,3]],np.array([[47.,124.65],[1415.,124.65]]),[18.,2.44],[]
    yield 'G_centre',np.r_[centre[0],centre[1],centre[2,1]],np.array([656.45,212.2,802.11,211.2,185.1]),1.87,[3]
    yield 'G_side',outer[:,0],np.array([280.4,467.16,993.7,1180.02,300.18,478.14,982.72,1161.25]),1.66,[2,4,7]
    yield 'G_row',g09(c,[(D,-53.,T),(D,53.,T)])[:,1],np.array([168.62,168.4]),1.4,[1]
    yield 'G_seams',joints[:,1],SEAMS,1.16,[1,3,5,7,9]


def solve(old=False,fixed_lens=False):
    if old:
        preset=[-83.49,47.6,6.02,22.155,-46.41,-64.44,55.31,6.809,-47.55,
                -59.1,53.53,3.568,18.18,35.71,11.66,2.651,4.61,.641]
    choose=np.array([j for j in range(18 if old else len(PRIOR))
                     if j!=26 and (j!=14 or not fixed_lens)])
    def expand(x):
        c=np.r_[PRIOR[:18],preset] if old else PRIOR.copy()
        c[choose]=x
        if fixed_lens:c[14]=1470*24/36
        c[26]=-47.55
        return c
    def cost(x):
        c=expand(x)
        result=[(c-PRIOR)/SIGMA]
        for name,p,q,w,held in predictions(c,old):
            r=((p-q)/w)
            result.append(np.delete(r,held,axis=0).ravel())
        return np.concatenate(result)
    low,high=PRIOR-6.*SIGMA,PRIOR+6.*SIGMA
    low[[2,5,9,14]]=[141.,4425.,12.,480.]
    sol=least_squares(cost,PRIOR[choose],x_scale='jac',bounds=(low[choose],high[choose]))
    assert sol.success
    return expand(sol.x)


def residuals(c,old=False):
    groups={}
    for key,p,q,w,hold in predictions(c,old):
        a=groups.setdefault(key[0],dict(fit=[],held=[]))
        for j,d in enumerate(p-q):
            a['held' if j in hold else 'fit'].extend(np.ravel(d))
    return {k:{n:dict(count=len(r),rms_component_px=round(float(np.sqrt(np.mean(np.square(r)))),3),
                  max_px=round(float(np.max(abs(np.array(r)))),3)) for n,r in v.items()} for k,v in groups.items()}


def monitors():
    """Estimate eight leading edges using ten of their sixteen ends."""
    from stand_frame import AIR
    from gym_frame import MONITORS,PITCHES
    left=[(111,277),(133,254),(155,231),(175,206),(256,121),(277,101),(297,78),(317,54)]
    right=[(594,294),(609,272),(628,250),(647,224),(714,134),(737,111),(759,91),(778,69)]
    targets=np.vstack([left,right])*.5+[969.,295.]
    start=np.array([W+8.54,E-6.78,-52.5,9.08,H-.072])
    def forecast(p):
        l,r,y,d,z=p
        return np.array([[x,y+d*i,z] for x in (l,r) for i in PITCHES])
    fit=[0,1,3,4,6,8,10,11,13,15]
    def err(p):
        diff=project(AIR[:8],forecast(p),roll=AIR[8])-targets
        return np.r_[diff[fit].ravel(),(p-start)/[.8,.81,.82,.07,.212]]
    sol=least_squares(err,start)
    assert np.max(abs(sol.x-MONITORS))<.0001
    return forecast(MONITORS),targets,fit


def measure(meta,read):
    from stand_frame import AIR,GRASS,FIELD,ORIGIN,SCREEN as S,CANOPY,STAND,surface
    from civic import xyz
    from visibility import hits
    from scipy.spatial import cKDTree
    from geometry import GRID,rotate
    lookup={p['key']:p for p in meta['parts']}
    cache={}
    for key in ['gym_silver','gym_lights','west_veil','west_stand_roof','west_tribune']:
        v,f,ma,poses=read(lookup[key])
        assert len(poses)==1
        cache[key]=cKDTree(apply(v,poses[0]))
    u,v,t,h=CANOPY
    front,back,span,height,y,Y,width,head,depth,cap=STAND
    gpoints=[surface(j,1.) for j in (-1.,1.,0.)]
    rpoints=[(x,j*t,h) for j in (-1,1) for x in (v,u)]
    strip,obs,idx=monitors()
    reports={}
    for cam,frame,pose,offset,rows in [
        ('FieldWestPhoto',FIELD,GRASS,[0.,CUT],[
            ('west_veil',gpoints,GRAY,[0,1]),
            ('west_tribune',[(front,-span,.011),(front,span,.011),
                 (back,-span,height+cap),(back,span,height+cap)],
                 [[33.,212.],[1428.,211.],[118.,159.1],[1341.,159.1]],[0,1,2]),
            ('west_stand_roof',rpoints[1::2],[[47.,124.65],[1415.,124.65]],[0,1])]),
        ('FieldFlight',ORIGIN,AIR,[0.,0.],[
            ('gym_silver',AERIAL,GABLE,[0,1,2,4]),
            ('west_veil',np.array(gpoints[:2]+[surface(-1.,4./18)])+[DIST,0.,0.],SCREEN,[0,1]),
            ('west_stand_roof',np.array(rpoints)+[DIST,0.,0.],CORNERS,[0,1,2]),
            ('gym_lights',strip,obs,idx)])]:
        targets=[]
        table=[]
        eye=xyz(frame,*pose[:3])
        camera=meta['cameras'][cam]
        assert np.linalg.norm(np.subtract(camera['eye'],eye))<.002
        width,height,origin=(1470.,1470.*2000/4485,(0.,0.)) if cam=='FieldWestPhoto' else (
            1310.,737.,(815.,35.))
        a,b=np.radians(pose[3:5])
        aim=xyz(frame,pose[0]+60*np.cos(a),pose[1]+60*np.sin(a),pose[2]+60*np.tan(b))
        assert np.linalg.norm(np.subtract(camera['target'],aim))<.002
        assert abs(camera['lens']*width/36-pose[5])<.001
        assert abs(camera['roll']-pose[8])<1.e-6
        sensor=(np.array(pose[6:8])-origin-np.array([width,height])/2)/width
        assert np.linalg.norm(np.subtract(camera['offset'],sensor))<1.e-6
        for name,q,marks,fit in rows:
            for j,(target,mark) in enumerate(zip(q,marks)):
                idx=cache[name]
                gap,n=idx.query(xyz(frame,*target))
                near=idx.data[n]
                x,y,z=near-np.array(xyz(frame,0.,0.,0.))
                uv=project(pose[:8],[(*rotate(x,y,-GRID),z)],roll=pose[8])[0]-offset
                table.append(dict(key=name,id=j,fit=j in fit,gap=round(float(gap),4),
                             error=round(float(np.linalg.norm(uv-mark)),4)))
                targets.append(near)
        for row,hit in zip(table,hits(meta,read,eye,targets,pad=.29)):
            row['blocked']=hit['part'] if hit['blocked'] else None
            row['foreground_m']=float(hit['foreground_m'])
        report=dict(rows=table,max_gap_m=max(r['gap'] for r in table))
        for flag in (True,False):
            subset=[r for r in table if r['fit']==flag]
            key='fit' if flag else 'held'
            report[key]=dict(n=len(subset),rms_2d_px=round(float(np.mean([r['error']**2 for r in subset])**.5),3),
                             hidden=sum(int(bool(r['blocked'])) for r in subset))
            print(cam,key,report[key])
            assert report[key]['rms_2d_px']<5.
        assert report['max_gap_m']<.08
        reports[cam]=report
        print(cam,'gap',report['max_gap_m'],[(r['key'],r['id'],r['blocked'])for r in table if r['blocked']])
    return reports


def run(model,out=None,tool=None,spp=4):
    from stand_frame import AIR,GRASS,SCREEN as S,CANOPY,STAND
    c=np.r_[AIR,GRASS,S,CANOPY,STAND]
    assert np.max(abs(c-solve()))<.001
    results=dict(parameters=c.tolist(),joint=residuals(c),
                 fixed_24mm=residuals(solve(fixed_lens=True)),
                 old_refit=residuals(solve(old=True),True))
    results['mesh']=measure(*read_model(model))
    return results


if __name__=='__main__':
    from photogates import command
    command(run)
