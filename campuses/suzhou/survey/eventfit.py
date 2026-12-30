"""Relative dimensions and registered views of an independent historical prop."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model
from check import tri,apply
from photogates import command
import numpy as np
from scipy.optimize import least_squares
from forumfit import project
import scholar_event as E

# V131.4, NJU group photograph and luminaire tops in native pixels.
V=np.array([[238,69],[886,65],[887,305],[238,308],[461,92],[963,90],[965,286],[462,288]])*2864/1112+[541,720]
G=np.array([[43,49],[730,69],[723,319],[42,306],[282,82],[800,96],[800,300],[279,288]])*1590/894+[1878,1168]
LAMP=[720,600]+np.array([[72,52],[1129,94]])*3987/1250


def panel(w,h,x,y,z):
    return np.array([[x+i*w*.5,y,z+j*h*.5]for i,j in ((-1,1),(1,1),(1,-1),(-1,-1))])


A=panel(E.BACK[0],E.BACK[2],0.,-E.BACK[1]/2,.791)
F=panel(E.FACE[0],E.FACE[2],E.MOVE[0],E.MOVE[1]-E.FACE[1]/2,E.MOVE[2])
C=np.vstack([A,F])
SEED=np.array([[0.,-15.,1.5,90.,-2.,7110.,1920.,1080.,0.],
               [-4.5,-19.,1.52,76.,-1.,6750.,2727.,1175.,.011]])
SIG=np.array([[2.29,6.24,.46,6.,4.3,2990.,40.,40.,.017],
              [5.,9.91,.39,17.,3.1,2951.,266.,227.,.015]])


def pix(c,p):return project(c[:8],p,roll=c[8],trial=True)


def both():
    # The pale stone rectangle fixes the metric scale.
    a0=np.r_[SEED.ravel(),4.768,.12,.09,2.796,.164,.818,.789,2.722,1.065]
    sig=np.r_[SIG.ravel(),.58,.34,.637,.267,.091,.083,.081,.113,.088]
    W=np.array([[3.,3.,4.,25.,3.,4.,3.,3.],[47.,4.,6.,24.,2.,12.,8.,2.]])[:,:,None]
    def diag(x):
        w,u,v,h,d,x0,z0,L,H=x[18:]
        control=np.vstack([A,panel(L,H,x0,-.123-d,z0)])
        a=pix(x[:9],control)-V
        b=pix(x[9:18],control)-G
        return np.array([a,b]),pix(x[9:18],[(u-w,v,h),(u+w,v,h)])-LAMP
    def cost(x):
        p,q=diag(x)
        return np.r_[(x-a0)/sig,(p/W).ravel(),q.ravel()/7.4]
    lo=a0-8*sig
    lo[22]=.014
    l=least_squares(cost,a0,x_scale=sig,loss='soft_l1',bounds=(lo,a0+8*sig))
    return l.x,diag(l.x)


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    from catalog import bundles
    assets=bundles(meta,read)
    assert list(assets)==['grove_event'] and assets['grove_event']['local_only']
    parts={p['key']:p for p in meta['parts']}
    def mesh(key):
        v,f,m,t=read(parts[key])
        assert len(t)==1
        q=apply(v,t[0])
        a,b,c=q[tri(f)].transpose(1,0,2)
        assert min(np.linalg.norm(np.cross(b-a,c-a),axis=1))>1.e-8
        return q
    core=mesh('event_stone')
    posts=mesh('event_lights')
    first=mesh('event_type')
    cloth=mesh('event_cloth')
    assert np.min(cloth[:,2])<.009 and first[:,1].min()<core[:,1].min()
    errors=np.min(np.linalg.norm(C[:,None]-core[None,:],axis=2),axis=1)
    assert errors.max()<.0001
    w,u,v,h=E.LIGHT
    tops=np.array([[u-w,v,h],[u+w,v,h]])
    for p in tops:
        ends=posts[(np.abs(posts[:,0]-p[0])<.23)&(np.abs(posts[:,2]-h)<.0001)]
        assert len(ends)==4 and np.linalg.norm(ends.mean(0)-p)<.0001
    estimate,fit=both()
    fitted=np.r_[E.FILM,E.GROUP,E.LIGHT,-F[0,1]+A[0,1],E.MOVE[0],E.MOVE[2],E.FACE[0],E.FACE[2]]
    assert np.max(abs(estimate-fitted))<.00075
    rms=[]
    held=[]
    for c,p,key,keep in [(E.FILM,V,'UnveilFilm',[0,1,2,4,5,6,7]),
                         (E.GROUP,G,'UnveilGroup',[1,2,4,7])]:
        assert np.allclose(meta['cameras'][key]['eye'],c[:3])
        delta=np.linalg.norm(pix(c,C)-p,axis=1)
        rms.append(float(np.sqrt(np.mean(delta[keep]**2))))
        held.append(delta.tolist())
    assert rms[0]<2.5 and rms[1]<4.
    q=pix(E.GROUP,tops)-LAMP
    assert np.linalg.norm(q,axis=1).max()<4.
    print('historical',rms,'corners',max(held[1]),'lamp',q,'faces',assets['grove_event']['triangles'])
    return dict(rms=rms,all_corners=held,posts=q.tolist(),fit=estimate.tolist(),
                stone_vertex_m=max(errors),asset=assets['grove_event'])


if __name__=='__main__':
    command(run)
