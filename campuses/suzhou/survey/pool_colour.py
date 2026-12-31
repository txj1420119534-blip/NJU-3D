"""Measure the same visible parts of the path and grass in three sets.

A photograph, the prior rendering and the adjusted rendering always have
the same footprints. Also report the original pane sample sites, including
any that subsequently disappear behind newly positioned vegetation.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys
from hashlib import sha256

import cv2
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import require,read,digest,write,model
from pool_tree import PARENT,verify
from hill_views import SHA,INDEX,LIT,samples
from stair_measure import proj
from eave_fit import error


def view(folder,packet):
    header=read(folder/'report.json')
    proof=read(packet/'assembly.json')
    require(header['input']==proof['mesh'] and header['scene']==proof['scene']
            and header['gates']==SHA and header['poses']==digest(folder/'lenses.json')
            and header['light']==list(LIT) and header['spp']==4,'camera series')
    for key,want in header['photos'].items():
        require(digest(folder/'views'/key)==want,'modified '+key)
    return header


def positives(v,f,m,index):
    p=v[f[m==index]].astype(float)
    a,b,c=p[:,:3].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    return p[(n[:,2]>0)&(a[:,1]<-62.)]


def raster(faces,cam):
    out=np.zeros((540,960),np.uint8)
    sel=(faces[:,:,1]>cam[1]+1.73).all(1)
    uv=proj(cam[None],faces[sel].reshape(-1,3))[0].reshape(-1,4,2)
    for poly in uv:cv2.fillConvexPoly(out,np.rint(poly-.5).astype('i'),1)
    return out


def region(polygons,cam):
    a,b=[raster(k,cam) for k in polygons]
    stone=cv2.erode(a,np.ones((11,11),np.uint8)).astype(bool)
    lawn=cv2.erode(b*(1-a),np.ones((17,17),np.uint8)).astype(bool)
    lawn[:246]=0
    return dict(stone=stone,lawn=lawn)


def inv(rgb):
    x=(rgb/255)**2.21
    d=np.sqrt((.8*x-1.23)**2+.48*(1-x)*x)
    return 2*x/(d+1.23-.8*x)/LIT[-1]


def srgb(path):
    with Image.open(path) as image:
        require(image.size==(960,540),'raster')
        return np.asarray(image.convert('RGB'),np.int16)


def zone(key,mask,pics):
    def valid(t):
        if key=='stone':return (t.min(axis=2)>96)&(np.ptp(t,axis=2)<54)
        return (t[:,:,1]-t[:,:,0]>4)&(t[:,:,1]-t[:,:,2]>20)
    # Selection uses only the first rendering and photo. Any subsequent
    # color, including a darker result at the same pixel, is counted.
    m=mask&valid(pics[0])&valid(pics[1])
    require(m.sum()>150,('visibility',key))
    channels=[p[m].astype(float) for p in pics]
    med=np.array([np.median(row,axis=0) for row in channels])
    orig=[223,216,205] if key=='stone' else [121,149,66]
    tint=orig*(inv(med[0])/inv(med[1]))**(1/2.2)
    return dict(visible=int(m.sum()),projected=int(mask.sum()),selection=sha256(m).hexdigest(),
                median=med.tolist(),indicative=tint.round(1).tolist(),
                before=error(channels[1],channels[0]),after=error(channels[2],channels[0]))


def boxes(pics,uv):
    x,y=uv.astype(int).T
    a=np.arange(-3,4)
    p,b,c=[np.median(i[y[:,None,None]+a[:,None],x[:,None,None]+a[None,:]],axis=(1,2)) for i in pics]
    return dict(visible=len(p),before=error(b,p),after=error(c,p))


def report(site,previous,folder,before,after,frames,terms,out):
    cv2.setNumThreads(1)
    old=view(before,previous)
    new=view(after,folder)
    require(digest(previous/'campus.json')==PARENT and old['poses']==new['poses'] and
            old['tool']==new['tool'] and old['photos']['camera.txt']==new['photos']['camera.txt'],
            'comparison')
    data,get=model(site,previous)
    v,f,m,t=get('ridge_garden')
    _,edited=verify(site,folder)
    require(all(np.array_equal(k,a) for k,a in zip((v,f,t),
            [edited('ridge_garden')[i] for i in (0,1,3)],strict=True)),'stone moved')
    keys=[row[0] for row in data['materials']]
    polys=[positives(v,f,m,keys.index(k)) for k in ('ivory','lawn')]
    require(list(map(len,polys))==[93,245],'top faces')
    rows=np.load(terms/'terms.npz',allow_pickle=False)['terms']
    source=read(terms/'terms.json')
    require(sha256(rows).hexdigest()==source['data'] and source['gates']==SHA
            and len(rows)==61433,'original sheet set')
    cameras=samples()
    checks={}
    for i in INDEX:
        paths=[frames/f'F{i:02}.jpg']+[k/'views'/f'Lawn{i:02}.jpg' for k in (before,after)]
        pics=[srgb(p) for p in paths]
        rec={k:zone(k,mask,pics) for k,mask in region(polys,cameras[i]).items()}
        rec['panes']=boxes(pics,rows[rows[:,0]==i,1:3])
        checks[i]=rec
        print('F',i,[(k,a['visible'],a['before'][0],a['after'][0]) for k,a in rec.items()],flush=True)
    def summary(k):
        n=sum(r[k]['visible'] for r in checks.values())
        def reduce(side):
            return round(sum(r[k][side][0]*r[k]['visible'] for r in checks.values())/n,4)
        return dict(count=n,before=reduce('before'),after=reduce('after'))
    total={k:summary(k) for k in ('stone','lawn','panes')}
    require(total['panes']['count']==7332,'revisited pixels')
    receipt=dict(prior=digest(before/'report.json'),review=digest(after/'report.json'),
                 frames=checks,totals=total,poses=old['poses'],photo_grid=SHA,
                 keys=['mae','median','bias','abs_p90'],source=source['data'],
                 script=digest(Path(__file__)))
    write(out,receipt)
    print('total',total,digest(out),flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for k in 'site previous folder before after frames terms out'.split():
        parser.add_argument(k,type=Path)
    report(**vars(parser.parse_args()))
