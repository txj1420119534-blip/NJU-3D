"""Reopen both 75-page editions, inspect links, reproject and compare all spreads.

Use the same interpreter as journal6 plus PyMuPDF. Does not contact hosts.
JSON only records counts, hashes and display differences. No local paths.
"""
import argparse,csv,hashlib,json,re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
import fitz
from PIL import Image,ImageChops,ImageStat

ROOT=Path(__file__).resolve().parent
PARTS=[1,2,3,4,34,40,51,54,67,74]


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def frame(x):
    return f'{x//1440:02d}:{x//24%60:02d}:{x%24:02d}'


def terms(i):
    if i['kind']==fitz.LINK_URI:
        u=urlsplit(i['uri'])
        if u.scheme!='https' or not u.hostname or u.username is not None or u.password is not None:
            raise ValueError('Non-public link')
        return i['uri']
    if i['kind']==fitz.LINK_GOTO:return int(i['page'])+1
    if i['kind']==fitz.LINK_NAMED:return int(i['page'])
    raise ValueError(('Unexpected PDF action',i['kind']))


def check(doc,file,cut):
    toc=doc.get_toc()
    if (len(doc)!=75 or doc.needs_pass or doc.is_repaired or len(toc)!=19 or
        [i for depth,_,i in toc if depth==1]!=PARTS or doc.embfile_count()):
        raise ValueError('Expected the complete film album')
    out=[]
    hosts=Counter()
    links=0
    images=set()
    printed=0
    foreign=[]
    for i,p in enumerate(doc,1):
        if not (p.rect==fitz.Rect(0,0,1024,576)):raise ValueError(('Unexpected crop',i))
        full=p.get_text()
        if not full.strip() or any(c in full for c in '\0□�'):raise ValueError(('Type',i))
        if i!=1 and ('/workspace/' in full or '/dev/shm/' in full):raise ValueError('Private path')
        route=[]
        for a in p.get_links():
            if not p.rect.contains(a['from']):raise ValueError(('Button outside page',i))
            v=terms(a)
            route.append(v)
            if isinstance(v,int):
                if not 1<=v<=75:raise ValueError(('Destination',i,v))
                links+=1
            else:hosts[urlsplit(v).hostname]+=1
        seen=p.get_images()
        printed+=len(seen)
        for ob in seen:images.add(ob[0])
        if 34<=i<=39:
            if len(seen)!=2:raise ValueError('Missing site photograph')
            foreign.extend(x for x in route if isinstance(x,str))
        if 54<=i<=66:
            if len(seen)!=4:raise ValueError(('Contact sheet',i))
            for shot in cut['shots'][(i-54)*4:(i-53)*4]:
                if shot['title'] not in full or frame(shot['first']) not in full:
                    raise ValueError((i,'Shot missing or re-timed',shot['name']))
        out.append((full,route))
    with (ROOT/'photographs6.csv').open(encoding='utf8',newline='') as f:
        for row in csv.DictReader(f):
            if row['page'] not in foreign or row['terms'] not in foreign:
                raise ValueError(('Attribution',row['ref']))
    if ([x for x in out[1][1] if isinstance(x,int)][:8]!=PARTS[2:] or out[33][1].count(67)!=2 or
        out[66][1].count(34)!=2 or links!=199 or sum(hosts.values())!=172 or
        printed!=132 or not 110<=len(images)<=132):raise ValueError('Incomplete pages or links')
    report=dict(name=file.name,sha256=sha(file),bytes=file.stat().st_size,pages=len(doc),
                bookmarks=len(toc),internal=links,https=sum(hosts.values()),hosts=dict(hosts),
                images=printed,distinct=len(images))
    return report,out


def display(p):
    buf=p.get_pixmap(matrix=fitz.Matrix(1,1),colorspace=fitz.csRGB,alpha=False)
    im=Image.frombytes('RGB',(buf.width,buf.height),buf.samples)
    if max(ImageStat.Stat(im).stddev)<12.:raise ValueError(('Blank page',p.number+1))
    return im


def run(o):
    if o.out.exists():raise FileExistsError(o.out)
    take=json.loads((o.take/'edit.json').read_text(encoding='utf8'))
    if take['frames']!=5742 or len(take['shots'])!=52 or take['hash']!=sha(o.take/'camera.txt'):
        raise ValueError('Unexpected film edition')
    with fitz.open(o.volume) as a,fitz.open(o.reader) as b:
        full,one=check(a,o.volume,take)
        reader,two=check(b,o.reader,take)
        if one!=two or a.get_toc()!=b.get_toc():raise ValueError('Different text or links')
        tables=[]
        for n,(p,q) in enumerate(zip(a,b,strict=True),1):
            x,y=display(p),display(q)
            error=ImageStat.Stat(ImageChops.difference(x,y))
            mean=round(sum(error.mean)/3,4)
            tiles=max(sum(ImageStat.Stat(ImageChops.difference(
                x.crop((i,j,i+256,j+144)),y.crop((i,j,i+256,j+144)))).mean)/3
                for i in range(0,1024,256) for j in range(0,576,144))
            if mean>8 or tiles>16:raise ValueError(('Inspect mismatch',n,mean,tiles))
            tables.append(dict(page=n,mae=mean,max_tile_mean=round(tiles,4)))
    receipt=dict(volume=full,reader=reader,cut=take['hash'],size=[1024,576],compare=tables)
    with o.out.open('x',encoding='utf8') as f:json.dump(receipt,f,indent=1,allow_nan=False)
    print(full,reader)
    for key in ('mae','max_tile_mean'):print(key,max(tables,key=lambda v:v[key]))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for a in ['take','volume','reader','out']:parser.add_argument(a,type=Path)
    run(parser.parse_args())
