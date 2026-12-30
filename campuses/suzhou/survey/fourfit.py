"""V125, 3840 x 2160 source, 1:1 crop from (0,870).
44 coupled roof and ground corners. Ten separate south visor ends.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import shapely as sh
from geometry import read_model
from pufit import hidden
from stand_frame import ORIGIN
from clubfit import stats
from photogates import command
from four_frame import PARAM,point
from canalfit import surface
from scipy.optimize import least_squares
import numpy as np
from stand_frame import AIR
from courtfit import image
from threefit import rot

PRIOR=np.array([10.284,-600.549,.0099,117.24,30.15,25.24,1.964,26.11,31.71,31.741,47.969,
                83.983,75.771,110.639,74.171,83.843,22.682,51.776,45.75,85.681,135.612,174.043,23.68,
                -60.327,29.261,84.831,111.538,-29.236,134.067,177.483,206.766,53.839,
                -24.042,8.341,69.096,28.991,2.508])
WEIGHT=np.array([1.147,1.277,.011,1.634,.961,.92,.437,1.873,1.688,.875,.711,
                 1.636,2.723,1.782,1.716,1.337,1.962,1.9,1.854,1.741,2.33,1.974,.975,
                 1.812,1.631,1.745,1.725,1.732,2.011,1.772,1.787,1.886,
                 1.732,1.728,2.115,.988,.66])

def controls(q):
    (x,y,t,W,H,E,L,A,AR,ST,END,BX,B,B2,K,G,CX,CR,C,C2,S,S2,Z,DW,DR,D,D2,
     FX,F,F1,F2,FR,VR,V,V2,VH,R)=q
    control=[
        ((0,0,0),(345,747)),((W,0,0),(1202,792)),
        ((0,0,E),(340,573)),((W,0,E),(1201,615)),
        ((ST,0,0),(576,758)),((END,0,0),(696,765)),
        ((R,L,H),(358,532)),((ST,L,H),(571,541)),((ST+8.37,L,H),(636,546)),((W-R,L,H),(1185,570)),
        ((R,A-L,H),(412,475)),((W-R,AR-L,H),(1238,489)),
        ((BX,B,E),(1089,416)),((W,B,E),(1306,427)),
        ((BX+L,B+L,H),(1092,379)),((W-R,B+L,H),(1300,386)),((W-R,B2-L,H),(1344,313)),
        ((K+L,G+L,H),(1039,354)),((K+L,B2-L,H),(1077,302)),
        ((CX,C,Z),(592,475)),((CR,C,Z),(793,486)),((CX,C2,Z),(662,380)),
        ((CX,S,Z),(749,277)),((CR,S,Z),(948,281)),((CX,S2,Z),(828,177)),
        ((DW+L,D+L,H),(125,312)),((DR-L,D+L,H),(719,339)),
        ((DW+L,D2-L,H),(176,254)),((DR-L,D2-L,H),(763,285)),
        ((DW,D,E),(113,350)),((DR,D,E),(725,377)),
        ((DW+L,F+L,H),(223,211)),((FX-L,F+L,H),(423,218)),
        ((FX-L,F1+L,H),(494,126)),((FR-L,F1+L,H),(1012,145)),
        ((DW+L,F2-L,H),(356,70)),((FR-L,F2-L,H),(1048,95)),
        ((DW,F,E),(209,252)),((FX,F,E),(426,258)),((FR,F1,E),(1023,179)),
        ((VR,V,0),(192,713)),((VR,V,VH),(181,510)),((VR,V2,VH),(300,370)),
        ((DW,V2,VH),(69,354))]
    return np.array([p for p,v in control]),np.array([v for p,v in control])


def view(q):
    pts,obs=controls(q)
    return image(AIR,rot(pts,q))-[0.,870.],obs

def solve():
    def diff(q):
        pts,obs=view(q)
        return np.r_[(pts-obs).ravel()/3.27,(q-PRIOR)/WEIGHT,
                     (q[19]-q[25]+1.77)/.337,(q[21]-q[29]+1.984)/.366]
    # Keep the exterior cameras in the original A frame. The high front
    # walls of D and F hid the northern ends of both green bars.
    first=least_squares(lambda q:diff(q)[:-2],PRIOR,loss='soft_l1').x
    def local(values):
        q=first.copy()
        q[16:23]=values
        return q
    inner=least_squares(lambda row:diff(local(row)),first[16:23],loss='soft_l1')
    return local(inner.x).round(6)



def headers():
    from four import FLOORS,BAYS
    obs=[[725,739],[724,708],[724,675],[723,644],[723,612],
         [1074,754],[1076,723],[1076,691],[1076,659],[1077,628]]
    a,b=BAYS[1][0]-.044,BAYS[-1][1]+.044
    return np.array([(x,-1.1775,h-.394) for x in (a,b) for h in FLOORS[1:]]),np.array(obs)


def lanes(meta,read):
    window=sh.Polygon([point(x,y,0.)[:2] for x,y in
                      [(-92.,-11.),(140.,-11.),(140.,224.),(-92.,224.)]])
    road=sh.union_all([surface(meta,read,'link_'+k,['asphalt','slate','step','walk','stone'],window)
                       for k in ['south','west_loop','platform','library_n']])
    assert road.area>3900.
    gap={}
    labels=['rosebrick','marl','lab_ash','pearl','inside','lab_lip','lab_band','parchment']
    for key in ('research_4','research_4_b','research_4_ce','research_4_d',
                'research_4_f','vivarium','public_19','public_20'):
        face=surface(meta,read,key,labels,window)
        assert face.area>300.,(key,face.area)
        gap[key]=round(road.distance(face),4)
    print('Road margins m',gap,flush=True)
    assert min(gap.values())>1.
    return gap


def run(model,out=None,tool=None,spp=4):
    from scipy.spatial import cKDTree
    q=solve()
    assert np.allclose(q,PARAM,rtol=0.,atol=4.e-6)
    assert 1.5<q[25]-q[19]<2.5 and 1.5<q[29]-q[21]<2.5
    meta,read=read_model(model)
    verts=np.vstack([read(p)[0] for p in meta['parts'] if p['key'].startswith('research_4')
                     or p['key']=='vivarium'])
    a,b=controls(q)
    c,d=headers()
    error,index=cKDTree(verts).query(np.vstack([a,c]))
    actual=rot(verts[index],q)
    window=image(AIR,actual[len(a):])-d-[0.,870.]
    top=image(AIR,actual[:len(a)])-b-[0.,870.]
    mask=hidden(meta,read,'FourFlight',AIR,ORIGIN,(0.,870.,1544.,868.5),actual)
    result=dict(params=q.tolist(),nearest=error.tolist(),shape=stats(top),
                west=stats(window[:5]),east=stats(window[5:]),hidden=mask)
    print('V125',[(k,round(result[k]['rms'],3)) for k in ('shape','west','east')],
          error.max(),mask,flush=True)
    assert error.max()<.0001 and result['shape']['rms']<4.1 and result['east']['rms']<3.7
    result['clearance_m']=lanes(meta,read)
    return result


if __name__=='__main__':
    command(run)
