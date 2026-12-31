"""Install both slopes, with a single crease across the centre of the roof."""
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hinge_cells as lower
import hinge_section as profile
import lozenge_mesh as upper
import prism_mesh as last
from hinge_section import PAIRS,SECTIONS,STATIONS,section,require
from eave_mesh import lerp,translated,START,END,FRONT,FRAME,GUTTER,ridge,OLD
import eave_mesh as em
from slot_site import triangles
from check import tri


def crank(glass,frame,a,b,d,rows):
    # Do not build a return of zero depth. At either change of profile
    # three real triangles meet the end point of the unbroken crease.
    left=a[1]!=a[2]
    right=b[1]!=b[2]
    if left and right:
        last.returns(glass,frame,a,b,d,rows)
        return
    if not left and not right:return
    for k in range(3):
        x,y=(lerp(a[1],a[2],i/3) for i in (k,k+1))
        u,v=(lerp(b[1],b[2],i/3) for i in (k,k+1))
        rows.append((len(glass.mat),d,1,k))
        glass.poly('veilglass',[u,y,x] if left else [u,v,x])
        if k>0:frame.beam('steel',x,u,.022,.028)
        if left:
            frame.beam('alum',x,y,.043,.067)
            frame.beam('iron',translated(x,.118,.061),translated(y,.118,.061),.04,.071)
    frame.beam('steel',a[2],b[2],.082,.108)


def coat(glass,rows,names,get,grid):
    v,f,m,t=em.extract(glass)
    n=m.copy()
    veil=OLD['veilglass']
    faces=v[f]
    ends=np.flatnonzero((m==veil)&(faces[:,:,2].max(1)<13.344)&
                       (faces[:,:,1].max(1)<=-129.99)&(faces[:,:,1].min(1)<-130.1))
    old,f0,m0,_=get(FRONT)
    require(len(ends)==21 and np.array_equal(faces[ends],
            old[f0[m0==names.index('return_coat')]]),'south return')
    n[ends]=names.index('return_coat')
    high=np.array(grid['panels'])[:,0]
    require((n[high]==veil).all() and np.all(np.diff(high)==1),'standing panes')
    n[high]=names.index('eave_upper')
    k=np.array(rows)
    for zone,mat in enumerate(('eave_silver','eave_recess')):
        ids=k[k[:,2]==zone,0]
        require((n[ids]==veil).all(),'lower film')
        n[ids]=names.index(mat)
    i=names.index('veilglass')
    require(np.array_equal(faces[n==i],old[f0[m0==i]]),'unmodified north glazing')
    return (v,f,n,t),ends.tolist()


def openings(faces,panels):
    """In each bridge bay no standing glass may close the doorway."""
    clear=[]
    for a,b in upper.LIPS:
        d=-faces[:,:,1]
        select=(d.max(1)>a+.0001)&(d.min(1)<b-.0001)
        low=float(faces[select,:,2].min())
        require(low>=upper.DOOR-.0001,'blocked link')
        clear.append(low)
    fixed=faces[np.array(panels)[:,3]==0]
    require((fixed[:,:,2]>=profile.Z-.0001).all() and
            (fixed[:,:,2]<=profile.HEAD+.0001).all(),'height of lights')
    return clear


