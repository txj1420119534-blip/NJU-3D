"""Compare two 24 Hz exposures of the same bicycle insert on common tracks.

Optical flow only finds coordinates for inspection. It never modifies the film.
The measurement field comes from both takes so the sharper or noisier exposure
cannot gain extra weight by proposing more feature points.
"""
from pathlib import Path
from collections import deque
import argparse,sys,json
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cadence6 import neighbour,luminance,stats
from dailies6 import decode
from edit6 import rd,digest,SIZE

FAR=(1020,8,1200,65)       # above the handlebars, first triplet
CAGE=(931,177,1159,309)    # last basket at the middle frame
SPOKES=(874,496,1214,794)  # wheel centre and crossing wires at the middle frame
LOCATIONS=[(2517,763,0),(2518,763,0),(2519,763,0),(2556,823,140),
           (2556,753,505),(2592,1150,80)]
CROP=(534,139)
W,H=1024,432


def shared(seq):
    a,b,c=[p[0] for p in seq]
    corners=cv2.goodFeaturesToTrack(b,maxCorners=400,qualityLevel=.002,minDistance=10,blockSize=5)
    if corners is None:raise ValueError('Missing texture')
    points=corners[:,0,:].copy()
    left,u=neighbour(b,a,points)
    right,v=neighbour(b,c,points)
    good=u&v&((points>4)&(points<[W-5,H-5])).all(1)
    l,m,r=left[good],points[good],right[good]
    if len(m)<15:raise ValueError('Insufficient common tracks')
    data=[]
    for slot in (1,2):
        g,h,j=(im[slot] for im in seq)
        e=luminance(h,m)-.5*(luminance(g,l)+luminance(j,r))
        data.append(stats(np.abs(e)))
    return dict(count=len(m),before=data[0],after=data[1])


def texture(frame,box):
    a,b,c,d=box
    q=frame[b:d,a:c].astype('f')
    delta=q-cv2.GaussianBlur(q,(5,5),1.0)
    # Spatial residual in the final raster. A loss measured here on sharp
    # wires warrants inspection even if the defocused background is calmer.
    return dict(average=float(np.mean(q)),rms=float(np.sqrt(np.mean(delta**2))),
                p95=float(np.percentile(np.abs(delta),95)))


def text(size):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',size)


def table(record,labels,takes,images,paper):
    w,h=CROP
    board=Image.new('RGB',(2*w+90,158+(h+37)*len(LOCATIONS)),'#101c1c')
    pen=ImageDraw.Draw(board)
    tin='#e7ae6d'
    pen.text((32,23),'06    /    FOCUS      +      APERTURE',fill=tin,font=text(17))
    for k,base in enumerate([32,w+58]):
        pen.text((base,63),f'{labels[k]}   /   {takes[k]} spp    /    24 fps    /    f1.86',font=text(16))
        for i,(frame,x,y) in enumerate(LOCATIONS):
            y0=107+i*(h+37)
            im=images[(k,frame,x,y)]
            if im.size!=CROP:raise ValueError('Wrong crop')
            board.paste(im,(base,y0))
            pen.text((base,y0+h+4),'F%04d   /   x%04d y%03d   /   1:1'%(frame,x,y),fill=tin,font=text(13))
    pen.text((32,board.height-32),'GULOU      /      Geometry from OpenStreetMap contributors   -   openstreetmap.org/copyright',
             fill='#bed1ca',font=text(13))
    with paper.open('xb') as file:board.save(file,format='PNG')
    record.update(image=digest(paper),rects=LOCATIONS,dimensions=CROP)


def measure(o):
    if o.report.exists():raise FileExistsError(o.report)
    files=[o.original,o.test]
    meta=[rd(p.with_suffix('.json')) for p in files]
    src=[k['source'] for k in meta]
    shot=src[0]['shot']
    if (shot!=src[1]['shot'] or shot['name']!='basket' or shot['first']!=2514 or shot['stop']!=2598 or
        src[0]['poses']!=src[1]['poses'] or src[0]['inputs']['geometry']!=src[1]['inputs']['geometry'] or
        any(s['settings']['size']!=SIZE for s in src) or
        any(digest(f)!=m['media']['sha256'] for f,m in zip(files,meta))):
        raise ValueError('Different camera path, geometry or file')
    q=deque(maxlen=3)
    measurements=[]
    sharp=[]
    images={}
    for i,(a,b) in enumerate(zip(decode(files[0],*SIZE),decode(files[1],*SIZE),strict=True),shot['first']):
        for f,x,y in LOCATIONS:
            if f!=i:continue
            for k,z in enumerate((a,b)):
                images[k,f,x,y]=Image.fromarray(z[y:y+CROP[1],x:x+CROP[0]])
        g,h=[cv2.cvtColor(im,cv2.COLOR_RGB2GRAY) for im in (a,b)]
        if i in (2517,2518,2519,2555,2556,2557):
            regions={'leaves':FAR} if i<2530 else {'basket':CAGE,'spokes':SPOKES}
            for name,roi in regions.items():
                sharp.append(dict(name=name,frame=i,roi=roi,before=texture(g,roi),after=texture(h,roi)))
        small=[cv2.resize(m,(W,H),interpolation=cv2.INTER_AREA) for m in (g,h)]
        q.append([cv2.addWeighted(small[0],.5,small[1],.5,0),*small])
        if len(q)==3:measurements.append(dict(frame=i-1,**shared(q)))
    if len(measurements)!=shot['frames']-2:raise ValueError('Incomplete difference test')
    rec=dict(poses=src[0]['poses'],before=meta[0]['media']['sha256'],after=meta[1]['media']['sha256'],
             points=sum(k['count'] for k in measurements),tracks=measurements,detail=sharp)
    for tag in ('before','after'):
        v=np.asarray([s[tag][2] for s in measurements])
        rec[tag+'_p95']=dict(median=float(np.median(v)),maximum=float(v.max()),
                              at=measurements[int(v.argmax())]['frame'],
                              tree=next(r[tag][2] for r in measurements if r['frame']==2518))
        print(tag,rec[tag+'_p95'])
    print('Detail (before and after RMS in a fixed window)')
    for entry in sharp:print(entry['name'],entry['frame'],*(round(entry[k]['rms'],3) for k in ('before','after')))
    table(rec,['01  /  ORIGINAL','02  /  RE-EXPOSED'],[r['settings']['passes'] for r in src],
          images,o.report.with_suffix('.png'))
    with o.report.open('x',encoding='utf8') as file:json.dump(rec,file,indent=1,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['original','test','report']:p.add_argument(k,type=Path)
    measure(p.parse_args())
