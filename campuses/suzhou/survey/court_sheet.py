"""Compare eleven views of the west court and print five matched pairs."""
from argparse import ArgumentParser
from pathlib import Path
import sys

from PIL import Image,ImageDraw
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'guide')]
from court_views import cameras,digest,read,write,require,LIT
from paired import text,plate,WINE,TEAL,PAGE,MUTED

MESH=('fe9234236786d7d6ab0bd9b622ce148f177d966463e851af56f310ef558c0d8e',
      '22f74a31eb15f7b95a89ea8d570621d662a59d93b5b0c010e916aa71246e7e9f')
GATE='2a0e4417f8fd7d04433a69fb283ed5644714b358ddf1b852aab838a74a2ee222'
PICKS=[('SlitA20','沿西窗向北看，楼板退到窗下，树冠露出。'),
       ('WestDown','二层俯视，近处横栏后方是挑空和首层天井。'),
       ('WestLobby','从首层看回天井，横向通路从画面左侧经过。'),
       ('WestPass','从西廊另一端绕回，隔着玻璃能看见庭树。'),
       ('WestTurn','从草坡回望北段，横挡改为连续弧栏，外侧为金属檐面。')]


def check(root,key,mesh):
    doc=root/(key+'.json')
    v=read(doc)
    poses,size=cameras(key)
    require(v['assembly']['mesh']==mesh and v['gate']['after']==GATE and
            v['poses']==poses and v['size']==size,'model and poses')
    files=v['pictures']
    names=set(['camera.txt','layout.txt','run.json',*(s+'.jpg' for s in poses)])
    p=root/key
    require(names==set(files) and all(files[k]==digest(p/k) for k in names),'render digest')
    run=read(p/'run.json')
    require([run['width'],run['height']]==size and run['frames']==list(poses)
            and [run[k] for k in ('sun','ambient','exposure')]==list(LIT)
            and run['spp']==4 and run['motion'] is False,'render settings')
    images={}
    for name in poses:
        with Image.open(p/(name+'.jpg')) as src:
            require(list(src.size)==size and src.mode=='RGB','image size')
            images[name]=src.copy()
    return images,v,dict(report=digest(doc),camera=files['camera.txt'],
                         shots={k:files[k+'.jpg'] for k in poses},
                         layout=files['layout.txt'],renderer=v['gate']['renderer'])


def compare(roots):
    result={}
    images={}
    for side,paths in enumerate(roots):
        key=('exterior','court')[side]
        a,u,i=check(paths[0],key,MESH[0])
        b,v,j=check(paths[1],key,MESH[1])
        require(i['camera']==j['camera'] and u['gate']==v['gate'] and
                i['layout']!=j['layout'],'common gate')
        delta={}
        for name,img in a.items():
            other=b[name]
            d=np.max(np.abs(np.array(img,'i2')-np.array(other)),axis=2)
            delta[name]=int((d>12).sum())
            require(delta[name]>0,'same image')
            images[name]=(img,other)
        result[key]=dict(before=i,after=j,changed_gt12=delta)
    for tag in ('before','after'):
        require(result['exterior'][tag]['layout']==result['court'][tag]['layout'],'scene layout')
    return result,images


def sheet(images,out):
    width=680
    height=[round(width*images[k][0].height/images[k][0].width) for k,_ in PICKS]
    total=134+sum(height)+len(PICKS)*58+43
    im=Image.new('RGB',(1436,total),PAGE)
    g=ImageDraw.Draw(im)
    text(g,28,38,'南雍楼   /   西窗下的天井',35,WINE,True)
    text(g,1408,38,'苏州校区      01     /     05 组同机位复拍',20,MUTED,anchor='rm')
    g.line((28,74,1408,74),fill='#cfcabf',width=2)
    text(g,28,105,'改动前    连续楼板与直角栏杆',24,WINE,True)
    text(g,728,105,'改动后    退窗、挑空与弧形栏杆',24,TEAL,True)
    y=134
    for (k,label),h in zip(PICKS,height,strict=True):
        for j,img in enumerate(images[k]):
            im.paste(img.resize((width,h),Image.Resampling.LANCZOS),(28+j*700,y))
        y+=h
        text(g,28,y+24,k,20,TEAL,True)
        text(g,177,y+24,label,21)
        y+=58
    g.line((28,y,1408,y),fill='#cfcabf',width=2)
    text(g,28,y+21,'每对共用相机、光照与渲染程序。均为三维重建，尺寸及构造可修订。',17,MUTED)
    shot=plate(im,out/'hill-court.jpg')
    shot['size']=list(shot['size'])
    return shot


def make(before,after,first,last,out):
    result,images=compare(((first,last),(before,after)))
    out.mkdir()
    p=sheet(images,out)
    doc=dict(mesh=list(MESH),spp=4,light=list(LIT),picture=p,compare=result,
             script=digest(Path(__file__)))
    write(out/'hill-court.json',doc)
    require(read(out/'hill-court.json')==doc,'readback')
    print('court',p,digest(out/'hill-court.json'),flush=True)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for k in 'before after first last out'.split():parser.add_argument(k,type=Path)
    make(**vars(parser.parse_args()))
