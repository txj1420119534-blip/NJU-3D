"""A ground path through the two turns on the mapped avenue, without flight."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d as blur, median_filter
import shapely

def unit(x):
    return x/np.linalg.norm(x,axis=-1,keepdims=True)

def smooth(v,k):
    return blur(v,k,axis=0,mode='nearest')

def itinerary():
    # Survey 05 places the lawn stairs west of the tower centreline.
    c,s=np.cos(.15872),np.sin(.15872)
    def local(u,v):return [c*u-s*v,s*u+c*v]
    through=[[-28.26,-359.8],[-30.36,-342.86],[-34.18,-320],[-41.07,-280],
             [-53.81,-201.93],[28.41,-188.69],[20.9,-140.8],[10.55,-77.8],
             [1.58,-24],local(-1.36,-21.1),local(-.12,-16.2),local(0,-15),local(0,1.1)]
    p=np.array(through)
    d=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    t=np.arange(0,d[-1],.02)
    road=np.stack([np.interp(t,d,a) for a in p.T],axis=1)
    delta=smooth(road,142)-road
    w=np.exp(-((t[:,None]-d[4:6])/13)**4).sum(axis=1)
    road+=delta*w[:,None]
    w=(np.clip((d[-1]-t)/1.3,0,1)*np.clip(t/1.3,0,1))[:,None]
    road+=(smooth(road,36)-road)*w
    return road

def terrain(raw,xy):
    s=raw['surface']
    v=np.array(s['vertices'])[np.array(s['faces'])]
    idx=shapely.STRtree(shapely.polygons(v[:,:,:2])).query(shapely.points(xy),predicate='intersects')
    m=np.full(len(xy),-1)
    m[idx[0]]=idx[1]
    assert m.min()>=0
    t=v[m]
    a=t[:,0]
    n=np.cross(t[:,1]-a,t[:,2]-a)
    z=a[:,2]-((xy-a[:,:2])*n[:,:2]).sum(axis=1)/n[:,2]
    kinds=np.array(s['materials'])[np.array(s['index'])[m]]
    return z,dict(zip(*[x.tolist() for x in np.unique(kinds,return_counts=True)]))

def walk(src,output,actual=None):
    fps=24
    road=itinerary()
    arclength=np.r_[0,np.linalg.norm(np.diff(road,axis=0),axis=1).cumsum()]
    d=arclength[-1]
    # Distance measured from end. Slow down on the two flights, pause to turn.
    v=PchipInterpolator([0,.35,2,9,12,14,16.5,19,21.5,22.5,25.3,28,56,80,183,191,207,274,287,304,d-32,d-12,d],
                        [.095,.31,.64,.87,.76,.61,.79,1.03,.86,.65,.67,.99,1.13,1.24,1.3,1.,1.27,1.31,1.04,1.34,1.27,1.06,.43])(d-arclength)
    timeline=np.r_[0,(np.diff(arclength)/v[1:]).cumsum()]
    times=np.arange(0,timeline[-1]+1.8,1/fps)
    a=np.interp(times,timeline,arclength)
    q=d-a
    xy=np.column_stack([np.interp(a,arclength,m)for m in road.T])
    direction=unit(smooth(np.gradient(xy,axis=0),22))
    yaw=-np.degrees(np.arctan2(direction[:,0],direction[:,1]))
    yaw=smooth(yaw,20)
    def curve(knots):
        keys=np.array(knots)
        return PchipInterpolator(*keys.T)(np.clip(q,*keys[[0,-1],0]))
    # Short glances to the museum, auditorium and tree line.
    yaw+=curve([(0,-180),(1,-103),(3,-27),(6,0),(14,0),(26,-2),(49,0),(59,-32),(64,-50),(74,0),
                (86,0),(104,80),(111,73),(126,0),(137,0),(151,-29),(169,0),(207,0),
                (216,7),(237,0),(259,-8),(273,0),(306,0),(326,-51),(344,-73),(363,0),(d,0)])
    pitch=curve([(0,-1),(2,1),(6,2),(12,-1),(15,2),(19,12),(22,8),(25,3),(29,14),(34,22),(39,21.1),
                 (51,14.4),(64,6),(76,8),(96,7),(111,7),(127,2),(150,5),(202,3),(232,7),(272,2),(311,5),(334,7),
                 (364,3),(d-32,4),(d-16,3),(d-10,9),(d-5,12),(d,7.8)])
    lens=curve([(0,21),(11,19.8),(16,19.5),(26,20.1),(34,18.4),(42,19.8),(52,22.6),(64,24),(88,25),(109,30),(154,24),(302,24),(343,29),(368,24),(d-25,24),(d-12,19),(d,23.5)])
    speed=np.gradient(a)*fps
    amp=smooth(np.minimum(1,speed/.89),7)
    phase=np.cumsum(np.clip(speed/.68,1.49,1.84)*amp)*np.pi/fps
    xy+=np.column_stack([direction[:,1],-direction[:,0]])*(.014*np.sin(phase)*amp)[:,None]
    base,types=terrain(json.loads((src/'metric.json').read_text()),xy)
    base+=(q<15)*np.clip((16-q)/2,0,1)*1.05
    if actual:
        height=np.loadtxt(actual)
        assert len(height)==len(base) and np.isfinite(height).all()
        if np.max(np.abs(np.diff(height)))>.32:raise ValueError('height jump before smoothing')
        base=median_filter(height,size=5,mode='nearest')
        if np.abs(np.diff(base)).max()>.32:raise ValueError(('surface break',np.argmax(abs(np.diff(base)))))
    z=smooth(base,7)+1.594-.009*np.cos(phase*2)*amp
    yaw+=.031*np.sin(phase)*amp
    pitch+=.018*np.cos(phase*2)*amp
    poses=np.column_stack([xy,z,yaw,pitch,lens]).round(7)
    # Keep precision identical in all representations.
    marks=[(d,'汉口路'),(d-17,'穿过校门'),(345,'馆西林带'),(287,'林荫路口'),(203,'转向北方'),(105,'大礼堂'),
           (74,'中央庭院'),(64,'东大楼'),(46,'北大楼'),(25,'草坪台阶'),(14,'抱鼓石'),(11,'门厅'),(3,'回望')]
    chapters=[[int(np.argmin(abs(q-i))),name]for i,name in marks]
    meta=dict(fps=fps,distance_m=round(d,3),seconds=len(times)/fps,peak_mps=round(speed.max(),3),chapters=chapters,
              surface_samples=types,footfalls=np.where(np.diff((phase/np.pi).astype(int))>0)[0].tolist(),
              floor_m=[round(base.min(),3),round(base.max(),3)],poses=poses.tolist())
    if actual:
        with (output/'shot.json').open('x') as f:json.dump(meta,f,ensure_ascii=False,allow_nan=False)
        output=output/'poses.txt'
    print({k:v for k,v in meta.items()if k not in ('footfalls','poses')},flush=True)
    with output.open('x') as f:np.savetxt(f,poses,fmt='%.7f')
if __name__=='__main__':walk(*(Path(x)for x in sys.argv[1:]))
