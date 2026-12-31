"""Independent air-gate fit and actual first hits around the skyline.

Source columns/edges are observations, not a distributed reference image.
A09 predates the west campus. Render both the obstructed historical pose
and a second, elevated check. Never clear or hide buildings to make it fit.
"""
import argparse
from collections import Counter
import json
from math import cos,sin,tan,radians
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'porch'),str(ROOT/'film')]
from gardencheck import Audit
from assemble import digest
from check import apply,tri,shaft
from forumfit import project
from frame import prepare
from outlook import RIDGE,CITY,ISLAND
from towers import ESTATE

# 1080 x 488. Left extremum, right extremum, high edge and low edge.
# Hidden left corners of the two rear wings are deliberately omitted.
ROOFS={
    'dorm_24_a': (66,138,266,355),
    'dorm_24_b': (None,192,271,None),
    'dorm_24_c': (None,248,274,None),
    'dorm_23_e': (198,274,296,None),
    'dorm_23_c': (274,336,296,None),
    'dorm_23_a': (339,389,296,None),
    'dorm_23_f': (263,303,287,None),
    'dorm_23_d': (316,355,287,None),
    'dorm_23_b': (364,405,287,None),
    'forum': (926,1012,274,None)}
HOLD={'tianshu_pleats':(512,582,299,None)}
# Median of a small neighbourhood, rounded to whole source pixels.
# G08 dark ridges at B-R > 52. Skip trees, tower and ambiguous left edge.
LEFT=dict(zip(range(200,1101,50),(
    1844,1843,1830,1821,1819,1812,1808,1802,1795,1796,1804,
    1816,1807,1810,1814,1827,1838,1848,1859),strict=True))
RIGHT=dict(zip(range(3400,4376,75),(
    1797,1785,1780,1777,1755,1752,1723,1705,1695,1699,1706,1723,
    1754,1781),strict=True))
# A09 R < 143. Avoid the first and last high-rise blocks.
EAST=dict(zip(range(557,708,10),(
    283,281,279,278,278,279,279,278,276,277,277,277,276,277,278,283),strict=True))
SAMPLES=np.dtype([('id','<u4'),('z','<f4'),('back','<u4'),('z2','<f4')])


def metrics(values):
    v=np.array(values)
    return dict(n=len(v),rms_px=round(float(np.sqrt(np.mean(v**2))),3),
                mean_px=round(float(np.mean(v)),3),max_px=round(float(abs(v).max()),3))


def world(site,key):
    v,f,_,t=site.data(key)
    if len(t)!=1:raise ValueError(key)
    return apply(v.astype(float),t[0]),f


def fit(site):
    corners={}
    for k in ROOFS|HOLD:
        x,_=world(site,k)
        corners[k]=x[ConvexHull(x).vertices]
    a=np.array([-420.,-2.,36.,4.,0.,465.,540.,286.])
    scale=np.array([128.,98.,13.,12.,1.2,193.,105.,36.])
    def profile(p,k):
        q=project(p,corners[k],trial=True)
        return np.r_[q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()]
    def distances(p,gates):
        return [float(u-v) for k,q in gates.items()
                for u,v in zip(profile(p,k),q) if v is not None]
    def errors(p):return np.r_[2.5*(p-a)/scale,distances(p,ROOFS)]
    res=least_squares(errors,a,loss='soft_l1',f_scale=3.)
    if not res.success:raise ValueError(res.message)
    p=res.x
    x,y,z,az,el,f,u,v=map(float,p)
    vtx,fac=world(site,'dorm_27_d')
    heights=shaft(vtx[tri(fac)],(x-1,y-1,x+1,y+1))(x,y)
    def camera(h):
        t=radians(az)
        return dict(eye=[x,y,h],target=[x+80*cos(t),y+80*sin(t),h+80*tan(radians(el))],
                    lens=f*36/1080,offset=[(u-540)/1080,(v-244)/1080])
    return dict(pose=p.tolist(),training=metrics(distances(p,ROOFS)),
                check=metrics(distances(p,HOLD)),
                projected={k:profile(p,k).round(3).tolist() for k in corners},
                vertical_intersections_m=np.unique(heights.round(4)).tolist(),
                air=camera(z),raised=camera(56.))


def request(camera,size,window):
    x,y,w,h=window
    W,H=size
    dx,dy=camera['offset']
    focal=W*camera['lens']/36
    line=[w,h,*camera['eye'],*camera['target'],focal*36/w,
          (W*(.5+dx)-x)/w-.5,(.5*H+W*dy-y-.5*h)/w,0.]
    return ' '.join(map(str,line))+'\n'


