"""Attach two Nanyong walks and prove lossless recovery of the level viewer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import mmap
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from high_proof import digest,read,write,verify,require,MODEL,SCENE
from high_tours import galleries

FIRST=b'<script id="data"'
LAST=b'</script>'
BEFORE=b'"indoor":['
AFTER=b'],"cutmap":'
NAME='Suzhou-Walk.html'


def offsets(m):
    start=m.find(FIRST)
    require(start>=0 and m.find(FIRST,start+1)<0,'page header')
    left=m.find(b'>',start)+1
    right=m.find(LAST,left)
    a=m.find(BEFORE,left,right)
    b=m.find(AFTER,a,right)
    require(start<left<a<b<right and m.find(BEFORE,a+1,right)<0 and
            m.find(AFTER,b+1,right)<0,'expected indoor field')
    return json.loads(m[left:right]),b


def supplement(old,items,expected,file,check):
    with old.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        before,offset=offsets(m)
        require(sha256(m).hexdigest()==expected and before['model']==MODEL and
                before['guide']['model']==MODEL and before['guide']['scene']==SCENE,
                'viewer sources')
        require(len(before['indoor'])==15 and len(before['guide']['stops'])==59
                and before['indoor'][-1]['key']=='return','catalog size')
        require(json.loads(json.dumps(galleries(before),allow_nan=False))==items,'lift inventory')
        chars=json.dumps(items,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        require('<' not in chars and chars[0]=='[' and chars[-1]==']','script markup')
        patch=(','+chars[1:-1]).encode()
        if not check:
            with file.open('xb') as stream:
                stream.write(memoryview(m)[:offset])
                stream.write(patch)
                stream.write(memoryview(m)[offset:])
    with file.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        after,end=offsets(m)
        require(end==offset+len(patch) and m[offset:end]==patch,'route bytes')
        proof=sha256(memoryview(m)[:offset])
        proof.update(memoryview(m)[end:])
        require(proof.hexdigest()==expected,'unexpected changes outside the two routes')
        before['indoor'].extend(items)
        require(before==after and len(set(s['key'] for s in after['indoor']))==17,'catalog')
        return dict(viewer=sha256(m).hexdigest(),bytes=len(m),inserted=len(patch),indoor=17,
                    start=[f"#indoor/{s['key']}" for s in items])


def bundle(a):
    original=read(a.base/'level.json')
    ref=a.base/'Suzhou-Level.html'
    proof=read(a.proof)
    require((original['pairs'],original['links'],len(original['stations']))==(360,43,47),
            'outdoor network')
    require(verify(a.site,a.links,a.run,a.tool)==proof,'different high gallery checks')
    if not a.verify:
        a.out.mkdir()
    result=supplement(ref,read(a.run/'routes.json'),original['viewer'],a.out/NAME,a.verify)
    result.update(model=MODEL,scene=SCENE,base=original['viewer'],proof=digest(a.proof),
                  registration=original['proof'],outdoor=original['pairs'],script=digest(Path(__file__)))
    path=a.out/'checked.json'
    if not a.verify:
        write(path,result)
    require(read(path)==result,'receipt')
    print('high galleries',result['viewer'],result['bytes'],result['inserted'])


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for arg in ('site','links','run','proof','tool','base','out'):
        cli.add_argument(arg,type=Path)
    cli.add_argument('--verify',action='store_true')
    bundle(cli.parse_args())
