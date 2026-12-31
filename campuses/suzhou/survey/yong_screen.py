"""Audit both full sets and compare the windows at the original pixel pitch."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import map_coordinates

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from facade_pairs import Image,LIT,digest,read,write,require,audit,publish
from yong_views import cameras,loggia_views
from yong_zoom import cameras as zoom,BOX
import yong_camera as pose
import yong_fit as table

MESH=('e22977ed6ce76ed603373e189cca5ed72b5df14ce9d3cde94224266e88b31765',
      'ec1673f14c248d6cfcf581e0ac7c61438d65361906e1ba7091182b5a8389ee29')
PACKET='4a21c2d2f707cb98639eb34a52f03b91aa849fbb330c10421db09f3a03b721ee'
VIEWS=[
    ('YongFront',None,'甲栋    左侧竖窗从首个居住层起，十列阳台逐层交错，顶部是百叶。'),
    ('YongStepsB',None,'乙栋    从西端斜看上部，竖窗退到墙后，亮边来自层间的小横梁。'),
    ('YongShade',None,'丙栋    沿墙面向西看，栏板在窄口，门窗在阳台深处。'),
    ('YongTurn',None,'甲栋    在取件点前仰看，保留原有入口、店招和底层橱窗。')]


def crop_gate(crop,site,expected):
    row=read(crop/'heads.json')
    path=crop/'heads'
    run=read(path/'run.json')
    views,size=zoom('heads',site)
    require(row['assembly']==expected['assembly'] and row['gate']==expected['gate'] and
            row['poses']==views and row['size']==size and run['frames']==list(views) and
            [run['width'],run['height']]==size and run['spp']==36 and not run['motion'] and
            [run[k] for k in ('sun','ambient','exposure')]==list(LIT),'zoom proof')
    names={'run.json','layout.txt','camera.txt'}|{k+'.jpg' for k in views}
    require(set(row['pictures'])==names and set(run['rgb24_sha256'])==set(views) and
            row['pictures']['layout.txt']==expected['pictures']['layout.txt'],'geometry')
    for name in sorted(names):
        require(digest(path/name)==row['pictures'][name],name)
        if name.endswith('.jpg'):
            with Image.open(path/name) as p:
                require(list(p.size)==size and p.mode=='RGB','zoom image')
                p.verify()


def gray(path):
    with Image.open(path) as im:
        return np.array(im.convert('L'),dtype=float)


def sample(picture,points,offset=(0.,0.)):
    xy=points-.5-np.array(offset)
    require((xy>=0).all() and (xy+1<np.array(picture.shape[::-1])).all(),'measured area')
    return map_coordinates(picture,xy.T[::-1],order=1)


def probe(q,i,k,record,reference,images,scale):
    # Limit measurements to shared visible openings. Probe luminance inside
    # the upper part and on its lintel. For photos use the two roof corners
    # to compensate for estimated camera and footprint drift. The renderer
    # has the original global projection. Do not warp or alter the pictures.
    r,j,left,right,top=np.array(record['headers']).T
    x=(left+right)*(.5/scale)
    y=top/scale
    centres=np.column_stack([x,y])
    dx=np.linspace(-.64,.64,7)
    dv=np.array([-.81,-.61,-.41,.32,.52,.72])
    offsets=np.stack(np.meshgrid(dx,dv),axis=2)
    samples=(centres[:,None,None,:]+offsets).reshape(-1,2)
    projected=pose.screen(q,[pose.xyz(k,*uv) for uv in samples])
    result=[]
    if reference is not None:
        pts=pose.transform(pose.plane(q,i,k),samples)
        result.append(sample(reference,pts))
    result.extend(sample(pic,projected,loc) for pic,loc in images)
    values=np.array(result).reshape(len(result),len(x),2,-1).mean(3)
    light,shadow=values.transpose(2,0,1)
    return np.stack([light,shadow,light-shadow],axis=2)


def roughness(q,images):
    # Compare horizontal and vertical second differences on the service
    # grilles. Keep real slats, shadows, highlights and JPEG filtering in
    # the statistic. This is a texture diagnostic, not an estimate of noise.
    x,y,w,h=BOX
    a,b=[pic[y:y+h,x:x+w] if loc==(0,0) else pic for pic,loc in images[-2:]]
    require(a.shape==b.shape==(h,w),'registered crop')
    rows=[]
    for k in range(3):
        for j in range(10):
            u=table.FIRST[k]+j*table.PITCH-table.OFFSET
            uv=np.array([[u+dx,v] for dx in (-.81,.81) for v in (1.,2.17)])
            points=pose.screen(q,[pose.xyz(k,*p) for p in uv])-[x,y]
            # Inscribed rectangle. Order is TL, BL, TR, BR.
            l,t=np.ceil([max(points[:2,0]),max(points[::2,1])]).astype(int)
            r,f=np.floor([min(points[2:,0]),min(points[1::2,1])]).astype(int)
            require(0<l<r-1<w-1 and 0<t<f-1<h-1,'vent interior')
            def residual(pic):
                p=pic[t:f,l:r]
                h0=pic[t:f,l-1:r-1]+pic[t:f,l+1:r+1]
                v0=pic[t-1:f-1,l:r]+pic[t+1:f+1,l:r]
                return np.abs(p-.25*(h0+v0)).ravel()
            rows.append(np.stack([residual(a),residual(b)],axis=1))
    return np.concatenate(rows)


def measure(folders,crop,photos):
    data=read(table.REF)
    require(digest(table.REF)==table.SHA and data['scale']==20,'reading table')
    rows=[]
    vents=[]
    groups={}
    for name,frame in data['frames'].items():
        source=None
        if photos is not None:
            path=photos/('F-'+name+'.jpg')
            require(digest(path)==frame['hash'],'local photo')
            source=gray(path)
        q,_=pose.solve(int(name))
        key='Yong'+name+'.jpg'
        images=[(gray(f/'bend'/key),(0,0)) for f in folders]
        images.append((gray(crop/'heads'/key),BOX[:2]))
        for k,block in enumerate(frame['blocks']):
            obs=probe(q,int(name),k,block,source,images,data['scale'])
            groups[name+'-'+str(k)]=obs.mean(1).round(4).tolist()
            rows.append(obs)
        vents.append(roughness(q,images))
    z=np.concatenate(rows,axis=1)
    require(z.shape==(3+int(photos is not None),244,3),'joint coverage')
    v=np.concatenate(vents)
    result=dict(sample=table.SHA,labels=(['F'] if photos else [])+['before','after','36'],
                points=244,levels=['lintel','opening','difference'],blocks=groups,
                overall=z.mean(1).round(4).tolist(),brighter_lintel=(z[:,:,2]>0).sum(1).tolist(),
                vent_pixels=len(v),vent_residual=v.mean(0).round(4).tolist())
    if photos:
        d=z[1:]-z[0]
        result['mean_absolute_differences']=abs(d).mean(1).round(4).tolist()
    return result

def make(site,before,after,left,right,crop,out,photos):
    bend=(before,after)
    court=(left,right)
    a,b=audit(bend,'bend',cameras('bend',site),MESH,False)
    records=audit(court,'court',cameras('court',site),MESH,False)
    require(b['assembly']['exchange']==PACKET and len(records[1]['poses'])==10 and
            a['gate']['script']==digest(Path(loggia_views.hinge_light.__file__)) and
            all(r['assembly']==s['assembly'] and r['gate']==s['gate']
                for r,s in zip((a,b),records,strict=True)),'both sets')
    crop_gate(crop,site,b)
    result=measure(bend,crop,photos)
    result['proofs']=[digest(d/(key+'.json')) for d,key in
                      zip([*bend,*court,crop],['bend','bend','court','court','heads'],strict=True)]
    publish(court,'court',records,
            ('原版    竖窗缺失，各层同向','修订    三栋分别定轴，十排错开'),
            VIEWS,'勇园    /    临河三栋的南立面',
            '首层以上改造。两版共用相机与日光。洞口按两帧航拍估计，'
            '栏板、百叶、阳台深度和遮挡处为推定。','yong-front.jpg',out)
    write(out/'measure.json',result)
    require(read(out/'measure.json')==result,'result')
    print(result,flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','before','after','left','right','crop','out'):
        cli.add_argument(k,type=Path)
    cli.add_argument('--photos',type=Path,help='optional local F-52.jpg and F-53.jpg')
    make(**vars(cli.parse_args()))
