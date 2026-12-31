"""Pull the neighbouring frames at a large matched light residual for review."""
import argparse
from pathlib import Path
import sys
from PIL import Image,ImageCms

sys.path.insert(0,str(Path(__file__).resolve().parent))
from duet6 import arguments,matched,fetch,SIZE,rd,digest


def printout(o):
    if o.out.exists():raise FileExistsError(o.out)
    src,dst,edit,n=matched(o)
    data=rd(o.audit)
    if n!=data['frames'] or data['track']!=edit['hash']:raise ValueError('Input films')
    ratio=SIZE[0]/data['measurement'][0]
    icc=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    o.out.mkdir()
    w,h=432,238
    for j,((old,_),(new,_)) in enumerate(zip(src,dst,strict=True)):
        shot=data['shots'][j]
        name=shot['name']
        if shot['old_sha256']!=digest(old) or shot['new_sha256']!=digest(new):
            raise ValueError('Timing receipt')
        frame=shot[o.find]['frame']
        clip=frame-shot['first']
        rec=shot['measurements'][clip-1]
        if rec['frame']!=frame:raise ValueError('Frame alignment')
        x,y=[round((q+.5)*ratio-.5) for q in rec['where']]
        left=min(max(0,x-w//2),SIZE[0]-w)
        top=min(max(0,y-h//2),SIZE[1]-h)
        proof=Image.new('RGB',(3*w+6,2*h+3),'#101615')
        for i,path in enumerate([old,new]):
            for k in range(3):
                im=fetch(path,clip+k-1,SIZE)
                proof.paste(im.crop((left,top,left+w,top+h)),((w+3)*k,(h+3)*i))
                if k==1:
                    im.thumbnail((1296,547),Image.Resampling.LANCZOS)
                    with (o.out/(name+('-A' if i==0 else '-B')+'.jpg')).open('xb') as f:
                        im.save(f,'JPEG',quality=92,subsampling=0,icc_profile=icc)
        with (o.out/(name+'.jpg')).open('xb') as f:
            proof.save(f,'JPEG',quality=96,subsampling=0,icc_profile=icc)
        print(name,frame,left,top,w,h,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    arguments(p)
    p.add_argument('audit',type=Path)
    p.add_argument('--find',choices=['change','new','old'],default='change')
    printout(p.parse_args())
