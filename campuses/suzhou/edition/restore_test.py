"""Exercise content reuse, clean-directory extraction and failure cases."""
from argparse import ArgumentParser
from hashlib import sha256
import io
import json
from pathlib import Path
from random import Random
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pack_views import parts,pack,summary,require,matches
import restore


def glb(chunks):
    data=bytearray()
    views=[]
    for chunk in chunks:
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(chunk)))
        data.extend(chunk)
        data.extend(bytes(-len(data)%4))
    header=dict(asset=dict(version='2.0'),buffers=[dict(byteLength=len(data))],bufferViews=views)
    js=json.dumps(header).encode()
    js+=b' '*(-len(js)%4)
    return (struct.pack('<4sIIII',b'glTF',2,len(js)+len(data)+28,len(js),0x4e4f534a)+js+
            struct.pack('<II',len(data),0x004e4942)+data)


def archive(path,change,wrong=False):
    shared=bytes(range(251))*7520
    blocks=[b'x',shared,b'first',b'last',shared]
    if change:blocks=[b'first',shared,b'last',shared,b'finish',b'finish']
    files={'Suzhou.glb':glb(blocks),'suzhou_bld_test_01.glb':glb([b'base'])}
    header=dict(entries=[dict(name=k,sha256=sha256(v).hexdigest()) for k,v in files.items()])
    files.update({'manifest.json':json.dumps(header).encode(),'catalog.json':b'{}',
                  'NOTICE.txt':b'123' if not wrong else b'345'})
    with ZipFile(path,'x') as z:
        for name,data in files.items():z.writestr(name,data)
    return files


def negative(fn,*args):
    try:fn(*args)
    except (ValueError,FileExistsError):return
    raise AssertionError('negative case accepted')


def order_test():
    # O(mn) reference on short strings, independent of the sparse method.
    random=Random(37)
    for _ in range(500):
        keys=[(str(i),random.randrange(1,10000)) for i in range(6)]
        a,b=([random.choice(keys) for n in range(random.randrange(33))] for _ in (0,1))
        scores=[0]*(len(a)+1)
        for q in b:
            nxt=[0]
            for i,p in enumerate(a):
                nxt.append(max(nxt[i],scores[i+1],scores[i]+(p[1] if p==q else 0)))
            scores=nxt
        idx=matches(a,b)
        order=[idx[j] for j in sorted(idx)]
        require(order==sorted(set(order)) and all(b[j]==a[i] for j,i in idx.items()) and
                sum(a[i][1] for i in order)==scores[-1],'weighted subsequence')
    repeated=[('small',12)]*1800
    require(len(matches(repeated,repeated))==len(repeated),'repeated views')
    print('500 order comparisons and 1800 identical sections passed',flush=True)


def run(temp):
    order_test()
    with TemporaryDirectory(dir=temp) as td:
        root=Path(td)
        base,rev,bad,app,target,dst,partial=[root/k for k in (
            'Suzhou-GLB.zip','revision.zip','other.zip','overlay.pyz','retake.zip','unpacked','campus')]
        archive(base,False)
        intended=archive(rev,True)
        archive(bad,False,True)
        src=pack(base,rev,app,dict(edition=1))
        log=summary(src)
        require(log['reused']>3700000 and len(log['changed'])==2,'expected retained views')
        expected={k:sha256(v).hexdigest() for k,v in intended.items()}
        require(restore.restore(app,base)==expected,'stream check')
        require(restore.restore(app,base,target,True)==expected,'zip')
        require(restore.restore(app,base,dst)==expected,'whole')
        with ZipFile(target) as z:
            for name,data in intended.items():
                require(z.read(name)==data==(dst/name).read_bytes(),'full bytes')
        subprocess.run([sys.executable,'-I','-B',app,'--campus','--out',partial],check=True)
        require({p.name for p in partial.iterdir()}=={'Suzhou.glb','NOTICE.txt'} and
                (partial/'Suzhou.glb').read_bytes()==intended['Suzhou.glb'],'script')
        negative(restore.restore,app,base,dst)
        negative(restore.restore,app,bad,root/'wrong')
        require(not (root/'wrong').exists(),'wrong base created output')
        with ZipFile(base) as z:
            info=z.getinfo('Suzhou.glb')
            negative(list,parts(io.BytesIO(z.read(info)[:-3]),info))
        require(not restore.valid('../a.glb') and not restore.valid('/etc/test') and
                not restore.valid('suzhou_bld_../out.glb'),'unsafe path')
        print('passed',log,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('temp',type=Path)
    run(**vars(cli.parse_args()))