def scan(picker,folder,site,layout,angles):
    specs=[
        ('left',angles['LinkG08'],(5472,3648),(0,1170,1160,1080)),
        ('right',angles['LinkG08'],(5472,3648),(3300,1440,1160,570)),
        ('air',angles['SightA09'],(1080,488),(0,192,1080,199)),
        ('raised',angles['AboveA09'],(1080,488),(0,192,1080,199))]
    prepare(folder,layout,site.meta)
    lines=''.join(request(c,s,r) for key,c,s,r in specs)
    stream=subprocess.run([picker,folder/'mesh.bin',layout,'1'],
        input=lines.encode('ascii'),stdout=subprocess.PIPE,check=True).stdout
    batch=np.frombuffer(stream,dtype=SAMPLES)
    names=['sky']
    for p in site.meta['parts']:names.extend([p['key']]*p['instances'])
    result={}
    at=0
    for name,cam,gate,(x,y,w,h) in specs:
        entry=batch[at:at+w*h].reshape(h,w)
        at+=w*h
        if entry['id'].max()>=len(names):raise ValueError('unknown placement')
        first=entry['id']
        top=(first>0).argmax(axis=0)
        sample=entry[top,np.arange(w)]
        rays={'left':LEFT,'right':RIGHT,'air':EAST,'raised':EAST}[name]
        columns=[]
        for i,v in rays.items():
            q=sample[i-x]
            if not q['id']:raise ValueError('no skyline hit')
            u=int(top[i-x])+y
            columns.append([i,v,u,names[q['id']],round(float(q['z']),3)])
        # Also count the complete first-hit area of each resolved object,
        # not just the pixels selected from a reference.
        hist={names[j]:0 for j in np.unique(first)}
        for j,n in enumerate(np.bincount(first.ravel())):
            if n:hist[names[j]]+=int(n)
        top_counts=Counter(c[3] for c in columns)
        # Reconstruct first-hit points on the screen rays. z is the
        # *forward* component returned by atlas/pick.cpp.
        F=np.subtract(cam['target'],cam['eye'])
        F/=np.linalg.norm(F)
        R=np.cross(F,[0.,0.,1.])
        R/=np.linalg.norm(R)
        U=np.cross(R,F)
        W,H=gate
        cx=W*(.5+cam['offset'][0])
        cy=.5*H+W*cam['offset'][1]
        scale=36./(cam['lens']*W)
        xyz=[(np.array(cam['eye'])+dep*(F+scale*((i+.5-cx)*R+(cy-u-.5)*U))).round(3).tolist()
             for i,v,u,part,dep in columns]
        full=Counter(names[i] for i in sample['id'])
        rec=dict(window=[x,y,w,h],pixels={k:hist.get(k,0)
               for k in (CITY,ISLAND,ESTATE,RIDGE,'sky')},top=full,columns=columns,
               at_marks=top_counts,xyz=xyz)
        if name in ('left','right'):
            rec['difference']=metrics([a-b for _,b,a,_,_ in columns])
        if name in ('air','raised'):
            rec['centre_part']=names[first[244-y,540-x]]
            rec['centre_depth_m']=round(float(entry['z'][244-y,540-x]),3)
        result[name]=rec
    if at!=len(batch):raise ValueError('pixel count')
    return result


def relief(site,camera,size,marks):
    """Exact upper edge of the actual relief ignoring foreground trees.

    Cut every 3-D edge by the vertical plane of each surveyed pixel.
    No raster interpolation, skyline scaling or peak translations.
    """
    v,fac=world(site,RIDGE)
    p=tri(fac)
    w,h=size
    eye=np.array(camera['eye'])
    F=camera['target']-eye
    F/=np.linalg.norm(F)
    R=np.cross(F,[0.,0.,1.])
    R/=np.linalg.norm(R)
    U=np.cross(R,F)
    d=v-eye
    along=d@F
    right=d@R
    cx=w*(.5+camera['offset'][0])
    cy=.5*h+w*camera['offset'][1]
    f=w*camera['lens']/36.
    edges=np.concatenate([p[:,[0,1]],p[:,[1,2]],p[:,[2,0]]])
    edges=edges[np.max(along[edges],1)>0]
    result=[]
    for u,sample in marks.items():
        z=right-along*((u+.5-cx)/f)
        values=z[edges]
        a,b=edges[(values[:,0]<=0)&(values[:,1]>0)].T
        if not len(a):raise ValueError('missing relief')
        t=z[a]/(z[a]-z[b])
        at=v[a]+(v[b]-v[a])*t[:,None]
        r=at-eye
        near=r@F
        valid=near>10.
        py=cy-f*(r[valid]@U)/near[valid]
        i=py.argmin()
        result.append([u,sample,round(float(py[i]),2),at[valid][i].round(2).tolist()])
    return dict(samples=result,difference=metrics([u-v for _,v,u,_ in result]))


def test(before,after,picker,target):
    target.mkdir()
    old=Audit(before)
    new=Audit(after)
    study=fit(new)
    shared=new.meta['cameras']['LinkG08']
    if shared!=old.meta['cameras']['LinkG08']:raise ValueError('camera changed')
    shots={'LinkG08':shared,'SightA09':study['air'],'AboveA09':study['raised']}
    records={}
    for name,model,root in [('old',old,before),('new',new,after)]:
        splice=json.loads((root/'splice.json').read_text())
        if (splice['mesh']!=digest(root/'mesh.bin') or splice['preview'] or
                splice['catalogue']!=digest(root/'campus.json')):
            raise ValueError('revision')
        report=scan(picker,root,model,target/(name+'.txt'),shots)
        records[name]=dict(mesh=splice['mesh'],scene=splice['catalogue'],views=report)
        for key,r in report.items():
            print(name,key,r['at_marks'],r['pixels'],r.get('difference',r.get('centre_depth_m')))
    for key,marks in [('left',LEFT),('right',RIGHT),('air',EAST)]:
        a=key=='air'
        peaks=relief(new,study['air'] if a else shared,
                     (1080,488) if a else (5472,3648),marks)
        print(key,'mesh only',peaks['difference'])
        records['new']['views'][key]['relief']=peaks
    out=dict(study=study,cameras=shots,comparisons=records,picker=digest(picker))
    with (target/'report.json').open('x') as f:
        f.write(json.dumps(out,indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','picker','target'):p.add_argument(name,type=Path)
    test(**vars(p.parse_args()))
