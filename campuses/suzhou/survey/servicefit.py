"""#5 at original image resolution. V125 and V272.70 use independent lenses."""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,rotate,GRID
from civic import xyz
from check import apply
from service_frame import CORNERS
from photogates import command
from twofit import metrics
from visibility import hits
from stand_frame import AIR,ORIGIN,FIELD
from west_court_frame import FLIGHT
from courtfit import image,ud
# Original pixels from V272.70 and V125 crops. Both from south, opposite sides.
LEFT=np.array([(374.,161.),(1013.,121.),(371.,690.),(1002.,648.),
               (371.,593.),(1004.,546.),(372.,503.),(1005.,460.),
               (372.,414.),(1006.,373.),(373.,324.),(1008.,281.),
               (375.,272.),(1009.,230.)])*(896/1120)+[1400.,0.]
RIGHT=np.array([(56.,353.),(551.,371.),(58.,768.),(551.,781.),
                (59.,701.),(550.,713.),(57.,628.),(550.,647.),
                (56.,557.),(550.,575.),(55.,481.),(550.,499.),
                (55.,437.),(548.,455.),(178.,155.),(654.,169.)])*(296/772)+[1970.,105.]
AOUT=[2,5,6,9,12]
BOUT=[1,3,4,7,8,13,14]


def loc(c):
    w,e,n,b,z,h,l,s,crown=c
    return [(x,b,d) for d in (z,0.,h,h+l,h+2*l,s,crown) for x in (w,e)]+[(w,n,z),(e,n,z)]


def errors(q):
    p=loc(q)
    return ud(FLIGHT,p[:-2])-LEFT,image(AIR,p)-RIGHT


def fit():
    m=np.array([135.,170.,170.,103.,29.78,5.12,4.61,20.,23.])
    s=np.array([3.,3.,6.,4.,3.,.59,.43,2.,2.])
    def cost(q):
        a,b=errors(q)
        return np.r_[(q-m)/s,(q[7]-q[5]-q[6]*3.)/.33,
                     np.delete(a,AOUT,axis=0).ravel()/3.78,np.delete(b,BOUT,axis=0).ravel()/2.784]
    return least_squares(cost,m).x


def readback(meta,read):
    a,b=rotate(1.,0.,-GRID)
    basis=np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])
    mesh=[]
    for part in meta['parts']:
        if part['key'] not in ('services','service_roof'):continue
        v,_,_,t=read(part)
        assert len(t)==1
        mesh.append((apply(v,t[0])-xyz(ORIGIN,0.,0.,0.))@basis)
    cloud=np.vstack(mesh)
    d,idx=cKDTree(cloud).query(loc(CORNERS))
    assert max(d)<.125,d
    return cloud[idx]


def fins(meta,read):
    """Check transverse centre offsets on V125, rectified on the south plane.

    Only V272.70 was used to choose fin centres and widths. The rectification
    uses the joint box model so it cannot give an independent scale check.
    """
    a,b=rotate(1.,0.,-GRID)
    basis=np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])
    v,_,ma,t=read(next(p for p in meta['parts'] if p['key']=='service_ribs'))
    assert len(t)==1
    boxes=((apply(v,t[0])-xyz(ORIGIN,0.,0.,0.))@basis).reshape(-1,8,3)
    color=next(i for i,m in enumerate(meta['materials']) if m[0]=='service_fin')
    panels=boxes[ma[::6]==color]
    w,_,_,y,z=CORNERS[:5]
    out=[]
    for row,u in [(235,[44,107,181,250,329,392,465,537,614,686,754,822]),
                  (171,[58,126,183,239,317,386,457,523,602,672,742,807])]:
        h=z-row/23.
        cut=panels[(panels[:,:,1].max(1)<y+.13)&
                   (panels[:,:,2].min(1)<h)&(panels[:,:,2].max(1)>h)]
        assert len(cut)==12,len(cut)
        x=np.sort(cut[:,:,0].mean(1))
        observed=w+np.array(u)/23.
        ref=image(AIR,[(c,y,h) for c in observed])
        pred=image(AIR,[(c,cut[0,:,1].min(),h) for c in x])
        out.extend(pred[:,0]-ref[:,0])
    assert max(abs(np.array(out)))<4.5
    return dict(n=len(out),dx_px=np.round(out,3).tolist(),
                rms_px=float(np.sqrt(np.mean(np.square(out)))))


def inspect(meta,read,pts,frame,camera,base,u,v,w):
    view=meta['cameras'][frame]
    eye=xyz(base,*camera[:3])
    assert np.allclose(view['eye'],eye,rtol=0,atol=.0004)
    assert np.allclose(view['offset'],(np.array(camera[6:8])-[u,v])/w-[.5,9/32])
    assert abs(camera[8]-view['roll'])<.00001
    assert abs(36.*camera[5]/w-view['lens'])<.0001
    rays=hits(meta,read,eye,[xyz(ORIGIN,*p) for p in pts],pad=.424)
    return [(i,r['part'],float(r['foreground_m'])) for i,r in enumerate(rays) if r['blocked']]


def run(model,out=None,tool=None,spp=4):
    q=fit()
    assert max(abs(q-CORNERS))<.00002
    meta,read=read_model(model)
    p=readback(meta,read)
    f=metrics(ud(FLIGHT,p[:-2])-LEFT,AOUT)
    v=metrics(image(AIR,p)-RIGHT,BOUT)
    report=dict(corners=CORNERS,southwest=f,southeast=v,second_view_fins=fins(meta,read),
                blocked_sw=inspect(meta,read,p[:-2],'ServiceFlight',FLIGHT,FIELD,1360,0,1120),
                blocked_se=inspect(meta,read,p,'ServiceSky',AIR,ORIGIN,1807,116,528))
    print('service',report,flush=True)
    assert f['held']<3.4 and v['held']<5.3
    return report


if __name__=='__main__':
    command(run)
