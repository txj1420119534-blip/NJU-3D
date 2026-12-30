"""Audit the wet-lamp transport on paired exposures at the recorded lens.
Do not retouch either print. Compare in display space only to diagnose dots.
"""
from pathlib import Path
import argparse,json,hashlib,sys,math
import numpy as np
from scipy.ndimage import median_filter
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit6 import rd,digest
from develop6 import store

# Pixel rectangles in the 3840 x 2160 exposure, left/top included.
# Left is the wet test area, right the dry or architectural control.
ROIS={'gate':((1125,1621,1320,1946),(1665,605,2469,933),(968,1666)),
      'library':((1751,1632,2073,1902),(1449,867,2277,1144),(1590,1635)),
      'steps':((1587,1974,2018,2157),(433,1540,1063,1851),(1512,1904))}


def meter(im,box):
    pix=np.array(im.crop(box).convert('L'),dtype='f')
    delta=pix-median_filter(pix,3,mode='nearest')
    return dict(mean=round(float(pix.mean()),4),difference_rms=round(float(np.mean(delta**2)**.5),4),
                bright_12=int(np.sum(delta>=12.)),positive_p99=float(np.percentile(delta,99)),
                count=int(pix.size))


def weights(path):
    groups=[]
    for line in path.read_text().splitlines():
        if not line.startswith('Reflected lamps pass '):continue
        row=line.split()
        n=int(row[3])
        if n==1:groups.append([])
        if n!=len(groups[-1])+1:raise ValueError('Unordered lamp passes')
        hits=int(row[5])
        a,b,e=map(float,row[7::2])
        if (not all(map(math.isfinite,(a,b,e))) or hits<1 or a<=0 or b<=0
                or abs(a-b)>2.e-5*a or e>2.e-5):
            raise ValueError(line)
        groups[-1].append((hits,a,b,e))
    return groups


def read(folder,name):
    meta=rd(folder/(name+'.json'))
    f=folder/(name+'.png')
    if f.name!=meta['file'] or meta['sha256']!=digest(f):raise ValueError(f)
    with Image.open(f) as photo:
        if (photo.mode!='RGB' or photo.size!=(meta['width'],meta['height'])
                or hashlib.sha256(photo.tobytes()).hexdigest()!=meta['pixel_sha256']):
            raise ValueError('RGB or size')
        return photo.copy(),meta


def compare(o):
    report={}
    log=o.after/'lens.log'
    groups=weights(log)
    if len(groups)!=3:raise ValueError('Use the gate, library, steps roll')
    w,h=592,248
    plate=Image.new('RGB',(2*w+4,3*h+8),(28,29,29))
    for i,(name,(water,witness,crop)) in enumerate(ROIS.items()):
        a,ma=read(o.before,name)
        b,mb=read(o.after,name)
        n=ma['samples']
        if (ma.keys()!=mb.keys() or ma['source'].keys()!=mb['source'].keys()
             or ma['index']!=i or len(groups[i])!=n
             or any(ma[k]!=mb[k] for k in ma if k not in ('sha256','bytes','pixel_sha256','source','seconds'))
             or any(ma['source'][k]!=mb['source'][k] for k in ma['source'] if k not in ('renderer','views'))):
            raise ValueError('Exposure, camera, plate or lighting differs')
        if a.width%16 or a.width*9!=a.height*16:raise ValueError('Wrong format')
        def scaled(box):return tuple(round(j*a.width/3840.) for j in box)
        loss=np.abs(np.array(a.crop(scaled(witness)),dtype=np.int16)-np.array(b.crop(scaled(witness))))
        m1,m2=[meter(im,scaled(water)) for im in (a,b)]
        if abs(m1['mean']-m2['mean'])>10 or loss.mean()>.3:
            raise ValueError((name,m1,m2,loss.mean()))
        item=dict(width=a.width,passes=n,wet=scaled(water),before=m1,after=m2,
                  control=scaled(witness),max_code_error=int(loss.max()),
                  mean_code_error=float(loss.mean()),different_channels=int(np.count_nonzero(loss)),
                  contacts=sum(r[0] for r in groups[i]),max_relative_error=max(r[3] for r in groups[i]),
                  negatives=[ma['pixel_sha256'],mb['pixel_sha256']])
        if a.size==(3840,2160):
            x,y=crop
            item['detail']=(x,y,x+w,y+h)
            if m2['difference_rms']>=m1['difference_rms'] or m2['bright_12']>=m1['bright_12']:
                raise ValueError(('Bright detail unresolved',item))
            for j,im in enumerate((a,b)):
                plate.paste(im.crop(item['detail']),((w+4)*j,i*(h+4)))
        report[name]=item
        print(name,'lamps',item['contacts'],item['max_relative_error'],'control',loss.max(),round(loss.mean(),6))
        print(m1,m2)
    o.out.mkdir(parents=True)
    if all(r['width']==3840 for r in report.values()):
        target=o.out/'pools.jpg'
        with target.open('xb') as f:plate.save(f,format='JPEG',quality=97,subsampling=0)
    store(o.out/'pools.json',dict(images=report,log=digest(log)))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('before','after','out'):p.add_argument(k,type=Path)
    compare(p.parse_args())
