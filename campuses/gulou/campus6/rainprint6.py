"""Exhibit the nine night negatives and a typographic end card.

The chart on the right is a top-down plot of the lighting design, in
register with the nine actual camera trajectories. All positions in metres.
"""
from pathlib import Path
from math import sin,cos
import sys,json,argparse
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rainmusic6 import verify,DURATIONS
from credits6 import D,W,H,face
from edit6 import gather,project,rd
from travelling6 import digest


def drawing(edit,stage,cut,look):
    info=rd(look/'source.json')
    p=stage/'survey.geo'
    if (digest(p)!=info['source'] or digest(cut/'camera.txt')!=edit['hash']
            or digest(look/'lamps.txt')!=info['fixtures']):
        raise ValueError('Card geometry')
    lights=np.loadtxt(look/'lamps.txt')
    if lights.shape!=(info['lights'],11):raise ValueError('Light sheet')
    poses=np.loadtxt(cut/'camera.txt')
    alpha=.163
    orient=np.array([[cos(alpha),sin(alpha)],[-sin(alpha),cos(alpha)]])
    def local(positions):
        a=positions[:,:2].copy()
        a[:,1]+=130.
        a[:,0]+=9.
        return a@orient.T
    # Equal scale, also for the nine broken camera lines.
    a=local(lights)
    b=local(poses)
    z=np.concatenate([a,b])
    x0,y0=(z.min(0)+z.max(0))*.5
    scale=min(765/np.ptp(z[:,0]),686/np.ptp(z[:,1]))
    def pts(v):
        return [(round((1516.+scale*(x-x0))*D),round((436.-scale*(y-y0))*D)) for x,y in v]
    base=Image.new('RGB',(W*D,H*D),'#0c1826')
    field=Image.new('RGB',base.size)
    g=ImageDraw.Draw(field)
    def dot(canvas,xy,rgb,r):
        x,y=xy
        r=round(r*D)
        canvas.ellipse((x-r,y-r,x+r,y+r),rgb)
    centers=pts(a)
    for i,xy in enumerate(centers):
        dot(g,xy,(182,136,83) if i<info['road'] else (227,138,58),3.75)
    # Point-spread only in the schematic. No raster from the film is used.
    z=np.asarray(base,dtype='f')
    for r,e in [(14,.83),(4.62,.51)]:
        z+=np.asarray(field.filter(ImageFilter.GaussianBlur(r*D)),dtype='f')*e
    paper=Image.fromarray(np.clip(z,0,255).astype('uint8'))
    g=ImageDraw.Draw(paper)
    for i,xy in enumerate(centers):
        dot(g,xy,'#eac292' if i<info['road'] else '#ffebbb',1.43 if i<info['road'] else 1.16)
    cams=pts(b)
    for j,s in enumerate(edit['shots']):
        path=cams[s['first']:s['stop']]
        g.line(path,fill='#bad5d7',width=D*2)
        x,y=path[0]
        rad=D*6
        g.ellipse((x-rad,y-rad,x+rad,y+rad),outline='#b5ebef',width=D)
    def label(x,y,text,size,color,serif=False,spacing=0):
        font=face(size,serif,False)
        at=x*D
        for ch in text:
            g.text((round(at),y*D),ch,font=font,fill=color,anchor='ls')
            at+=font.getlength(ch)+spacing*D
        if at>1024*D:raise ValueError(('Measure',text,at/D))
    gold='#dbb385';ivory='#f9eed7';blue='#b4c9d6'
    label(172,149,'南京大学   /   鼓楼校区',28,gold,True,4)
    label(159,378,'雨歇',186,ivory,True,51)
    label(177,460,'AFTER THE RAIN',28,gold,False,10)
    g.line((172*D,518*D,812*D,518*D),fill='#4b5967',width=D)
    label(171,589,'三维重建第六稿   /   暮色短片',32,ivory,True,2)
    label(172,650,'灯光、雨后天气和声音为艺术创作。',24,blue)
    label(172,692,'右图为场景灯位和摄影机轨迹。',22,blue)
    label(172,786,'© OpenStreetMap contributors   ·   openstreetmap.org/copyright   ·   ODbL 1.0',19,blue)
    return paper.resize((W,H),Image.Resampling.LANCZOS)


def card(o,edit):
    im=drawing(edit,o.stage,o.cut,o.look)
    o.card.parent.mkdir(parents=True,exist_ok=True)
    if o.card.exists():
        with Image.open(o.card) as old:
            if im.size!=old.size or im.tobytes()!=old.convert('RGB').tobytes():
                raise ValueError('Existing card differs from print')
    else:
        with o.card.open('xb') as f:im.save(f,format='PNG')
    print('Card',o.card,digest(o.card),flush=True)


def assemble(o):
    edit=verify(o.cut)
    card(o,edit)
    if o.card_only:return
    if not o.score or not o.folders or not o.out:raise ValueError('Score, negatives and destination')
    if o.out.suffix!='.mp4' or o.out.exists() or o.out.with_suffix('.json').exists():
        raise ValueError('New MP4 expected')
    take,info,count=gather(o.folders,o.cut,len(DURATIONS))
    if edit!=info or count!=864:raise ValueError('Incorrect edit')
    expected=rd(o.look/'source.json')
    sweep=rd(o.cut/'sweep.json')
    if (sweep['failures'] or sweep['poses_sha256']!=edit['hash'] or
            sweep['measurements_sha256']!=digest(o.cut/'rays.csv') or
            sweep['geometry_sha256']!=expected['source']):raise ValueError('Camera suite')
    start=take[0][1]['source']['inputs']
    if (start['geometry']!=expected['source'] or start['fixtures']!=expected['fixtures']
            or start['rooms']!=expected['panes'] or start['path']!=edit['hash']
            or start['check']!=digest(o.cut/'sweep.json') or start['rig']!=edit['rig']
            or start['materials']!=digest(o.stage/'survey.parts.json')
            or start['emulsion']!=digest(o.stage/'film.bin')
            or start['lighting']!=digest(o.stage/'front.light')):raise ValueError('Wrong light table')
    for _,record in take:
        sig=record['source']['inputs']
        if sig!=start:raise ValueError('Changed sky, camera, or geometry between shots')
        if record['source']['settings']['passes']<2:raise ValueError('Insufficient samples')
    if rd(o.score.with_suffix('.json'))['title']!='雨歇':raise ValueError('Sound negative')
    scratch=o.out.with_suffix('.work')
    scratch.mkdir(exist_ok=False,parents=True)
    project(o,take,edit,count,scratch,chapters={s['name']:s['title'] for s in edit['shots']},
            title='雨歇 · 南京大学鼓楼校区',introduction='灯光、雨后天气和声音为艺术创作。建筑细部含推定。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['stage','cut','look','card']:p.add_argument(key,type=Path)
    p.add_argument('--score',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--folders',nargs='+',type=Path)
    p.add_argument('--card-only',action='store_true')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--preset',default='slow')
    p.add_argument('--crf',type=float,default=16.87)
    assemble(p.parse_args())
