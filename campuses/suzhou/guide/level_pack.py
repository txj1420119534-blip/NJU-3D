"""Create a separate outdoor step-free edition. Keep the tested viewer intact.

The only change in the new HTML is the block of application code. The original
binary, camera data, stairs, ordinary graph and movement code must round-trip
byte for byte. The base viewer must be a trusted, locally built file.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
import mmap
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from level import WEB,require,digest,load,write,publish,adjacency
from view_source import find,scene

EDITION='3bdfd2a66022d062cce48d189f83b5b7a55c78a5c1f36bf09ea72a08360470df'
INIT=b'new WalkingGuide(meta.guide)'
FOLLOW=b'const follow=()=>openCatalogueDestination(catalogueDestination(location.hash,meta));'


def info(graph,proof):
    """No untested or one-way combinations in any dropdown or deep link."""
    direct,all_pairs=adjacency(graph)
    for mode,expected in (('links',direct),('matrix',all_pairs)):
        rows=proof[mode]['rows']
        keys=[(r['a'],r['b']) for r in rows]
        require(keys==sorted(expected) and len(keys)==proof[mode]['pairs'],'coverage')
        require(proof[mode]['mode']==mode and proof[mode]['graph']==proof['matrix']['graph'] and
                proof[mode]['model']==graph['model'] and proof[mode]['scene']==graph['scene'],
                'edition mismatch')
        require(proof[mode]['figure_min_m']>=.385 and proof[mode]['radius_m']==.385 and
                proof[mode]['guard_m']==.0001,'sweep limits')
        for r in rows:
            a,b=r['a'],r['b']
            ids=r['ids']
            require(2<=len(ids)<=59 and len(set(ids))==len(ids)
                    and all(type(i) is int and 1<=i<=59 for i in ids),'station IDs')
            legs=list(zip(ids,ids[1:]))
            require(all(pair in direct for pair in legs) and
                    abs(sum(direct[k] for k in legs)-expected[a,b])<.00001,'leg lengths')
            require(.3851<=r['minimum_m']<=.5 and
                    abs(expected[a,b]-r['metres'])<=.00001 and
                    r['ids'][0]==a and r['ids'][-1]==b and (b,a) in expected,
                    ('failed trip',a,b))
    choices=[[54,35],[26,41],[25,26]]
    first=next((v for v in choices if tuple(v) in all_pairs),None)
    require(first,'no demonstration available')
    return {'default':first,'edges':graph['edges'],
            'rows':[dict(a=r['a'],b=r['b'],metres=r['metres'],ids=r['ids'],
                         minimum=r['minimum_m']) for r in proof['matrix']['rows']]}


def body(data):
    raw=(WEB/'app.js').read_bytes()
    module=(WEB/'bearing.js').read_bytes()+b'\n'+(WEB/'levelguide.js').read_bytes()
    require(raw.count(INIT)==raw.count(FOLLOW)==1,'application changed')
    changed=raw.replace(INIT,b'new LevelGuide(meta.guide,screened)')
    changed=changed.replace(FOLLOW,b'const follow=()=>followLevel(location.hash);')
    obj=json.dumps(data,allow_nan=False,separators=(',',':')).encode('ascii')
    require(b'<' not in obj and b'</script' not in module.lower(),'unexpected script markup')
    return raw,b'const screened='+obj+b';\n'+module+b'\n'+changed


def emit(source,raw,changed,output):
    start=find(source,raw)
    with output.open('xb') as f:
        f.write(memoryview(source)[:start])
        f.write(changed)
        f.write(memoryview(source)[start+len(raw):])


def roundtrip(path,raw,changed,original):
    with path.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        at=find(m,changed)
        h=sha256(memoryview(m)[:at])
        h.update(raw)
        h.update(memoryview(m)[at+len(changed):])
        require(h.hexdigest()==original,'viewer recovery')
        return sha256(m).hexdigest()


def prepare(a):
    # Never create missing route evidence while verifying a delivered viewer.
    for k in ('verified.json','inputs.json'):
        require((a.proof/k).is_file(),k)
    for name in ('matrix','links'):
        require(any(a.proof.glob(name+'_??/scan.json')),name)
    cached=load(a.proof/'verified.json')
    graph,verified=publish(a.site,a.links,a.tool,a.routes,a.proof)
    require(cached==verified,'stale review')
    return info(graph,verified)


def build(a):
    data=prepare(a)
    raw,changed=body(data)
    rec=a.out/'level.json'
    dest=a.out/'Suzhou-Level.html'
    original=a.rebuilt or EDITION
    with a.viewer.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as source:
        require(sha256(source).hexdigest()==original,'unrecognized original')
        scene(source,load(a.links/'direct1/pathways.json'))
        if not a.verify:
            a.out.mkdir()
            emit(source,raw,changed,dest)
    checksum=roundtrip(dest,raw,changed,original)
    require(digest(a.viewer)==original,'original changed')
    result=dict(version='SZ01-level-viewer/1',base=original,viewer=checksum,
                bytes=dest.stat().st_size,proof=digest(a.proof/'verified.json'),
                script=digest(WEB/'levelguide.js'),bearing=digest(WEB/'bearing.js'),
                data=sha256(changed).hexdigest(),
                stations=sorted({r['a'] for r in data['rows']}),links=len(data['edges']),
                pairs=len(data['rows']),example=data['default'])
    if not a.verify:
        write(rec,result)
    require(result==load(rec),'viewer report')
    print(json.dumps(result))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('site','links','routes','proof','tool','viewer','out'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--verify',action='store_true')
    cli.add_argument('--rebuilt',help='SHA-256 of your own trusted base viewer when rebuilt locally')
    build(cli.parse_args())
