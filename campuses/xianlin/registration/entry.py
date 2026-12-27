"""Two-view resection of the south name wall. Dimensions relative to the plan span.

NJU 仙林初雪，岁暮清欢 (21 Dec 2026), https://www.nju.edu.cn/info/3401/490641.htm
Video frames at 0 and 2.4 seconds, 3840 x 2160. Observations are selected corners,
not survey controls. No pixels from the source or school name artwork required.
"""
import numpy as np
from scipy.optimize import least_squares
from math import sin,cos
# Wall and relative dimensions followed by two camera centres, lenses (px), yaw, pitch and roll.
start = np.array([6.51,2.562,2.475,.212,2.80,1.47,1.12,1.44,.26,
                  19.,-17.,2.24,3790.,-.792,0.,0.,
                  -.1,-46.,14.,2980.,-.023,-.09,0.])
scale = np.array([.317,.188,.304,.127,.67,.21,.63,.26,.173,
                  20.,20.,1.4,1700.,1.,.22,.011,
                  4.,18.,7.,1200.,.12,.36,.017])
survey = [
    dict(ft=[(481,1206),(685,1190),(1056,1161),(1329,1144),(1882,1089),(2300,1055),(3150,988),(3829,935)],
         foot=[(395,1509),(600,1508),(972,1508),(1251,1502),(1800,1526),(2225,1526),(3088,1532),(3803,1532)],
         back=[(1,880,1197),(3,1541,1151),(5,2501,1078)]),
    dict(ft=[(1267,1819),(1427,1818),(1684,1819),(1841,1819),(2099,1816),(2259,1816),(2511,1817),(2669,1817)],
         foot=[(1267,1947),(1427,1951),(1684,1948),(1843,1950),(2099,1948),(2260,1949),(2510,1946),(2672,1945)],
         back=[(0,1282,1779),(1,1438,1778),(2,1688,1779),(3,1843,1778),(4,2092,1777),(5,2249,1777),(6,2494,1777),(7,2650,1777)],
         wall=[(848,1852),(3090,1843),(874,1819),(3066,1808),(851,1933),(3090,1924)])]
def camera(raw):
    x,y,z,f,yaw,p,roll = raw
    right = np.array([cos(yaw),-sin(yaw),0.])
    fwd = np.array([sin(yaw)*cos(p),cos(yaw)*cos(p),sin(p)])
    up = np.cross(right,fwd)
    return np.array([x,y,z]),f,np.array([cos(roll)*right-sin(roll)*up,-cos(roll)*up-sin(roll)*right,fwd])

def project(raw,points):
    eye,f,r = camera(raw)
    co = (np.array(points)-eye)@r.T
    return f*co[:,:2]/co[:,2:]+[1920,1080]

def model(q):
    pitch,w,h,k,d,cap,side,edge,z = q[:9]
    u = np.ravel(((np.arange(4)-1.5)*pitch)[:,None]+[-w*.5,w*.5])
    def pair(y,t):
        return np.array([[x,y,t] for x in u])
    face = .39-side*.5-edge
    return dict(ft=pair(face+h*k,h),foot=pair(face+z*k,z),back=pair(face+d,h),
                wall=np.array([[x,y,t] for y,t in [(.39-side*.5,cap),(.39+side*.5,cap),(.39-side*.5,.157)]for x in (-17.95,17.95)]))

def residual(q,norm=True,prior=True):
    v=model(q)
    err=[]
    for i,obs in enumerate(survey):
        raw=q[9+7*i:16+7*i]
        for k,a in obs.items():
            pr = project(raw,v[k])
            sig = {'ft':3. if i==0 else 2.3,'foot':14. if i==0 else 6.,'back':5. if i==0 else 2.4,'wall':4.}[k]
            if k=='back':
                ix,*a = np.array(a).T
                pr = pr[ix]
                a=np.array(a).T
            err.extend(((pr-a)/(sig if norm else 1.)).ravel())
    if prior:
        err.extend((q-start)/scale)
    return np.array(err)

def solve():
    return least_squares(residual,start,x_scale=scale,loss='soft_l1',f_scale=2.).x


# Per-view position/scale estimates on the inclined face in a preliminary
# calibration. Fitted to the school-name silhouettes for internal study. The
# target below is five abstract registration points per sign, not artwork.
proj_vals=[[(.102,1.372,1.85,1.721),(.027,1.36,1.87,1.712),(.059,1.373,1.849,1.72),(-.009,1.37,1.862,1.737)],
[(.004,1.433,1.878,1.748),(-.003,1.395,1.894,1.689),(.038,1.406,1.917,1.722),(-.1,1.41,1.962,1.721)]]
def marks(q,params,depth,n):
 v=[]
 pitch,w,h,k,d,cap,side,edge,z=q[:9]
 a=.39-side*.5-edge
 for i,(x,y,wd,ht)in enumerate(params):
  u=(i-1.5)*pitch
  for dx,dy in [(0,0),(-.24,0),(.24,0),(0,-.37),(0,.37)]:
   z0=y+dy*ht
   v.append([u+x+dx*wd,a+z0*k-depth,z0])
 return project(q[9+7*n:16+7*n],v)
