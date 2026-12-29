"""Check all camera centres against the evaluated triangle and material IDs.
Thresholds describe these selected dollies, not public access or survey error.
"""
from pathlib import Path
import numpy as np
import json,csv,sys,hashlib


def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def analyse(scene,cut,raw,out):
    meta=json.loads((cut/'edit.json').read_text())
    if meta['hash']!=digest(cut/'camera.txt') or meta['rig']!=digest(scene/'rig.json'):
        raise ValueError('Stale shot file')
    camera=np.loadtxt(cut/'camera.txt')
    if camera.shape!=(meta['frames'],16):raise ValueError('Shape')
    library=json.loads((scene/'survey.parts.json').read_text())
    def obj(i):return library['instances'][int(i)][1] if i>=0 else None
    def desc(i):return library['materials'][int(i)]['label'] if i>=0 else None
    data=np.genfromtxt(raw,names=True,delimiter=',',ndmin=1)
    if not len(data)==meta['frames'] or not np.array_equal(data['frame'],np.arange(len(data))) or (
        not np.array_equal(camera[:,15],data['cut'])):
        raise ValueError(('Frame correspondence',len(data)))
    result=[]
    for idx,t in enumerate(meta['shots']):
        p=t['first'];stop=t['stop'];q=data[p:stop]
        if (q['cut']!=idx).any():raise ValueError('Cut correspondence')
        def rnd(v):return round(float(v),4)
        def rng(k):return [rnd(np.min(q[k])),rnd(np.max(q[k]))]
        def count(k):return int(np.sum(q[k]>=0))
        def peak(k):return int(np.max(q[k]))
        def where(key,mask):
            return [int(i+p) for i in np.flatnonzero(mask)[:5]]
        f=q['clear'].argmin()
        first=q['front'].argmin()
        hits=q['path_id']>=0
        bodies=q['body_id']>=0
        floors=q['floor']
        centre=q['centre_id'].astype(int)
        issues=[]
        if hits.any():issues.append('segment')
        if peak('near_pixels')>0:issues.append('near plane')
        if q['clear'].min()<t['radius']:issues.append('lens')
        if t['floor']:
            if bodies.any():issues.append('shoulder')
            if floors.min()<1.15 or floors.max()>1.926:issues.append('eye')
            if np.abs(np.diff(floors)).max()>.262:issues.append('riser')
        result.append(dict(name=t['name'],first=p,frames=len(q),
            clear=rnd(q['clear'][f]),at=int(f+p),closest=obj(q['clear_id'][f]),
            min_front=rnd(q['front'][first]),front_at=int(first+p),front=obj(q['front_id'][first]),
            nearest_foliage_fraction=rnd(peak('mask_pixels')/495.),
            max_near_pixels=peak('near_pixels'),height=rng('floor'),
            floor_materials=sorted({desc(k) for k in q['floor_material'] if k>=0}),
            floor_jump=rnd(np.abs(np.diff(floors)).max()),
            height_limited=t['floor'],focus=rng('centre'),
            centre_probes=[obj(i) for i in centre[[0,len(centre)//2,-1]]],
            crossing=count('path_id'),first_crossing=where('path',hits),
            obstacles=sorted({obj(i) for i in q[hits]['path_id']}),
            shoulder=count('body_id'),first_shoulder=where('body',bodies),
            seen_at_shoulder=sorted({obj(i) for i in q[bodies]['body_id']}),
            issues=issues))
        print(t['name'],'clear',rng('clear')[0],'frame',p+f,'front',rng('front')[0],
              'eye',rng('floor'),'lens',rng('centre'),'issues',','.join(issues) or '-')
    failures=[t['name'] for t in result if t['issues']]
    report=dict(frames=meta['frames'],cuts=len(result),poses_sha256=meta['hash'],
                geometry_sha256=digest(scene/'survey.geo'),measurements_sha256=digest(raw),
                gate_samples=len(data)*495,clearance_samples=len(data)*70,failures=failures,shots=result)
    with out.open('x') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    if failures:raise SystemExit('Review shots '+','.join(failures))


if __name__=='__main__':analyse(*map(Path,sys.argv[1:]))
