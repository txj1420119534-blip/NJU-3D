"""Small companion to the N8 Blender release, with a stand-alone edit file.

No renaming, external lookup, extraction over an existing file or scripts
inside the archive. Check the master bytes in the library ZIP as well.
"""
from argparse import ArgumentParser
from hashlib import file_digest,sha256
import json
from pathlib import Path
from zipfile import ZIP_STORED,ZipFile,ZipInfo

MASTER='7305a8e3f45d495c6ffc9050f98a3aab5fee8fe430fe61e59858c20abf489472'
TRIAL='bb3c56a7401ee4b59f7953d2f0bea7cea168c7dd8cd5a6837407cfeb8b1c3941'
GUIDE="""南京大学苏州校区    /    南雍楼 · 宽梯与折檐
Blender 4.5.16 LTS    /    米制，X 东、Y 北、Z 上

单独打开 Suzhou-Return.blend 可编辑局部。此文件不需其他下载。
整校请先从本次 Suzhou-Blender.zip 取出 Suzhou.blend，放在此包三个整校文件旁。
只需同名主库一个文件。不覆盖已修改的工程，建议解压至新文件夹。
主库 SHA-256  """+MASTER+"""

Suzhou-Fold.blend    主修订场景。八个局部网格可编辑。原库场景供同机位比较。
Suzhou-Lit.blend     另存的灯带点亮版。日景光源、场景曝光和环境不变。
Suzhou-Day.blend     从点亮版将灯带切回金属，再保存并重开。
Suzhou-Return.blend  独立的南雍楼局部，含宽梯、转角、相邻构件与相机。

校区工程在场景选择器里切到 Suzhou · 折檐与宽梯。在集合 01_nanyong
中找带自定义属性 south_revision 的八个网格。保存个人修改请另存文件。
来源与假设见项目仓库 campuses/suzhou/notes/stand-05.md 和 stand-06.md。
楼层、开口、覆面和走廊均可修订。非测绘或竣工图。本组不含后续花池试装。
"""


def require(test,why):
    if not test:raise ValueError(why)


def digest(src):
    with src.open('rb') as stream:return file_digest(stream,'sha256').hexdigest()


def read(src):return json.loads(src.read_bytes())


def contents(root):
    return {'Suzhou-'+key+'.blend':(root/('south4' if key=='Return' else 'return1')/
                                      ('Suzhou-'+key+'.blend')) for key in ['Fold','Lit','Day','Return']}


def add(stream,key,blob):
    spec=ZipInfo(key,date_time=(2026,12,31,0,0,0))
    spec.external_attr=0o100644<<16
    stream.writestr(spec,blob,compress_type=ZIP_STORED)


def assemble(root,bundle,check):
    prior=root/'Suzhou-Blender.zip'
    with ZipFile(prior) as archive:
        require(archive.namelist().count('Suzhou.blend')==1,'unique master')
        with archive.open('Suzhou.blend') as f:
            require(file_digest(f,'sha256').hexdigest()==MASTER,'master archive')
    require(digest(root/'return1/Suzhou.blend')==MASTER,'working master')
    files=contents(root)
    files.update({'whole.json':root/'fold2/readback.json',
                  'wing.json':root/'south4/readback.json',
                  'movement.json':root/'qa/foldsteps2/report.json'})
    a,b,c=[read(files[name+'.json']) for name in ('whole','wing','movement')]
    require(a['master']==MASTER and a['project']==digest(files['Suzhou-Fold.blend'])
            and b['project']==digest(files['Suzhou-Return.blend'])
            and a['trial']==b['trial']==c['model']==TRIAL and c['rays']==37354814,'source receipts')
    index={k:digest(p) for k,p in files.items()}
    index['README.txt']=sha256(GUIDE.encode()).hexdigest()
    lines=''.join(sha+'  '+k+'\n' for k,sha in index.items())
    if not check:
        with ZipFile(bundle,'x',allowZip64=False) as stream:
            add(stream,'README.txt',GUIDE.encode())
            for k,p in files.items():add(stream,k,p.read_bytes())
            add(stream,'SHA256SUMS',lines.encode())
    with ZipFile(bundle) as archive:
        names=archive.namelist()
        require(len(names)==len(set(names))==9 and archive.testzip() is None and
                set(names)==set(index)|{'SHA256SUMS'},'file list')
        for k,sha in index.items():
            with archive.open(k) as f:require(file_digest(f,'sha256').hexdigest()==sha,k)
        require(archive.read('SHA256SUMS')==lines.encode(),'inventory')
    print(bundle.name,len(names),bundle.stat().st_size,digest(bundle),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('bundle',type=Path)
    cli.add_argument('--check',action='store_true')
    assemble(**vars(cli.parse_args()))
