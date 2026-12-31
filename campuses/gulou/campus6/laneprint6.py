"""Native 3840×1620 film print. The end card projects the actual bicycle."""
import sys,argparse,json
from pathlib import Path
from math import sin,cos
import numpy as np
from PIL import Image,ImageDraw,ImageCms,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lane6 import rd,sha,WIDTH,HEIGHT,FPS,CUTS,FIRST,detailed,load_rig
from lanemix6 import TAIL,STOP
from credits6 import FONTS
from edit6 import project,gather

PAPER=(234,223,199)
EMBER=(242,168,96)
DIM=(137,164,149)
D=2


def picture(edit,rider):
    model=load_rig(rider)
    m,v,b,t,c,poses=model
    if not detailed(*model) or m['rider']!=edit['rider'] or not m.get('drive',{}).get('pivots'):
        raise ValueError('Close-up bike required')
    # The rider is off the bicycle on the card. Use the real leg phase
    # and chain position at the centre of the low tracking shot.
    frame=120+FIRST-m['rollin']
    xf=poses[frame].astype(float)
    p=np.einsum('kij,kj->ki',xf[b,:,:3],v)+xf[b,:,3]
    p=(p-xf[0,:,3])@xf[0,:,:3]
    a=.076
    z=-p[:,0]*sin(a)+p[:,1]*cos(a)
    x=p[:,0]*cos(a)+p[:,1]*sin(a)
    h=p[:,2]-.063*z
    pts=np.stack((2792.+951.*x,1293.-951.*h),axis=-1)*D
    take=(b[t[:,0]]<6)|(b[t[:,0]]>=21)
    faces=t[take]
    ids=b[faces[:,0]]
    # Flat copperplate tones on a dark ground. Sort the actual surfaces
    # by mean transverse coordinate for this orthographic illustration.
    tri=p[faces]
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1.e-14)
    beam=np.abs(normals@np.array([-.36,-.58,.731]))
    color=c[take]**.4545
    light=color@np.array([.226,.691,.083])
    patina=np.array([92,150,146])
    copper=np.array([237,164,92])
    paint=(color[:,2]>1.24*color[:,0])
    orange=(color[:,0]>1.38*color[:,2])|(ids>=21)
    leaf=np.where(paint[:,None],patina,np.where(orange[:,None],copper,np.array(PAPER)))
    strength=np.minimum(1.,(.39+light*.77)*(.497+.547*beam))
    strength[paint|orange]=.56+.44*beam[paint|orange]
    glints=np.clip(leaf*strength[:,None],0,255).astype('B')
    base=(11,28,29)
    im=Image.new('RGB',(WIDTH*D,HEIGHT*D),base)
    pen=ImageDraw.Draw(im)
    def text(x,y,label,px,ink,serif=False,space=0):
        font=ImageFont.truetype(str(FONTS/('Noto'+('Serif' if serif else 'Sans')+'CJK-Regular.ttc')),
                                D*px,index=2)
        pos=D*x
        for char in label:
            pen.text((int(pos),y*D),char,font=font,anchor='ls',fill=ink)
            pos+=font.getlength(char)+space*D
        if pos>im.width-120*D:raise ValueError('Credit outside picture')
    pen.line((1855*D,1294*D,3715*D,1294*D),fill=(57,78,73),width=D*2)
    order=np.argsort(z[faces].mean(axis=1),kind='stable')[::-1]
    polygons=np.rint(pts[faces]).astype(int).reshape(-1,6)
    for k in order:pen.polygon(polygons[k].tolist(),fill=tuple(glints[k]))
    text(222,425,'南京大学   ·   鼓楼校区',61,EMBER,False,11.5)
    text(209,828,edit['title'],248,PAPER,True,37.)
    text(221,1021,'梧桐树下的秋日清晨',64,DIM,True,8.4)
    text(219,1389,'NJU-3D    /    GULOU     06',42,EMBER,False,4)
    text(219,1467,'© OpenStreetMap contributors     ·     openstreetmap.org/copyright     ·     ODbL 1.0',38,DIM)
    return im.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)


