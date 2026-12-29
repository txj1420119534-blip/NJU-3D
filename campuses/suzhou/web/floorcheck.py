"""Independent image-region check of the offline MoonPass WebGL render."""
from pathlib import Path
import argparse
import json

import numpy as np
from PIL import Image


def check(root):
    log=json.loads((root/'proof.json').read_text())
    assert log['ok'] and not log['network'] and not log['issues']
    assert log['part'] in ('floor','floor-touch')
    samples={q['name']:q for q in log['screens']}
    assert all(q['mode']=='fly' and not q['error'] for q in samples.values())
    on=samples['screen']
    for key in ('eye','offset','width','height','triangles'):
        assert samples['matte'][key]==on[key]
    assert not samples['matte']['mirror']
    assert on['mirror']['kind']==19 and on['mirror']['z']==0
    assert samples['daylight']['mirror']['kind']==19
    assert samples['pond']['mirror']['kind']==9 and samples['pond']['mirror']['z']==.108
    images=[Image.open(root/(name+'.png')).convert('RGB') for name in ('matte','screen')]
    a,b=[np.array(x,dtype=np.int16) for x in images]
    h,w=a.shape[:2]
    diff=np.max(np.abs(a-b),axis=2)

    def region(x,y,X,Y):
        delta=diff[round(h*y):round(h*Y),round(w*x):round(w*X)]
        return {'pixels':int(delta.size),'changed':int((delta>=4).sum()),
                'fraction':round(float(np.mean(delta>=4)),5),
                'mean_peak_channel':round(float(delta.mean()),3)}
    top=region(.10,.18,.92,.43)
    ground=region(.35,.57,.65,.678)
    assert top['fraction']<.005 and ground['fraction']>.55
    return dict(browser=log['browser'],size=[w,h],above=top,ground=ground),images


def main(args):
    data={}
    panels=[]
    for key in ('floor','floor-touch'):
        data[key],pair=check(args.root/key)
        panels.extend(pair)
    print(json.dumps(data,indent=2))
    if args.sheet:
        # Bottom row also shows the detailed shader and return to water.
        panels.extend(Image.open(args.root/'floor-touch'/(key+'.png')).convert('RGB')
                      for key in ('daylight','pond'))
        out=Image.new('RGB',(1126,935),'#f3f3f2')
        for i,(x,y,w,h) in enumerate([(0,0,561,351),(565,0,561,351),
                                      (1,355,278,580),(283,355,278,580),
                                      (565,355,278,580),(847,355,278,580)]):
            out.paste(panels[i].resize((w,h),Image.Resampling.LANCZOS),(x,y))
        with args.sheet.open('xb') as f:out.save(f,'JPEG',quality=91,subsampling=0,optimize=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('root',type=Path)
    ap.add_argument('--sheet',type=Path)
    main(ap.parse_args())
