"""Conform whole 24 fps camera rolls, including optional native retakes.

Usage: conform6.py take output first master last --choose rabe court
       --choose bottle windows --choose office windows

Writes a new directory of relative links for a local edit plus a portable
record of selected negatives. A second exposure cannot change poses, scale,
world geometry or frame count. Original rolls are always read-only here.
"""
from pathlib import Path
import os,sys,json,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import gather,rd,FPS,SIZE
from travelling6 import digest


def retake(meta,previous,cut,p):
    s=meta['source']
    a=previous['source']
    i=s['inputs']
    shot=s['shot']
    if (a['poses']!=s['poses'] or a['shot']!=shot or s['clip']!=a['clip'] or
            s['settings']['size']!=a['settings']['size'] or i['geometry']!=a['inputs']['geometry']
            or i['rig']!=a['inputs']['rig'] or meta['media']['sha256']==previous['media']['sha256']):
        raise ValueError(('Invalid retake',p))
    if s.get('engine')=='Cycles CPU':
        r=s['exposure']
        log=p.parent/meta['log']
        if (r['track']!=cut['hash'] or r['shot']!=shot['name'] or r['geometry']!=i['geometry']
                or r['size']!=SIZE or r['samples']<6 or r['still'] or r['shutter']<=0
                or r['sha256']!=i['camera'] or digest(log)!=meta['log_sha256']):
            raise ValueError(('Changed Cycles input',p))
        frames=rd(log)['frames']
        expected=range(shot['first'],shot['stop'])
        if ([row['frame'] for row in frames]!=list(expected)
            or len(set(k['sha256'] for k in frames))!=shot['frames']
            or any(k['exposure']!=i['cycles'] for k in frames)):
            raise ValueError(('Incomplete Cycles log',p))
    else:
        if any(i[k]!=a['inputs'][k] for k in ('field','maps','lighting','emulsion')):
            raise ValueError(('Mismatched outdoor shot',p))
        if shot['name']=='rabe' and not i.get('courtyard'):
            raise ValueError('Missing courtyard layer')
        if shot['name'] in ('lion','lintel') and not i.get('brass'):
            raise ValueError('Missing museum insert')
        if shot['name'] in ('east','inscription') and not i.get('arts'):
            raise ValueError('Missing arts insert')


def portable_record(n,meta,old):
    s=meta['source']
    shot=s['shot']
    record=dict(ordinal=n,name=shot['name'],title=shot['title'],first=shot['first'],
        stop=shot['stop'],frames=shot['frames'],metres=shot['distance_m'],
        engine=s.get('engine','Embree'),settings=s['settings'],seconds=meta['seconds_spent'],
        camera_rows=s['poses'],sha256=meta['media']['sha256'],inputs=s['inputs'],
        exposure=s.get('exposure'),replaces=old)
    return record


def select(o):
    base,cut,total=gather(o.originals,o.take,o.count)
    scene=rd(o.take/'sweep.json')
    if scene['poses_sha256']!=cut['hash'] or scene['failures']:raise ValueError('Uncleared route')
    opening=scene
    if o.opening:
        # The ivy and star close-ups were filmed on assembly F. Validate
        # its own clearance and compare every row against the new cut.
        opening=rd(o.opening/'sweep.json')
        start=(o.opening/'camera.txt').read_bytes().splitlines()
        end=(o.take/'camera.txt').read_bytes().splitlines()
        limit=cut['shots'][1]['stop']
        if (opening['poses_sha256']!=digest(o.opening/'camera.txt') or opening['failures']
                or start[:limit]!=end[:limit] or opening['frames']<limit):
            raise ValueError('Unverified opening')
    picked={k:Path(v) for k,v in o.choose}
    if len(picked)!=len(o.choose):raise ValueError('Duplicate retake')
    if not set(picked)<={m['source']['shot']['name'] for _,m in base}:
        raise ValueError('Unknown shot or outside selected range')
    if o.out.exists():raise FileExistsError(o.out)
    sources=[]
    book=[]
    for n,(clip,meta) in enumerate(base,1):
        key=meta['source']['shot']['name']
        old=None
        if key in picked:
            old=meta['media']['sha256']
            clip=picked[key]/clip.name
            fresh=rd(clip.with_suffix('.json'))
            retake(fresh,meta,cut,clip)
            meta=fresh
        inputs=meta['source']['inputs']
        world=opening if n<=2 else scene
        if (inputs['geometry']!=world['geometry_sha256'] or inputs['rig']!=cut['rig']
             or digest(clip)!=meta['media']['sha256']):
            raise ValueError(('Scene or film changed',key))
        sources.extend([clip,clip.with_suffix('.json')])
        book.append(portable_record(n,meta,old))
    inserts=[row['inputs'].get('brass') for row in book if row['name'] in ('lion','lintel')]
    if len(set(inserts))>1:raise ValueError('Keep the same entrance across both cuts')
    lights=[row['inputs'].get('arts') for row in book if row['name'] in ('east','inscription')]
    if len(set(lights))>1:raise ValueError('Inconsistent glass doors on the east facade')
    o.out.mkdir(parents=True)
    for p in sources:
        target=o.out/p.name
        os.symlink(os.path.relpath(p,target.parent),target)
        if not p.samefile(target):raise OSError(target)
    result,_,count=gather([o.out],o.take,o.count)
    if total!=count or any(meta['media']['sha256']!=row['sha256'] for (_,meta),row in zip(result,book)):
        raise ValueError('Reread changed the edit')
    log=dict(track=cut['hash'],fps=FPS,size=SIZE,shots=o.count,frames=total,
        metres=round(sum(i['metres'] for i in book),5),retakes=sorted(picked),negatives=book)
    journal=o.out/'negative-index.json'
    with journal.open('x',encoding='utf8') as f:json.dump(log,f,ensure_ascii=False,allow_nan=False,indent=2)
    print('Conformed',o.count,'cuts',total,'frames',len(picked),'retakes',digest(journal))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('take',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('originals',type=Path,nargs='+')
    p.add_argument('--count',type=int,default=52)
    p.add_argument('--opening',type=Path,help='Optional separately audited assembly for shots 1 and 2')
    p.add_argument('--choose',metavar=('SHOT','DIRECTORY'),nargs=2,action='append',default=[])
    select(p.parse_args())
