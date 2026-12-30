"""Photograph the separate real-geometry mid-summer trial with a fresh light."""

from pathlib import Path
import argparse,json,sys,hashlib,time,subprocess,os,csv
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest

# Solar azimuth (west of facade normal pointing into the lawn), elevation,
# direct colour multiplier, diffuse strength, haze, EV, warm bias, saturation.
PLATES={
    'edge':(95.,17.5,3.46,.277,.83,-.103,-.073,1.02),
    'cross':(116.,24.5,2.91,.255,.77,-.15,-.018,1.006),
    'rim':(263.,18.5,3.13,.302,.74,-.076,.014,1.024),
    'veil':(80.,20.2,3.9,.39,1.23,-.11,-.081,1.11),
    'pearl':(98.,17.5,4.72,.544,.85,.20,-.191,1.11),
    'shade':(91.,15.32,4.74,.607,.82,.11,-.21,1.15),
    'west':(108.,16.37,4.57,.596,.8,.196,-.187,1.093),
    'leaves':(86.,19.8,5.24,.539,1.17,.233,-.155,1.057),
    'cloud':(102.77,17.38,4.97,.506,.847,.146,-.119,1.035),
    'late':(96.35,15.1,4.62,.545,.827,.213,-.104,1.02),
    'amber':(82.45,17.43,4.93,.576,.855,.143,-.057,1.018),
    'window':(99.7,19.85,4.13,.566,.887,.091,-.185,1.032),
    # First two directions from sunpatch6, and a warmer evening trial.
    'stripe':(87.2,21.7,3.88,.482,.847,.055,-.089,.994),
    'linden':(88.4,18.4,4.826,.552,.876,.154,-.066,1.008),
    'slant':(86.,21.15,3.53,.512,.84,.185,-.092,.988),
    'dapple':(86.7,20.86,3.82,.567,.836,.164,-.078,1.011),
    'verge':(88.34,21.02,3.76,.573,.865,.165,-.077,1.008),
    'cypress':(89.04,20.98,5.36,.584,.799,.182,-.051,1.04),
    'leader':(94.21,20.64,5.55,.573,.794,.16,-.046,1.039),
    'slate':(91.78,19.22,5.82,.566,.808,.171,-.056,1.044),
    'ceramic':(98.56,18.23,5.49,.521,.775,.209,-.018,1.023),
    'canopy':(97.1,20.45,5.63,.572,.765,.194,-.033,1.018),
    'flush':(94.54,21.38,5.28,.548,.712,.209,-.024,1.009),
    'still':(90.31,21.33,5.38,.537,.719,.186,-.048,1.021),
    'arc':(96.22,19.86,5.32,.561,.729,.179,-.048,1.024),
}


def expose(o):
    b=o.layer
    meta=json.loads((b/'summer.json').read_text())
    import bed6
    bed6.verify(b,meta)
    source=dict(inputs=digest(b/'summer.json'),renderer=digest(o.renderer),detail=digest(o.stage/'film.bin'))
    for path,attr in [(o.stage/'survey.geo','source'),(b/'survey.geo','layer'),
                      (b/'survey.parts.json','index'),(b/'trees.txt','planting')]:
        source[attr]=digest(path)
        if meta[attr]!=source[attr]:raise ValueError('The planting plan or the drawing changed')
    if not meta['full'] and not o.proof:raise ValueError('Low density foreground')
    if o.width%4 or not 320<=o.width<=5120 or not 1<=o.passes<=256:raise ValueError('Camera')
    if not o.proof and (o.width<1600 or o.passes<12):raise ValueError('Proof only')
    if len(set(o.only))!=len(o.only):raise ValueError('Duplicate weather name')
    w=o.width;h=w*3//4
    o.dest.mkdir(parents=True,exist_ok=False)
    lines=o.dest/'lenses.txt'
    pics=[]
    with lines.open('x') as f:
        for key in o.only:
            r=PLATES[key]
            pose=meta['pose'].split()
            pose[8:11]=list(map(str,r[5:]))
            view=' '.join(pose)
            f.write(view+'\n'+' '.join(map(str,r[:5]))+(' varnish' if o.varnish else '')+'\n')
            pics.append(dict(name=key,title='北园夏景试拍',photo='W47',scene=source,
                width=w,height=h,passes=o.passes,view=view,lights=list(r[:5]),proof=o.proof))
            if o.varnish:pics[-1]['finish']='varnish'
    start=time.monotonic()
    with (o.dest/'render.log').open('xb') as log,subprocess.Popen(
            [o.renderer.resolve(),o.stage,b,lines,str(w),str(h),str(o.passes)],stdout=subprocess.PIPE,stderr=log) as p:
        for record in pics:
            pixels=p.stdout.read(w*h*3)
            if len(pixels)!=3*w*h:raise ValueError('Incomplete frame')
            img=o.dest/(record['name']+'.png')
            with img.open('xb') as file:
                Image.frombytes('RGB',(w,h),pixels).save(file,format='PNG',compress_level=4)
            with Image.open(img) as test:
                if test.size!=(w,h) or test.tobytes()!=pixels:raise ValueError('Pixel change')
            stop=time.monotonic()
            record.update(file=img.name,pixel_sha256=hashlib.sha256(pixels).hexdigest(),bytes=img.stat().st_size,
                          sha256=digest(img),elapsed=round(stop-start,3))
            start=stop
            with img.with_suffix('.json').open('x',encoding='utf8') as f:
                json.dump(record,f,indent=2,ensure_ascii=False,allow_nan=False)
            print(img.name,record['bytes'],record['elapsed'],record['sha256'],flush=True)
        if p.stdout.read(1) or p.wait():raise ValueError('Summer exposure failed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('stage','layer','renderer','dest'):parser.add_argument(k,type=Path)
    parser.add_argument('--only',nargs='+',choices=list(PLATES),default=['edge','cross','rim'])
    parser.add_argument('--width',type=int,default=960)
    parser.add_argument('--passes',type=int,default=4)
    parser.add_argument('--proof',action='store_true')
    parser.add_argument('--varnish',action='store_true',help='Use the second sky, leaf pigments and lacquer reflections')
    expose(parser.parse_args())
