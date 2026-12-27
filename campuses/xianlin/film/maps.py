"""Mipmapped CC0 material maps and high dynamic range skies for the CPU pass."""
import argparse
from pathlib import Path
import struct
import sys

import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
from cache import MANIFEST, assets


def atlas(path, target):
    names = [name for name,data in MANIFEST.items() if any('_diff_' in k for k in data['files'])]
    cv2.setNumThreads(1)
    with target.open('xb') as out:
        out.write(struct.pack('<8sI',b'XLmaps01',len(names)+1))
        for name in names+['cover']:
            if name=='cover':
                img = Path(__file__).resolve().parents[1]/'survey/context/cover.png'
                colour = cv2.cvtColor(cv2.imread(str(img)),cv2.COLOR_BGR2RGB)
                normal = np.full_like(colour,128)
                rough = np.full(colour.shape[:2],211,dtype='uint8')
            else:
                def read(role):
                    f = next(k for k in MANIFEST[name]['files'] if '_'+role+'_' in k)
                    return cv2.cvtColor(cv2.imread(str(path/f)),cv2.COLOR_BGR2RGB)
                colour, normal, rough = read('diff'),read('nor_gl'),read('rough')[:,:,0]
            h,w = rough.shape
            size = min(2048,2**round(np.log2(w)))
            if (h,w)!=(size,size):
                colour,normal,rough = [cv2.resize(v,(size,size),interpolation=cv2.INTER_AREA)
                                       for v in (colour,normal,rough)]
            tex = np.concatenate([colour,normal,rough[:,:,None],np.zeros((size,size,1),np.uint8)],axis=2)
            out.write(struct.pack('<I',size))
            while True:
                tex.tofile(out)
                if size==1:
                    break
                size //= 2
                # Filter in (approximate) linear radiance, not display RGB.
                next_level = np.empty((size,size,8),np.uint8)
                rgb = (tex[:,:,:3].astype('f')/255.)**2.2
                rgb = cv2.resize(rgb,(size,size),interpolation=cv2.INTER_AREA)
                next_level[:,:,:3] = np.rint(np.clip(rgb,0.,1.)**(1/2.2)*255).astype('B')
                next_level[:,:,3:7] = cv2.resize(tex[:,:,3:7],(size,size),interpolation=cv2.INTER_AREA)
                next_level[:,:,7] = 0
                tex = next_level
        for name in ('kloofendal_48d_partly_cloudy','qwantani_late_afternoon','qwantani_sunset'):
            p = path/(name+'_puresky_2k.hdr')
            a = cv2.imread(str(p),cv2.IMREAD_UNCHANGED)[:,:,::-1]
            if a.shape!=(1024,2048,3) or not np.isfinite(a).all():
                raise ValueError(p)
            y,x = np.unravel_index(a.sum(axis=2).argmax(),a.shape[:2])
            # Let the local analytic sun replace the spike captured by the HDRI.
            out.write(struct.pack('<ff',(x+.5)/2048,(y+.5)/1024))
            np.ascontiguousarray(np.minimum(a,8.),dtype='<f4').tofile(out)
    print('Material atlas',len(names),'surfaces, cover map and three skies',target.stat().st_size)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('maps',type=Path)
    p.add_argument('output',type=Path)
    args = p.parse_args()
    assets(args.maps)
    atlas(args.maps,args.output)