def adjust(par,q,obs):
 v=par[:len(q)]
 w,stem,dx,h=par[len(q):len(q)+4];k=v[3]
 xcorr=par[len(q)+4:]
 params=[(dx+defl,h,w,w/(1.+k*k)**.5) for defl in xcorr]
 err=residual(v)
 for i in range(2):
  s=marks(v,params,stem,i)
  diff=(s-obs[i])
  wt=(6. if i==0 else 3.)*np.repeat(np.array([.682,.84,1.01,1.21]) if i==0 else np.ones(4),5)
  err=np.r_[err,(diff/wt[:,None]).ravel()]
 return np.r_[err,xcorr/.032,(w-1.81)/.052,(stem-.069)/.023,dx/.046,(h-1.387)/.084]


def joint():
    q=solve()
    obs=[marks(q,r,.055,j) for j,r in enumerate(proj_vals)]
    return least_squares(adjust,np.r_[q,1.77,.055,0.,1.388,[0.]*4],
                         args=(q,obs),x_scale=np.r_[scale,.097,.036,.032,.074,[.041]*4],
                         loss='soft_l1').x


# A second pass measures the gold masks after rectification with joint().
# Multiresolution 27/12/5.2 px blurred silhouettes at 331px/m. These
# estimated width/height pairs are observations; they are NOT applied
# independently to the letters. One common scale is fitted in the plane.
sampled = [
    [(.04098,1.38451,1.86726,1.73362),(-.00796,1.37025,1.88664,1.70617),
     (.03862,1.38431,1.83952,1.72488),(-.02524,1.38347,1.86792,1.74012)],
    [(-.01443,1.42435,1.88066,1.76561),(-.01169,1.38013,1.88784,1.69553),
     (.04582,1.39333,1.91511,1.73685),(-.07125,1.40357,1.95139,1.73182)]]


def surface_fit():
    u=joint()
    obs=[marks(u,r,.032,j) for j,r in enumerate(sampled)]
    def errors(q):
        v=q[:23]
        w,stem,dx,h=q[23:27]
        xcorr,zcorr=q[27:31],q[31:35]
        params=[(dx+di,h+dz,w,w/np.hypot(1.,v[3])) for di,dz in zip(xcorr,zcorr)]
        err=residual(v)
        for j in range(2):
            diff=marks(v,params,stem,j)-obs[j]
            wt=np.repeat(2.4*np.array([.572,.648,.821,1.048]) if j==0 else np.full(4,1.42),5)
            err=np.r_[err,(diff/wt[:,None]).ravel()]
        return np.r_[err,xcorr/.047,zcorr/.017,(w-1.806)/.038,(stem-.035)/.009,dx/.057,(h-1.387)/.049]
    return least_squares(errors,np.r_[u,[0.]*4],
                         x_scale=np.r_[scale,.097,.036,.032,.074,[.041]*4,[.021]*4],
                         loss='soft_l1').x


def views(frame,z):
    """Preserve real camera height and the straight-line pinhole approximation."""
    theta = np.deg2rad(frame[2])
    basis = np.array([[cos(theta),sin(theta),0.],[-sin(theta),cos(theta),0.],[0.,0.,1.]])
    q = surface_fit()
    out = {}
    for tag,i in [('Inscription',9),('GateDec',16)]:
        centre,f,rotation=camera(q[i:i+7])
        eye=centre@basis+[*frame[:2],z]
        aim=eye+rotation[2]@basis*np.linalg.norm(centre)
        out[tag]=dict(eye=eye.tolist(),aim=aim.tolist(),lens=f*36./3840.,aspect=16/9,
                      roll_rad=q[i+6],mood='day',label='2026-12-21 · '+tag)
    return out


if __name__=='__main__':
    q=surface_fit()
    err=np.linalg.norm(residual(q[:23],False,False).reshape(-1,2),axis=1)
    print('Shape (m, slope):',q[:9].round(5))
    print('Sign scale, relief, shift, centre Z, corrections:',q[23:].round(5))
    print('Camera samples:',len(err),'median, p90, max (px):',np.quantile(err,[.5,.9,1.]).round(3))
    if np.median(err)>3. or np.max(err)>15.:
        raise ValueError('Gate observation fit changed')
