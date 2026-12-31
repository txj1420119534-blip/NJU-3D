"""Read actual SJ01 vertices, placements and camera gates back from disk.

Pixel coordinates are in the per-camera gate, not a rescaled contact print.
A18 is a collection of 1-D measurements. Flight rows are 2-D corners. A
withheld coordinate is a check on a fit to the same view. It does not give
an independent station, date or measurement of absolute length.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble import digest,index
from fit import (A18,TRAIN,PIER,DEPTH,station,edge,fit_colonnade,
                 fit_water,flight,project)
from blades import CAMERAS,DOCS,marks,solve
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from check import apply,tri
from geometry import read_model,AXIS,wing,rotate
from visibility import hits
import bundle
from portal import REF,READINGS,KEYS


def rms(errors):
    return round(float(np.sqrt(np.mean(np.square(errors)))),4) if len(errors) else None


def view(meta,key):
    c=meta['cameras'][key]
    gates=meta['meta']['photo_gates']
    w,h=(gates[key] if key in gates else
         next(REF[k][:2] for k in REF if KEYS[k]==key))
    x,y,z=c['eye']
    v=np.subtract(c['target'],c['eye'])
    az=np.arctan2(v[1],v[0])-AXIS
    el=np.arctan2(v[2],np.linalg.norm(v[:2]))
    ox,oy=c['offset']
    if c['ortho']:
        raise ValueError('unexpected projection')
    heading=np.degrees(az)%360
    if abs(heading-360)<1.e-8:heading=0.
    return np.array([*rotate(x,y,-AXIS),z,heading,np.degrees(el),
                     c['lens']*w/36,(.5+ox)*w,h/2+oy*w,c.get('roll',0.)])


class Measurements:
    def __init__(self,model):
        self.meta,self.read=read_model(model)
        self.parts=index(self.meta)

    @lru_cache(maxsize=32)
    def cloud(self,key):
        m=self.parts[key]
        v,f,ma,t=self.read(m)
        if len(t)>32:raise ValueError(key)
        a=np.vstack([apply(v.astype(float),pose) for pose in t])
        c,s=np.cos(AXIS),np.sin(AXIS)
        a[:,:2]=a[:,:2]@np.array([[c,-s],[s,c]])
        return cKDTree(a),len(v)

    def centreline(self,label,centre):
        """F44 uses axes of the front faces. F78 has a centre mark at
        either end of the last Wenzheng pier. Use symmetric endpoints of
        real edges rather than picking one of several equally near corners.
        """
        x,y,z=centre
        if label.startswith('pier.'):
            part='east_arcade'
            a,b=[(x,y+k*DEPTH,-.011) for k in (-1,1)]
        elif label in ('wz','wzf','foot_east') and y>109.6:
            part='wenzheng'
            a,b=[(x+k*.2935,y+k*.69,9.519 if z>9. else -.061) for k in (-1,1)]
        else:return None
        tree,n=self.cloud(part)
        dist,ids=tree.query([a,b])
        if dist.max()>.056 or ids[0]//n!=ids[1]//n:
            raise ValueError((part,label,dist))
        v=tree.data[ids].mean(axis=0)
        return part,ids.tolist(),v

    def rows(self,key,expected,samples):
        c=view(self.meta,key)
        if np.max(abs(c-expected))>1.e-5:
            raise ValueError((key,c,expected))
        rows=[]
        for label,options,centre,uv,indices,fit in samples:
            pair=self.centreline(label,centre) if key.startswith('Approach') else None
            if pair is None:
                dist,part,idx=min((float(d),p,int(i)) for p in options.split()
                                  for d,i in [self.cloud(p)[0].query(centre)])
                tree,n=self.cloud(part)
                v=tree.data[idx]
            else:
                part,indices3,v=pair
                idx=indices3[0]
                _,n=self.cloud(part)
                dist=float(np.linalg.norm(v-centre))
            if key.startswith('Approach') and dist>.26:
                raise ValueError(('out of range',key,label,part,dist))
            pixel=project(c[:8],[v],roll=c[8])[0]
            ids=list(indices)
            delta=pixel[ids]-uv
            rows.append(dict(label=label,source=part,instance=idx//n,vertex=idx%n,
                distance_to_hint_m=round(dist,5),local_m=v.round(5).tolist(),
                observed_px=list(uv),components=ids,pixel=pixel.round(3).tolist(),
                residual=delta.round(4).tolist(),error_px=round(float(np.linalg.norm(delta)),5),
                fitted=bool(fit)))
            if pair is not None:
                rows[-1]['midpoint_vertices']=[i%n for i in indices3]
        pts=[[*wing(x,y),z] for x,y,z in (r['local_m'] for r in rows)]
        eye=self.meta['cameras'][key]['eye']
        for r,k in zip(rows,hits(self.meta,self.read,eye,pts,pad=.09),strict=True):
            r['sight']=k
        def stats(group):
            return dict(n=len(group),rms_px=rms([r['error_px'] for r in group]),
                        max_px=max([r['error_px'] for r in group],default=None))
        withheld=[r for r in rows if not r['fitted']]
        visible=[r for r in withheld if not r['sight']['blocked']]
        gate=(self.meta['meta']['photo_gates'].get(key) or
              list(next(REF[k][:2] for k in REF if KEYS[k]==key)))
        report=dict(gate=gate,
                    dimension=len(rows[0]['components']),all=stats(rows),
                    fitted=stats([r for r in rows if r['fitted']]),
                    withheld=stats(withheld),visible_withheld=stats(visible),
                    blocked=sum(r['sight']['blocked'] for r in rows))
        print(key,report['all'],report['withheld'],report['blocked'],flush=True)
        return dict(summary=report,rows=rows)


def colonnade(c):
    for j,y in enumerate(station(c)):
        for i,(label,sign,z,axis) in enumerate([
            ('left',-1,c[9],0),('crown',-1,c[9],1),('foot',-1,-.01,1),
            ('right',1,c[9],0),('band',-1,c[10],1)]):
            if not np.isfinite(A18[j,i]):continue
            parts='east_arcade porch_tiles'
            hint=(PIER+sign*c[13],y-DEPTH,z)
            yield f'{label}.{j}',parts,hint,[A18[j,i]],(axis,),TRAIN[j,i]


def blade_rows(c,d,doc):
    for label,v,uv,_,k in marks(c,doc,d):
        parts='east_arcade'
        if label.startswith(('cap','west','foot')):
            parts+=' '+['return_one','return_two','return_three'][int(label[-1])]
        elif label in ('rear','base'):parts+=' return_three'
        elif label.startswith(('pier','leg')):parts+=' porch_tiles'
        yield label,parts,v,uv,(0,1),k


def north_rows(samples,shape):
    for label,v,uv,_,k in samples:
        if label.startswith('pleat'):parts='tianshu_pleats'
        elif label in ('lawn','pool'):parts='east_forecourt'
        elif label in ('elbow','foot_east','soffit_east'):parts='wenzheng wenzheng_tiles'
        else:parts='east_arcade porch_tiles'
        yield label,parts,shape.fit(label,v,79.2),uv,(0,1),k


def approach_rows(samples,shape,t):
    for label,v,uv,_,fit in samples:
        if label.startswith(('fold','pleat','crest','lower_fold')):
            parts='tianshu_pleats'
        elif t=='A17':
            parts='gate_garden'
        elif label.startswith(('lawn','land','water','pool','bank','west','east')):
            parts='east_forecourt'
        elif label.startswith(('lipCorner','lipE','corner','elbow','foot_east','soffit_east','wz')):
            parts='wenzheng wenzheng_tiles'
        else:
            parts='east_arcade porch_tiles'
        if t not in ('A17',):v=shape.fit(label,v,t)
        yield label,parts,v,uv,(0,1),fit if t==78.6 else True


def fixed_gate(check,g,ref):
    """Re-evaluate both legacy cameras with re-identified outermost tips.
    The old A17 camera is kept alongside the new pose, even if it fits worse.
    G14 is an input to the solver. Neither test is independent of calibration.
    """
    w,h,cx,cy,f,x,z,side=REF[ref]
    cam=np.array([x,57.,z,180. if side>0 else 0.,0.,f,cx,cy,0.])
    samples=[]
    for label,points,mesh,_,(a,b,t) in READINGS[ref]:
        if label in ('crest','lower_fold'):
            a=g.east if side>0 else g.west
            b=g.pitch*13.5
            t=g.crest if label=='crest' else g.sill
        for j,k in enumerate((-1,1)):
            samples.append((label+str(j),mesh,(a,57.+k*side*b,t),
                            points[2*j:2*j+2],(0,1),True))
    return check.rows(KEYS[ref],cam,samples)


def verify(model):
    check=Measurements(model)
    info=json.loads((model/'splice.json').read_text())
    if (digest(model/'mesh.bin')!=info['mesh'] or digest(model/'campus.json')!=info['catalogue']
            or check.meta['summary']!=info['summary']):
        raise ValueError('different installed model')
    # Geometric checks also include thin triangles at the mitred returns.
    surfaces={}
    for key in list(info['changed'])+list(info['added']):
        v,f,ma,t=check.read(check.parts[key])
        pts=v[tri(f)].astype(float)
        areas=.5*np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)
        if not np.isfinite(areas).all() or areas.min()<=1.e-9:raise ValueError(key)
        surfaces[key]=dict(triangles=len(areas),min_triangle_mm2=round(areas.min()*1.e6,5))
    c=fit_colonnade()
    poses,d=solve(c)
    params=check.meta['meta']['porch']
    if not np.allclose(d,params['blade_m'],atol=1e-6):raise ValueError('blade stations')
    delta=edge(c)-A18
    fit0=dict(train=int(TRAIN.sum()),train_px=rms(delta[TRAIN]),
              withheld=int(np.isfinite(delta[~TRAIN]).sum()),
              withheld_px=rms(delta[~TRAIN&np.isfinite(delta)]))
    report={'EastA18':check.rows('EastA18',c[:9],colonnade(c))}
    for key,p,doc in zip(CAMERAS,poses,DOCS,strict=True):
        report[key]=check.rows(key,p,blade_rows(c,d,doc))
    water=fit_water()
    p,marks79=flight('F79',c,water)
    g=bundle.ORIGINAL
    if 'screen_m' in params:
        g,poses,sets=bundle.bundle(c,water)
        if g.summary().keys()!=params['screen_m'].keys() or not all(
            abs(x-params['screen_m'][k])<1e-5 for k,x in g.summary().items()):
            raise ValueError('recheck folding')
        for name,pose,rows,t in zip(bundle.NAMES,poses,sets,(*bundle.FRAMES,'A17'),strict=True):
            report[name]=check.rows(name,pose,approach_rows(rows,g,t))
    report['NorthF79']=check.rows('NorthF79',p,north_rows(marks79,g))
    if 'screen_m' in params:
        report['NorthF79']['summary']['used_by_joint_solve']=True
        for ref in REF:
            report[KEYS[ref]]=fixed_gate(check,g,ref)
    # Use the actual horizontal water surface, then reflect the topmost
    # folded glass, separately from the fitted direct image of the crown.
    v,f,m,t=check.read(check.parts['east_forecourt'])
    pid=[k[0] for k in check.meta['materials']].index('pond')
    sheet=v[f[m==pid]].reshape(-1,3)
    bounds=np.r_[sheet.min(0)[:2],sheet.max(0)[:2]]
    z=float(sheet[:,2].max())
    if not np.allclose(bounds,params['pool'],rtol=0.,atol=1e-5) or abs(z-.108)>1.e-5:
        raise ValueError('pool changes')
    camera=view(check.meta,'PondG14')
    trees=check.cloud('tianshu_pleats')[0]
    P=trees.data[trees.query((g.east,57+g.pitch*13.5,g.crest))[1]].copy()
    P[2]=2*z-P[2]
    t=(z-camera[2])/(P[2]-camera[2])
    hit=camera[:3]+(P-camera[:3])*t
    if not (0<t<1 and np.all((hit[:2]>bounds[:2])&(hit[:2]<bounds[2:]))):
        raise ValueError('reflection ends outside the pond')
    mark=float(project(camera[:8],[P],roll=camera[8])[0,1])
    refl=dict(z_m=round(z,4),hit_m=hit.round(3).tolist(),observed_y_px=615.,
              reflection_y_px=round(mark,3),difference_px=round(mark-615.,3))
    print('A18 ideal',fit0,'G14',refl,flush=True)
    return dict(install=info,surfaces=surfaces,params=params,ideal=fit0,
                reflection=refl,views=report)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    result=verify(args.model)
    with args.out.open('x') as dst:
        json.dump(result,dst,ensure_ascii=False,indent=1,allow_nan=False)
        dst.write('\n')
