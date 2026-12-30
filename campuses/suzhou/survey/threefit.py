"""V125, original 3840x2160. Two crops of the same frame.
Main measurements scaled to 1100 from x2090 y1105 width 1650.
Window heads scaled to 976 from x2090 y1495 width 1220.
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
from three_frame import PARAM,point
from canalfit import surface
from scipy.optimize import least_squares
import numpy as np
from stand_frame import AIR
from courtfit import image
def rot(pts,q):
 c,s=np.cos(q[2]),np.sin(q[2])
 w=np.array(pts,float)
 w[:,:2]=w[:,:2]@np.array([[c,s],[-s,c]])+q[:2]
 return w
def pic(pts,q):return (image(AIR,rot(pts,q))-[2090.,1105.])/1.5

PRIOR=np.array([275.141,-599.62,.022,8.619,85.4,93.745,40.24,110.,23.78,30.832,24.763,29.436,
                -12.894,-1.912,24.636,96.124,117.956,27.826,24.111,121.08,129.4,
                24.931,76.81,120.131,100.165,2.523,1.88,1.72,27.711,4.308,.731,3.55,1.983])
WEIGHT=np.array([1.5,2.78,.011,.762,1.5,1.5,2.1,2.57,1.12,1.27,.816,1.194,
               .64,.48,1.,.865,1.14,1.09,1.,.8,1.078,
               1.712,1.77,1.57,1.024,1.44,1.221,1.437,.873,1.84,.66,.51,.912])
def points(q):
 x,y,t,L,R,D,H,N,B,TOP,EAVE,CAP,W,U,V,P,Q,Z,F,I,J,A,K,M,RN,S,T,Y,RED,RIDGE,OFF,DROP,returnY=q
 control=[
 ((0,0,0),(151,411)),((L,0,0),(193,414)),((R,0,0),(590,432)),((D,0,0),(633,434)),
 ((0,0,CAP),(152,269)),((L,0,CAP),(196,271)),((R,0,CAP),(595,290)),((D,0,CAP),(638,293)),
 ((L,H,CAP),(213,202)),((R,H,CAP),(604,221)),((D,H,CAP),(646,223)),
 ((0,N-H,CAP),(192,140)),((L,N-H,CAP),(232,142)),((R,N-H,CAP),(612,160)),((D,N-H,CAP),(652,162)),
 ((0,N,CAP),(208,80)),((L,N,CAP),(248,82)),((D,N,CAP),(659,99)),
 ((L,S,TOP),(199,263)),((R,S,TOP),(595,282)),((L,S+B,TOP),(209,224)),((R,S+B,TOP),(600,239)),
 ((L,N-T-B,TOP),(236,125)),((R,N-T-B,TOP),(610,141)),((L,N-T,TOP),(246,89)),((R,N-T,TOP),(616,104)),
 ((L,S,EAVE),(196,292)),((R,S,EAVE),(594,310)),((L,N-T-B,EAVE),(236,155)),((R,N-T-B,EAVE),(609,169)),
 ((W,0,0.),(84,408)),((U,0,0.),(142,410)),((W,0,V),(85,291)),((U,0,V),(144,293)),
 ((W,H,V),(104,221)),((U,H,V),(162,223)),
 ((W,N-H,V),(128,161)),((U,N-H,V),(182,163)),((W,N,V),(143,101)),((U,N,V),(198,103)),
 ((P,Y,0),(645,438)),((Q,Y,0),(752,439)),((P,RIDGE,Z),(649,282)),((Q,RIDGE,Z),(755,285)),
 ((P,N-returnY,Z),(669,108)),((Q,N-returnY,Z),(766,109)),((P,Y,F),(647,312)),((Q,Y,F),(754,316)),
 ((I,0,0),(774,442)),((J,0,0),(816,444)),((I,-OFF,RED),(776,310)),((J,-OFF,RED-DROP),(820,329)),
 ((I,N,RED),(788,113)),((J,N,RED-DROP),(827,130)),
 ((A,0,0),(276,419)),((K,0,0),(545,430)),((M,Y,F),(772,320)),
 ((RN,Y,F),(669,312))]
 return np.array([p for p,v in control]),np.array([v for p,v in control])
def solve():
 def diff(q):
  pts,obs=points(q)
  return np.r_[(pic(pts,q)-obs).ravel()/2.8,(q-PRIOR)/WEIGHT]
 return least_squares(diff,PRIOR,loss='soft_l1').x.round(6)


def check_sills(q):
 from three_frame import L,W,U,K,R
 from three import FLOORS
 obs=[[(101,157),(102,131),(104,105),(104,78),(105,52)],
      [(231,164),(232,137),(233,111),(233,85),(235,58)],
      [(654,184),(708,167),(709,141),(709,114),(710,89)]]
 targets=[(x if j<2 or i else K,-.1565,h-(1.325 if i else 1.824))
          for j,x in enumerate((W,L,R)) for i,h in enumerate(FLOORS[1:])]
 return np.array(targets),np.array(obs).reshape(-1,2)


def rows(q):
 def residual(a):
  targets,obs=check_sills(q)
  targets[:,2]=np.tile(a,3)-np.tile([1.824]+[1.325]*4,3)
  dx=(image(AIR,rot(targets,q))-[2090.,1495.])*.8-obs
  return np.r_[dx[:10,1]/2.16,np.diff(a,n=2)/.171,(a-[5.,9.51,14.,18.5,23.])/.56]
 return least_squares(residual,np.array([5.,9.51,14.,18.5,23.])).x.round(5)


def grades(meta,read):
    def patch(x,y,u,v):
        return sh.Polygon([point(a,b,0.)[:2] for a,b in [(x,y),(u,y),(u,v),(x,v)]])
    view=patch(-34.,-13.,208.,177.)
    lake=surface(meta,read,'lize',['lake'],view)
    street=sh.union_all([surface(meta,read,'link_'+key,['slate','walk','step','stone'],view)
                         for key in ['south','lize_w','dining_e']])
    fields={}
    for key in ('research_3','research_3_c','research_3_d','research_3_yard'):
        base=surface(meta,read,key,['base','walk','stone','step'],view)
        assert base.area>80
        fields[key]=dict(road=round(base.distance(street),3),water=round(base.distance(lake),3))
    print('Clearances in m',fields,flush=True)
    assert min(r['water'] for r in fields.values())>.91
    assert min(r['road'] for k,r in fields.items() if k!='research_3_yard')>.7
    assert not lake.intersects(street)
    return fields


def run(model,out=None,tool=None,spp=4):
    from three import FLOORS
    from scipy.spatial import cKDTree
    q=solve()
    assert np.allclose(q,PARAM,rtol=0,atol=4.e-6)
    assert np.allclose(rows(q),FLOORS[1:],rtol=0,atol=2.e-5)
    meta,read=read_model(model)
    verts=np.vstack([read(p)[0] for p in meta['parts'] if p['key'].startswith('research_3')])
    a,b=points(q)
    c,d=check_sills(q)
    error,index=cKDTree(verts).query(np.vstack([a,c]))
    actual=rot(verts[index],q)
    window=image(AIR,actual[len(a):])-d/.8-[2090.,1495.]
    top=image(AIR,actual[:len(a)])-b*1.5-[2090.,1105.]
    mask=hidden(meta,read,'ThirdFlight',AIR,ORIGIN,(2090.,1105.,1650.,928.125),actual)
    result=dict(params=q.tolist(),nearest=error.tolist(),shape=stats(top),
                headers=stats(window[:10]),hold=stats(window[10:]),hidden=mask)
    print('V125',[(k,round(result[k]['rms'],3)) for k in ('shape','headers','hold')],
          error.max(),mask,flush=True)
    assert error.max()<.0001 and result['shape']['rms']<4.1 and result['hold']['rms']<6.5
    result['check']=grades(meta,read)
    return result


if __name__=='__main__':
    command(run)
