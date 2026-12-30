"""A 24-second 4K cut on Zhongda Road, including four tracking dollies.

All 330 moving poses use the original metric route at its original speed.
The editorial clock runs from zero, the scene clock starts at J frame 456.
Both are left in the camera manifest for independent reprojection.
"""
from pathlib import Path
import sys,argparse,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rider6 import load_rig,sha
from plates6 import look
from edit6 import rd

FPS=24
FIRST=456
WIDTH,HEIGHT=3840,1620
CUTS=[
    ('entrance','汉口路校门',84),('crank','踏动',72),('ride','穿过光斑',84),
    ('shoulder','从肩头望去',72),('leaving','树影相随',102),('leaf','爬山虎',66),
    ('spire','北大楼',96)]
FORMAT=['%.8f']*15+['%d']


def smooth(x):
    return .38*x+.62*x*x*(3-2*x)


def track(key,u,axes,src):
    # The local road frame is forward, left, up, tyre contact midpoint.
    # Pan with the real bend in the lane. Keep roll level to the horizon.
    x,y,z,b=axes.T
    a=smooth(u)
    def place(f,l,h):return b+x*f+y*l+z*h
    if key=='crank':
        eye=place(.928-1.527*a,-2.095-.355*a,.262+.183*a)
        subject=place(.142-.264*a,-.066,.357+.074*a)
        aim=place(.19-.115*a,-.035,.402+.053*a)
        optics=(31.63,3.15,.226,.305)
    elif key=='ride':
        eye=place(8.31-1.392*a,-2.67+.98*a,.968-.377*a)
        subject=place(.07,0.,1.09)
        aim=place(-.22,.763+.307*a,1.202-.107*a)
        optics=(41.18,2.46,.154,.305)
    elif key=='shoulder':
        eye=place(-2.842-.925*a,-1.296+.52*a,1.227+.211*a)
        subject=place(-.077,0.,1.313)
        aim=place(.41,-.548-.126*a,1.335+.141*a)
        optics=(41.11,2.52,.253,.279)
    elif key=='leaving':
        eye=place(-10.7-8.36*u,1.428+.522*a,1.132+.775*a)
        subject=place(.0,0,1.03)
        aim=place(2.34,1.824+1.209*a,1.478+.893*a)
        optics=(42.27,2.47,.355,.314)
    else:raise KeyError(key)
    lens,ap,ev,white=optics
    p=look(src,eye,aim,lens,subject,ap)
    p[8:11]=ev,white,.971
    return p


def campus(key,u,j,table):
    if key=='entrance':
        p=table[456+j].copy()
        p[5]*=1.003
        p[8]+=.054
        return p
    if key=='leaf':
        return table[13+j].copy()
    if key!='spire':raise KeyError(key)
    a=smooth(u)
    eye=np.array([-4.54+9.671*a,-58.432+8.471*a,7.15+7.217*a])
    aim=np.array([.223+.93*a,-6.72,17.319+.189*a])
    focus=np.array([.065,-9.84,20.07])
    p=look(table[246],eye,aim,20.93,focus,3.71)
    p[8:11]=.139,.279,.965
    return p


def guard(v,bones,poses,rows):
    # Signed support of every component along the optical axis. The
    # minimum over vertices bounds all points on their closed triangles.
    pts=[v[bones==i].astype(float) for i in range(poses.shape[1])]
    if any(not len(g) for g in pts):raise ValueError('Empty component')
    low=[]
    for f,r in enumerate(rows[84:414],1):
        pose=poses[f].astype(float)
        angle,tilt=np.deg2rad(r[3:5])
        d=np.array([-np.sin(angle)*np.cos(tilt),np.cos(angle)*np.cos(tilt),np.sin(tilt)])
        axes=pose[:,:,:3].transpose(0,2,1)@d
        origin=(pose[:,:,3]-r[:3])@d
        low.append(min((pt@axis).min()+z for pt,axis,z in zip(pts,axes,origin)))
    low=np.asarray(low)
    if low.min()<.42:raise ValueError(('Close to cyclist',low.min()))
    return dict(frames=len(low),closest_axial_bound_m=float(low.min()),at=int(low.argmin()+84),
                limits=[float(x) for x in np.minimum.reduceat(low,[0,72,156,228])])


def detailed(meta,v,part,tri,dye,poses):
    if not meta.get('drive'):
        return len(v)==151033 and len(tri)==287172 and poses.shape==(331,21,3,4)
    d=meta['drive']
    if 'pivots' in d:
        centers={'1':[-535,0,331],'2':[535,0,331],'3':[-94,0,294]}
        if d['pivots']['origin_mm']!=centers or d['pivots']['centre_bound_mm']>.05:return False
        for key,origin in centers.items():
            p=poses[:,0].astype(float)@np.r_[np.array(origin)*.001,1.]
            if np.linalg.norm(p-poses[:,int(key),:,3],axis=1).max()>.00005:return False
    return (d['links']==100 and d['frames']==331 and d['gear_teeth']==[20,39]
       and d['pin_gap_max_mm']<.12 and d['rotation_max_rad']<.7 and poses.shape==(331,121,3,4)
       and len(v)>151033 and len(tri)>287172 and meta['parts'][21:]==[f'chain_{i:03}' for i in range(100)]
       and np.isfinite(poses).all() and np.isfinite(v).all())


