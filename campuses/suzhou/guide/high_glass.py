"""Apply one reversible clarity override to a packaged WebGL gallery.

This does not edit any SJ01 mesh file. Only the 8 vertices of the north
pane acquire the RGBA of the clear southern one. Rebuild both index slices
from the source packing rules, including all six area cutoffs.
"""
from argparse import ArgumentParser
import base64
import gzip
from hashlib import sha256
from io import BytesIO
import json
import mmap
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE))
from high_tours import WEB,require,MODEL
from high_pack import NAME,FIRST,LAST,SCENE,read,write,digest
from pack import draw_data,tri,KINDS,THRESHOLDS,terse
from geometry import read_model,NAMES

TAG=b'<script id="buffer" type="application/octet-stream">'
KEY='ridge_high'
NORTH=69
SOUTH=24


def one_glass(p,blocks,palette,start,forward):
    v,f,mat,w=blocks
    require((p['key'],len(v),len(f),len(w))==(KEY,3976,2982,1),'source')
    def band(i):
        return slice(i*6,(i+1)*6)
    def pane(i):
        return slice(i*8,(i+1)*8)
    a,b=pane(SOUTH),pane(NORTH)
    require((mat[band(SOUTH)]==NAMES.index('clear')).all()
            and (mat[band(NORTH)]==NAMES.index('graphite')).all(),'pane assignments')
    require(np.array_equal(v[a][:,[0,2]],v[b][:,[0,2]]) and
            abs(v[b,1].min()+21.896)<1.e-5 and abs(v[b,1].max()+21.811)<1.e-5
            and set(f[band(NORTH)].flat)==set(range(b.start,b.stop)),'pane limits')
    t=tri(f)
    def encode(ma):
        raw=BytesIO()
        colors=np.r_[ma,ma[f[:,2]!=f[:,3]]]
        spec=draw_data(raw,p,v,t,colors,w,palette)
        spec['offset']+=start
        spec['poses']+=start
        return spec,raw.getvalue()
    amended=mat.copy()
    amended[band(NORTH)]=NAMES.index('clear')
    original=encode(mat)
    new=encode(amended)
    piece,buf=original
    changed,alt=new
    require(len(buf)==len(alt) and
            dict(piece,slices=changed['slices'])==changed and piece['n']==len(v)
            and piece['idx']==2 and piece['instances']==1,'reindexed vertices')
    n=piece['n']*16
    stop=n+piece['bytes']
    require(buf[stop:]==alt[stop:],'placement')
    v1,v2=[np.frombuffer(x[:n],'u1').reshape(-1,16) for x in (buf,alt)]
    require(np.array_equal(v1[:,:12],v2[:,:12]) and
            np.array_equal(np.flatnonzero((v1!=v2).any(axis=1)),np.arange(b.start,b.stop)) and
            np.array_equal(v1[a,12:],v2[b,12:]),'vertex colour override')
    def faces(meta,binary,lod):
        arrays=[]
        for at,counts in meta['slices']:
            arrays.append(np.frombuffer(binary,'<u2',counts[lod],n+at).reshape(-1,3))
        xyz=np.vstack(arrays)
        # Compare ordered corners within each triangle, including duplicates.
        order=np.lexsort(xyz[:,::-1].T)
        return xyz[order]
    totals=[]
    for i in range(len(THRESHOLDS)):
        left=faces(piece,buf,i)
        right=faces(changed,alt,i)
        require(np.array_equal(left,right),('geometry drift',i))
        totals.append(len(left))
    require(totals[0]==len(t) and piece['slices'][1][1][0]+36==changed['slices'][1][1][0],
            'full detail')
    return (original,new,totals) if forward else (new,original,totals)


def data(m):
    k=m.find(FIRST)
    i=m.find(b'>',k)+1
    j=m.find(LAST,i)
    b=m.find(TAG,j)+len(TAG)
    e=m.find(LAST,b)
    require(0<k<i<j<b<e and m.find(TAG,e)<0,'envelope')
    meta=json.loads(m[i:j])
    require(meta['materials']==KINDS and meta['model']==MODEL and len(meta['indoor'])==17,'viewer')
    raw=gzip.decompress(base64.b64decode(m[b:e],validate=True))
    require(len(raw)==meta['bytes'],'payload')
    return meta,raw,j,b,e


def revise(site,before,after,check=False):
    require(digest(site/'mesh.bin')==MODEL and digest(site/'campus.json')==SCENE,'site')
    d,stream=read_model(site)
    pal=np.array([[int(c[j:j+2],16) for j in (0,2,4)]+
                  [KINDS.index(k if k in ('terrazzo','veilglass','perforated','taihu','silver_frit') else t)]
                  for k,c,r,t in d['materials']],dtype='u1')
    p=next(p for p in d['parts'] if p['key']==KEY)
    with before.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        meta,raw,j,b,e=data(m)
        [item]=[v for v in meta['parts'] if v['key']==KEY]
        a=item['offset']
        (old,x),(new,y),levels=one_glass(p,stream(p),pal,a,True)
        z=a+len(x)
        require(old==item and raw[a:z]==x,'unexpected source pane')
        token=terse(item).encode()
        require(m[:j].count(token)==1,'catalog reference')
        head=m[:b].replace(token,terse(new).encode())
        tail=m[e:]
        if not check:
            patched=raw[:a]+y+raw[z:]
            with after.open('xb') as g:
                g.write(head)
                g.write(base64.b64encode(gzip.compress(patched,compresslevel=6,mtime=0)))
                g.write(tail)
            del patched
        source=sha256(m).hexdigest()
    with after.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        revised,body,j,b,e=data(m)
        require(m[:b]==head and m[e:]==tail,'application or metadata')
        out=dict(meta,parts=[new if v['key']==KEY else v for v in meta['parts']])
        require(revised==out and body[a:z]==y and raw[:a]==body[:a] and raw[z:]==body[z:],
                'unrelated data changed')
        require(sha256(body[:a]+x+body[z:]).digest()==sha256(raw).digest(),'recovery')
        return dict(previous=source,viewer=sha256(m).hexdigest(),bytes=len(m),
                    original=sha256(raw).hexdigest(),packed=sha256(body).hexdigest(),
                    component=KEY,solid=NORTH,changed_vertices=8,levels=levels,
                    old_slices=old['slices'],new_slices=new['slices'],script=digest(Path(__file__)))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','parent','out'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--verify',action='store_true')
    a=cli.parse_args()
    parent=read(a.parent/'checked.json')
    if not a.verify:
        a.out.mkdir()
    patch=revise(a.site,a.parent/NAME,a.out/NAME,a.verify)
    require(parent['viewer']==patch['previous'],'parent')
    doc=dict(parent,viewer=patch['viewer'],bytes=patch['bytes'],glass=patch)
    file=a.out/'checked.json'
    if not a.verify:
        write(file,doc)
    require(doc==read(file),'catalog')
    print(doc['viewer'],patch['levels'])
