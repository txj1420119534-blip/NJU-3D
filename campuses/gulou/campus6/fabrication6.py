"""Curved garment panels for the portrait lens, on the original articulated rig.

Use cubic point-normal edge midpoints in joint space. The first six
components retain their faces except for an optional frame tube retrofit.
New terminal caps and welds share the frame joint. Joint poses, route,
contact points and the shoe soles stay fixed.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rider6 import load_rig,sha


def length(v):return np.linalg.norm(v,axis=-1)


def unit(v):return v/np.maximum(length(v)[...,None],1.e-19)


def dot(a,b):return np.sum(a*b,axis=-1)


def split(p,t,colors,limit):
    x,y,z=p[t].transpose(1,0,2)
    face=unit(np.cross(y-x,z-x))
    vertex=np.zeros_like(p)
    for j in range(3):
        a,b,c=np.roll(t,j,axis=1).T
        angle=np.arccos(np.clip(dot(unit(p[b]-p[a]),unit(p[c]-p[a])),-1,1))
        np.add.at(vertex,a,face*angle[:,None])
    vertex=unit(vertex)
    # Keep caps, shallow seams and every sharp profile straight. Welded
    # panel edges receive precisely one new point for both adjacent faces.
    normal=np.ones(len(p))
    for i in range(3):
        np.minimum.at(normal,t[:,i],dot(vertex[t[:,i]],face))
    ed=np.stack((t,np.roll(t,-1,axis=1)),axis=2)
    edge,mapping,occ=np.unique(np.sort(ed.reshape(-1,2),axis=1),axis=0,
                              return_inverse=True,return_counts=True)
    a,b=edge.T
    base=(p[a]+p[b])*.5
    direction=p[b]-p[a]
    na=vertex[a];nb=vertex[b]
    tweak=(dot(direction,nb)[:,None]*nb-dot(direction,na)[:,None]*na)*.125
    keep=(occ==2)&(normal[a]>.865)&(normal[b]>.865)&(dot(na,nb)>.558)
    width=length(tweak)
    bound=np.minimum(limit,.102*length(direction))
    tweak*=np.where(keep,np.minimum(1.,bound/np.maximum(1.e-18,width)),0.)[:,None]
    ab,bc,ca=(mapping.reshape(-1,3)+len(p)).T
    a,b,c=t.T
    tri=np.array([[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]).transpose(2,0,1).reshape(-1,3)
    coords=np.vstack((p,base+tweak))
    raw=coords.astype('<f4').astype(float)
    v1,v2,v3=raw[tri].transpose(1,0,2)
    cos=dot(np.cross(v2-v1,v3-v1),np.repeat(face,4,axis=0))
    if np.any(cos<=1.e-14):
        # A very thin triangle can become inverted at a sharp, curved join.
        # Freeze all its edge points for every adjacent face and retest.
        for _ in range(6):
            faults=np.flatnonzero(cos<=1.e-14)//4
            ids=np.unique(mapping.reshape(-1,3)[faults])
            tweak[ids]=0.
            coords[len(p):]=base+tweak
            raw=coords.astype('<f4').astype(float)
            v1,v2,v3=raw[tri].transpose(1,0,2)
            cos=dot(np.cross(v2-v1,v3-v1),np.repeat(face,4,axis=0))
            if cos.min()>1.e-14:break
        if cos.min()<=1.e-14:raise ValueError('Garment triangle folded')
    measure=length(tweak)
    return coords,tri,np.repeat(colors,4,axis=0),dict(edges=len(edge),adjusted=int((measure>1.e-6).sum()),
        max_offset_mm=round(float(measure.max()*1000),6))


def soften(p,t,rgb,label):
    """Relax the broad panels, protect bindings, zippers, seams and soles."""
    from profile6 import rgb as linear
    from rider6 import INK
    colors=('coat','cloth','pack','canvas','flap','denim','trouser')
    mask=np.logical_or.reduce([np.max(abs(rgb-linear(INK[k])),axis=1)<1.e-6 for k in colors])
    if not mask.any():return p,0.
    allow=np.ones(len(p),bool)
    allow[t[~mask].ravel()]=False
    edges=np.vstack((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]))
    a,b=np.vstack((edges,edges[:,::-1])).T
    count=np.bincount(a,minlength=len(p))
    allow&=(count>=6)&(count<18)
    q=p.copy()
    x,y,z=q[t].transpose(1,0,2)
    ref=unit(np.cross(y-x,z-x))
    # Tangential drift affects seams more than the height of a crease.
    # Reduce displacement on narrow faces and freeze any inverted element.
    for level in range(4):
        norm=np.zeros_like(q)
        corners=q[t]
        x,y,z=corners.transpose(1,0,2)
        area=np.cross(y-x,z-x)
        for i in range(3):np.add.at(norm,t[:,i],area)
        norm=unit(norm)
        avg=np.column_stack([np.bincount(a,weights=q[b,i],minlength=len(q)) for i in range(3)])
        d=avg/np.maximum(1,count)[:,None]-q
        delta=.09*d+.575*norm*dot(norm,d)[:,None]
        delta[~allow]=0.
        cap=.00118 if label!='torso' else .00168
        delta*=np.minimum(1.,cap/np.maximum(1.e-11,length(delta)))[:,None]
        for _ in range(10):
            v=q+delta
            x,y,z=v.astype('<f4').astype(float)[t].transpose(1,0,2)
            bad=dot(np.cross(y-x,z-x),ref)<1.e-14
            if not bad.any():break
            delta[t[bad].ravel()]=0.
        else:raise ValueError('Cloth fold inverted')
        q=v
    return q,round(float(length(q-p).max()*1000),5)


def zipline(pts,faces,dyes):
    from profile6 import rgb as linear,Skin
    from rider6 import INK
    coat=np.max(abs(dyes-linear(INK['coat'])),axis=1)<1.e-6
    mid=pts[np.unique(faces[coat])]*1000
    mid=mid[(mid[:,0]>80)&(abs(mid[:,1])<3)]
    mid=mid[mid[:,2].argsort()]
    if len(mid)<10:raise ValueError('Front coat seam')
    g=Skin()
    def track(z):
        return np.interp(z,mid[:,2],mid[:,0])+1.24
    z=np.linspace(13.,464.,138)
    x=track(z)
    for s in (-1.,1.):
        g.line(np.stack((x,s*2.15+z*0,z),axis=-1),2.46,INK['pocket'])
        zz=np.arange(16+s*1.25,464.,5.)
        for a,b in zip(track(zz),zz):
            g.oval((a+2.16,s*1.23,b),(1.11,1.36,1.18),INK['zip'],n=8)
    g.oval((track(457)+3.,0,457),(3.7,5.25,8.15),INK['zip'],n=12)
    g.line([(track(454)+4.,0,455),(track(451)+9.,0,449),
            (track(442)+9.,0,437)],2.06,INK['heel'])
    v,t,c=g.result()
    return np.vstack((pts,v)),np.vstack((faces,t+len(pts))),np.vstack((dyes,c))


def fixtures(rig,bent=False):
    """Fill the open mitres on the curved steel tubes for the close lens."""
    from profile6 import Skin
    meta,pts,parts,faces,colors,m=rig
    if meta['style']!=1:raise ValueError('Detail drawings refer to the blue city frame')
    paint='3468a7'
    g=Skin()
    v=m[0,meta['parts'].index('hand_l'),:,3]-m[0,0,:,3]
    pos=(m[0,0,:,:3].T@v)*1000
    if np.max(abs(pos[:2]-[273,226]))>.08:raise ValueError('Grip moved')
    h=pos[2]-12
    for center,r in [] if bent else [((145,0,329),34.32),((221,0,375),34.15),
                    ((132,0,421),16.23),((226,0,463),16.21)]:
        g.oval(center,(r,r,r),paint,n=24)
    g.oval((366,0,h-52),(15.8,16.6,15.8),'a1a2a2',n=20)
    for s in (-1,1):
        g.oval((481,43*s,609),(13.35,)*3,paint,n=16)
        g.oval((365,93*s,h-43),(11.17,)*3,'a1a2a2',n=20)
        g.oval((311,180*s,h-6),(12.03,)*3,'a1a2a2',n=20)
        g.oval((326,170*s,h),(8.4,7.3,7.9),'464d4d',n=16)
        g.line([(316,178*s,h-4.5),(326,170*s,h)],6.74,'464d4d',14)
        g.oval((316,271*s,h-24),(5.65,)*3,'464d4d',n=16)
        g.oval((326,170*s,h+6.85),(2.53,2.53,2.03),'a1a2a2',n=10)
        g.oval((239,285*s,h),(16.44,16.44,16.44),'242629',n=20)
    return g.result()


def refine(src,out,subdivision,face=False,detail=False,bent=False):
    meta,p,parts,t,c,matrices=load_rig(src)
    if meta['parts'][:6]!=['frame','rear','front','crank','pedal_l','pedal_r']:raise ValueError('Joint order')
    if out.with_suffix('.json').exists():raise FileExistsError(out)
    out.parent.mkdir(exist_ok=True,parents=True)
    shell=[];tags=[];tri=[];palette=[];note={};size=0
    eased={};extra=0;fit=None
    if bent and not detail:raise ValueError('Need --detail')
    for i,label in enumerate(meta['parts']):
        vertices=np.flatnonzero(parts==i)
        mask=parts[t[:,0]]==i
        if not np.all(np.diff(vertices)==1):raise ValueError('Part ranges')
        pts=p[vertices].astype(float)
        faces=t[mask].astype(int)-vertices[0]
        rgb=c[mask]
        if detail and label=='frame':
            if bent:
                from downtube6 import build
                pts,faces,rgb,fit=build(pts,faces,rgb)
            caps,con,colors=fixtures((meta,p,parts,t,c,matrices),bent)
            faces=np.vstack((faces,con+len(pts)))
            pts=np.vstack((pts,caps))
            rgb=np.vstack((rgb,colors))
            extra=len(con)
        elif face and label=='head':
            from profile6 import replace
            from rider6 import INK
            pts,faces,rgb=replace(pts,faces,rgb,INK)
        elif detail and label.startswith('hand_'):
            from profile6 import grip
            from rider6 import INK
            pts,faces,rgb=grip(label[-1],INK)
        elif i>=6:
            if detail and label=='torso':
                from profile6 import rgb as linear
                from rider6 import INK
                keep=(np.max(abs(rgb-linear(INK['wrist'])),axis=1)>1.e-6)&(
                      np.max(abs(rgb-linear(INK['strap'])),axis=1)>1.e-6)
                faces=faces[keep]
                rgb=rgb[keep]
                pts,remap=np.unique(faces,return_inverse=True)
                pts=p[vertices[pts]].astype(float)
                faces=remap.reshape(-1,3)
            pts,remap=np.unique(pts,axis=0,return_inverse=True)
            faces=remap.ravel()[faces]
            checks=[]
            for level in range(subdivision):
                pts,faces,rgb,stats=split(pts,faces,rgb,.0032/(3**level))
                checks.append(stats)
            note[label]=checks
            if detail:
                pts,eased[label]=soften(pts,faces,rgb,label)
                if label=='pelvis':
                    # The upper front of the trousers protruded by about
                    # two millimetres through the jacket at B0760. Ease the
                    # seam within the jacket without shifting either hip.
                    u=np.clip((pts[:,0]-.045)/.061,0,1)
                    w=np.clip((pts[:,2]+.081)/.048,0,1)
                    pts[:,0]-=.008*u*u*(3.-2.*u)*w*w*(3.-2.*w)
                if label=='torso':
                    from profile6 import harness
                    pts,faces,rgb=zipline(pts,faces,rgb)
                    add,panels,paint=harness(INK)
                    faces=np.vstack((faces,panels+len(pts)))
                    pts=np.vstack((pts,add))
                    rgb=np.vstack((rgb,paint))
        shell.append(pts);tags.append(np.full(len(pts),i,'<u4'))
        tri.append(faces+size);palette.append(rgb)
        size+=len(pts)
    v,b,j,k=map(np.concatenate,(shell,tags,tri,palette))
    head=[len(v),len(j),len(tags),len(matrices),meta['rollin']]
    if len(v)>1000000 or len(j)>2000000:raise ValueError('Geometry exceeds limits')
    with out.open('xb') as f:
        f.write(b'RIDE0601')
        for obj,dtype in [(head,'<u4'),(v,'<f4'),(b,'<u4'),(j,'<u4'),(k,'<f4'),(matrices,'<f4')]:
            np.asarray(obj,dtype=dtype).tofile(f)
    record=dict(meta)
    if fit:record['downtube']=fit
    record.update(coarse=meta['rider'],rider=sha(out),triangles=len(j),vertices=len(v),welds=extra,
                  panels=note,subdivision=subdivision,portrait_head=face,grips=detail,eased_mm=eased)
    with out.with_suffix('.json').open('x') as f:json.dump(record,f,indent=2,allow_nan=False)
    _,q,owners,faces,colors,poses=load_rig(out)
    if not np.array_equal(poses,matrices):raise ValueError('Retimed rider')
    for k in range(6):
        a=np.flatnonzero(parts==k)
        b=np.flatnonzero(owners==k)
        first=parts[t[:,0]]==k
        last=owners[faces[:,0]]==k
        if k==0 and fit:
            if (not np.array_equal(q[b],shell[0].astype('<f4')) or
                not np.array_equal(faces[last],tri[0]) or
                not np.array_equal(colors[last],palette[0].astype('<f4')) or
                last.sum()!=first.sum()+extra+fit['fitted']-fit['replaced']):
                raise ValueError('Replacement frame did not round trip')
            print('Frame',fit)
            continue
        n=first.sum()
        if (not np.array_equal(p[a],q[b[:len(a)]]) or
            not np.array_equal(t[first]-a[0],faces[last][:n]-b[0]) or
            not np.array_equal(c[first],colors[last][:n]) or
            last.sum()!=n+(extra if k==0 else 0)):raise ValueError('Bicycle changed')
    print('Portrait',len(q),'points,',len(faces),'triangles,',sum(f['adjusted'] for s in note.values() for f in s),'adjustments')
    retained=int((parts[t[:,0]]<6).sum())-(fit['replaced'] if fit else 0)
    print('Unchanged poses',len(poses)*len(tags),'and',retained,'bicycle faces, added fixtures',extra)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--subdivision',type=int,default=2,choices=[1,2,3])
    p.add_argument('--portrait',action='store_true')
    p.add_argument('--detail',action='store_true',help='ease cloth, fit zipper and hands')
    p.add_argument('--step-through',action='store_true',help='fit the checked curved downtubes')
    a=p.parse_args()
    refine(a.source,a.output,a.subdivision,a.portrait,a.detail,a.step_through)
