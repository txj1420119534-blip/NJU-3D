"""V125 through the gap between the main gym and the residence row.
Use the smaller south projection to read the exposed support heights.
"""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from photogates import command
from pufit import hidden
from clubfit import stats
from geometry import read_model
from north_frame import AIR_ONLY,GATE,ORIGIN
from courtfit import image
from stand_frame import AIR
from scipy.optimize import least_squares
# V125 crop x2190,y87,width263 enlarged to 947. Portico under the main roof.
OBS=np.array([[163,266],[319,266],[139,215],[203,407],[282,407],[202,268],[282,268],
              [286,208],[257,154],[333,410],[424,411],[334,247],[424,248]])
LOWER=np.array([[244.,366.],[241.,336.],[242.,306.]])
GUESS=np.array([165.2,288.893,9.471,8.598,6.98,1.403,2.701,4.918,.224,
                172.21,289.27,12.071,13.09,2.04,175.186,5.475,1.041])
def mark(q):
    x,y,d,h,b,k,r,w,t,X,Y,Z,L,m,n,u,o=q
    return [(x,y,h),(x+d,y,h),(x-b*.21,y+b,h+k),(x+r,y+t,.04),(x+r+w,y+t,.04),
            (x+r,y+t,h),(x+r+w,y+t,h),(X,Y,Z),(X-.231*L,Y+L,Z),
            (n,Y+o,.04),(n+u,Y+o,.04),(n,Y+o,Z-m),(n+u,Y+o,Z-m)]
def gp(points):return (image(AIR,points)-[2190.,87.])*947./263
def slit(q):
    return [(q[0]+q[6]+q[7]/2,q[1]+q[8]-.082,z) for z in (2.584,4.533,6.463)]
def cost(q):
    base=(q-GUESS)/[2.,2.114,.94,.94,1.734,.313,1.12,.68,.425,2.,1.957,1.13,1.11,.48,2.,.773,.482]
    return np.r_[(gp(mark(q))-OBS).ravel()/6.29,base,(q[8]-.252)/.097,(q[10]-q[1]-2.181)/.611]
def fit():return least_squares(cost,GUESS).x.round(6)


def bridges(meta,read):
    from geometry import GRID,mapxy,SCALE
    from check import apply
    c,s=np.cos(GRID),np.sin(GRID)
    results={}
    def width(name,a,b,h,mat,expected,road):
        v,f,m,t=read(next(p for p in meta['parts'] if p['key']==name))
        label=next(i for i,w in enumerate(meta['materials']) if w[0]==mat)
        pt=apply(v[np.unique(f[m==label])],t[0])
        xy=(pt[:,:2]-mapxy(*ORIGIN))@np.array([[c,-s],[s,c]])
        tang=np.subtract(b,a)
        norm=np.linalg.norm(tang)
        tangent=tang/norm
        u=(xy-a)@tangent
        sel=(abs(u-norm/2)<5.3)&(abs(pt[:,2]-h)<.0004)
        dist=(xy[sel]-a)@np.array([-tangent[1],tangent[0]])
        assert len(dist)>=4
        dim=float(np.ptp(dist))
        results[name]=dict(vertices=len(dist),deck=round(dim,4),height=h,
                           paved=road,nominal=expected)
        assert abs(dim-expected)<.015
    x=171*SCALE
    width('link_dorm',(x,196.3),(x,218.7),.047,'step',15.402,6.13)
    width('link_clinic',(321.619,266.622),(358.718,251.284),.051,'stone',7.969,6.217)
    return results


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    # The original aerial-only solution is the prior for pierfit.py.
    assert np.allclose(fit(),AIR_ONLY,rtol=0,atol=.000005)
    parts=[p for p in meta['parts'] if p['key'] in ('gate_48','gate_48_fold')]
    verts=np.vstack([read(p)[0] for p in parts])
    targets=mark(GATE)
    dist=np.linalg.norm(verts[:,None]-targets,axis=2)
    actual=verts[np.argmin(dist,axis=0)].astype(float)
    # Slot centre via the centre of the 8 corners in the dark panel.
    built=[]
    v,f,ma,t=read(next(p for p in parts if p['key']=='gate_48'))
    ink=next(i for i,m in enumerate(meta['materials']) if m[0]=='ink')
    panes=v[np.unique(f[ma==ink])]
    for q in slit(GATE):
        corners=panes[np.all(np.abs(panes-q)<[.944,.046,.406],axis=1)]
        assert len(corners)==8
        built.append(corners.mean(axis=0).astype(float))
    dx=(gp(actual)-OBS)*263/947
    held=(gp(built)-LOWER)*263/947
    mask=hidden(meta,read,'NorthFlight',AIR,ORIGIN,(2158.,65.,328.,184.5),np.vstack([actual,built]))
    result=dict(params=GATE,nearest=dist.min(axis=0).tolist(),frame=stats(dx),slots=stats(held),
                hidden=mask,bridges=bridges(meta,read))
    print('North portico',[(k,round(result[k]['rms'],3)) for k in ('frame','slots')],
          max(result['nearest']),mask,flush=True)
    assert max(result['nearest'])<.001 and result['slots']['rms']<1.25
    return result


if __name__=='__main__':
    command(run)
