"""Retain the exact 10-file offline Tour with only the revisions on disk.

Restore uses the standard library and local release files. The new window
bays extend the per-channel arrays from the moving FilmMap. Never patch the
source file, and never extract untrusted filenames. All files are checked
against the separately retained receipt from tour6.py before a ZIP is made.
"""
import argparse,base64,hashlib,json,struct,zipfile,zlib
from pathlib import Path

SAME={'Gulou.mp4':'Gulou.mp4','Gulou-Prints.html':'Gulou-Prints.html',
      'Gulou-360.html':'Gulou-360.html','Gulou-06-Compare.html':'Gulou-06-Compare.html',
      'Gulou-06-Guide.zh.srt':'Gulou-06-Guide.zh.srt','Rain.mp4':'Dusk.mp4'}
MAP='Gulou-06.html'
BASE='Gulou-FilmMap.html'
LOCAL=['index.html','Screen.html','SHA256SUMS.txt']
NAMES={*SAME,*LOCAL,MAP}
TAG=b'<script type="application/octet-stream" id="'
FILE='Gulou-06-Tour'
AUX='Gulou-Tour-Parts.zip'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def digest(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        while chunk:=f.read(1048576):h.update(chunk)
        return h.hexdigest()


def require(x,msg):
    if not x:raise ValueError(msg)


def parts(html):
    """The unchanged floor, projector, animation and leaves are contiguous."""
    i=html.index(TAG+b'floor">')
    j=html.index(TAG+b'ids">',i)
    tag=TAG+b'shapes">'
    k=html.index(tag,j)+len(tag)
    m=html.index(b'</script>',k)
    data=base64.b64decode(html[k:m],validate=True)
    f=zlib.decompressobj()
    geom=f.decompress(data,256*1024**2)
    require(f.eof and not f.unused_data,'Check mesh dimensions')
    return [html[:i],html[i:j],html[j:k],html[m:]],geom


def bands(data):
    magic,h,n,m,poses,frames,palette=struct.unpack_from('<8s6I',data)
    require(magic==b'GULOU6V2' and frames==5742 and 0<h<6_000_000,'Expected the moving campus')
    buf=memoryview(data)
    a=0
    for length in [32+h]+[n]*8+[m]*4+[48*poses,frames*24]:
        require(a+length<=len(buf),'Unexpected plane dimensions')
        yield buf[a:a+length]
        a+=length
    require(a==len(buf),'Changed model format')


def shared(a,b):
    n=0
    while n+16384<=min(len(a),len(b)) and a[n:n+16384]==b[n:n+16384]:n+=16384
    return n


def store(z,name,b,level=3):
    entry=zipfile.ZipInfo(name)
    entry.external_attr=0o100644<<16
    if name.endswith('.mp4'):z.writestr(entry,b,compress_type=zipfile.ZIP_STORED)
    else:z.writestr(entry,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=level)


def receipt(root):
    path=root/(FILE+'.json')
    r=json.loads(path.read_text(encoding='utf8'))
    require(not r['trial'] and r['linked'] and len(r['links'])==72 and
            len(r['assets'])==10 and set(r['assets'])==NAMES,'Expected release receipt')
    for key,name in SAME.items():
        require(digest(root/name)==r['assets'][key]['sha256'],'Missing or changed '+name)
    return r,digest(path)


def check(z,r):
    require(len(z.infolist())==10 and set(z.namelist())==NAMES,'Names')
    for k,v in r['assets'].items():
        require(v['bytes']==z.getinfo(k).file_size and sha(z.read(k))==v['sha256'],'Different '+k)


def save(root,original):
    r,key=receipt(root)
    require(digest(original)==r['sha256'],'Wrong volume')
    base,src=parts((root/BASE).read_bytes())
    with zipfile.ZipFile(original) as full:
        check(full,r)
        text,geo=parts(full.read(MAP))
        require(base[1]==text[1],'The four motion layers differ')
        with zipfile.ZipFile(root/AUX,'x') as z:
            for name in LOCAL:store(z,name,full.read(name),6)
            for k in (0,2,3):store(z,f'layout-{k}',text[k],6)
            offsets=[]
            for i,(a,b) in enumerate(zip(bands(src),bands(geo),strict=True)):
                n=shared(a,b)
                offsets.append(n)
                store(z,f'band-{i}',b[n:],6)
            manifest=dict(receipt=key,base=digest(root/BASE),stops=offsets,mesh=sha(geo),
                          zlib=zlib.ZLIB_RUNTIME_VERSION)
            store(z,'bands.json',json.dumps(manifest,sort_keys=True).encode('ascii'))
    print(AUX,(root/AUX).stat().st_size,digest(root/AUX),flush=True)


def expand(root,record):
    with zipfile.ZipFile(root/AUX) as z:
        m=json.loads(z.read('bands.json'))
        require(m['receipt']==record and digest(root/BASE)==m['base'],'Check source versions')
        text,geo=parts((root/BASE).read_bytes())
        data=bytearray()
        for i,(old,n) in enumerate(zip(bands(geo),m['stops'],strict=True)):
            require(0<=n<=len(old) and n%16384==0,'Invalid offset')
            item=z.getinfo(f'band-{i}')
            require(len(data)+n+item.file_size<=256*1024**2,'Excessive size')
            data.extend(old[:n])
            data.extend(z.read(item))
        require(sha(data)==m['mesh'],'Reconstructed geometry differs')
        walk=b''.join((z.read('layout-0'),text[1],z.read('layout-2'),
                       base64.b64encode(zlib.compress(data,6)),z.read('layout-3')))
        files={key:z.read(key) for key in LOCAL}
        files[MAP]=walk
    return files,m['zlib']


def restore(root,path):
    if path.is_symlink() or path.exists():raise FileExistsError(path)
    r,key=receipt(root)
    files,version=expand(root,key)
    for k,v in files.items():
        require(sha(v)==r['assets'][k]['sha256'],f'{k} differs. Original zlib {version}')
    with zipfile.ZipFile(path,'x') as out:
        for k in r['assets']:
            store(out,k,files[k] if k in files else (root/SAME[k]).read_bytes())
    with zipfile.ZipFile(path) as z:check(z,r)
    actual=digest(path)
    print('Verified 10 files',path.name,path.stat().st_size,actual)
    if actual!=r['sha256']:
        raise ValueError(f'Content matched, container differed. Original zlib {version}')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['save','restore'])
    p.add_argument('root',type=Path)
    p.add_argument('archive',type=Path)
    o=p.parse_args()
    (save if o.action=='save' else restore)(o.root,o.archive)
