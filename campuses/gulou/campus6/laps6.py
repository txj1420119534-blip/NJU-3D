"""Find actual kiln lots on the existing tower roof without re-meshing.

The 03 roof lofts each row as a continuous surface. Down the row, groups
of two or three spans define the physically modelled overlap of one tile.
A corner field allows separate firing variation across the shared loops.
Assign only after checking the centreline, ring radii and row construction.
"""
import hashlib
import numpy as np
from math import hypot

FIELD='VI_fired_course'
KINDS=('tile','slate')


def read(elements,name,n=1,floating=False):
    ar=np.empty(len(elements)*n,'f' if floating else 'i')
    elements.foreach_get(name,ar)
    return ar.reshape(-1,n) if n!=1 else ar


def runs(edges,n):
    # Faces were appended in contiguous vertex ranges by study/roofs.py.
    # Split only where not a single edge crosses the index boundary.
    diff=np.zeros(n,'i')
    np.add.at(diff,edges.min(1),1)
    np.add.at(diff,edges.max(1),-1)
    a=0
    for b in np.flatnonzero(np.cumsum(diff)==0)+1:
        yield int(a),int(b)
        a=b
    if a!=n:raise ValueError('Broken edge ranges')


def identify(xyz,pan):
    n=len(xyz)
    if pan:
        if n<50 or n%20!=10:return
        layers=xyz.reshape(2,-1,5,3)
        if not np.allclose(layers[0]-layers[1],(0.,0.,.034),atol=6.e-6):return
        grid=layers[0]
        # Gutter infill, with individual displacement at a diagonal hip.
        if (not np.allclose(grid[:,:,0],grid[0,:,0],atol=1.e-5)
            or not np.allclose(grid[0,:,0]-grid[0,0,0],[0.,.05,.098,.146,.185],atol=1.e-5)
            or not np.allclose(grid[-1,:,1],6.35,atol=1.e-5)):return
        if np.any(np.diff(grid[:,:,1],axis=0)<-.00001):raise ValueError('Pan reversal')
        length=grid[:,:,1].mean(axis=1)
        return 'pan',2,np.tile(np.repeat(np.arange(len(grid)),5),2),length
    if n<24 or n%8:return
    ring=xyz.reshape(-1,8,3)
    ct=ring.mean(1)
    radii=np.linalg.norm(ring-ct[:,None,:],axis=2)
    if n%24==8 and np.ptp(ct[:,0])<2.e-5 and abs(ct[-1,1]-6.35)<2.e-5:
        kind,step='roll',3
        target=[.074]+[.083,.087,.075]*((len(ct)-1)//3)
        length=ct[:,1]
    elif n%16==8 and ct[:,2].min()>26.92:
        kind,step='gable',2
        target=[.078]+[.093,.077]*((len(ct)-1)//2)
        # Prior conservation work displaced X below the curled ridge.
        # Validate the full rise and all 8 original Z ordinates instead of
        # assuming that each section still has a perfectly circular radius.
        slope=3.146/3.065
        length=(30.086-ct[:,2])/slope
        if np.min(np.diff(length))<.01198:return
        if not np.allclose(np.diff(length)[1::2],.012,atol=4.e-6):return
        profile=np.sort(np.sin(np.arange(8)*np.pi/4))/hypot(1.,slope)
        z=np.sort(ring[:,:,2]-ct[:,None,2],axis=1)
        if not np.allclose(z,np.asarray(target)[:,None]*profile[None,:],atol=4.e-6):return
    else:return
    if kind=='roll' and not np.allclose(radii,np.asarray(target)[:,None],rtol=0,atol=5.e-6):return
    if np.min(np.diff(length))<=0:raise ValueError('Row reversal')
    return kind,step,np.repeat(np.arange(len(ct)),8),length


def field(data,tf,source,write):
    _,side,finish=source.rsplit('_',2)
    assert finish in KINDS
    index='senw'.index(side)
    pts=read(data.vertices,'co',3,True)
    mat=np.asarray(tf)
    xyz=pts@mat[:3,:3].T+mat[:3,3]
    x,y,z=xyz.T
    y+=6.69
    # Recover the face coordinates prior to the four cardinal rotations.
    xyz=np.column_stack(((x,y,-x,-y)[index],(-y,x,y,-x)[index],z))
    seq=read(data.loops,'vertex_index')
    starts=read(data.polygons,'loop_start')
    sizes=read(data.polygons,'loop_total')
    row=np.full(len(xyz),-1,'i')
    strip=np.full(len(xyz),-1,'i')
    t=np.zeros(len(xyz),'f')
    freq=[]
    pieces={}
    stats={}
    for a,b in runs(read(data.edges,'vertices',2),len(xyz)):
        entry=identify(xyz[a:b],finish=='slate')
        if entry is None:continue
        kind,step,indices,length=entry
        number=(len(length)-1)//step
        if len(length)!=number*step+1:raise ValueError('Truncated run')
        strip[a:b]=len(freq)
        row[a:b]=indices
        freq.append((number,step))
        start=np.minimum(indices//step,number-1)*step
        t[a:b]=(length[indices]-length[start])/(length[start+step]-length[start])
        pieces[kind]=pieces.get(kind,0)+number
        stats[kind]=stats.get(kind,0)+1
    expect={'pan':45} if finish=='slate' else {'roll':45,'gable':24}
    if stats!=expect:raise ValueError(('Unmatched historic courses',source,stats,pieces,expect))
    rid=strip[seq]
    rows=row[seq]
    begin=np.minimum.reduceat(rows,starts)
    end=np.maximum.reduceat(rows,starts)
    if np.any(end-begin>1) or not np.array_equal(rid,np.repeat(rid[starts],sizes)):
        raise ValueError('Faces cross unrelated rows')
    # Index the fired piece by the lower ring of each face. Attribute
    # at the start of a new piece must be zero even on a shared ring.
    start=np.repeat(begin,sizes)
    ns,steps=np.asarray(freq,'i')[rid].T
    tile=np.minimum(start//steps,ns-1)
    valid=rid>=0
    phase=t[seq].copy()
    phase[(rows==(tile+1)*steps)&valid]=1.
    if np.any((phase<-.0001)|(phase>1.0001)):raise ValueError('Invalid course phase')
    f=np.zeros((len(seq),3),'f')
    # Use a fixed sequence for the whole assembly. Course colour should
    # not depend on the camera or on process-specific hash seeds.
    rnd=np.random.default_rng(6576+2*index+int(finish=='tile'))
    table=np.clip(rnd.normal(.5,.191,(len(freq),int(ns.max()))),0.,1.)
    f[valid,0]=table[rid[valid],tile[valid]]
    f[valid,1]=phase[valid]
    f[valid,2]=1.
    if write:
        if FIELD in data.attributes:raise ValueError('Existing lot field')
        attr=data.attributes.new(name=FIELD,type='FLOAT_VECTOR',domain='CORNER')
        attr.data.foreach_set('vector',f.ravel())
    current=data.attributes[FIELD]
    if current.domain!='CORNER' or not np.array_equal(f,read(current.data,'vector',3,True)):
        raise ValueError('Burn field mismatch')
    return dict(rows=stats,units=pieces,corners=int(valid.sum()),sha256=hashlib.sha256(f).hexdigest())