def build(o):
    take=rd(o.take/'edit.json')
    source=o.take/'camera.txt'
    road=rd(o.route)
    air=rd(o.drop.with_name('gust.json'))
    meta,v,part,tri,dye,poses=load_rig(o.cyclist)
    if 'bearing' in road:
        support=road['bearing']
        if (support['geometry']!=sha(o.stage/'survey.geo')
            or support['index']!=sha(o.stage/'survey.parts.json')
            or support['centres']!=2*len(road['frames']) or meta['route']!=sha(o.route)
            or support['source']!='gulou_way_surface_asphalt'):
            raise ValueError('The loaded wheels and the finished road must share a stage')
    if 'tyres' in meta.get('drive',{}):
        tyres=meta['drive']['tyres']
        if (tyres['bearing']!=road.get('bearing') or tyres['radius_mm']!=331
            or len(v)!=229179 or len(tri)!=412632):
            raise ValueError('Expected the complete rolling pair')
    if (take['hash']!=sha(source) or meta['track']!=take['hash'] or road['track']!=meta['track']
       or take['rig']!=sha(o.stage/'rig.json') or not meta['portrait_head'] or not meta['grips']
       or road['frames']!=list(range(539,870)) or meta['rollin']!=539 or meta['stop']!=870
       or air['flight']!=sha(o.drop) or air['script']!=meta['track']
       or not detailed(meta,v,part,tri,dye,poses)):
        raise ValueError('Use the detailed, corrected motion asset from the J route')
    table=np.loadtxt(source)
    if table.shape!=(5742,16):raise ValueError('Reference timeline')
    grid=np.asarray(road['grid'])
    if grid.shape!=(331,3,4):raise ValueError('Alignment')
    allrows=[]
    shots=[]
    for k,(key,title,n) in enumerate(CUTS):
        start=len(allrows)
        vals=[]
        for j in range(n):
            f=FIRST+start+j
            u=j/(n-1)
            r=track(key,u,grid[f-539],table[f]) if 540<=f<870 else campus(key,u,j,table)
            r[11]=f/FPS
            r[-1]=k
            vals.append(r)
        p=np.array(vals)
        if not np.all(np.isfinite(p)) or (p[:,6]<=.1).any():raise ValueError(key)
        dist=np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1)
        angular=np.linalg.norm(np.diff(np.unwrap(np.radians(p[:,3:5]),axis=0),axis=0),axis=1)
        probes=[start,start+n//2,start+n-1]
        shots.append(dict(name=key,title=title,first=start,stop=start+n,frames=n,seconds=n/24.,
                          radius=.141,floor=False,distance_m=round(float(dist.sum()),5),
                          max_mps=round(float(dist.max()*24.),5),max_degrees_s=round(float(
                              np.degrees(angular.max()*24.)),5),probes=probes,clock_first=FIRST+start))
        print(key,probes,'travel',shots[-1]['distance_m'],'peak',shots[-1]['max_mps'],shots[-1]['max_degrees_s'])
        allrows.extend(vals)
    rows=np.array(allrows)
    if len(rows)!=24*FPS or np.max(abs(np.diff(rows[:,11])*24-1))>1e-6:raise ValueError('Clock')
    check=guard(v,part,poses,rows)
    print(check)
    o.out.mkdir(parents=True,exist_ok=False)
    spec=o.out/'camera.txt'
    np.savetxt(spec,rows,fmt=FORMAT)
    lines=spec.read_bytes().splitlines(keepends=True)
    (o.out/'proof.txt').write_bytes(b''.join(lines[j] for t in shots for j in t['probes']))
    info=dict(title='骑过中大路',frames=len(rows),fps=FPS,seconds=len(rows)/FPS,shots=shots,
              resolution=[WIDTH,HEIGHT],rig=take['rig'],source=take['hash'],hash=sha(spec),
              route=sha(o.route),rider=sha(o.cyclist),leaves=sha(o.drop),clock_start=FIRST,
              metres=round(sum(t['distance_m'] for t in shots),5),proof=sha(o.out/'proof.txt'),
              clearance=check)
    with (o.out/'edit.json').open('x',encoding='utf8') as f:json.dump(info,f,ensure_ascii=False,indent=2)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['stage','take','route','cyclist','drop','out']:p.add_argument(k,type=Path)
    build(p.parse_args())
