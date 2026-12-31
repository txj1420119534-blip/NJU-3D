"""The fifth-letter group closest to the crest. F 72.0 to 72.8 s.

Project independent typeset solids. No tracing or distribution of the
letterforms in the film. See survey/NOTICE.txt and notes/stand-07.md.
"""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stair_frame import AFTER,NOSES,base,CAMERAS,require
from stair_points import BOARDS
from stair_measure import proj
from stair_oblique import CHECKS,projection
from geometry import COLOR
from tread_survey import fit

KEY='stand_letters'
# Centre, depth, length, plate elevation. Plate front edge 157.5 mm forward.
ORIGIN=AFTER[3]
PITCH=.869*ORIGIN[2]/4.475
TARGET=(1.56,147.98,3.49,3.372)
CENTRES=(.128,.68,1.405,2.13,2.91)
WIDTH=(.94,.94,1.19,1.19,1.19)
HEIGHT=(1.,1.,1.16,1.16,1.16)
THICK=.10
# Manual plate centres at the two front corners. Negative denotes missing.
PLATES=np.array([[[472,395],[822,401]],[[459,425],[928,433]],[[436,479],[-1,-1]]])
# Approximate visible extents, from the left, in four successive gates.
# Source blur and perspective affect the extremes. The final first-letter
# pair is clipped by the bottom of the frame. Do not fit the cropped edge.
EXTENTS=np.array([[[481,345,520,389],[534,346,578,390],[579,327,645,392],
                   [646,324,722,393],[721,323,794,393]],
                  [[474,352,523,415],[537,354,594,417],[597,333,688,420],
                   [688,332,791,420],[784,329,886,423]],
                  [[461,374,529,463],[546,376,624,466],[629,343,767,469],
                   [760,343,924,469],[927,338,-1,-1]],
                  [[432,418,538,-1],[571,422,684,-1],[705,376,-1,-1],
                   [-1,-1,-1,-1],[-1,-1,-1,-1]]])


def partition(row):
    v,f,m,_=row
    a,b,_,_=ORIGIN
    mask=abs(v[:,1]+b)<.25
    text=np.zeros(len(v),bool)
    for key in ('white','scarlet'):text[np.unique(f[m==COLOR[key]])]=True
    letters=np.rint((v[:,0]-a)/PITCH).astype(int)+2
    glyphs=[text&mask&(letters==k) for k in range(5)]
    require(mask.sum()==848 and (text&mask).sum()==792==sum(j.sum() for j in glyphs)
            and all(j.sum()>100 for j in glyphs),'last board')
    for j in [mask,*glyphs]:
        require(not (np.any(j[f],1)&~np.all(j[f],1)).any(),'divided face')
    return mask,mask&~text,glyphs


def rebuild(row,target=TARGET,centres=CENTRES,width=WIDTH,height=HEIGHT,thick=THICK):
    mask,structure,glyphs=partition(row)
    v,f,m,t=row
    a,b,w,z=ORIGIN
    x,d,W,h=target
    require(np.min(abs(NOSES-d))>.231 and base(d)==base(b),'platform change')
    out=v.astype(float)
    out[mask,1]+=b-d
    out[structure,0]=x+(out[structure,0]-a)*W/w
    out[structure&(v[:,2]>base(b)+.06),2]+=h-z
    edges=[]
    for i,select in enumerate(glyphs):
        local=v[select].astype(float)
        X=centres[i]+(local[:,0]-a-(i-2)*PITCH)*width[i]
        Y=-d-.004+(local[:,1]+b+.004)*thick/.156
        Z=h+.0485+(local[:,2]-z-.0485)*height[i]
        out[select]=np.column_stack((X,Y,Z))
        require(np.max(abs(Y+d))<.1575 and Z.min()<h+.0485<Z.max(),'letter on base')
        edges.append((float(X.min()),float(X.max())))
    gaps=np.array([edges[0][0]-(x-W/2),(x+W/2)-edges[-1][1],
                   *[l-r for (_,r),(l,_) in zip(edges,edges[1:])]])
    require(gaps.min()>.018 and abs(out[mask,2].min()-base(d))<.000002,'foot or side gap')
    result=out.astype('<f4')
    require(np.array_equal(result[~mask],v[~mask]) and
            np.all(np.isfinite(result)) and np.all(np.any(result[mask]!=v[mask],1)),'scope')
    return (result,f,m,t),gaps.tolist()


def rms(r):
    d=np.asarray(r,float)
    return dict(n=d.size,rms=float(np.sqrt(np.mean(d*d))),peak=float(np.max(np.abs(d))))


def observations(row,new,late):
    mask,structure,glyphs=partition(row)
    v,f,m,t=row
    m=(new if new is not None else row)[0].astype(float)
    plate=structure&(m[:,2]>3.2)
    lo=m[plate].min(0)
    hi=m[plate].max(0)
    # Recover actual two endpoints from the cut, including any changed width.
    ends=np.array([[a,lo[1],(lo[2]+hi[2])/2] for a in (lo[0],hi[0])])
    outside=[]
    for (name,_,c),refs in CHECKS:
        pred=projection(c,ends)
        outside.extend([pred[j-6]-[x,y] for j,x,y in refs if j>=6])
    early=proj(CAMERAS[:6],ends)-BOARDS[:6,6:]
    near=proj(late[:3],ends)-PLATES
    image=[]
    for ids in glyphs:
        p=proj(late[:4],m[ids])
        image.append(np.c_[p.min(1),p.max(1)])
    frame=np.stack(image,axis=1)-EXTENTS
    framed=proj(late[4:5],m[mask])[0]
    visible=(framed[:,0]>=0)&(framed[:,0]<960)&(framed[:,1]>=0)&(framed[:,1]<540)
    return dict(plate_before_72=rms(early),plate_close=rms(near[PLATES>=0]),
                other_angles=rms(outside),extents=rms(frame[EXTENTS>=0]),
                by_frame=[rms(x[y>=0]) for x,y in zip(frame,EXTENTS,strict=True)],
                vertices_on_frame_72_8=int(visible.sum()))


def measure(row):
    late=np.array([r['pose'] for r in fit()['views']])
    new,gap=rebuild(row)
    old=observations(row,None,late)
    result=observations(row,new,late)
    require(old['extents']['rms']>28 and result['extents']['rms']<10
            and result['plate_close']['rms']<15 and not result['vertices_on_frame_72_8']
            and result['other_angles']['rms']>old['other_angles']['rms'],'projection control')
    return new,dict(prior=old,revised=result,gaps=gap)
