"""Check the auditorium in the two solved flight cameras and 28 mm front view.

The fixed-camera and joint trials keep their original south-facing
assumption for reproducibility of the roof fit. New models use a second
solve for the actual west face. See hallfront.py and notes/hall-02.md.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import SCALE,read_model
from civic import OFFICE, PODIUM
from westfit import solve as fly,loss as west_loss,pairs as west_points
from forumfit import project

PLAN=(639.,752.3)
# The outline traced on the map is included as a prior. The jpeg, a
# schematic site plan, may include the outer volume and secondary eaves.
M1=(1353.3,1594.6,1465.3,1722.0)
MAP_SPAN=(np.array(M1[2:])-M1[:2])*1500/3308*SCALE
FX=28*672/36
CX=333.
G02=[
    (-28.83,-32.56,22.50,78,165),(28.83,-32.56,22.50,589,166),
    (-20.08,-30.50,20.95,160,184),(20.08,-30.50,20.95,506,185),
    (-14.25,-27.70,20.48,216,194),(14.25,-27.70,20.48,450,195),
    (-14.25,-27.70,11.99,215,264),(14.25,-27.70,11.99,451,264),
    (-11.6,-34.05,6.51,225,306),(11.6,-34.05,6.51,436,306),
    (-11.6,-34.05,1.89,224,348),(11.6,-34.05,1.89,436,348)]
# SW, SE, NE, NW. Local measurements on a full-resolution crop at (2336,955)
# rescaled to 58%, and a second at (3274,892) rescaled to 119%.
V124=(np.array([
    [(389,321),(799,190),(422,28),(10,155)],
    [(393,258),(684,168),(414,54),(119,143)],
    [(394,178),(519,139),(411,95),(291,132)]])/.58+[2336,955])*[1080/3840,608/2160]
V125=(np.array([
    [(110,206),(522,223),(513,107),(114,90)],
    [(167,180),(465,188),(458,106),(170,99)],
    [(255,143),(375,147),(374,114),(262,110)]])/1.19+[3274,892])*.5
PARAMETERS=dict(
    east=(0,4.),north=(0,4.),width=(MAP_SPAN[0],3.2),depth=(MAP_SPAN[1],5.7),
    height=(21.47,1.86),middle_x=(.73,.053),middle_y=(.73,.053),step=(2.18,.65),
    sky_x=(.28,.032),sky_y=(.28,.032),lift=(4.72,.84),distance=(82.2,7.52),
    eye=(3.22,.65),principal=(335.,12.7),setback=(1.,.17))
START=np.array([x for x,y in PARAMETERS.values()])
SIGMA=np.array([y for x,y in PARAMETERS.values()])


def center(p):
    return (PLAN[0]+p[0]/SCALE,PLAN[1]-p[1]/SCALE)


def corners(p):
    x,y,w,d,h,mx,my,s,kx,ky,r,*_=p
    u,v=center(p)
    c=np.array([(u-OFFICE[0])*SCALE,(OFFICE[1]-v)*SCALE,-PODIUM])
    a=np.array([[-.5,-.5,1.],[.5,-.5,1.],[.5,.5,1.],[-.5,.5,1.]])
    return [c+a*q for q in [(w,d,h),(w*mx,d*my,h+s),(w*kx,d*ky,h+r)]]


def south(p):
    x,y,w,d,h,mx,my,s,kx,ky,r,D,E,V,K=p
    coords=np.array(G02)[:,:3].copy()
    coords[:,0]*=w/57.66
    coords[:,1]=(coords[:,1]+32.56)*K-d*.5
    coords[:,2]*=h/22.5
    proj=[CX,V]+(coords[:,[0,2]]-[0,E])*[FX,-FX]/(D+coords[:,1:2])
    return coords,proj


def errors(p,cameras):
    front=south(p)[1]-np.array(G02)[:,3:]
    aerial=[]
    for j,views in enumerate([V124,V125]):
        pos=cameras[j*8:j*8+8]
        aerial.append([project(pos,f,trial=True)-b for f,b in zip(corners(p),views)])
    return front,np.array(aerial)


HOLD_G02={2,3,8,9}
HOLD_VIDEO=[{7,9,11},{6,8,10}]


def loss(p,cameras,all_points=False):
    front,aerial=errors(p,cameras)
    # Each layer is constrained to be nearly square. The corners of the
    # outer eave are less ambiguous than the small roof junctions behind it.
    weights=np.array([3.88,4.31,4.64])[None,:,None,None]
    aa=(aerial/weights).reshape((2,12,2))
    if not all_points:
        front=np.delete(front,sorted(HOLD_G02),axis=0)
        aa=np.stack([np.delete(v,sorted(ids),axis=0) for v,ids in zip(aa,HOLD_VIDEO)])
    return np.r_[(p-START)/SIGMA,(p[2]-p[3])/2.31,
                 (p[5]-p[6])/.029,(p[8]-p[9])/.028,
                 (front/1.87).ravel(),aa.ravel()]


def solve(joint=True):
    cameras=fly()
    result=least_squares(loss,START,args=(cameras,not joint),loss='soft_l1',f_scale=1.91)
    assert result.success
    if not joint:return result.x,cameras
    def combined(z):
        v=np.r_[z[:16],cameras[16:]]
        return np.r_[west_loss(v),loss(z[16:],v)]
    both=least_squares(combined,np.r_[cameras[:16],result.x],loss='soft_l1',f_scale=1.85)
    assert both.success
    return both.x[16:],np.r_[both.x[:16],cameras[16:]]


def actual(model,p,cameras,out=None,tool=None,spp=3):
    from hall_frame import FLIGHTS,CENTRE
    from photogates import assess,summarise
    assert np.allclose(CENTRE,center(p),atol=.0001,rtol=0.)
    fit=[[],[]]
    held=[[],[]]
    for j,view in enumerate((V124,V125)):
        for k,(layer,seen) in enumerate(zip(corners(p),view)):
            for i,(q,mark) in enumerate(zip(layer,seen)):
                key=('eave','step','light')[k]+'_'+('sw','se','ne','nw')[i]
                rows=held if 4*k+i in HOLD_VIDEO[j] else fit
                rows[j].append((key,'hall_roof',q,mark.round(3).tolist()))
    data=assess(model,FLIGHTS,cameras,fit,held,OFFICE,.36,out=out,tool=tool,spp=spp)
    # Before the quarter-turn correction the wall was on the south.
    # Keep old saved models readable for historical comparison.
    current='west_wall' in read_model(model)[0]['meta']
    if current:
        from hallfront import solve as fit_wall,axes,HOLD_G
        wall,_=fit_wall()
        coords=axes(wall)[:6].reshape(-1,3)
        coords=np.c_[coords[:,1],-coords[:,0],coords[:,2]]
        pos=np.array([-wall[0],0.,wall[1],0.,0.,FX,CX,wall[2]])
    else:
        coords,_=south(p)
        pos=np.array([0.,-p[11],p[12],90.,0.,FX,CX,p[13]])
        HOLD_G=HOLD_G02
    front,extra=[],[]
    for i,(q,r) in enumerate(zip(coords,G02)):
        level=['eave','soffit','glass_top','glass_bottom','relief_top','relief_bottom'][i//2]
        (extra if i in HOLD_G else front).append((
            level+(('_s' if i%2 else '_n') if current else ('_e' if i%2 else '_w')),'hall_roof' if i<2 else 'auditorium',q,r[3:]))
    ground=assess(model,[('G02','HallShift',(672,448))],pos,[front],[extra],CENTRE,
                  .19,out=out,tool=tool,spp=spp)
    data.update(ground)
    for k,view in data.items():
        view['total']=summarise(view['rows'])
        view['eave']=summarise([r for r in view['rows'] if r['feature'].startswith('eave')])
        print(k,'total',view['total'],'eave',view['eave'])
    return data


def report(model,out,tool=None,spp=3):
    p,cams=solve()
    data=actual(model,p,cams,out,tool,spp)
    def rms(error):
        return round(float(np.sqrt(np.mean(np.sum(np.square(error),axis=-1)))),3)
    trials={}
    for key,(q,c) in [('fixed',solve(False)),('joint',(p,cams))]:
        a,b=errors(q,c)
        neighbours=[]
        for j,obs in enumerate(west_points(c[16:])):
            diff=project(c[8*j:8*j+8],[r[2] for r in obs])-np.array([r[3] for r in obs])
            neighbours.append(rms(diff))
        trials[key]=dict(g02_px=rms(a),outer_px=[rms(rows[0]) for rows in b],
                         all_roof_px=[rms(rows) for rows in b],neighbours_px=neighbours)
    current='west_wall' in read_model(model)[0]['meta']
    wall=None
    if current:
        from hallfront import solve as fit_wall
        v,u=fit_wall()
        wall=dict(WALL=v.tolist(),WING=u.tolist())
    print('historical trials before and after pose adjustment',trials)
    return dict(guide=tuple(np.round(center(p),6)),map_span_m=MAP_SPAN.round(4).tolist(),
                side='west' if current else 'south',wall_current=wall,
                trials_note='parameters and trials retain the original south assumption',
                parameters=dict(zip(PARAMETERS,p.round(5).tolist())),views=data,trials=trials,
                facade_pose=data['G02']['pose'])


if __name__=='__main__':
    from photogates import command
    command(report)
