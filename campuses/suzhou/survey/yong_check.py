"""Read local apertures out of the installed campus table and test complete wings."""
from hashlib import sha256
from math import cos,sin
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import yong_mesh as front
import yong_fit as dims
from loggia_check import axis
from revision import require,read,digest,checked
from check import apply,tri


def base(row):
    """Hash face coordinates and finishes, independent of dense reindexing."""
    v,f,m,t=row
    pts=v[f]
    ground=pts[:,:,2].min(1)<front.GRADE-.001
    require(ground.sum()>100,'insufficient ground faces')
    h=sha256(pts[ground].tobytes()+m[ground].tobytes()+t.tobytes())
    return int(ground.sum()),h.hexdigest()


def project(i):
    theta=front.ren.THETA+front.angle(i)
    R=np.array([[cos(theta),-sin(theta),0.],[sin(theta),cos(theta),0.],[0.,0.,1.]])
    O=np.array([*front.site(*front.origin(i)),0.])
    def local(v,t):
        return (apply(v,t)-O)@R
    return local


def apertures(data,get,i,local):
    slots=data['meta']['yong_front']['blocks'][i]
    require(slots['tower']==front.block(i) and slots['angle_deg']==front.ren.YONG[i][5],
            'wing angle')
    measured=np.zeros((10,10,3))
    seen=set()
    sets=data['meta']['residence_sets'][front.block(i)]['ranges']
    w=front.extents(i)[2]
    for r,j,k,index in slots['rows']:
        key=front.FRONT+str(k)
        require(k//2==int(r%2==0) and 0<=j<10 and 0<=r<10 and
                sets[key][0]<=index<sets[key][1] and (key,index) not in seen,'bay identity')
        seen.add((key,index))
        v,f,m,t=get(key)
        # Identify the two uninterrupted outer jambs at full width,
        # independent of the infill and the cap above the lintel.
        faces=local(v,t[index])[f]
        h=front.sill(i,r)+1.65
        active=((np.abs(faces[:,:,1]-front.bay.FOIL)<.0001).all(1)&
                (faces[:,:,2].min(1)<h)&(faces[:,:,2].max(1)>h))
        a,b=faces[active]
        if a[:,0].mean()>b[:,0].mean():a,b=b,a
        l=a[:,0].max()
        right=b[:,0].min()
        require(abs(a[:,2].max()-b[:,2].max())<.0001,'lintel')
        measured[r,j]=(.5*(l+right)+w,dims.CAP-a[:,2].max(),right-l)
    require(len(seen)==100 and np.all(measured[:,:,2]>2.3),'occupied rows')
    r,j=np.mgrid[:10,:10]
    # The fit reports the offset to a millimetre. Keep a common vertical
    # jamb by scaling the full section, including the 0.43 m offset.
    offset=front.bay.OFFSET*dims.PITCH/front.bay.PITCH
    require(round(offset,3)==dims.OFFSET,'design rounding')
    predicted=np.stack([dims.FIRST[i]+j*dims.PITCH+(-1.)**r*offset,
                        dims.HEAD[i]+r*dims.STEP,np.full_like(r,dims.WIDE,dtype=float)],axis=2)
    err=np.max(abs(measured-predicted),axis=(0,1))
    require(err[0]<.0003 and err[1]<.0001 and err[2]<.0001,'parameter agreement')
    return measured,err.tolist()


def residuals(table,i,measured):
    result={}
    for second,raw in table['frames'].items():
        r,j,x,X,y=np.array(raw['blocks'][i]['headers']).T
        t=np.array([.5*(x+X),y,X-x]).T/table['scale']
        delta=measured[r,j]-t
        result[second]=dict(count=len(t),rms=np.sqrt((delta*delta).mean(0)).tolist(),
                            worst=np.abs(delta).max(0).tolist())
    return result


def profile(t,i):
    Y=axis(t,1)
    groups={}
    def shot(label,x,z,lo,hi):
        d=Y(x,z)
        require(lo<d<hi,(i,label,x,z,d))
        groups.setdefault(label,[]).append(d)
    for j in range(10):
        X=front.centre(i,j)
        for r in range(-1,10):
            z=front.sill(i,r)
            vent=r<0
            high=z+(2.53 if vent else 1.675)
            low=z+.535
            vals=front.bay.limits(dims.sign(r),vent)
            a,b,l,u=(p*dims.PITCH/front.bay.PITCH for p in vals)
            for x,h in ((a-.052,high),(b+.052,high),(l-.055,low),(u+.055,low)):
                shot('jamb',X+x,h,-.0281,-.0279)
            for x in (a+.072,b-.072):
                if vent:shot('louver',X+x,high,.02,.2)
                else:shot('room',X+x,high,.24,1.89)
            for x in (l+.072,.137,u-.072):
                if vent:shot('louver',X+x,low,.02,.2)
                else:shot('guard',X+x,low,.0409,.0411)
            if not vent:
                shot('under',X+.053,z+dims.OPEN-.03,.24,1.89)
                shot('over',X+.053,z+dims.OPEN+.03,-.18,-.02)
    for r in range(10):
        z=front.sill(i,r)+1.33
        x=front.SHAFT[i]-front.extents(i)[2]
        for dx in [-.66,.13,.705]:shot('stair glass',x+dx,z,.83,.84)
        for dx in [-.93,.93]:shot('stair reveal',x+dx,z,-.0281,-.0279)
    return dict(rays=sum(map(len,groups.values())),
                depths={k:[len(v),min(v),max(v)] for k,v in groups.items()})


def inspect(data,get):
    require(digest(dims.REF)==dims.SHA and
            data['meta']['yong_front']['scale']==checked(dims.gauge()),'wall scale')
    table=read(dims.REF)
    result={}
    ends={front.FRONT+str(k):0 for k in range(4)}
    ends[front.FAN]=0
    for i in range(3):
        local=project(i)
        key=front.block(i)
        sections=[]
        for name,(lo,hi) in data['meta']['residence_sets'][key]['ranges'].items():
            if name in ends:
                require(ends[name]==lo,'overlap')
                ends[name]=hi
            v,f,_,t=get(name)
            p=np.array([local(v,a) for a in t[lo:hi]])
            require(len(p)==hi-lo>0,'empty building group')
            sections.append(p[:,tri(f)].reshape(-1,3,3))
        whole=np.concatenate(sections)
        measured,err=apertures(data,get,i,local)
        stats=profile(whole,i)
        result[key]=dict(triangles=len(whole),agreement=err,ground=base(get(key)),
                         comparison=residuals(table,i,measured),**stats)
    require(all(v==len(get(k)[-1]) for k,v in ends.items()) and
            sum(ends.values())==330,'incomplete panel inventory')
    return checked(result)
