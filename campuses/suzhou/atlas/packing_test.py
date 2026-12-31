"""Streaming GLB extraction and private visitor staging. No master is modified."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import Files
from package import Edition,archive
from records import digest,read,require,packed_glbs


def read_all(root):
    """Check the 77 source streams against import hashes, without expanding a copy."""
    reports=[read(root/'qa'/kind/'checks.json')['items'] for kind in ['glb','glb_site']]
    docs={r['filename']:r for rows in reports for r in rows}
    require(len(docs)==77==sum(map(len,reports)),'GLB importer inventory')

    class Audit:
        def __init__(self):
            self.seen=set()
            self.total=0

        def glb_member(self,pack,key,row):
            info=pack.getinfo(key)
            require(key not in self.seen and info.file_size==row['bytes'] and
                    (info.external_attr>>16)&0o170000 in (0,0o100000),key)
            with pack.open(info) as stream:
                head=stream.read(12)
                require(head[:8]==b'glTF\x02\0\0\0' and
                        int.from_bytes(head[8:],'little')==info.file_size,key)
                value=hashlib.sha256(head)
                size=len(head)
                while chunk:=stream.read(1<<20):
                    value.update(chunk)
                    size+=len(chunk)
            require(size==row['bytes'] and value.hexdigest()==row['sha256']==docs[key]['sha256'],
                    ('GLB importer receipt',key))
            self.seen.add(key)
            self.total+=size

    audit=Audit()
    packed_glbs(root,audit,docs)
    require(audit.seen==docs.keys(),'incomplete stream')
    print('GLB streams checked',len(audit.seen),'uncompressed bytes',audit.total)


def tests(root,folder,complete=False):
    group=read(root/'qa/glb/checks.json')['items']
    table={r['filename']:r['sha256'] for r in group}
    src=root/'Suzhou-GLB.zip'
    with zipfile.ZipFile(src) as z:
        key=min(table,key=lambda s:z.getinfo(s).file_size)
        raw=z.read(key)
    size=len(raw)
    true=dict(sha256=table[key],bytes=size)
    require(size<2000000 and hashlib.sha256(raw).hexdigest()==table[key],'sample')
    trial=0

    def reject(fn):
        nonlocal trial
        trial+=1
        try:fn()
        except (FileExistsError,FileNotFoundError,KeyError,ValueError):return
        raise AssertionError(('invalid input accepted',trial))

    def mini(path,name=key,buf=raw,mode=0o100600):
        info=zipfile.ZipInfo(name)
        info.external_attr=mode<<16
        with zipfile.ZipFile(path,'x') as z:z.writestr(info,buf)

    def stream(dest,proof=true,**kw):
        bio=io.BytesIO()
        mini(bio,**kw)
        with zipfile.ZipFile(bio) as z:
            return dest.glb_member(z,kw.get('name',key),proof)

    with TemporaryDirectory(dir=folder) as d:
        temp=Path(d)
        dst=Files(temp/'full',False,True)
        result=stream(dst)
        require(result=='GLB/'+key and dst.items[result]==true,'sample stream')
        reject(lambda:stream(dst))
        reject(lambda:Files(temp/'public',False,True,True))
        reject(lambda:Files(temp/'short',True,False,True))
        reject(lambda:stream(Files(temp/'visitor',False,False)))
        for name in ['../Suzhou.glb','./x.glb','Suzhou.blend','GLB/Suzhou.glb','test.glb']:
            reject(lambda:stream(dst,name=name))
        for opts,proof in [({'mode':0o120644},true),({'buf':b'notg'+raw[4:]},true),
                           ({'buf':raw[:8]+bytes(4)+raw[12:]},true),
                           ({},dict(true,bytes=size-1)),({},dict(true,sha256='0'*64))]:
            target=Files(temp/str(trial),False,True)
            reject(lambda:stream(target,proof,**opts))
        # One actual imported component, packaged with matching receipts,
        # exercises the inventory and metadata branch without expanding 1.4 GB.
        sample=temp/'sample'
        for folder_name in ['glb','site','qa']:(sample/folder_name).mkdir(parents=True)
        for name in ['mesh.bin','campus.json']:(sample/'site'/name).write_bytes(name.encode())
        a=sample/src.name
        mini(a)
        with zipfile.ZipFile(a,'a') as z:
            for name in ['catalog.json','manifest.json','NOTICE.txt']:
                data=(root/'glb'/name).read_bytes()
                (sample/'glb'/name).write_bytes(data)
                z.writestr(name,data)
        package=dict(file=a.name,bytes=a.stat().st_size,sha256=digest(a))
        report=dict(scene=digest(sample/'site/campus.json'),model=digest(sample/'site/mesh.bin'),
                    editions=dict(glb=dict(main=dict(member_of=a.name),package=package)),
                    files={key:true})
        (sample/'qa/final-exchange.json').write_text(json.dumps(report))
        manifest={key:dict(sha256=true['sha256'])}
        one=Files(temp/'streamed',False,True)
        packed_glbs(sample,one,manifest)
        require(one.items==dst.items,'archive and isolated stream differ')
        reject(lambda:packed_glbs(sample,one,{}))
        reject(lambda:packed_glbs(sample,one,{key:dict(sha256='0'*64)}))
        (sample/'glb'/key).write_bytes(raw)
        reject(lambda:packed_glbs(sample,one,manifest))
        (sample/'glb/catalog.json').write_text('{}')
        reject(lambda:packed_glbs(sample,one,manifest))
        # Verify visitor payloads are truly independent after packaging.
        data=sample/'sheet.png'
        data.write_bytes((root/'sections/back/WenzhengGap.png').read_bytes())
        index=sample/'input.json'
        index.write_text('{"test":true}')
        visit=Files(temp/'press',False,False,True)
        photo=visit.add(data,'views/WenzhengGap.png')
        doc=visit.add(index,'proof/test.json')
        visit.write('edition.json',json.dumps(dict(edition='test')))
        visit.finish()
        require(not (visit.directory/doc).samefile(index) and
                (visit.directory/photo).samefile(data),'private staging')
        reject(lambda:Edition(visit.directory))
        output=temp/'proof.zip'
        archive({k:visit.directory/k for k in [photo,doc]},output)
        expected=digest(output)
        initial=digest(data)
        data.write_bytes(b'mutated independent test input')
        require(digest(output)==expected,'ZIP should be independent')
        with zipfile.ZipFile(output) as z:
            require(hashlib.sha256(z.read('proof/'+photo)).hexdigest()==initial!=digest(data),
                    'original image was not preserved')
        reject(lambda:visit.add(data,'views/changed.png',initial))
        print('independent member',key,size,'negative cases',trial)
    if complete:read_all(root)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('folder',type=Path,help='Existing private build directory on the same volume')
    p.add_argument('--complete',action='store_true',help='Read every GLB stream in the delivery ZIP.')
    tests(**vars(p.parse_args()))
