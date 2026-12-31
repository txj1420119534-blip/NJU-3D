"""Synthetic round trips through the encoder, browser decoder and bpy decoder.

First run with the modelling Python to create fixtures in a new directory.
Run with the Blender Python and --read on that directory. No campus file
is required for the positive and negative tests.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import zlib

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def require(ok,reason):
    if not ok:raise ValueError(reason)


def rejects(fn,reason):
    try:fn()
    except ValueError:print('rejected',reason)
    else:raise ValueError('unexpected acceptance '+reason)


def make(root):
    from refine_picks import encode
    from pick import packed,SAMPLE
    root.mkdir()
    views={}
    old={}
    for number,far in enumerate([4.,33.,151.,387.,12900.]):
        w,h=72,25
        key='TEST'+str(number)
        a=np.zeros((h,w),SAMPLE)
        a['id']=a['see']=1
        a['z']=a['back']=np.geomspace(.2,far,w*h).reshape(a.shape)
        a[0,1]=(0,0,0,0)
        a[0,2]=(1,1.,1,np.nextafter(np.float32(1),np.float32(2)))
        a[0,3]=(1,2.,2,2.000001)
        a[0,4]=(2,1.5,0,0)
        a[0,5]=(2,.9,1,far-.005)
        a[0,6]=(1,1.5,2,1.5)
        a[0,7]=(1,2.5,2,2.499999)
        a[0,8]=(1,far-.0001,1,far)
        if far>100:
            # Force both sides of a shared fine-grid endpoint.
            _,v=packed(a)
            join=v['base_m']*math.exp(v['step']*65533.5)
            below=np.nextafter(np.float32(join),np.float32(0))
            above=np.nextafter(np.float32(join),np.float32(far))
            a[0,9]=(1,below,1,above)
        raw,previous=packed(a)
        previous.update(width=w,height=h,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                        basis=[[4,3,2],[-.5,.2,-1],[1/w,0,0],[0,-1/w,0]])
        stream,v=encode(a,previous,raw)
        flags=v['precision']
        require(flags['restored'] and v['raw_secondary']==v['secondary'] and
                flags['exact']>=3 and flags['forward_bound_m']==.005,'lost layer')
        require(bool(flags['front'])==(far>100),'wrong threshold')
        require(v['quantisation_m']<=.005,'forward error')
        old[key]=previous
        views[key]=v
        (root/(key+'.z')).write_bytes(stream)
        (root/(key+'.f32')).write_bytes(a.tobytes())
        if number==4:
            a['id'][0,6]=2
            rejects(lambda:encode(a,previous,raw),'changed ray')
            a['id'][0,6]=1
            rejects(lambda:encode(a,{**previous,'step':.001},raw),'stale metadata')
            rejects(lambda:encode(a,previous,zlib.compress(b'x')),'truncated map')
    parts=[dict(first=1,count=2,label='test',key='test',owners=[])]
    (root/'index.json').write_text(json.dumps(dict(frames=views,parts=parts,old=old))+'\n')
    print('created',len(views),'views')


def verify(root):
    from relocate import decode
    src=json.loads((root/'index.json').read_text())
    count=0
    for name,v in src['frames'].items():
        get=decode(root,name,v)
        a=np.fromfile(root/(name+'.f32'),dtype='u4,f4,u4,f4').reshape(v['height'],v['width'])
        for (y,x),row in np.ndenumerate(a):
            for face in [False,True]:
                k=2*int(face)
                if row[k]==0:
                    try:get([x,y],face)
                    except ValueError:continue
                    raise ValueError('accepted sky')
                ident,p,depth,dual,bound=get([x,y],face,True)
                require(row[k]==ident and dual==(row[0]!=row[2] or row[1]!=row[3]),'ID')
                fwd=float(row[k+1])
                error=abs(fwd-depth)
                require(error<=.005 and error*math.dist(p,v['basis'][0])/depth<=bound+1.e-12,
                        (name,x,y,error,bound))
                count+=1
    require(count>17000,'insufficient samples')
    for field,value in [('codec','x'),('divisions',0),('exact',0),('first_code',65537)]:
        bad={**v,'precision':{**v['precision'],field:value}}
        rejects(lambda:decode(root,name,bad),field)
    rejects(lambda:decode(root,name,src['old'][name]),'wrong revision')
    rejects(lambda:get([-1,2],False),'off screen')
    print('read',count,'hits in Blender Python')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path',type=Path)
    ap.add_argument('--read',action='store_true')
    args=ap.parse_args()
    (verify if args.read else make)(args.path)
