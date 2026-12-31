"""Rebuild the clerestory, inclined glass and channel as one joined envelope."""
from pathlib import Path
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eave_mesh as em
import eave_channel as drain
import eave_inner as inner
import prism_cells as cells
from prism_section import PAIRS,SECTIONS,STATIONS,section,require
from eave_mesh import lerp,translated,START,END,FRONT,FRAME,GUTTER,ridge,OLD
from slot_site import triangles
from check import tri


def returns(glass,frame,a,b,d,rows):
    """Turn the skin back to the new foot of the upper screen."""
    for k in range(3):
        def points(e):
            return [lerp(e[1],e[2],j/3) for j in (k,k+1)]
        x,y=points(a)
        u,v=points(b)
        rows.append((len(glass.mat),d,1,k))
        glass.poly('veilglass',[u,v,y,x])
        if k>0:frame.beam('steel',x,u,.022,.028)
        frame.beam('alum',x,y,.043,.067)
        if d+2==END:frame.beam('anodized',u,v,.061,.095)
        if d<108:
            frame.beam('iron',translated(x,.118,.061),translated(y,.118,.061),.04,.071)
    frame.beam('steel',a[2],b[2],.082,.108)
    if d+2==END:
        u,v=b[:2]
        p,q=(u[0],-END,5.396),(v[0],-END,5.396)
        glass.poly('veilglass',[p,q,v,u])
        frame.beam('steel',p,u,.107,.126)
        frame.beam('steel',q,v,.109,.121)
        frame.beam('steel',p,q,.124,.133)


def gutter(names):
    with patch.object(drain,'section',section):
        row,channels=drain.construct()
        (v,f,m,t),stats=inner.extend(row)
    m=m.copy()
    m[m==names.index('lawn')]=names.index('hill_fescue')
    return (v,f,m,t),channels,stats


def coat(glass,rows,names,get):
    v,f,m,t=em.extract(glass)
    n=m.copy()
    veil=OLD['veilglass']
    faces=v[f]
    # The two door heads reset the strip at the lips of each bridge.
    # A fold crossing one horizontal module changes the face count.
    ends=np.flatnonzero((m==veil)&(faces[:,:,2].max(1)<13.344)
                        &(faces[:,:,1].max(1)<=-129.99)&(faces[:,:,1].min(1)<-130.1))
    old,f0,m0,_=get(FRONT)
    require(len(ends)==21 and np.array_equal(faces[ends],
            old[f0[m0==names.index('return_coat')]]),'south return')
    n[ends]=names.index('return_coat')
    upper=np.flatnonzero((m==veil)&(np.arange(len(m))>=11)&
                         (np.arange(len(m))<ends[0]))
    require(len(upper)==476 and faces[upper,:,2].min()>13.342,'clerestory')
    n[upper]=names.index('eave_upper')
    k=np.array(rows)
    for zone,mat in enumerate(('eave_silver','eave_recess')):
        ids=k[k[:,2]==zone,0]
        require((n[ids]==veil).all(),'fold classification')
        n[ids]=names.index(mat)
    # Other than the updated screens, keep the original windows and both
    # caps exactly. Include the unaltered head jambs of the two links.
    for key in ('veilglass','graphite','charcoal','iron','anodized'):
        i=names.index(key)
        require(np.array_equal(faces[n==i],old[f0[m0==i]]),'unchanged '+key)
    return (v,f,n,t),ends.tolist()


def inspect(data,get):
    names=[k[0] for k in data['materials']]
    v,f,m,t=get(FRONT)
    rows=np.array(data['meta']['eave']['main'])
    main=np.flatnonzero(m==names.index('eave_silver'))
    recess=np.flatnonzero(m==names.index('eave_recess'))
    require(np.array_equal(main,rows[rows[:,2]==0,0]) and
            np.array_equal(recess,rows[rows[:,2]==1,0]) and len(recess)==96,'panel labels')
    a,b,c=v[tri(f[main])].astype(float).transpose(1,0,2)
    n=np.cross(b-a,c-a)
    n/=np.linalg.norm(n,axis=1)[:,None]
    require(n[:,0].max()<-.01 and n[:,2].min()>.07,'inverted pane')
    # Shared edges on the return, both sides of the main sheets and
    # the toe above the channel. Use the installed vertex tables.
    p=v[np.unique(f[main])].astype(float)
    q=v[np.unique(f[recess])].astype(float)
    def match(pts,w):
        return np.linalg.norm(pts[:,None]-w[None],axis=2).min(0).max()
    miss=max(match(w,SECTIONS[:,i]) for w,i in ((p,0),(p,1),(q,1),(q,2)))
    require(miss<.00001,'open rebate')
    # The upper screen cannot enter the level-four bridge openings.
    hi=v[tri(f[m==names.index('eave_upper')])].astype(float)
    clear=[]
    for y,_ in em.roof.LINKS:
        a,b=y-em.roof.HALF,y+em.roof.HALF
        aperture=(hi[:,:,1].max(1)>a+.0001)&(hi[:,:,1].min(1)<b-.0001)
        low=float(hi[aperture,:,2].min())
        require(low>=em.roof.BRIDGE_HEAD+.0379,'blocked link')
        clear.append(low)
    return dict(bays=len(PAIRS)-1,station_count=len(STATIONS),surfaces=len(main),
                recess=len(recess),upper=int(np.sum(m==names.index('eave_upper'))),
                match_m=float(miss),top_z=clear,n_min=n.min(0).tolist(),n_max=n.max(0).tolist())


def build(data,get,attrs):
    names=[k[0] for k in data['materials']]
    glass=em.blank(FRONT)
    frame=em.blank(FRAME)
    with patch.object(em.roof,'edge',section):
        for d in range(20,START,2):
            em.roof.bay(glass,frame,d,d+2,ridge.height(d),ridge.height(d+2),ridge.height)
    rows,panels=cells.build(glass,frame)
    for d in range(START,END,2):
        D=d+2
        a,b=section(d,ridge.height(d)),section(D,ridge.height(D))
        returns(glass,frame,a,b,d,rows)
        em.fixed(glass,frame,a,b,d,D)
    glazing,ends=coat(glass,rows,names,get)
    bars=em.extract(frame)
    def lights(p):
        v,f,m,t=p
        return v[f[m==OLD['opal']]]
    require(len(lights(bars))==848 and np.array_equal(lights(bars),lights(get(FRAME))),
            'gallery lamps')
    drainage,channels,stays=gutter(names)
    tab={FRONT:glazing,FRAME:bars,GUTTER:drainage}
    attrs['field_steps']['return_panes']=ends
    a=attrs['eave']
    a['parent_profile']=dict(base=a.pop('base'),knots=a.pop('knots'))
    a.update(main=rows,sections=SECTIONS.tolist(),anchors=PAIRS.tolist(),
             channel=channels['profile'],new_plants=channels['plants'],ribs=stays,
             strips=panels,provisional=True)
    return tab,dict(areas={k:triangles(row) for k,row in tab.items()},
                    lights=len(lights(bars)),gutter=channels)
