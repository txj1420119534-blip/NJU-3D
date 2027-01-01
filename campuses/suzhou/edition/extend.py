"""从同目录的苏州 GLB 底包和测绘增订还原含西区筛墙的新整校。"""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

if Path(__file__).parent.is_dir():
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import restore

LIMIT=160*1024*1024
FORMAT='suzhou-glb-supplement-1'


def compose(app,prior):
    if not prior.is_file():raise ValueError('缺少前次增订 '+str(prior))
    with ZipFile(app) as z:
        verify=restore.require
        verify(z.getinfo('recipe.json').file_size<=8*1024*1024,'索引异常')
        r=json.loads(z.read('recipe.json'))
        verify(r['format']==FORMAT and prior.stat().st_size==r['from_bytes']
               and 0<r['from_bytes']<=LIMIT and 0<r['bytes']<=LIMIT,'增订版本不符')
        src=prior.read_bytes()
        verify(sha256(src).hexdigest()==r['from'],'增订摘要不符')
        verify(z.getinfo('tail.bin').file_size<=r['bytes'],'补充段异常')
        tail=z.read('tail.bin')
        out=BytesIO()
        for block in r['ranges']:
            verify(isinstance(block,list) and len(block)==3 and
                   all(type(x) is int for x in block),'索引字段异常')
            part,start,n=block
            data=src if part==0 else tail
            verify(part in (0,1) and start>=0 and 0<n<=len(data)-start and
                   n<=r['bytes']-out.tell(),'补充段边界错误')
            out.write(memoryview(data)[start:start+n])
        verify(out.tell()==r['bytes'] and sha256(out.getbuffer()).hexdigest()==r['sha256'],
               '合并结果不符')
        out.seek(0)
        return out


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--patch',type=Path,help='独立脚本运行时指定本次补充包')
    cli.add_argument('--previous',type=Path,help='默认同目录的 Suzhou-Edition.pyz')
    cli.add_argument('--base',type=Path,help='默认同目录的 Suzhou-GLB.zip')
    cli.add_argument('--campus',action='store_true',help='只需整校 GLB 和署名')
    cli.add_argument('--verbose',action='store_true')
    options=cli.add_mutually_exclusive_group()
    options.add_argument('--check',action='store_true',help='逐件校验，不写出')
    options.add_argument('--join',type=Path,help='仅合成完整增订程序，以后与 N8 底包配对使用')
    options.add_argument('--out',type=Path,help='输出到新目录，默认 Suzhou-Campus')
    options.add_argument('--zip',type=Path,help='输出为新 ZIP')
    args=cli.parse_args()
    app=args.patch or Path(sys.argv[0])
    if app.suffix=='.py' and not args.patch:cli.error('从源码运行需要 --patch')
    previous=args.previous or app.with_name('Suzhou-Edition.pyz')
    with compose(app,previous) as stream:
        if args.join:
            if args.campus:cli.error('合并程序时无需 --campus')
            with args.join.open('xb') as f:f.write(stream.getbuffer())
            with args.join.open('rb') as f:
                expected=sha256(stream.getbuffer()).hexdigest()
                restore.require(restore.sha256(f)==expected,'写出后不符')
            print('合并校验通过',expected)
            return
        base=args.base or app.with_name('Suzhou-GLB.zip')
        if not base.is_file():cli.error('缺少底包 '+str(base))
        out=None if args.check else args.out or args.zip or app.with_name('Suzhou-Campus')
        restore.restore(stream,base,out,args.zip is not None,args.campus,args.verbose)


if __name__=='__main__':
    main()
