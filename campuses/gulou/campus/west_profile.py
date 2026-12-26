"""Compare the visible roofline to the original NJU Archives elevations.

Only numerical residuals for fixed images are public. The optional graphic
contains archive material and belongs in the private research folder.
"""
import argparse
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw

# Wall faces at y=308 on the supplied 10651 line drawings. Pixel coordinates
# use image edges as origin. Datum is the middle of each thick grade line.
# The rear wall projects above the lower grade, assumed at -1.59 m.
DRAWINGS={
    'west_front': ('a05.png',(1031,448),85,953,399.5,0.),
    'west_reverse': ('a06.png',(1080,457),97,987,430.,-1.59),
}
LENGTH=56.96


def profile(mask,mid,scale,z0):
    start,stop=np.flatnonzero(mask.any(axis=0))[[0,-1]]
    u=np.arange(start,stop+1)
    if not mask[:,u].any(axis=0).all():
        raise ValueError('Discontinuous roofline')
    return (u+.5-mid)/scale,(z0-mask[:,u].argmax(axis=0))/scale


def measure(name,folder,photos,graphic):
    file,size,left,right,grade,z=DRAWINGS[name]
    ref=Image.open(photos/file).convert('L')
    if ref.size!=size:
        raise ValueError('Expected original archive drawing, no cropping')
    im=Image.open(folder/(name+'.png'))
    cam=json.loads((folder/(name+'.json')).read_text())['pose']
    if cam['projection']!='ORTHO' or cam['fit']!='HORIZONTAL' or any(cam['shift']):
        raise ValueError('Use unshifted horizontal orthographic projection')
    scale=(right-left)/LENGTH
    mid=(right+left)/2
    z0=grade+z*scale
    rx,ry=profile(np.asarray(ref)[:round(.60*ref.height)]<92,mid,scale,z0)
    density=im.width/cam['scale']
    mx,my=profile(np.asarray(im.getchannel('A'))>=128,im.width/2,density,
                  im.height/2+cam['matrix'][2][3]*density)
    # Uniform stations span only the common wall width, excluding overhangs.
    x=np.linspace(-LENGTH/2,LENGTH/2,1001)
    d=np.abs(np.interp(x,mx,my)-np.interp(x,rx,ry))
    if graphic:
        img=ref.convert('RGB')
        draw=ImageDraw.Draw(img)
        draw.line([(mid+u*scale,z0-v*scale) for u,v in zip(mx,my)],fill='#c34430',width=3)
        with (graphic/(name+'-private.png')).open('xb') as f:
            img.save(f,format='PNG')
    values=dict(drawing_px_per_model_m=scale,model_px_per_m=density,
                abs_mean_m=d.mean(),abs_p90_m=np.quantile(d,.9),abs_max_m=d.max(),
                peak_delta_m=my.max()-ry.max(),
                eave_width_delta_m=(mx[-1]-mx[0])-(rx[-1]-rx[0]))
    return {k:round(float(v),4) for k,v in values.items()}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('renders',type=Path)
    parser.add_argument('photos',type=Path)
    parser.add_argument('result',type=Path)
    parser.add_argument('--private',type=Path)
    args=parser.parse_args()
    if args.private:
        args.private.mkdir(parents=True,exist_ok=True)
    result=dict(source='https://dawww.nju.edu.cn/info/1201/10651.htm',
                units='model metres conditional on a 56.96 m wall, not survey errors',
                samples_per_side=1001)
    for key in DRAWINGS:
        result[key]=measure(key,args.renders,args.photos,args.private)
    with args.result.open('x') as stream:
        json.dump(result,stream,indent=2)
        stream.write('\n')
    print(result)
