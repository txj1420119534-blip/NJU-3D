"""G07 and V265. Test a common arc on the old grade and on a level bed.

Use the already fitted cameras. The reported pixel errors do not include
uncertainty in the underlying camera registration or in the satellite grid.
"""
from pathlib import Path
import sys
import numpy as np
import shapely as sh
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model,SCALE,mapxy
from check import tri,apply,shaft
from photogates import command
from grovefit import plot,photo,cylinder,ray,index,angular_back
from scholar_frame import grade,floor,DAY,DUSK
import scholar_seat as B


# West end, six construction joints, two ends of the dark area and the
# partially obscured return. Coordinates in the full-resolution images.
G=np.asarray([[160,133],[313,123],[468,109],[620,105],[771,105],[918,106],[1057,117]])*934/1720+[4136.,1728.]
V=np.asarray([[168,118],[350,144],[536,174],[707,208],[868,253],[1027,306],[1135,348]])*666/1518+[2654.,1554.]
GM=np.asarray([[347,121],[421,114]])*934/1720+[4136.,1728.]
VM=np.asarray([[389,150],[478,163]])*666/1518+[2654.,1554.]
TAIL=np.asarray([[1190,373],[1286,448],[1322,493],[1346,551]])*666/1518+[2654.,1554.]
INIT=np.array([782.26,806.17,.874,-.033,4.28,6.47,7.21,7.69,8.29])
SIGMA=np.array([1.513,1.621,.41,.015,.648,.619,.898,.931,1.2])


def dual(p,q):
    u=ray(DUSK,q)
    v=ray(DAY,angular_back(DAY,p))
    a,b=np.linalg.lstsq(np.array([u,-v]).T,np.subtract(DAY[:3],DUSK[:3]),rcond=None)[0]
    P=np.array(DUSK[:3])+a*u
    Q=np.array(DAY[:3])+b*v
    x=(P+Q)*.5
    i=index(x)
    return [*i,x[2],x[2]-grade(*i),np.linalg.norm(P-Q)]


def fit(ids=np.arange(7),level=True):
    def show(x,t):
        u,v,a,k,L=x[:5]
        r=a+k*L*t
        xy=np.c_[u+(np.sin(r)-np.sin(a))/k/SCALE,v+(np.cos(r)-np.cos(a))/k/SCALE]
        p=plot(xy)
        if level:p[:,2]=x[9]
        else:p[:,2]+=.12
        return cylinder(DAY,p,1.),photo(DUSK,p)
    def diff(x):
        a,b=show(x,ids)
        tail=show(x,x[5:9])[1]-TAIL
        prior=np.r_[(x[:9]-INIT)/SIGMA,(x[9]-9.6)/1.38]
        return np.r_[prior,((a-G[ids])/9.1).ravel(),((b-V[ids])/8.7).ravel(),(tail/11).ravel()]
    p=least_squares(diff,np.r_[INIT,9.6],loss='soft_l1').x
    a,b=show(p,np.arange(7))
    residual=np.c_[a-G,b-V]
    def letters(t):
        a,b=show(p,t)
        return np.r_[(a-GM).ravel(),(b-VM).ravel()]
    marks=least_squares(letters,[1.215,1.697])
    def rms(e):return float(np.sqrt(np.mean(np.sum(e**2,axis=1))))
    return dict(parameters=p.tolist(),radius=abs(1./p[3]),errors=residual.tolist(),
                rms_g=rms(a-G),rms_v=rms(b-V),rms_tail_v=rms(show(p,p[5:9])[1]-TAIL),
                marks=marks.x.tolist(),mark_error=marks.fun.tolist())


def regress():
    test=fit()
    original=fit(level=False)
    held=fit(np.arange(6))
    points=[dual(p,q) for p,q in zip(G,V)]
    assert max(test['rms_g'],test['rms_v'])<4.6
    assert min(original['rms_g'],original['rms_v'])>max(test['rms_g'],test['rms_v'])
    assert max(map(abs,held['errors'][-1]))<9.
    assert np.allclose(np.array(test['parameters'])[[0,1,2,3,4,9]],
                       [B.U0,B.V0,B.A0,B.K,B.L,B.ZF],atol=.0002,rtol=0.)
    assert np.allclose(test['marks'],B.INLAY,atol=.0002,rtol=0.)
    return dict(grade=original,level=test,omit_last=held,closest_rays=points)


def survey(meta,read):
    lookup={p['key']:p for p in meta['parts']}
    colors=[a[0] for a in meta['materials']]
    field=B.outline()
    bounds=field.buffer(66.).bounds

    def mesh(key,mat=None):
        v,f,m,t=read(lookup[key])
        assert len(t)==1
        if mat:f=f[m==colors.index(mat)]
        v=apply(v,t[0])
        return v[np.unique(f)],v[tri(f)]

    _,patch=mesh('scholar_lawn')
    A,E,F=patch.transpose(1,0,2)
    n=np.cross(E-A,F-A)
    assert min(n[:,2])>0 and abs(n[:,2].sum()/2.-field.area)<.003
    slopes=np.hypot(n[:,0],n[:,1])/n[:,2]
    assert slopes.max()<.49
    lawn=shaft(patch,bounds)
    old=shaft(np.vstack([mesh('zhuangli')[1],mesh('scholar_pond','moss')[1]]),bounds)
    seat=shaft(mesh('scholar_bench')[1],bounds)
    tread=shaft(mesh('scholar_paths')[1],bounds)
    heights=[]
    for t in np.r_[np.linspace(.016,B.LAST-.016,149),np.arange(1,10)]:
        for w in [.113,.345,.546]:
            x,y=B.axis(t,w)
            z=lawn(x,y)
            f=seat(x,y)
            assert len(z) and len(f) and not len(old(x,y)) and f.min()<z.min()
            heights.append(f.max()-z.max())
            expected=.404 if abs(t-round(t))<.0056 else .463
            assert abs(heights[-1]-expected)<.005,(t,w,heights[-1],expected)

    # Sample both sides of the turf cut. Do not accept the generic
    # full-site plane several metres below the local hillside.
    edge=[]
    for m in [field.buffer(-.049),field.buffer(.049)]:
        line=m.boundary
        for d in np.arange(.108,line.length,.501):
            x,y=line.interpolate(d).coords[0]
            h=np.r_[lawn(x,y),old(x,y)]
            assert len(h)
            edge.append(abs(h.max()-floor(x,y)+.136))
    assert max(edge)<.061
    result={}
    for item,color,count in [('scholar_ties','stone',14),('scholar_lights','slate',18),
                              ('scholars','base',8)]:
        points=mesh(item,color)[0].reshape(-1,count,3)
        contacts=[]
        for p in points:
            x,y,_=p.mean(0)
            z=np.r_[lawn(x,y),old(x,y)]
            assert len(z)
            contacts.append([z.max()-p[:,2].min(),p[:,2].max()-z.max()])
            assert not len(tread(x,y)),(item,x,y)
        depth,cap=np.min(contacts,axis=0)
        assert depth>.071 and cap>-.006,(item,depth,cap)
        result[item]=dict(count=len(points),buried_min=depth,exposed_min=cap)
    print('seat',len(patch),'slope',slopes.max(),'heights',len(heights),'rim',max(edge),result)
    return dict(faces=len(patch),slopes=np.percentile(slopes,[50,95,100]).tolist(),
                perimeter=len(edge),rim_max=max(edge),heights=len(heights),low=min(heights),
                high=max(heights),supports=result)


def run(model,out=None,tool=None,spp=4):
    return dict(fit=regress(),mesh=survey(*read_model(model)))


if __name__=='__main__':
    command(run)
