"""Independently reconstruct each menu and cast into the complete film mesh.

Validate both mobility profiles and both viewports. A displaced estimate
from a photographic camera is permitted, but the eye in walk mode must stand
on an actual surface. No source positions are corrected in this audit.
"""
import argparse
from collections import Counter
import csv
import inspect
import json
import math
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
sys.path.append(str(HERE.parent/'film'))
from ambientcheck import digest,require,result
from frame import prepare
from study_data import stops

SHAPES=dict(nanyong=(33,9),tianshu=(7,3),wenzheng=(3,2),library=(20,8),canteen_17=(5,2))
SUITES=('landings','landings-touch')
EYE=1.63
PI=math.pi
ANGLES=[(math.cos(k*PI/4),math.sin(k*PI/4)) for k in range(8)]
OFFSETS=[(0.,0.),(-.285,0.),(.285,0.),(0.,-.285),(0.,.285)]


def name(p):
    return p.get('ref') or (p['lift']+'/'+str(p['storey']) if 'lift' in p else p['title'])


def floors(scene,key):
    # Plane presets are compared in campus Z, independent of the asset origin.
    row=dict(key=key,anchor=[0.,0.,0.,0.])
    stops(scene,row)
    levels={**dict(row.get('below',[])),**{f'{i} 层':z for i,z in enumerate(row['levels'],1)}}
    rows={}
    for p in row['landings']:
        choices=[n for n,z in levels.items() if abs(z-p['xyz'][2])<.23]
        k=name(p)
        require(len(choices)==1 and k not in rows,(k,choices))
        label=p['title']+(' · '+str(p['storey'])+' 层电梯厅' if 'lift' in p else '')
        rows[k]=dict(p=p,floor=choices[0],label=label)
    require((len(rows),len(levels))==SHAPES[key],key)
    return rows,levels


def near(p,q):
    return len(p)==len(q) and math.dist(p,q)<.0001


def probe(row,ref):
    k=row['id']
    p=ref['p']
    eye=row['eye']
    x,y,z=eye
    require(near(row['xyz'],p['xyz']) and near(eye[:2],p['xyz'][:2]) and
            near(row['target'],p['target']) and row['floor']==ref['floor'] and
            row['label']==ref['label'] and p['title'] in row['title'] and row['seat'],k)
    require(abs(z-row['height']-EYE)<.00001 and
            abs(row['adjust']-row['height']+p['xyz'][2])<.00001 and
            -.22<=row['adjust']<=.18,k)
    passed=[]
    for j,(q,(dx,dy)) in enumerate(zip(row['choices'],ANGLES,strict=True)):
        a,b=q['step'],q['back']
        require(len(a)==len(b)==3 and all(map(math.isfinite,a+b)),k)
        require(math.dist(a[:2],eye[:2])<=.24001 and math.dist(a[:2],b[:2])<=.24001,k)
        ok=near(a[:2],[x+.24*dx,y+.24*dy]) and near(b,eye)
        require(q['pass'] is ok,(k,j,'out and back'))
        if ok:passed.append((j,a))
    require(len(passed)==row['exits']>0,(k,'no return'))
    return passed


def audit(scene,proof):
    pictures={s['name']:s for s in proof['screens']}
    groups=proof['landings']
    require(len(pictures)==len(proof['screens'])==len(groups)==10,'screens')
    require([(g['free'],g['key'])for g in groups]==[(f,k)for f in (False,True) for k in SHAPES],
            'menus')
    stations=[]
    inputs=[]
    for g in groups:
        key=g['key']
        free=g['free']
        matches,levels=floors(scene,key)
        seq=g['rows']
        require([a['floor'] for a in g['available']]==list(levels),key)
        require(len(matches)==len(seq) and set(matches)=={p['id']for p in seq},key)
        for a in g['available']:
            floor=a['floor']
            ordered=[p for p in seq if p['floor']==floor]
            require(abs(a['z']-levels[floor]-1.43)<.00001 and
                    a['seen']==[p['label']for p in ordered] and
                    [p['option']for p in ordered]==[str(i)for i in range(len(ordered))],floor)
        require(g['capture']==key+('_wide' if free else '_default'),key)
        shot=pictures[g['capture']]
        focus=next(p for p in seq if p['id']==g['focus'])
        require(shot['mode']=='walk' and shot['eye']==focus['eye'] and
                shot['title']==focus['title'],g['capture'])
        for row in seq:
            passed=probe(row,matches[row['id']])
            eye=row['eye']
            idx=len(stations)
            if free:
                normal=stations[idx-68]
                require(normal['asset']==key and normal['id']==row['id'] and
                        normal['eye']==eye and normal['seat']==row['seat'],row['id'])
            stations.append(dict(asset=key,free=free,**{k:row[k]for k in
                ('id','floor','label','eye','seat','adjust','exits')}))
            if not free:
                for j,(dx,dy) in enumerate(OFFSETS):
                    inputs.append((idx,0,j,eye[0]+dx,eye[1]+dy,eye[2]))
            for j,pos in passed:
                inputs.append((idx,1,j,*pos))
    require(len(stations)==136 and len({tuple(p['eye'])for p in stations})==68,'stations')
    return stations,inputs