def inspect(data,get):
    names=[k[0] for k in data['materials']]
    v,f,m,t=get(FRONT)
    meta=data['meta']['eave']
    rows=np.array(meta['main'])
    main=np.flatnonzero(m==names.index('eave_silver'))
    recess=np.flatnonzero(m==names.index('eave_recess'))
    standing=np.flatnonzero(m==names.index('eave_upper'))
    grid=meta['lozenge']
    depth=64 if 'relief' in meta else 32
    # The updated seam phase crosses two additional bay boundaries.
    widths=[len(row['columns'])-1 for row in meta['strips']['strips']]
    count=130 if depth==64 else 128
    require(len(widths)==18 and sum(widths)==count and min(widths)>0,'strip widths')
    labels=rows[rows[:,2]==0]
    require(np.array_equal(main,rows[rows[:,2]==0,0]) and
            np.array_equal(recess,rows[rows[:,2]==1,0]) and
            np.array_equal(standing,np.array(grid['panels'])[:,0]) and
            meta['strips']['depth']==depth and len(recess)==48 and
            len(main)==count*depth and np.array_equal(labels[:,3],np.tile(np.arange(depth),count))
            and np.array_equal(labels[:,1],np.repeat(np.arange(18),np.array(widths)*depth)),
            'panel labels')
    a,b,c=v[tri(f[main])].astype(float).transpose(1,0,2)
    n=np.cross(b-a,c-a)
    n/=np.linalg.norm(n,axis=1)[:,None]
    require(n[:,0].max()<-.01 and n[:,2].min()>.07,'inverted pane')
    p=v[np.unique(f[main])].astype(float)
    q=v[np.unique(f[recess])].astype(float)
    u=v[np.unique(f[standing])].astype(float)
    def match(pts,w):
        return np.linalg.norm(pts[:,None]-w[None],axis=2).min(0).max()
    turned=np.r_[0:4,19:33]
    # At d=112 the return is the sill under the open south bridge.
    # Check all four jamb feet and heads, and that one separate sill.
    doors=np.array([any(a<d<b for a,b in upper.LIPS) for d in STATIONS])
    require(STATIONS[doors].tolist()==[112.],'bridge stations')
    corners=np.array([(x,-d,z) for lips in upper.LIPS for d in lips
                      for x,z in [upper.foot(d),(profile.plane(upper.DOOR),upper.DOOR)]])
    miss=max(match(p,SECTIONS[:,0]),match(p,SECTIONS[:,1]),
             match(q,SECTIONS[turned,1]),match(q,SECTIONS[turned,2]),
             match(q,SECTIONS[doors,2]),match(u,SECTIONS[~doors,2]),match(u,corners))
    require(miss<.00001,('open joint',miss))
    clear=openings(v[f[standing]].astype(float),grid['panels'])
    return dict(bays=len(PAIRS)-1,station_count=len(STATIONS),surfaces=len(main),
                recess=len(recess),upper=len(standing),lights=grid['lights'],
                open_sashes=len(grid['vents']),match_m=float(miss),top_z=clear,
                n_min=n.min(0).tolist(),n_max=n.max(0).tolist())


def build(data,get,attrs):
    names=[k[0] for k in data['materials']]
    glass=em.blank(FRONT)
    frame=em.blank(FRAME)
    grid={}
    def mount(a,b):grid.update(upper.clerestory(a,b))
    with patch.object(em.roof,'edge',section),patch.object(em.roof,'clerestory',mount):
        for d in range(20,START,2):
            em.roof.bay(glass,frame,d,d+2,ridge.height(d),ridge.height(d+2),ridge.height)
    rows,panels=lower.lower(glass,frame)
    for d in range(START,END,2):
        D=d+2
        a,b=section(d,ridge.height(d)),section(D,ridge.height(D))
        crank(glass,frame,a,b,d,rows)
        em.fixed(glass,frame,a,b,d,D)
    glazing,ends=coat(glass,rows,names,get,grid)
    bars=em.extract(frame)
    def lamps(p):
        v,f,m,t=p
        return v[f[m==OLD['opal']]]
    require(len(lamps(bars))==848 and np.array_equal(lamps(bars),lamps(get(FRAME))),
            'gallery lamps')
    with patch.object(last,'section',section):
        drainage,channels,stays=last.gutter(names)
    tab={FRONT:glazing,FRAME:bars,GUTTER:drainage}
    attrs['field_steps']['return_panes']=ends
    grid.update(long=upper.LONG,short=upper.SHORT,head=profile.HEAD,
                cap=[profile.CAP_X,profile.CAP_Z])
    attrs['eave'].update(main=rows,sections=SECTIONS.tolist(),anchors=PAIRS.tolist(),
        channel=channels['profile'],new_plants=channels['plants'],ribs=stays,
        strips=panels,lozenge=grid,bend=profile.BEND.tolist(),provisional=True)
    return tab,dict(areas={k:triangles(row) for k,row in tab.items()},
                    lamps=len(lamps(bars)),gutter=channels)
