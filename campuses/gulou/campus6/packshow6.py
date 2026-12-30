"""Embed the distributed screening copies in a portable single HTML file.

Python 3.11 or later, standard library only. Pass Theatre.html, the
directory with its MP4 companions and an unused output name. Requires
no cinematography sources, working copies or application server.
"""
import argparse,base64,hashlib,json,re
from pathlib import Path
from html import escape

MARK=b'<!--GULOU:SCREEN-->'
TAG=rb'<script type="application/json" id="films">(.*?)</script>'


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def copy(record,fd,root):
    key=record['key']
    clip=record['copy']
    if (not re.fullmatch(r'[A-Za-z0-9]+',key) or clip['file']!=key+'.mp4'
        or not (root/clip['file']).is_file()):raise ValueError('Use the matching set of MP4 files')
    file=root/clip['file']
    if file.stat().st_size!=clip['bytes'] or sha(file)!=clip['digest']:
        raise ValueError('Changed clip '+file.name)
    fd.write(f'<script type="application/octet-stream" id="link-{escape(key)}">'.encode('ascii'))
    with file.open('rb') as f:
        while data:=f.read(3*65536):fd.write(base64.b64encode(data))
    fd.write(b'</script>\n')


def check(path,records):
    # Re-open and decode each block. Compare with the MP4 digest from
    # the small release, not merely with a second hash of the HTML.
    with path.open('rb') as f:
        for r in records:
            name=r['key']
            needle=f'id="link-{name}">'.encode()
            while True:
                chunk=f.read(8192)
                n=chunk.find(needle)
                if n>=0:
                    f.seek(n+len(needle)-len(chunk),1)
                    break
                if len(chunk)<8192:raise ValueError('Missing media')
                f.seek(1-len(needle),1)
            md=hashlib.sha256()
            n=4*((r['copy']['bytes']+2)//3)
            while n:
                raw=f.read(min(n,262144))
                if not raw:raise EOFError('Truncated media')
                md.update(base64.b64decode(raw,validate=True))
                n-=len(raw)
            if f.read(9)!=b'</script>' or md.hexdigest()!=r['copy']['digest']:
                raise ValueError('Bad playback data')
            print('Embedded',name,md.hexdigest())


def assemble(template,root,out,locations=None):
    if out.exists() or out.suffix.lower()!='.html':raise FileExistsError('Use a new .html path')
    original=template.read_bytes()
    before,after=original.split(MARK)
    titles=json.loads(re.search(TAG,original,re.DOTALL)[1])
    if len(set(x['key'] for x in titles))!=len(titles):raise ValueError('Duplicate titles')
    def folder(r):
        return (locations or {}).get(r['key'],root)
    for item in titles:
        if not (folder(item)/item['copy']['file']).exists():raise FileNotFoundError('Missing '+item['key'])
    with out.open('xb') as f:
        f.write(before)
        for r in titles:copy(r,f,folder(r))
        f.write(after)
    check(out,titles)
    print(out.name,out.stat().st_size,sha(out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('template','root','out'):p.add_argument(key,type=Path)
    o=p.parse_args()
    assemble(o.template,o.root,o.out)
