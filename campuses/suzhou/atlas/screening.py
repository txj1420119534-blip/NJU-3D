"""Collate the three independent visual checks on the N8 campus.

Requires the actual render directories and a browser run on the same HTML.
The preview can have a shorter movie than the completed distribution.
"""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from records import read,digest,require,ANGLES


def verify_file(path,sha):
    require(path.is_file() and digest(path)==sha,('different file',path.name))


def web(root):
    q=root/'qa'
    source=q/'final-browser.json'
    a=read(source)
    verify_file(root/'view3/Suzhou.html',a['sha256'])
    verify_file(root/'site/campus.json',a['scene'])
    verify_file(root/'site/mesh.bin',a['model'])
    for k,v in a['inputs'].items():
        verify_file(q/(k+'.json'),v)
    tests=a['tests']
    browsers={v['browser'] for v in tests.values()}
    require(len(tests)==46 and len(browsers)==1 and
            all(v['mode']=='loopback' for v in tests.values()),'incomplete browser tests')
    counts={k:len(v['screens']) for k,v in tests.items()}
    require(sum(counts.values())==a['captures'] and a['captures']>=317,'capture count')
    entries={}
    for k in ('entrance','entrance-touch'):
        v=tests[k]['entry']['stop']
        require(v['done'] and v['gl']==0 and abs(v['walk']-v['metres'])<1e-5,'entrance')
        entries[k]={j:v[j] for j in ('step','walk','key','title','done')}
    require(a['motion']['webgl']['changed']==0 and
            all(not v['changed'] for v in a['motion']['recall'].values()),'moving geometry')
    return dict(report=digest(source),browser=browsers.pop(),sha256=a['sha256'],bytes=a['bytes'],
                scene=a['scene'],model=a['model'],inputs=len(a['inputs']),screens=counts,
                captures=a['captures'],layout=a['layout_cases'],entry=entries,transfer=a['transfer'],
                labels=a['corrected_labels'],motion={k:a['motion'][k] for k in ('manual','webgl','recall')},
                menus={k:a['menus'][k] for k in ('visits','selections','tries','casts','max_adjust_m')})


def studio(folder):
    data=read(folder/'index.json')
    require(data['studio'] and len(data['items'])==76,'missing plates')
    count=0
    for key,part in data['items'].items():
        verify_file(folder/key/'plate.jpg',part['plate_sha256'])
        angles=part['views']
        require(set(angles)==(set(ANGLES) if key=='canteen_17' else set(list(ANGLES)[:6])),key)
        for name,v in angles.items():
            require(v['file']==name+'.jpg' and min(v['edge_px'])>0,'frame crop')
            verify_file(folder/key/v['file'],v['sha256'])
            count+=1
    return dict(index=digest(folder/'index.json'),width=data['width'],samples=data['spp'],
                boards=len(data['items']),views=count)


def pairs(root,w):
    after=root/'gallery'
    before=root/'revisit'
    day=read(after/'index.json')
    old=read(before/'index.json')
    verify_file(after/'index.json',old['gallery'])
    require(old['current']['scene']==day['scene']==w['scene'] and
            old['current']['mesh']==day['model']==w['model'],'wrong edition')
    frames={v['camera']:v for v in day['items']}
    require(len(frames)==len(day['items'])==75 and len(old['items'])==19,'missing views')
    for k,v in frames.items():
        verify_file(after/v['file'],v['sha256'])
        verify_file(after/v['thumb'],v['thumb_sha256'])
    records={}
    for k,v in old['items'].items():
        now=frames[k]
        raw=now['capture']
        require(v['after']==now['sha256'] and v['current_rgb24']==raw['rgb24_sha256']
                and v['pose']==now['pose'] and all(v[t]==raw[t] for t in ('width','height','samples')),
                ('mismatched frame',k))
        verify_file(before/v['file'],v['sha256'])
        row=v['change']
        require(row['pixels']==v['width']*v['height'] and row['over16']>0,'difference count')
        records[k]=dict(size=[v['width'],v['height']],spp=v['samples'],
                        near=v['earlier']['close'],changed=row['over16'],mean=row['mean_abs'])
    return dict(day=old['gallery'],day_count=len(frames),index=digest(before/'index.json'),
                previous=old['previous']['mesh'],threshold=old['threshold'],pairs=records)


def book(folder,reader,compare,w,day):
    page=digest(folder/'index.html')
    r,p=read(reader/'proof.json'),read(compare/'proof.json')
    for proof in (r,p):
        require(proof['sha256']==page and proof['ok'] and proof['browser']==w['browser']
                and all(not proof[k] for k in ('outside','missing','errors')),'page test')
    require(p['mode']=='delivery' and [v['touch'] for v in p['cases']]==[False,True],'pair cases')
    for row in r['sizes']:
        require(not row['cut'] and row['w']<=row['width']+1,'layout')
    controls=[]
    for case in p['cases']:
        require(set(case['views'])==set(day['pairs']) and abs(case['drag']-18)<=1,'comparison navigation')
        for box in case['layouts']:
            require(not box['off'] and not box['clipped'] and box['overflow']<=1,'viewer layout')
        x=case['pixels']
        require(x['wrong']==0 and min(x['left'],x['right'])>0,'split pixels')
        controls.append(dict(touch=case['touch'],visits=len(case['views']),pairs=len(set(case['views'])),
                             drag=case['drag'],dimensions=[[b['width'],b['height']] for b in case['layouts']],
                             pixels=x))
    return dict(sha256=page,mode=r['mode'],chapter_count=r['movie']['chapters'],
                reader=digest(reader/'proof.json'),compare=digest(compare/'proof.json'),
                screens=len(r['screens']),layout=len(r['sizes']),profile=r['profileChecks'],
                comparison=controls)


def compose(a):
    w=web(a.root)
    pair=pairs(a.root,w)
    return dict(viewer=w,studio=studio(a.root/'plates'),daylight=pair,
                atlas=book(a.book,a.reader,a.compare,w,pair))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('root','book','reader','compare','out'):
        p.add_argument(k,type=Path)
    args=p.parse_args()
    result=compose(args)
    with args.out.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=1,allow_nan=False)
        stream.write('\n')
    print(result['studio'],result['atlas']['mode'],len(result['daylight']['pairs']),digest(args.out))
