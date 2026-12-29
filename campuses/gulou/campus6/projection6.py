"""Lay two model photographs into an emulated slide tray for the auditorium.
No campus photographs are included. The optical axis is defined in hall metres.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from travelling6 import digest

RES=(768,512)


def mounted(file,origin=.5):
    with Image.open(file) as src:
        src=src.convert('RGB')
        w,h=src.size
        if w/h<1.5:raise ValueError('Landscape slide expected')
        left=np.clip(round(w*origin-.75*h),0,w-round(1.5*h))
        crop=src.crop((left,0,left+round(1.5*h),h)).resize(RES,Image.Resampling.LANCZOS)
        return np.asarray(crop,dtype='f')/255.


def load(src,edit,first,second,lamp,out):
    stage=Stage(src)
    metadata=json.loads((edit/'edit.json').read_text())
    poses=edit/'camera.txt'
    if digest(poses)!=metadata['hash'] or digest(src/'rig.json')!=metadata['rig']:
        raise ValueError('Film or camera rig differs')
    shots={t['name']:t for t in metadata['shots']}
    start,end=shots['foyer']['first'],shots['balcony']['stop']
    change=shots['lectern']['first']
    i,=([i for i,q in enumerate(stage.objects) if q[1]=='gulou_bld_chapel_screen_02'])
    p,t,k=stage.geo[stage.ids[i]]
    m=stage.instances[i]
    if len(p)!=4 or len(t)!=2 or np.ptp(p[:,0])>.0001:raise ValueError('Front screen')
    middle=m[:,:3]@p.mean(0)+m[:,3]
    bulb=m[:,:3]@lamp+m[:,3]
    right,up=m[:,1],m[:,2]
    width,height=np.ptp(p,axis=0)[1:]
    if not 1.488<width/height<1.514:raise ValueError('Slide gate')
    # Prints are made from the rendered plates. Preserve a little colour and
    # let the second plate pick up the warm base of the projector.
    images=[]
    for j,srcimg in enumerate((mounted(first),mounted(second,.418))):
        luma=np.einsum('ijk,k->ij',srcimg,np.array([.244,.671,.085],dtype='f'))
        # Keep the corner stone visible on low-gain fabric.
        if j==1:luma=luma*1.35
        tint=np.array([1.142,1.,.853],dtype='f')
        ink=np.clip(srcimg*(.30 if not j else .085)+tint*(.7 if not j else .915)*luma[:,:,None],0,1)
        images.append((.0075+ink**2.18*.679).astype('<f4'))
    out.mkdir(parents=True,exist_ok=False)
    with (out/'slides.bin').open('xb') as b:
        b.write(b'SLIDES06')
        b.write(np.asarray([i,*RES,start,change,end],'<i4').tobytes())
        np.r_[middle,right,up,bulb,width,height].astype('<f4').tofile(b)
        for image in images:image.tofile(b)
    record=dict(first=digest(first),second=digest(second),screen=i,track=digest(poses),
                projection=digest(out/'slides.bin'),start=start,change=change,stop=end,
                bulb=bulb.tolist(),local=lamp,at=middle.tolist(),extent=[float(width),float(height)])
    with (out/'projection.json').open('x') as fd:json.dump(record,fd,indent=1,allow_nan=False)
    print('Slides',i,start,change,end,lamp)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for v in ('assembly','edit','tower','stone','out'):p.add_argument(v,type=Path)
    p.add_argument('--lamp',nargs=3,type=float,required=True)
    a=p.parse_args()
    load(a.assembly,a.edit,a.tower,a.stone,a.lamp,a.out)