def check_rays(stations,inputs,raw):
    values={}
    with raw.open() as stream:
        for key,r in zip(inputs,csv.DictReader(stream),strict=True):
            i,typ,j,*xyz=key
            who=stations[i]
            where=(i,typ,j,who['id'])
            require((i,typ,j)==tuple(int(r[k])for k in ('a','b','step')) and
                    near([float(r[k])for k in ('x','y','z')],xyz),where)
            cat='stride' if typ else 'edge' if j else 'origin'
            side,above,floor=[float(r[k])for k in ('clearance','above','floor')]
            require(min(side,above,floor)>0 and side<=.40001 and above<=.50001 and
                    abs(floor-EYE)<(.0471 if cat=='edge' else .003) and int(r['under'])>=0,
                    (where,side,above,floor))
            if cat!='edge':
                radius=.385 if who['free'] else .18
                require(side>=radius-.0001 and above>=.084,(where,side,above))
            v=values.setdefault(cat,dict(samples=0,side_m=.4,above_m=.5,level_error_m=0.))
            v['samples']+=1
            v['side_m']=min(v['side_m'],side)
            v['above_m']=min(v['above_m'],above)
            v['level_error_m']=max(v['level_error_m'],abs(floor-EYE))
    require(values['origin']['samples']==68 and values['edge']['samples']==272 and
            values['stride']['samples']==len(inputs)-340,'ray count')
    return values


def replay(model,desktop,contacts):
    code='\n'.join((HERE/(k+'.js')).read_text() for k in
                   ('reflection','draw','walk','path','test_stream','landing_limit'))
    with contacts.open('rb') as stream:
        run=subprocess.run(['node','-e',code,desktop/'proof.json'],stdin=stream,
                           stdout=subprocess.PIPE,check=True)
    report=json.loads(run.stdout)
    exceptions=report['rejects']
    require(report['mesh']==digest(model/'mesh.bin') and report['attempts']==1088 and
            len(exceptions)==2 and [r['direction'] for r in exceptions]==[4,5],'walk outcomes')
    for i,r in enumerate(exceptions):
        require(r['key']=='nanyong' and r['id']=='LabBoard' and r['free']
                and r['floor']=='lab_wall' and .15<=r['forward']<.24 and
                {k for k,d in r['faces']}==({'lab_display'} if i else {'lab_display','lab_plot'})
                and all(.18<d<.385 for k,d in r['faces']),r)
    return dict(**report,contacts=digest(contacts))


def run(model,html,desktop,touch,height,out,contacts=None):
    folders=desktop,touch
    require(tuple(q.name for q in folders)==SUITES,'use both profiles')
    scene=json.loads((model/'campus.json').read_text())
    sha=digest(html)
    proofs=[result(q,sha) for q in folders]
    for d,size in zip(proofs,[(1152,720),(390,813)],strict=True):
        require(all((s['width'],s['height'])==size for s in d['screens']),size)
    desk,cell=[audit(scene,d)for d in proofs]
    require(desk==cell and proofs[0]['browser']==proofs[1]['browser'],'different visits')
    stations,inputs=desk
    rest=replay(model,desktop,contacts or height.parent/'contacts.bin')
    out.mkdir(parents=True)
    job=out/'layout.txt'
    prepare(model,job,scene)
    with (out/'eyes.txt').open('x')as f:
        for p in inputs:print(*p,file=f)
    raw=out/'surfaces.csv'
    with (out/'eyes.txt').open('rb') as src,raw.open('xb') as dst:
        subprocess.run([height,model/'mesh.bin',job],stdin=src,stdout=dst,check=True)
    rays=check_rays(stations,inputs,raw)
    hist=Counter(v['exits']for v in stations)
    placements=sorted(stations[:68],key=lambda v:abs(v['adjust']),reverse=True)
    data=dict(model=digest(model/'mesh.bin'),scene=digest(model/'campus.json'),
              html=sha,browser=proofs[0]['browser'],
              reports={q.name:digest(q/'proof.json')for q in folders},
              visits=2*len(stations),selections=20,tries=2*len(stations)*8,
              exits=sorted(hist.items()),max_adjust_m=abs(placements[0]['adjust']),
              floor_probes=rays,casts=len(inputs)*62,stations=stations,travel=rest,
              inputs={path.name:digest(path)for path in (job,out/'eyes.txt',raw)})
    with (out/'report.json').open('x') as f:json.dump(data,f,indent=1,ensure_ascii=False,allow_nan=False)
    print(rays,hist,data['casts'],digest(out/'report.json'))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('model','html','desktop','touch','height','out'):
        ap.add_argument(k,type=Path)
    ap.add_argument('--contacts',type=Path,help='matching stream, defaults to contacts.bin by height')
    run(**vars(ap.parse_args()))
