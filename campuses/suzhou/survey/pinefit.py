"""Wanghu roof and tablet, using two frames at a working width of 1440 px.
The second pose holds out the four sign corners and two roof points.
Azimuth is local and scale is a prior, not a surveyed measurement.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import numpy as np
from scipy.spatial import cKDTree
from geometry import read_model,GRID
from check import shaft,tri,apply
from courtfit import image
from civic import xyz
from photogates import command
from visibility import hits
from lakes import inspect
import lookout_frame as m


def anchors(t):
    a,b,c,height,guard,ceiling,reach,lift,ratio,ledge,tagw,tagz,tilt,board=t
    corners=[(-1,-1),(1,-1),(1,1),(-1,1)]
    return np.array([
        *[(x*a,y*a*ratio,height) for x,y in corners],
        *[(x*b,y*(b-a+a*ratio),guard) for x,y in corners[:3]],
        *[(x*c,y*(c-a+a*ratio),.394) for x,y in corners[:3]],
        *[(b,v,guard) for v in (-ledge,ledge)],
        *[(tagw*x,-a*ratio-.223-d,tagz+z) for x,d,z in
          [(-1,tilt,board/2),(1,tilt,board/2),(1,0,-board/2),(-1,0,-board/2)]],
        (-reach-.304,-(reach-a+a*ratio)-.304,ceiling+lift+.982),
        (-reach,-(reach-a+a*ratio),ceiling+lift),
        *[(x*a,y*a*ratio,height-.27) for x,y in corners]
    ])


OBS=np.array([(373,355),(868,147),(1220,282),(707,402),
            (265,695),(938,642),(1385,654),
            (291,790),(918,808),(1343,764),
            (1105,648),(1264,650),
            (430,250),(584,175),(640,254),(476,323),
            (42,67),(108,211),
            (374,392),(865,208),(1223,320),(708,440)])
initial=np.array([6.35,-8.6,.646,128.6,11.86,1800.,720.,405.,.0,
              1.94,2.423,2.339,3.117,1.033,3.234,3.34,.83,1.,.736,.74,3.166,.23,.376])
scale=np.array([3.,3.,.61,13.,3.4,545.,9.,9.,.017,
             .306,.327,.318,.222,.069,.243,.353,.38,.127,.156,.147,.242,.113,.077])

TILES=np.array([(121,229),(157,250),(204,265),(218,267),(246,262),(277,257),(304,247),
               (334,234),(372,218),(420,192),(478,155),(548,106),(614,50),(665,2)])


def lip(p,r):
    a,b,c,height,guard,h,d,lift,ratio,*_=p
    return np.c_[r*d,np.full(len(r),-(d-a+a*ratio)),h+lift*(.55*r**2+.45*r**6)]


def curve(t):
    u,v=image(t[:9],lip(t[9:],np.linspace(-1.,1.,111))).T
    return np.interp(TILES[:,0],u,v)-TILES[:,1]

def solve(square=False):
    from scipy.optimize import least_squares
    def loss(t):
        p=t[9:]
        target=image(t[:9],anchors(p))
        blend=np.array([9,11,10,8,4,4,5,7,11,9,5,6,5,5,4,5,7,11,10,11,9,7])
        return np.r_[(t-initial)/scale,(p[1]-p[0]-.517)/.09,(p[1]-p[2]-.101)/.06,
                     (p[8]-1)/(.0005 if square else 1.5),curve(t)/4.,
                     ((target-OBS)/blend[:,None]).ravel()]
    return least_squares(loss,initial,x_scale=scale,bounds=(initial-scale*np.r_[1.,1.18,np.full(21,2.8)],initial+2.8*scale),loss="soft_l1",f_scale=2.7).x

# Earlier frame. Infer the pose only on the structure and rails, keep
# the tablet and the tip out of the camera solve.
EARLY=np.array([(404,352),(906,148),(1231,286),(719,399),
                (303,678),(954,623),(1378,635),
                (328,771),(952,778),(1324,744),
                (1131,630),(1267,635),
                (468,252),(623,178),(675,255),(514,319),
                (88,73),(145,216),
                (404,385),(906,211),(1231,321),(719,431)])


def prior(t):
    from scipy.optimize import least_squares
    p=anchors(t[9:])
    sel=np.r_[0:12,18:22]
    def loss(v):
        cam=np.r_[v[:5],t[5:8],v[5]]
        return np.r_[(v-t[[0,1,2,3,4,8]])/[1.,1.,.4,4.,3.,.008],
                     ((image(cam,p)-EARLY)[sel]/6).ravel()]
    q=least_squares(loss,t[[0,1,2,3,4,8]],loss="soft_l1",f_scale=1.93).x
    return np.r_[q[:5],t[5:8],q[5]]


def rms(d):
    return float(np.sqrt(np.sum(d*d)/len(d)))


def quality(cam,p,ref):
    delta=image(cam,p)-ref
    return dict(error_px=delta.round(3).tolist(),rms=rms(delta),
                tablet_and_tip=rms(delta[12:18]))


def run(model,out=None,tool=None,spp=4):
    t=solve()
    u=solve(True)
    prev=prior(t)
    fit=anchors(m.DIM)
    assert np.allclose(t,np.r_[m.LATE,m.DIM],atol=.00004,rtol=0.)
    assert np.allclose(prev,m.EARLY,atol=.00004,rtol=0.)
    alt=anchors(u[9:])
    info=dict(square_269=quality(u[:9],alt,OBS),square_268=quality(prior(u),alt,EARLY),
              ratio=m.RATIO,anchors=fit.tolist(),solution=t.tolist(),early=prev.tolist())
    scene,read=read_model(model)
    parts={k['key']:k for k in scene['parts']}
    h=scene['meta']['wanghu']['floor']
    survey=inspect(model)
    info['stairs']={k:v for k,v in survey.items() if k!='treads'}
    print('Steps',survey['count'],survey['min_gap_uv'])
    def mesh(key):
        v,f,ma,ins=read(parts[key])
        assert len(ins)==1
        return v.astype('f8'),f,ins[0]
    v,f,inst=mesh('zhuangli')
    x,y=xyz(m.UV,0.,0.,0.)[:2]
    ground=shaft(apply(v,inst)[tri(f)],(x-10.,y-10.,x+10.,y+10.))
    def world(pt):return xyz(m.UV,-pt[0],-pt[1],pt[2]+h)
    v,f,inst=mesh('lookout_bank')
    assert abs(inst[3]-GRID)<.000014 and abs(inst[2]-h)<.00002
    assert v[:,0].min()>3.4 and v[:,0].max()>5.9
    info['terraces']=[]
    for i in range(3):
        x1=4.081+.606*i
        bounds=shaft(v[tri(f)],(3.,-3.,7.,3.))
        top=float(bounds(x1+.291,.004)[-1])
        eye=xyz(m.UV,x1+.291,.004,h+top)
        margin=float(eye[2]-ground(*eye[:2])[-1])
        assert abs(top+1.959+1.397*i+.072)<.000013 and margin>1.48,(top,margin)
        info['terraces'].append([x1,top,margin])
    # Locate actual parts, not a separately drawn envelope.
    actual=fit.copy()
    for name,indices in [('plaque',list(range(12,16))),('timber',[4,5,6,10,11]),
                         ('tiles',[16,17])]:
        v,f,inst=mesh('lookout_'+name)
        assert abs(inst[-2]-GRID-np.pi)<.00002 and abs(inst[2]-h)<.00002
        d,j=cKDTree(v).query(fit[indices])
        info[name+'_snap_m']=d.tolist()
        assert max(d)<(.000015 if name=='plaque' else .139), (name,d)
        actual[indices]=v[j]
        if name=='tiles':
            # Front eave base vertices precede the other three facets.
            edge=v[:38*6+1:6]
            assert np.max(np.abs(edge-lip(m.DIM,np.linspace(-1.,1.,39))))<.000002
            x1,y1=image(m.LATE,edge).T
            info['eave_px']=rms(np.interp(TILES[:,0],x1,y1)-TILES[:,1])
    for key,pose,ref in [('Stand269',m.LATE,OBS),('Stand268',m.EARLY,EARLY)]:
        camera=scene['cameras'][key]
        eye=world(pose[:3])
        assert np.linalg.norm(np.subtract(camera['eye'],eye))<.0002
        assert abs(camera['roll']-pose[8])<1.e-6
        assert abs(camera['lens']-pose[5]/40.)<.0003
        assert np.allclose(camera['offset'],(np.array(pose[6:8])-[720,405])/1440)
        trial=quality(pose,fit,ref)
        trial['as_built']=quality(pose,actual,ref)
        trial['camera_above_hill']=[float(eye[2]-ground(*xyz(m.UV,u,v,0.)[:2])[-1])
              for u,v in [pose[:2],(-pose[1],pose[0]),(-pose[0],-pose[1]),(pose[1],-pose[0])]]
        occlusion=hits(scene,read,eye,[world(v) for v in actual],pad=.374)
        trial['hidden']=[(i,d['part'],round(float(d['foreground_m']),3))
                        for i,d in enumerate(occlusion) if d['blocked']]
        print(key,round(trial['rms'],2),round(trial['as_built']['rms'],2),trial['hidden'])
        info[key]=trial
    assert info['Stand268']['tablet_and_tip']<15 and info['Stand269']['rms']<11
    assert info['eave_px']<5
    return info


if __name__=='__main__':
    command(run)
