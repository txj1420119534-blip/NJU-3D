"""Public silhouette of building 31. Anticipate drift on the extreme left of V272."""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from stand_frame import AIR,GRASS,DX,ORIGIN,FIELD
from geometry import GRID,rotate,read_model
from civic import xyz
from check import apply
from courtfit import image,ud
from west_court_frame import FLIGHT
from photogates import command
from visibility import hits


def sky(p):
    return (image(AIR,p)-[993.,126.])*2


def field(p):
    return image(GRASS,np.array(p)-[DX,0.,0.])*(4485./1470.)-[3470.,916.]


def zoom(p):
    return ud(FLIGHT,p)-[0.,31.]


AIR_BOX=np.array([[601.,104.],[909.,111.],[946.,67.],[639.,60.],
                  [606.,242.],[918.,248.],[945.,223.]])
TERRACE=np.array([[32.,343.],[157.,317.],[301.,299.],[535.,268.],
                  [729.,233.],[903.,208.],[1001.,197.]])
TOWER=np.array([[630.,125.],[708.,108.],[802.,86.],[923.,57.],[1000.,40.]])
SKIRT=np.array([[517.,272.],[551.,284.],[615.,294.],[702.,298.],
                [790.,296.],[882.,286.],[911.,276.]])
RIM=np.array([[156.,295.],[192.,269.],[270.,253.],[325.,245.],
              [461.,233.],[553.,229.],[610.,229.],[710.,230.]])


def box(c):
    x,X,y,Y,z,b=c
    return np.array([[u,v,h] for h in (z,b) for u,v in ((x,y),(X,y),(X,Y),(x,Y))])


def height(q):
    u,v=field(q[:2]).T
    return np.interp(TOWER[:,0],u,v)


def boxfit():
    m=[-14.2,18.3,132.,155.,32.33,18.]
    w=[3.,3.,8.,7.,2.,2.]
    def cost(q):
        p=box(q)
        return np.r_[(q-m)/w,np.delete(sky(p[:7])-AIR_BOX,[2,5],axis=0).ravel()/4.06,
                     (field(p[:1])[0]-TOWER[0])/3.31,
                     (height(p)-TOWER[:,1])[[1,3]]/2.98]
    return least_squares(cost,m).x


def ring(q):
    x,y,a,b,z,u,v=q
    t=np.arange(256)/128.*np.pi
    return np.column_stack((x+a*np.cos(t),y+b*np.sin(t),z+u*np.cos(t)+v*np.sin(t)))


def profile(p,target):
    # Follow the same physical side in both views. It is the lower
    # contour in V125 and the upper silhouette at the west field.
    t=np.argmin(p[:,0])
    s=np.argmax(p[:,0])
    arc=np.take(p,np.arange(t,s+(len(p) if s<t else 0)+1),axis=0,mode='wrap')
    return np.interp(target[:,0],arc[:,0],arc[:,1])


def projection(p):
    a,g=sky(p),field(p)
    limits=np.array([a[:,0].min(),a[:,0].max(),a[:,1].max(),g[:,0].min()])
    return limits-[517.,912.,298.,155.],profile(a,SKIRT)-SKIRT[:,1],profile(g,RIM)-RIM[:,1]


def lobe():
    m=[2.,111.,19.71,16.2,20.1,.0,.0]
    w=[2.,5.,1.26,3.,1.1,.497,.842]
    def fn(q):
        a,b,c=projection(ring(q))
        return np.r_[(q-m)/w,a/[5.,6.,3.,4.],b[[1,3,5]]/3.0,c[[1,3,5,7]]/3.2]
    return least_squares(fn,m).x


def cylinder(c,n=144):
    x,y,z,r=c
    t=np.arange(n)*2.*np.pi/n
    return np.column_stack((x+r*np.cos(t),y+r*np.sin(t),z+0.*t))


def ext(p):
    return np.r_[np.min(p,axis=0),np.max(p,axis=0)]


# crop x107 y380 at 668/386; G09 crop x3810 y1161 at 498/331
DR=np.r_[np.array([254.,165.,456.,226.])*(386/668)+[107,349,107,349],np.array([32.,42.,366.])*(331/498)+[340,245,340]]


def circle_error(q):
    p=cylinder(q)
    return np.r_[ext(zoom(p)),ext(field(p))[:3]]-DR


def drumfit():
    m=[35.,87.,16.,4.13]
    def fn(q):return np.r_[(q-m)/[2.4,2.65,1.4,.61],np.delete(circle_error(q),[3,6])/[1.91,2.11,1.91,4.51,2.24]]
    return least_squares(fn,m).x


