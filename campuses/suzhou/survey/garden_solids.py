"""Real riser lights and garden geometry for the 08–01 climb.

Input is the south return workset. Only the on-site gardener and tread
parts are changed. A probe first reruns the planting generator to identify
the exact transforms to move in the shared full-campus arrays.
"""
from math import sin,cos,pi
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from garden_fit import BEDS,GRASS,footprint,original,NOSES,RISE,base,require
from stair_frame import moved
import geometry as geom
import stand


def blank(k):
    return geom.Scene().east(k,k)


def extract(model):
    return (np.asarray(model.xyz,dtype='<f4').reshape(-1,3),
            np.asarray(model.faces,dtype='<u4').reshape(-1,4),
            np.asarray(model.mat,dtype='<u4'),
            np.asarray(model.transforms,dtype='<f4'))


def trim(row,mask):
    v,f,m,t=row
    keep=f[mask]
    idx=np.unique(keep)
    return v[idx],np.searchsorted(idx,keep).astype('<u4'),m[mask],t


def join(a,b):
    v,f,m,t=a
    w,h,c,u=b
    require(np.array_equal(t,u),'spatial frames')
    return np.vstack([v,w]),np.vstack([f,h+len(v)]),np.r_[m,c],t


def lamp(part,x,d,centre):
    # Sections go from the lip of the aperture over a 3 mm chamfer and
    # back to a flush seat. Width, height, offset out of the riser.
    rings=[(.074,.032,.022),(.078,.036,.030),(.094,.052,.030),
           (.100,.058,.027),(.100,.058,.010),(.074,.032,.010)]
    mats=['steel','alloy','alloy','steel','steel','steel']
    corners=[(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
    root=part.verts((x+a*w,-d-o,centre+b*h) for w,h,o in rings for a,b in corners)
    for i,k in enumerate(mats):
        row=i*4
        other=4*((i+1)%6)
        part.index(root,[(row+j,other+j,other+(j+1)%4,row+(j+1)%4) for j in range(4)],k)
    part.box('light',x,-d-.017,centre,.073,.012,.031)


def turf(row,key):
    v,f,m,t=row
    w=v.copy()
    ids=np.unique(f[m==geom.COLOR[key]])
    ids=ids[np.abs(np.abs(w[ids,0])-2.224)<.0001]
    top=np.rint(w[ids,2]/RISE).astype(int)-1
    count=0
    for j,widths in GRASS.items():
        for r,a in enumerate(widths):
            pts=ids[top==j+r]
            require(len(pts)==8,'turf sides')
            w[pts,0]=np.sign(w[pts,0])*a
            count+=1
    require(count==12,'grass bands')
    return w,f,m,t


def tiles(row):
    v,f,m,t=turf(row,'moss')
    selected=(m==geom.COLOR['light'])|(m==geom.COLOR['steel'])
    old=v[f[m==geom.COLOR['light']]].reshape(62,6,4,3).astype(float).mean(axis=(1,2))
    cover=blank('stand_tiles')
    shift=0
    require(selected.sum()==744,'original lamps')
    targets=set()
    for x,y,z in old:
        j=int(round((z+.073)/RISE))-1
        side=0 if abs(x)<1 else 1 if x>0 else -1
        # stand.py uses ±358 on the lowest flight, outside the F controls.
        # stair_frame's ±406 estimate only applies to rows 4 through 16.
        source=.54622+(-.358 if j%2 else .358) if j<4 else moved(j,side)
        require((j,side) not in targets and 0<=j<36 and
                abs(y+NOSES[j]+.037)<.00003 and abs(x-source)<.00003,'old socket')
        targets.add((j,side))
        if j>=24:
            x=.16 if j%2 else -.16
            shift+=1
        lamp(cover,x,NOSES[j],(j+1)*RISE-.073)
    require(shift==12 and len(targets)==62,'lamp positions')
    return join(trim((v,f,m,t),~selected),extract(cover))


def basins(row):
    # First two low islands verified independently in generator_check.
    v,f,m,t=row
    masks=(v[f][:,:,1]<-158.).all(axis=1)
    require(masks.sum()==416 and np.all(masks[:416]),'front islands')
    beds=blank('stand_beds')
    for j,(x,d,z,w) in enumerate(BEDS):
        p=footprint(j,BEDS[j])
        soil=p.buffer(-.109)
        lower=base(-p.bounds[1])-.085
        require(lower<z-.2 and z>base(-p.bounds[3])+.11,'raised rim')
        beds.prism('cloud',list(p.exterior.coords)[:-1],lower,z)
        beds.prism('moss',list(soil.exterior.coords)[:-1],z-.047,z+.016)
    return join(trim(row,masks),extract(beds))


def stems(row):
    v,f,m,t=row
    w=v.copy()
    braces=np.unique(f[np.isin(m,[geom.COLOR[k] for k in ('iron','teak','bark')])])
    moved=np.zeros(len(v),bool)
    for j,(x,d,z,width) in enumerate(BEDS[:4]):
        u,y,h,_=original(j)
        mask=braces[np.linalg.norm(v[braces,:2]-[u,-y],axis=1)<1.37]
        xyz=v[mask].astype(float)-[u,-y,h]
        # Geometry includes the circular foot of an inclined brace. Its
        # lowest vertex is 1.87 mm above the curb plane, within the soil.
        require(len(mask)==346 and .0018<xyz[:,2].min()<.0020 and
                not moved[mask].any(),'support set')
        # Keep trunks and the eyelet at the original radius. Draw the
        # three feet inwards only where the new white curb is narrower.
        p=footprint(j,BEDS[j]).buffer(-.12)
        for radius in (1.,.96,.92,.88,.84,.80):
            trial=xyz.copy()
            trial[:,:2]*=(radius+(1.-radius)*np.clip(trial[:,2]/2.70,0,1))[:,None]
            trial+=[x,-d,z]
            if sh.contains_xy(p,*trial[:,:2].T).all():break
        require(sh.contains_xy(p,*trial[:,:2].T).all(),'tripod '+str(j))
        w[mask]=trial
        moved[mask]=True
    # One triangle per tuft. Scale its centre, leaving blade widths unchanged.
    blades=f[np.isin(m,[geom.COLOR[k] for k in ('pale','fern','green','spring')]),:3]
    require(len(blades)==6600 and len(np.unique(blades))==19800,'grass blades')
    centres=w[blades].mean(axis=1)
    step=np.argmin(abs(-centres[:,1,None]-(NOSES[None,:-1]+NOSES[None,1:])*.5),axis=1)
    for j,widths in GRASS.items():
        for r,a in enumerate(widths):
            ids=step==j+r
            x=centres[ids,0]
            require(len(x)==440,'grass tufts')
            dx=np.sign(x)*(a-2.224)*(11.26-abs(x))/(11.26-2.293)
            w[blades[ids],0]+=dx[:,None]
    return w,f,m,t


class Probe:
    def __init__(self):
        self.samples=[]

    def local(self,part,kind,u,v,h,a,k,conf,mode):
        require((kind,mode) in {('tree','sapling'),('shrub','spec')},'flora')
        name=f'leaf_{conf}_lsapling' if kind=='tree' else f'shrub_{conf}_close'
        x,y=geom.rotate(u,v,geom.AXIS)
        before=np.array([x,y,h,geom.AXIS+a,k],dtype='<f4')
        self.samples.append((name,before,(u,v,h,a,k)))


def generator_check(get):
    scene=geom.Scene()
    probe=Probe()
    stand.garden(scene,probe)
    for part in scene.parts:
        require(all(np.array_equal(u,v) for u,v in zip(get(part.key),extract(part),strict=True)),
                'source drift '+part.key)
    require(len(probe.samples)==136,'planting instances')
    return probe.samples


def placements(get):
    # Copies of the full placement lists, including all off-site instances.
    # Match all five float32 components, even of plants we do not move.
    sources=generator_check(get)
    tables={}
    plants=[]
    taken=set()
    for name,before,info in sources:
        if name not in tables:tables[name]=get(name)[-1].copy()
        where=np.flatnonzero((tables[name]==before).all(axis=1))
        require(len(where)==1 and (name,int(where[0])) not in taken,'plant '+name)
        k=int(where[0])
        taken.add((name,k))
        u,v,h,a,s=info
        if h<2.:continue
        j,=[i for i in range(6) if abs(h-original(i)[2])<.02]
        x,d,top,w=BEDS[j]
        is_tree=name.startswith('leaf')
        outline=footprint(j,BEDS[j]).buffer(-.265)
        X,Y=x,-d
        if is_tree:
            require(j<4 and abs(u-x)<3 and abs(v+d)<4,'sapling')
        else:
            bx,bd,bz,bw=original(j)
            for ratio in np.linspace(1,0,31):
                X=x+(u-bx)*ratio*min(1,w/bw)
                Y=-d+(v+bd)*ratio*(.68 if j==3 else min(1,w/bw) if j==5 else 1.)
                if outline.contains(sh.Point(X,Y)):break
            require(outline.contains(sh.Point(X,Y)),'bedding')
        # Keep the registered yaw, trunk scale and composition of each shrub.
        tables[name][k,:3]=(*geom.rotate(X,Y,geom.AXIS),top+(.01 if is_tree else .015))
        plants.append(dict(key=name,index=k,bed=j,local=[float(X),float(Y)]))
    require(len(plants)==80 and sum(p['key'].startswith('leaf') for p in plants)==4
            and len(taken)==136 and len(tables)==8,'flora count')
    for key,poses in tables.items():
        original_poses=get(key)[-1]
        ids=np.flatnonzero((poses!=original_poses).any(axis=1))
        require(np.array_equal(np.array(sorted(p['index'] for p in plants if p['key']==key)),ids)
                and np.array_equal(poses[:,3:],original_poses[:,3:]),'off-site move')
    return tables,plants


def assemble(get):
    rows={'stand_beds':basins(get('stand_beds')),'stand_tiles':tiles(get('stand_tiles')),
          'stand_trees':stems(get('stand_trees')),'ridge_stand':turf(get('ridge_stand'),'lawn')}
    tables,info=placements(get)
    for key,t in tables.items():rows[key]=(*get(key)[:3],t)
    require(len(rows)==12,'garden inventory')
    return rows,info
