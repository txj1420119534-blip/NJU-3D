"""The twenty-one south panes as seen from the stair.

Use the same camera, nearest-hit world test and 7 px median on all six
frames. Keep the two later views separate. Report only aggregate colour
errors, not the reference material. No inference of absolute reflectance.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import crest_site as crest
from crest_site import read,write,digest,require,coat
from crest_views import fit,shots,PICKS,LIT
import finite
import geometry as geom


def grid(c):
    x,y,z,az,el,fp,bank=c
    a,b,r=np.deg2rad([az+np.rad2deg(geom.AXIS),el,bank])
    normal=np.array([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)])
    right=np.array([np.sin(a),-np.cos(a),0.])
    up=np.cross(right,normal)
    eye=np.array([*geom.wing(x,y),z])
    px=np.array([(u,v) for v in range(44,313,15) for u in range(594,955,15)])
    u=right*np.cos(r)+up*np.sin(r)
    v=right*np.sin(r)-up*np.cos(r)
    rays=(px[:,0,None]-480)*u+(px[:,1,None]-270)*v+fp*normal
    return eye,px,eye+rays*(31/np.linalg.norm(rays,axis=1)[:,None])


def selection(site,work):
    data,get=crest.source(site,work)
    positions=fit()['views']
    rows={i:grid(positions[i-1]['pose']) for i in PICKS}
    pts=np.vstack([a for eye,px,tips in rows.values() for a in (eye[None],tips)])
    tree=finite.SegmentTree(data,get,pts,False)
    v,f,m,t=get(coat.KEY)
    active=[i for i,h in enumerate(m) if data['materials'][h][0]==coat.TINT]
    require(active==list(range(580,601)),'panes')
    co=finite.transform(v.astype(float),t[0])[f]
    normal=np.cross(co[:,1]-co[:,0],co[:,2]-co[:,0])
    selected={}
    controls={}
    for i,(eye,px,tips) in rows.items():
        points=[]
        top=[]
        for (x,y),tip in zip(px,tips,strict=True):
            h=tree.cast(eye,tip,0.)
            if not h or h['key']!=coat.KEY:continue
            face=h['face']
            if np.dot(tip-eye,normal[face])>=0:continue
            if face in active:
                require(h['material']==coat.TINT,'material')
                points.append([int(x),int(y),int(face)])
            elif h['material']=='veilglass' and v[f[face],2].max()>=13.344:
                top.append([int(x),int(y),int(face)])
        print(i,'lower and upper exterior readings',len(points),len(top),flush=True)
        selected[str(i)]=points
        controls[str(i)]=top
    return dict(panes=selected,neighbours=controls,mesh=read(work/'assembly.json')['mesh'],
                script=digest(Path(__file__)),cast=digest(Path(finite.__file__)))


def image(path):
    with Image.open(path) as im:
        require(im.size==(960,540) and im.mode=='RGB','gate')
        return np.asarray(im,dtype=float)


def sample(arrays,points):
    return np.array([[np.median(a[y-3:y+4,x-3:x+4],(0,1)) for a in arrays]
                     for x,y,face in points],float).reshape((-1,3,3))


def compare(block):
    if not len(block):return dict(count=0)
    err=np.abs(block[:,1:,:]-block[:,:1,:])
    return dict(count=len(block),median_rgb=np.median(block,axis=0).tolist(),
                mae=err.mean((0,2)).round(4).tolist(),
                green_mae=err[:,:,1].mean(0).round(4).tolist(),
                improves=int((err[:,1].mean(1)<err[:,0].mean(1)).sum()))


def census(site,work,output):
    doc=selection(site,work)
    write(output,doc)
    require(doc==read(output),'grid')
    print(digest(output))


def check(file,old,new,references,output):
    doc=read(file)
    require(doc['script']==digest(Path(__file__)) and doc['cast']==digest(Path(finite.__file__)),
            'repeat grid with same script')
    versions=[old,new]
    views=json.loads(json.dumps(shots('full')[0],allow_nan=False))
    data=[read(folder/'review.json') for folder in versions]
    require(data[0]['mode']=='revised' and data[1]['mode']=='full'
            and data[1]['sha256']==doc['mesh'],'stages')
    for block,folder in zip(data,versions):
        poses=read(folder/'poses.json')
        run=read(folder/'views'/'run.json')
        require(list(LIT)==block['light'] and digest(folder/'poses.json')==block['poses']
                and digest(folder/'views'/'run.json')==block['images']['run.json']
                and all(views[k]==poses[k] for k in ('Rise%02d'%i for i in PICKS))
                and tuple(run[k] for k in ('sun','ambient','exposure'))==tuple(LIT)
                and run['spp']==9 and run['width']==960 and run['height']==540,'pose and light')
        for i in PICKS:
            name=f'Rise{i:02}.jpg'
            require(block['images'][name]==digest(folder/'views'/name),'image')
    summary={}
    for group in ('panes','neighbours'):
        stacks=[]
        for i in PICKS:
            frames=[image(references/f'F{i:02}.jpg')]
            frames.extend(image(folder/'views'/f'Rise{i:02}.jpg') for folder in versions)
            stacks.append(sample(frames,doc[group][str(i)]))
        summary[group]=dict(by_frame={str(i):compare(s) for i,s in zip(PICKS,stacks,strict=True)},
                            first=compare(np.vstack(stacks[:4])),
                            last=compare(np.vstack(stacks[4:])))
        print(group,summary[group]['first'],summary[group]['last'])
    result=dict(summary=summary,grid=digest(file),script=doc['script'],
                shots=[digest(folder/'review.json') for folder in versions],
                models=[v['sha256'] for v in data],
                references={str(i):digest(references/f'F{i:02}.jpg') for i in PICKS})
    write(output,result)
    require(result==read(output),'readback')
    print(digest(output))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='task',required=True)
    for task,keys in [('census','site work output'),('check','file old new references output')]:
        c=sub.add_parser(task)
        for key in keys.split():c.add_argument(key,type=Path)
    args=vars(cli.parse_args())
    run=args.pop('task')
    (census if run=='census' else check)(**args)