def top_edges(meta,read):
    from club_frame import BOX,LOBE,DRUM,RIM as crest
    from club_outline import outline
    a,b=rotate(1.,0.,-GRID)
    basis=np.array([[a,b,0.],[-b,a,0.],[0.,0.,1.]])
    tracks={'club_tower':box(BOX),'club_rose':ring(LOBE),
            'club_cylinder':cylinder(DRUM),
            'club_terrace':np.array([(*q,crest) for q in list(outline().exterior.coords)[:-1]])}
    results={}
    topology={}
    for p in meta['parts']:
        key=p['key']
        if key!='activities' and not key.startswith('club_'):continue
        v,f,_,t=read(p)
        # Check pairing and incidence without welding different components.
        e=np.vstack([f[:,(0,1)],f[:,(1,2)],f[:,(2,3)],f[:,(3,0)]])
        e=e[e[:,0]!=e[:,1]]
        value=e[:,0].astype('int64')*len(v)+e[:,1]
        assert len(np.unique(value))==len(value),key
        assert np.array_equal(np.sort(value),np.sort(e[:,1].astype('int64')*len(v)+e[:,0])),key
        topology[key]=len(value)//2
        if key not in tracks:continue
        assert len(t)==1
        points=(apply(v,t[0])-xyz(ORIGIN,0.,0.,0.))@basis
        dist,idx=cKDTree(points).query(tracks[key])
        assert max(dist)<.142,(key,max(dist))
        results[key]=points[idx]
    return tuple(results[k] for k in tracks),topology


def occult(meta,read,key,pose,base,u,v,w,pts):
    eye=xyz(base,*pose[:3])
    cam=meta['cameras'][key]
    assert np.allclose(cam['eye'],eye,rtol=0,atol=.0009)
    assert np.allclose(cam['offset'],(np.array(pose[6:8])-[u,v])/w-[.5,9/32])
    assert abs(cam['roll']-pose[8])<.0001
    assert abs(cam['lens']-36.*pose[5]/w)<.0005
    rays=hits(meta,read,eye,[xyz(ORIGIN,*p) for p in pts],pad=.432)
    return [(i,r['part'],float(r['foreground_m'])) for i,r in enumerate(rays) if r['blocked']]


def stats(dx):
    dx=np.array(dx)
    return dict(n=len(dx),rms=float(np.sqrt(np.mean(dx*dx if dx.ndim==1 else np.sum(dx*dx,axis=1)))),
                px=np.round(dx,3).tolist())


def run(model,out=None,tool=None,spp=4):
    from club_frame import BOX,LOBE,DRUM
    meta,read=read_model(model)
    for p,q in ((boxfit(),BOX),(lobe(),LOBE),(drumfit(),DRUM)):
        assert np.allclose(p,q,rtol=0,atol=.0011),p
    (b,l,d,t),topology=top_edges(meta,read)
    sides,air,side=projection(l)
    v=(sky(b[:7])-AIR_BOX)/2.
    corners=height(b)-TOWER[:,1]
    # Independently record the mismatch at the new crop's very left edge.
    extreme=zoom(b[[1,5]])-[[20.,40.],[22.,230.]]
    circle=np.r_[ext(zoom(d)),ext(field(d))[:3]]-DR
    a=1470./4485.
    vi=np.vstack([b[:7],l[[128,160,192,224,0]]])
    gi=np.vstack([b[:2],l[[148,164,180,196,212]],d[[0,120,128]]])
    zi=np.vstack([b[[1,5]],l[[0,240]],d[[0,36,72,108]]])
    report=dict(tower_v_fit=stats(np.delete(v,[2,5],axis=0)),tower_v_check=stats(v[[2,5]]),
                tower_g_dy=stats(corners[[2,4]]),rim_v_dy=stats(air[[2,4]]/2.),
                rim_g_dy=stats(side[[2,4,6]]),rim_edges=np.round(sides/[2.,2.,2.,1.],2).tolist(),
                deck_g_dy=stats(profile(field(t),TERRACE)-TERRACE[:,1]),
                drum=stats(circle),drum_check=stats(circle[[3,6]]),
                edge_v272=stats(extreme),rim_v272_dx=float(zoom(l)[:,0].max()-116.),
                paired_edges=topology,
                hidden_v=occult(meta,read,'ClubHigh',AIR,ORIGIN,1077.,58.,541.,vi),
                hidden_g=occult(meta,read,'ClubField',GRASS,FIELD,3397.*a,866.*a,1088.*a,gi),
                hidden_z=occult(meta,read,'ClubZoom',FLIGHT,FIELD,0.,21.,834.,zi))
    assert report['tower_v_check']['rms']<6.8
    assert report['rim_v_dy']['rms']<3.5
    assert report['rim_g_dy']['rms']<4.2
    print('club',report,flush=True)
    return report


if __name__=='__main__':
    command(run)