def assemble(o):
    edit=rd(o.cut/'edit.json')
    sweep=rd(o.cut/'sweep.json')
    if (edit['hash']!=sha(o.cut/'camera.txt') or sweep['poses_sha256']!=edit['hash']
        or sweep['measurements_sha256']!=sha(o.cut/'rays.csv') or sweep['failures']
        or edit['rider']!=sha(o.rider) or edit['clock_start']!=FIRST or edit['fps']!=FPS
        or edit['resolution']!=[WIDTH,HEIGHT] or edit['frames']!=STOP
        or [(s['name'],s['title'],s['frames']) for s in edit['shots']]!=CUTS):
        raise ValueError('Source alignment')
    card=picture(edit,o.rider)
    if o.card.exists():
        with Image.open(o.card) as check:
            if check.size!=card.size or check.tobytes()!=card.tobytes():raise ValueError('Different card')
    else:
        icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        with o.card.open('xb') as f:card.save(f,format='PNG',icc_profile=icc)
    print('Road card',sha(o.card),flush=True)
    if o.card_only:return
    if not (o.out and o.score and o.folders):raise ValueError('Preview needs soundtrack and shots')
    if o.out.suffix!='.mp4' or o.out.exists() or o.out.with_suffix('.json').exists():
        raise ValueError('A new MP4 name is required')
    clips,doc,n=gather(o.folders,o.cut,len(CUTS),size=[WIDTH,HEIGHT])
    recording=rd(o.score.with_suffix('.json'))
    if (n!=STOP or doc!=edit or recording['rider']!=edit['rider']
        or recording['route']!=edit['route']):raise ValueError('Music or edit')
    source=clips[1][1]['source']['inputs']
    opening=source.copy()
    if o.gate_retake:
        from stripe6 import setup,checklog
        exe,plan,stage=o.gate_retake
        if 'paint' in source or sha(stage/'survey.geo')!=source['geometry']:
            raise ValueError('Retake must use the base geometry')
        opening['camera']=sha(exe)
        setup(plan,stage,{},exe,opening,source['geometry'])
        clip,meta=clips[0]
        checklog(clip.parent/meta['log'],opening['paint'])
    checks=dict(track=edit['hash'],check=sha(o.cut/'sweep.json'),geometry=sweep['geometry_sha256'],
                rider=edit['rider'],leaves=edit['leaves'],route=edit['route'],rig=edit['rig'])
    if any(source[k]!=v for k,v in checks.items()):raise ValueError('Camera or motion input')
    from stockcheck6 import checklog as check_surface
    for i,(clip,meta) in enumerate(clips):
        r=meta['source']
        check_surface(clip.parent/meta['log'],r['inputs'])
        if (r['inputs']!=(source if i else opening) or r['settings']['passes']<3 or r['shutter_degrees']!=136
            or r['settings']['size']!=[WIDTH,HEIGHT] or meta['field_sha256']!=source['field']):
            raise ValueError('Mixed rolls')
    work=o.out.with_suffix('.work')
    work.mkdir()
    project(o,clips,edit,n,work,size=[WIDTH,HEIGHT],tail=TAIL,
            title='骑过中大路 · 南京大学鼓楼校区',
            chapters={k:t for k,t,_ in CUTS},
            introduction='三维建模与合成音效。人物、车、天气均为情景设计。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['cut','rider','card']:p.add_argument(k,type=Path)
    p.add_argument('--card-only',action='store_true')
    p.add_argument('--folders',nargs='+',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--score',type=Path)
    p.add_argument('--gate-retake',nargs=3,type=Path,metavar=('CAMERA','PLAN','STAGE'))
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--preset',default='medium')
    p.add_argument('--crf',type=float,default=16.5)
    assemble(p.parse_args())
