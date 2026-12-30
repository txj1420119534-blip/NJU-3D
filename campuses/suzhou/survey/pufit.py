"""G12, V125 and V272.70. Reconstruct the two residential blocks together.

V frames are locked to #30 and #32. G uses 900x600 readings, with additional
window bands sampled on crops of the 6000x4000 original. Absolute heights
and location are weak. Keep an eye-height prior outside the gable eaves and
an east limit clear of the mapped roofs on the south side of the court.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from forumfit import project
from courtfit import image,ud
from stand_frame import AIR,ORIGIN,FIELD
from west_court_frame import FLIGHT
from pu_frame import GROUND,EST,GATE
from photogates import command
from geometry import read_model,GRID,rotate
from civic import xyz
from visibility import hits
from clubfit import stats


def corners(q):
    x,X,a,b,d,h=q[:6]
    return [np.array([(x,y,h),(X,y,h),(x,y+d,h),(X,y+d,h)]) for y in (a,b)]


def stop(q):return image(AIR,q)


def high(q):return ud(FLIGHT,q)

def plane(p):return (stop(p)-[2290.,148.])*2.


def side(p):return (high(p)-[2920.,0.])*(863/920)


ca=np.array([[213.,269.],[852.,288.],[244.,199.],[881.,221.]])
cb=np.array([[138.,441.],[811.,463.],[170.,366.],[840.,386.]])
ha=np.array([[177.,191.],[62.,67.],[165.,646.]])
hb=np.array([[475.,501.],[347.,370.],[458.,940.]])


def gtop(u,q,show=False):
    x,X,y,r,d,h,t,c,B,S=q
    roof=[(X,r,h),(X,r+d,h),(x,r,h),(x+(X-x)*2.5/8.5,r,h),
          (x+(X-x)*3.5/8.5,r,h),(X,y,h),(X,r+.334*d,h),(X,r+.398*d,h)]
    obs=np.array([(405.,94.),(644.,162.),(282.,288.),(306.,247.),(316.,236.),
                  (868.,230.),(491.,118.),(506.,122.)])
    levels=np.column_stack([np.array([452.,450.,445,441,435,429,425,420]),[235.,344.,451.,565.,684.,812.,939.,1074.]])
    levels=(levels*(2739-1701)/519+[1701,574])*.15
    points=[(X-(X-x)*.5/8.5,r,h-c-i*t) for i in range(len(levels))]
    end=np.array([(359.,172.),(361.,234.),(365.,301.),(369.,364.),
                  (375.,437.),(380.,509.),(385.,583.),(388.,660.)])
    side=(end*2120./660+[2450.,603.])*.15
    span=[(X,r+B*d,h-c-i*t) for i in range(len(side))]
    def g(p):return project(u[:8],p,trial=True,roll=u[8])
    gate=[(295.5,-46.87+i*S,z) for i,z in [(-1.,.01),(1.,.01),(-1.21,4.02),(1.21,4.02)]]
    posts=np.array([[70.,548.],[400.,548.],[0.,411.],[459.,439.]])
    a,b,k,m=g(roof)-obs,g(points)-levels,g(span)-side,g(gate)-posts
    if show:return a,b,k,m,np.array(roof+points+span)
    return np.r_[a.ravel()/[2.,2.,2.,2.,2.2,2.6,4.,4.,4.,4.,2.,2.,2.,2.,2.,2.],
                 b.ravel()/1.7,k[:3].ravel()/2.,m[:2].ravel()/27.,
                 (g([(264.8,-57.02,25.53)])[0]-[91.,266.])/10.]


qi=np.array([223.4,285.39,39.,-31.,30.,40.,3.64,5.14,.535,8.])
ui=np.array([329.,-48.,1.62,155.,19.,600.,450.,300.,.0])


def cost(u,q,show=False):return np.r_[gtop(u,q,show),(u-ui)/[.17,7.,.125,11.,8.,16.,5.,5.,.012]]


def pho(q,p=False):
    x,X,y,r,d,h,t,c,B,S=q
    Q,P=corners(q)
    m=plane(Q[:4])-ca;n=plane(P[:4])-cb
    M=side(Q[[0,2]])-ha[:2];N=side(P[[0,2]])-hb[:2]
    j=side([(x+1.82,y,h-c-k*t) for k in range(9)])[:,1]-[253.,299.,345.,391.,437.,482.,529.,575.,621.]
    k=side([(x+1.82,r,h-c-k*t) for k in range(8)])[:,1]-[571,617,664,712,759,805,854,903]
    g=stop([(X-11.,r,h-c-k*t) for k in range(8)])[:,1]-[403,422,441,460,479,499,518,537]
    if p:return (np.vstack((m,n))*.5,np.vstack((M,N))*920/863,j*920/863,k*920/863,g)
    return np.r_[m.ravel()/6,n.ravel()/6,M.ravel()/7,N.ravel()/7,
                 (j-j.mean())/1.2,(k-k.mean())/1.2,(g-g.mean())/1.2,
                 j.mean()/6,k.mean()/6,g.mean()/3,
                 (q-qi)/[2.,.12,2.5,2.,1.,2.,.13,.24,.02,1.],(h-c-8.5*t-4.1)/.36]


def joint(v):return np.r_[cost(v[:9],v[9:]),pho(v[9:])]


def fit():
    return least_squares(joint,np.r_[ui,qi]).x


def postfit():
    def geo(s):
        x,y,w,n,h,e,d,z,extra=s
        return np.array([(x,y+i*u,.03) for i in (-1,1) for u in (w,n)]+
                        [(x+e,y+i*(w+extra),h) for i in (-1,1)]+
                        [(x-d/2,y+i*(w+extra-e-d/2),z) for i in (-1,1)])
    actual=np.array([(61.,548.),(156.,548.),(399.,548.),(319.,548.),
                     (12.,412.),(459.,439.),(131.,386.),(328.,405.)])
    prior=np.array([299.52,-44.71,7.243,3.61,5.19,1.42,6.725,7.3,2.4])
    def score(r):
        return np.r_[((image(GROUND,geo(r))-actual)/[4.,5.]).ravel(),
                     (r-prior)/[.71,1.,.47,.41,.462,.427,.839,.579,.681]]
    sol=least_squares(score,prior).x
    assert np.allclose(sol,GATE,rtol=0.,atol=.00005)
    return geo(GATE),image(GROUND,geo(GATE))-actual


def hidden(meta,read,key,pose,base,crop,pts):
    u,v,w,h=crop
    eye=xyz(base,*pose[:3])
    cam=meta['cameras'][key]
    assert np.allclose(cam['eye'],eye,rtol=0,atol=.001)
    assert np.allclose(cam['offset'],(np.array(pose[6:8])-[u+w/2,v+h/2])/w)
    assert abs(cam['roll']-pose[8])<.00009
    assert abs(cam['lens']-36.*pose[5]/w)<.00051
    result=hits(meta,read,eye,[xyz(ORIGIN,*pt) for pt in pts],pad=.692)
    return [(i,p['part'],round(float(p['foreground_m']),3))
            for i,p in enumerate(result) if p['blocked']]


def run(model,out=None,tool=None,spp=4):
    from village import check
    meta,read=read_model(model)
    v=fit()
    assert np.allclose(v,np.r_[GROUND,EST],rtol=0.,atol=.00007)
    u,q=v[:9],v[9:]
    Q,P=corners(q)
    # Check every top corner in the saved meshes, independently of metadata.
    delta=[]
    for key,box in [('a',Q),('b',P)]:
        part=next(p for p in meta['parts'] if p['key']=='dorm_26_'+key)
        pts,_,_,poses=read(part)
        x,y,z,angle,scale=poses[0]
        assert abs(angle-GRID)<.00001 and scale==1
        for pt in box:
            a,b,c=xyz(ORIGIN,*pt)
            target=(*rotate(a-x,b-y,-angle),c-z)
            delta.append(float(np.linalg.norm(pts-target,axis=1).min()))
    a,b,k,m,g=gtop(u,q,True)
    i,j,h,l,t=pho(q,True)
    post,post_delta=postfit()
    # Transparent openings, the front edge of the parapet and the other
    # six faces can be occluded. Keep the back corners in the residuals.
    report=dict(parameters=v.tolist(),nearest_vertex_m=delta,G12_roof=stats(a),
                G12_near=stats(b),G12_end=stats(k[:3]),G12_held=stats(k[3:]),
                G12_gate_prior=stats(m),G12_gate=stats(post_delta),V125=stats(i),V272=stats(j),
                V125_A_y=stats(t),V272_A_y=stats(l),V272_B_y=stats(h),
                hidden_G12=hidden(meta,read,'PuPhoto',GROUND,ORIGIN,(0,0,900,600),np.vstack((g,post))),
                hidden_V125=hidden(meta,read,'PuFlights',AIR,ORIGIN,(2250,90,723,482),np.vstack((Q,P))),
                hidden_V272=hidden(meta,read,'PuColumns',FLIGHT,FIELD,(2328,0,1512,1134),
                                  np.vstack((Q,P))[[0,2,4,6]]),
                village=check(model))
    print('Pu',[(k,round(a['rms'],3)) for k,a in report.items() if isinstance(a,dict) and 'rms' in a],
          'nearest',max(delta),report['hidden_G12'],flush=True)
    assert max(delta)<.46,delta
    assert report['G12_held']['rms']<6.
    assert report['V125']['rms']<9.
    assert report['V272']['rms']<17.
    return report


if __name__=='__main__':
    command(run)
