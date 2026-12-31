"""Match GLB bufferViews by content and reuse the original ZIP in forward order.

The serializer's GLB header and adjoining PNG, vertex and index sections
are the boundaries. No geometry is resampled, requantized or reordered.
"""
from argparse import ArgumentParser
from bisect import bisect_left
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import restore
from restore import require


def parts(stream,info):
    """Yield all file bytes once, respecting four-byte aligned GLB sections."""
    size=info.file_size
    def take(n):
        data=stream.read(n)
        require(0<n==len(data)<=size,('short part',n))
        return data
    if info.filename.endswith('.glb'):
        header=take(20)
        magic,version,total,n,j=struct.unpack('<4sIIII',header)
        require((magic,version,total,j)==(b'glTF',2,size,0x4e4f534a) and n%4==0 and
                0<n<64000000,'glTF version or bounds')
        text=take(n)
        binhead=take(8)
        length,b=struct.unpack('<II',binhead)
        require(length+n+28==size and b==0x004e4942 and length%4==0,'BIN length')
        views=json.loads(text)['bufferViews']
        yield header+text+binhead
        offset=0
        for row in views:
            count=(row['byteLength']+3)&~3
            require(row['buffer']==0 and row.get('byteOffset',0)==offset and
                    0<count<=length-offset,'nonconsecutive GLB')
            yield take(count)
            offset+=count
        require(offset==length,'unaccounted BIN')
    else:
        yield take(size)
    require(not stream.read(1),'unexpected file bytes')


def write_entry(pack,name,buf):
    info=ZipInfo(name,(2026,1,1,0,0,0))
    info.create_system=3
    info.external_attr=0o100644<<16
    pack.writestr(info,buf,compress_type=ZIP_DEFLATED,compresslevel=6)


def matches(previous,target):
    """Keep the most reusable bytes in strictly increasing source order.

    A small early match must not jump over megabytes referenced later.
    A Fenwick tree stores the best prefix ending before each old view.
    Very common patterns, such as identical short triangle lists, have
    bounded candidates to avoid quadratic storage. This limits packing
    efficiency only. A missed match is included verbatim in the update.
    """
    offsets=defaultdict(list)
    for pos,(key,n) in enumerate(previous):offsets[key].append(pos)
    bound=len(previous)
    tree=[(0,None)]*(bound+1)
    def best(i):
        result=(0,None)
        while i>0:
            if tree[i][0]>result[0]:result=tree[i]
            i-=i&-i
        return result
    for j,(key,n) in enumerate(target):
        choices=offsets.get(key,())
        if len(choices)>128:
            at=bisect_left(choices,j*bound//len(target))
            choices=choices[max(0,at-12):at+12]
        for i in reversed(choices):
            score,node=best(i)
            added=(score+n,(node,i,j))
            t=i+1
            while t<=bound:
                if tree[t][0]<added[0]:tree[t]=added
                t+=t&-t
    selected={}
    _,node=best(bound)
    while node:
        node,i,j=node
        selected[j]=i
    return selected


def add_file(name,old,new,pack,seen):
    base=old.getinfo(name)
    target=new.getinfo(name)
    # Unmodified members can also be streamed directly. Do not trust the
    # CRC to skip a byte comparison. Verify their entire SHA-256 first.
    if (base.CRC,base.file_size)==(target.CRC,target.file_size):
        with old.open(base) as a,new.open(target) as b:
            h=restore.sha256(a)
            if h==restore.sha256(b):
                return dict(name=name,base_hash=h,base_size=base.file_size,base_crc=base.CRC,
                            size=target.file_size,hash=h,runs=[[0,target.file_size]])
    previous=[]
    positions=[]
    u,v=sha256(),sha256()
    pos=0
    with old.open(base) as stream:
        for chunk in parts(stream,base):
            u.update(chunk)
            previous.append((sha256(chunk).hexdigest(),len(chunk)))
            positions.append(pos)
            pos+=len(chunk)
    require(pos==base.file_size,'base coverage')
    proposed=[]
    with new.open(target) as stream:
        for chunk in parts(stream,target):
            proposed.append((sha256(chunk).hexdigest(),len(chunk)))
    selected=matches(previous,proposed)
    cursor=0
    covered=0
    runs=[]
    with new.open(target) as stream:
        for j,chunk in enumerate(parts(stream,target)):
            key=sha256(chunk).hexdigest()
            v.update(chunk)
            length=len(chunk)
            covered+=length
            require(proposed[j]==(key,length),'source changed')
            start=positions[selected[j]] if j in selected else None
            if start is None:
                if key not in seen:
                    write_entry(pack,'chunks/'+key,chunk)
                    seen.add(key)
                runs.append(key)
            else:
                require(start>=cursor,'backward reference')
                if runs and type(runs[-1]) is list and start==cursor:
                    runs[-1][1]+=length
                else:runs.append([start,length])
                cursor=start+length
    require(covered==target.file_size,'output coverage')
    return dict(name=name,base_hash=u.hexdigest(),base_size=base.file_size,base_crc=base.CRC,
                size=target.file_size,hash=v.hexdigest(),runs=runs)


def pack(base,full,out,source=None):
    files=[]
    seen=set()
    with ZipFile(base) as old,ZipFile(full) as new,ZipFile(out,'x') as target:
        names=new.namelist()
        require(sorted(names)==sorted(old.namelist()) and len(set(names))==len(names) and
                all(restore.valid(k) for k in names),'archive membership')
        write_entry(target,'__main__.py',(HERE/'restore.py').read_bytes())
        write_entry(target,'NOTICE.txt',new.read('NOTICE.txt'))
        for name in names:
            entry=add_file(name,old,new,target,seen)
            files.append(entry)
            if entry['hash']!=entry['base_hash']:
                print('updated',name,len(entry['runs']),'runs',len(seen),'payloads',flush=True)
        doc=dict(format=restore.FORMAT,model=source,files=files)
        write_entry(target,'index.json',json.dumps(doc,ensure_ascii=False,allow_nan=False,
                                                   separators=(',',':')).encode())
        byname={e['name']:e for e in files}
        for column,src in (('base_hash',old),('hash',new)):
            index=json.loads(src.read('manifest.json'))['entries']
            require(sorted(e['name'] for e in index)==sorted(n for n in names if n.endswith('.glb')),
                    'GLB catalogue')
            for entry in index:
                require(entry['sha256']==byname[entry['name']][column],'manifest mismatch')
    return doc


def summary(doc):
    files=doc['files']
    stored=sum(e['size'] for e in files)
    retained=sum(q[1] for e in files for q in e['runs'] if isinstance(q,list))
    return dict(members=len(files),bytes=stored,reused=retained,literal=stored-retained,
                changed=[e['name'] for e in files if e['hash']!=e['base_hash']])


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('base','full','out'):cli.add_argument(key,type=Path)
    args=cli.parse_args()
    data=pack(**vars(args))
    print(summary(data),flush=True)
    restore.restore(args.out,args.base)
