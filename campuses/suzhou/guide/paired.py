"""Keep a pair of annotated walk views tied to the recorded 3D cameras."""
from functools import lru_cache
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'film')]
from level import require,digest,load as read
from frame import prepare
from stops import face,DARK,PAGE,WINE,MUTED

TEAL='#086654'
BRICK='#993f29'
LINE='#d9d9ce'
LIGHT='#f0f0e8'


@lru_cache
def font(size,strong):
    return face('Noto Sans CJK SC'+(':style=Bold' if strong else ''),size)


def text(g,x,y,value,size,colour=DARK,bold=False,max_width=None,anchor='lm'):
    f=font(size,bold)
    if max_width:
        require(g.textlength(value,font=f)<=max_width,('label width',value))
    g.text((x,y),value,font=f,anchor=anchor,fill=colour)


def plate(im,p):
    with p.open('xb') as f:
        im.save(f,format='JPEG',quality=88,optimize=True,subsampling=0)
    with Image.open(p) as saved:
        require(saved.size==im.size and saved.mode=='RGB','plate format')
        saved.load()
    return dict(file=p.name,sha256=digest(p),bytes=p.stat().st_size,size=im.size)


def renders(site,tool,source,report,subfolder,shape,shots):
    # The derived camera-only JSON must leave every material, definition,
    # instance, source mesh and renderer setting unchanged.
    record=read(source/report)
    views=source/'views'
    base=source/subfolder
    model=read(site/'campus.json')
    require(record['scene']==digest(site/'campus.json') and
            record['model']==digest(site/'mesh.bin')==digest(base/'mesh.bin') and
            record['renderer']==digest(tool) and record['cameras']==shots,'geometry, render or cameras')
    content=dict(cameras=shots,materials=model['materials'],parts=model['parts'])
    require(read(base/'campus.json')==content,'auxiliary scene')
    with TemporaryDirectory() as d:
        layout=Path(d)/'layout.txt'
        prepare(base,layout,content)
        require(digest(layout)==digest(views/'layout.txt'),'render layout')
    run=read(views/'run.json')
    require(digest(views/'run.json')==record.get('run',record.get('shots')),'camera report')
    hashes=run['rgb24_sha256']
    settings=dict(source_sha256=digest(base/'campus.json'),width=shape[0],height=shape[1],
                  frames=list(shots),spp=9,motion=False,threads=1,sun=1.,ambient=1.,exposure=1.,
                  stills='jpg',crf=None,rgb24_sha256=hashes)
    require(run==settings and set(hashes)==set(shots) and
            all(re.fullmatch('[0-9a-f]{64}',v) for v in hashes.values()),'image identities')
    expected=np.array([[*v['eye'],*v['target'],v['lens'],0] for v in shots.values()])
    require(np.array_equal(expected,np.loadtxt(views/'camera.txt')),'camera list')
    captures={}
    for key in shots:
        require(re.fullmatch('[A-Za-z]+',key),'invalid camera key')
        path=views/(key+'.jpg')
        require(not path.is_symlink(),'missing frame')
        with Image.open(path) as frame:
            require(frame.mode=='RGB' and frame.size==shape and frame.format=='JPEG','sensor')
            image=frame.copy()
        y=np.asarray(image.convert('L'))
        require(y.std()>5 and np.ptp(y)>30,'unexposed image')
        captures[key]=image
    meta=dict(render=digest(source/report),tool=digest(tool),layout=digest(views/'layout.txt'),
              run=digest(views/'run.json'),cameras=digest(views/'camera.txt'),
              images={k:digest(views/(k+'.jpg')) for k in shots},rgb=hashes)
    require(len(set(meta['images'].values()))==len(shots),'repeated JPEG')
    return captures,meta
