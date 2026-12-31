"""Trace sightlines to the actual recessed emitters, measured along F."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import finite
import garden_site as beds
import tread_survey as t
import stair_measure as early
from garden_review import REVISED
from stair_replay import write,digest,require
from check import apply


def assembly(site,source,work):
    manifest,data=beds.stream(site,source,work)
    require(manifest['mesh']==REVISED and
            manifest==json.loads((work/'assembly.json').read_bytes()),'garden digest')
    _,_,first=beds.base(site,source)
    delta,second=beds.read_model(work)
    parts={p['key']:p for p in delta['parts']}
    return data,lambda k:second(parts[k]) if k in parts else first(k)


def lights(row):
    v,f,m,poses=row
    pose,=poses
    ids=np.flatnonzero(m==beds.solids.geom.COLOR['light']).reshape(62,6)
    index={}
    for seq in ids:
        xyz=v[f[seq]].astype(float)
        lo=xyz.min(axis=(0,1))
        hi=xyz.max(axis=(0,1))
        centre=(lo+hi)/2
        j=int(round((centre[2]+.073)/early.RISE))-1
        side=0 if abs(centre[0])<1 else int(np.sign(centre[0]))
        require((j,side) not in index and 0<=j<36 and
                np.max(abs(hi-lo-[.073,.012,.031]))<.00002,'emitter')
        outer=v[f[seq[0]-24:seq[0]]].astype(float).reshape(-1,3)
        a,b=outer.min(0),outer.max(0)
        require(np.max(abs((b-a)-[.100,.020,.058]))<.00002 and
                np.max(abs((a+b)[[0,2]]/2-centre[[0,2]]))<.00001 and
                abs(a[1]+early.NOSES[j]+.030)<.00002,'lip')
        centre[1]=lo[1]
        require(abs(centre[1]+early.NOSES[j]+.023)<.00002,'recess')
        if j>=24:
            require(side==0 and abs(centre[0]-(.16 if j%2 else -.16))<.00001,'upper centre')
        index[j,side]=(centre,set(map(int,seq)))
    return pose,index


def samples():
    groups=[]
    for i,v in enumerate(early.CAMERAS):
        ids=np.flatnonzero(early.I==i)
        groups.append((v,[(int(early.J[k]),int(early.S[k]),[early.LU[k],early.LV[k]]) for k in ids],
                       early.TIMES[i],'early'))
    for i,row in enumerate(t.fit()['views'],1):
        js,obs,_=t.rays(i)
        group='held' if row['held'] else 'fit'
        groups.append((np.array(row['pose']),[(int(j),0,list(uv)) for j,uv in zip(js,obs,strict=True)],
                       row['seconds'],group))
    return groups


def stats(rows):
    result={}
    for label in ('early','fit','held','lower'):
        block=[r for r in rows if r['group']==label]
        d=np.asarray([r['residual'] for r in block])
        result[label]=dict(centres=len(block),visible=sum(r['visible'] for r in block),
                           rms_px=np.mean(d*d,axis=0)**.5 if len(d) else None,
                           peak_px=abs(d).max(0).tolist() if len(d) else None)
        if len(d):result[label]['rms_px']=result[label]['rms_px'].tolist()
    return result


def check(site,source,work,out):
    data,get=assembly(site,source,work)
    pose,index=lights(get('stand_tiles'))
    def world(p):
        return apply(np.atleast_2d(p),pose)[0]
    tasks=[]
    for (j,side),(p,ids) in index.items():
        for u,v in ((0.,0.),(-.03,-.011),(.03,-.011),(.03,.011),(-.03,.011)):
            q=p+[u,0.,v]
            tasks.append((q-[0,.096,0],q,ids,dict(step=j,side=side,group='probe')))
    for camera,obs,time,group in samples():
        for j,side,uv in obs:
            p,ids=index[j,side]
            pixel=t.proj(camera[None],p[None])[0,0]
            block=group if j>=24 or group=='early' else 'lower'
            record=dict(step=j,side=side,group=block,time=float(time),uv=list(map(float,uv)),
                        residual=(pixel-uv).tolist())
            tasks.append((camera[:3],p,ids,record))
    endpoints=np.array([world(p) for a,b,_,_ in tasks for p in (a,b)])
    tree=finite.SegmentTree(data,get,endpoints)
    print('clipped triangles',len(tree.labels),'rays',len(tasks),flush=True)
    probes=[]
    observations=[]
    for a,b,ids,row in tasks:
        hit=tree.cast(world(a),world(b))
        require(hit is not None,'missing target')
        ok=hit['key']=='stand_tiles' and hit['face'] in ids and abs(hit['ahead_m'])<.0001
        row.update(visible=ok,hit=hit)
        (probes if row['group']=='probe' else observations).append(row)
    summary=stats(observations)
    foreground=Counter(r['hit']['key'] for r in observations if not r['visible'])
    cleared=sum(r['visible'] for r in probes)
    print('probes',cleared,len(probes),'blocked',foreground,'stats',summary,flush=True)
    for row in observations:
        if not row['visible']:print('hidden',row['time'],row['step'],row['side'],row['hit'],flush=True)
    require(len(index)==62 and len(probes)==cleared==310,'frame blocks lamp')
    require(summary['fit']['centres']==80 and summary['held']['centres']==47 and
            summary['held']['rms_px'][0]<1.3 and summary['held']['rms_px'][1]<1,'projection')
    report=dict(model=REVISED,normal=cleared,range_m=.096,summary=summary,foreground=dict(foreground),
                searched=len(tree.labels),observations=observations,code={k.name:digest(k)
                for k in map(Path,[__file__,finite.__file__,t.__file__,early.__file__])})
    write(out,report)
    require(json.loads(out.read_bytes())==report,'round trip')
    print('checked',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','source','work','out'):cli.add_argument(k,type=Path)
    check(**vars(cli.parse_args()))
