"""从 N8 的 Suzhou-GLB.zip 还原苏州校区增订版。仅需 Python 3.10+ 标准库。"""
from argparse import ArgumentParser
from contextlib import ExitStack,nullcontext
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from zipfile import ZipFile,ZIP_DEFLATED

BLOCK=1<<20
AUX=('manifest.json','catalog.json','NOTICE.txt')
FORMAT='suzhou-glb-views-1'


def require(value,why):
    if not value:raise ValueError(why)


def sha256(f):
    h=hashlib.sha256()
    while chunk:=f.read(BLOCK):h.update(chunk)
    return h.hexdigest()


def valid(name):
    return name in AUX or name=='Suzhou.glb' or re.fullmatch(r'suzhou_bld_[a-z0-9_]+\.glb',name)


def read_index(pack,original):
    """Accept a repacked ZIP only if every used source member still matches."""
    require(len(pack.namelist())==len(set(pack.namelist())),'增订包有重名文件')
    doc=json.loads(pack.read('index.json'))
    names=[entry['name'] for entry in doc['files']]
    require(doc['format']==FORMAT and len(names)==len(set(names)) and
            all(valid(k) for k in names) and set(AUX)|{'Suzhou.glb'}<=set(names),
            '包目录格式不符')
    require(sorted(names)==sorted(original.namelist()),'底包目录不符，请使用 N8 的完整 GLB ZIP')
    for entry in doc['files']:
        name=entry['name']
        info=original.getinfo(name)
        require(info.file_size==entry['base_size'] and info.CRC==entry['base_crc'],
                ('底包版本不符',name))
        require(0<entry['size']<=2**31 and entry['runs'],('还原长度异常',name))
        cursor=0
        length=0
        for run in entry['runs']:
            if isinstance(run,str):
                require(re.fullmatch('[a-f0-9]{64}',run),'数据块名称不符')
                n=pack.getinfo('chunks/'+run).file_size
                require(0<n<=entry['size'],'数据块长度异常')
            else:
                start,n=run
                require(type(start) is type(n) is int and start>=cursor and n>0 and
                        start+n<=entry['base_size'],('底包读取范围错误',name))
                cursor=start+n
            length+=n
        require(length==entry['size'],('分段长度不符',name))
    return doc


def reconstruct(pack,original,entry,sink):
    """Read the old ZIP member once, in order, including skipped data."""
    name=entry['name']
    old,new=hashlib.sha256(),hashlib.sha256()
    size=0
    def copy(stream,n,check,write):
        nonlocal size
        while n:
            part=stream.read(min(n,BLOCK))
            require(part,('数据截断',name))
            check.update(part)
            if write:
                if sink is not None:
                    count=sink.write(part)
                    require(count==len(part),'输出不完整')
                new.update(part)
                size+=len(part)
            n-=len(part)
    with original.open(name) as f:
        cursor=0
        for run in entry['runs']:
            if isinstance(run,str):
                key='chunks/'+run
                h=hashlib.sha256()
                with pack.open(key) as piece:
                    copy(piece,pack.getinfo(key).file_size,h,True)
                require(h.hexdigest()==run,('增订块哈希不符',name))
            else:
                start,n=run
                copy(f,start-cursor,old,False)
                copy(f,n,old,True)
                cursor=start+n
        copy(f,entry['base_size']-cursor,old,False)
    require(old.hexdigest()==entry['base_hash'],('底包哈希不符',name))
    require(new.hexdigest()==entry['hash'] and size==entry['size'],('还原哈希不符',name))
    return size


def output_check(path,archive,entries):
    """Reread the written files from disk, including compressed members."""
    with (ZipFile(path) if archive else nullcontext()) as z:
        found=z.namelist() if archive else [p.name for p in path.iterdir()]
        require(sorted(found)==sorted(e['name'] for e in entries),'输出目录异常')
        for e in entries:
            name=e['name']
            with (z.open(name) if archive else (path/name).open('rb')) as f:
                require(sha256(f)==e['hash'],('输出回读失败',name))


def restore(packet,base,out=None,archive=False,campus=False,verbose=False):
    """Omit out for full verification in memory. Never modify the base."""
    with ZipFile(packet) as pack,ZipFile(base) as original,ExitStack() as stack:
        doc=read_index(pack,original)
        files=[e for e in doc['files'] if not campus or e['name'] in ('Suzhou.glb','NOTICE.txt')]
        total=sum(e['size'] for e in files)
        print('苏州校区 · 资产数',len(files),'还原字节数',total,flush=True)
        if out is not None:
            require(not out.exists(),'请使用新的输出路径')
            if not archive:
                require(shutil.disk_usage(out.parent).free>=total,'输出空间不足')
                out.mkdir()
            else:
                target=stack.enter_context(ZipFile(out,'x',compression=ZIP_DEFLATED,compresslevel=5))
        for entry in files:
            name=entry['name']
            if out is None:stream=nullcontext()
            elif archive:stream=target.open(name,'w')
            else:stream=(out/name).open('xb')
            with stream as f:reconstruct(pack,original,entry,f)
            if verbose:print('SHA-256',entry['hash'],name,flush=True)
    if out is not None:output_check(out,archive,files)
    print('校验通过',str(out) if out is not None else '仅核对，未写出文件',flush=True)
    return {e['name']:e['hash'] for e in files}


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--patch',type=Path,help='增订包路径，默认读取当前 pyz')
    cli.add_argument('--base',type=Path,help='默认查找增订包旁的 Suzhou-GLB.zip')
    cli.add_argument('--campus',action='store_true',help='只还原整校 GLB 和说明')
    cli.add_argument('--verbose',action='store_true',help='打印各文件摘要')
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='校验输入和还原内容，不输出')
    mode.add_argument('--out',type=Path,help='新建文件夹，默认 Suzhou-Edition')
    mode.add_argument('--zip',type=Path,help='新建 ZIP 交付包')
    args=cli.parse_args()
    packet=args.patch or Path(sys.argv[0])
    if packet.suffix=='.py' and not args.patch:cli.error('从源码调用须指定 --patch')
    base=args.base or packet.with_name('Suzhou-GLB.zip')
    if not base.is_file():cli.error('缺少底包 '+str(base))
    out=None if args.check else args.zip or args.out or packet.with_name('Suzhou-Edition')
    restore(packet,base,out,args.zip is not None,args.campus,args.verbose)


if __name__=='__main__':
    main()
