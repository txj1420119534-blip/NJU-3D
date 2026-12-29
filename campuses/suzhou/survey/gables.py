"""South window rhythm. Check the upper headers and the displaced row below.

The marks are the upper left corners of the red surrounds, with the shift of
the long parapet alone insufficient to define them. Record occlusions on
the actual geometry. Middle windows are a cross-check, not a blind test.
"""
from pathlib import Path
import sys
import argparse
import json
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from photogates import assess
from forumfit import project
from field_frame import VIEWS
from lane_frame import ADJUSTED
from geometry import read_model

GATES=VIEWS[:1]+ADJUSTED
# source, gable, floor, left/top (native), native width, reading width,
# horizontal readings and vertical readings on that enlargement.
OBS=[
    (0,'east',5,665,351,344,1376,
     (178,271,364,457,548,640,734,825,916,1008,1100,1191,1283),
     (82,82,82,82,82,81,81,81,81,81,81,81,82)),
    (0,'east',4,665,351,344,1376,
     (209,302,395,487,579,671,764,856,948,1040,1130,1221),
     (232,232,232,232,232,232,232,232,232,232,232,232)),
    (0,'west',5,254,400,221,968,
     (118,193,272,349,426,504,581,657,734,812,889),
     (73,73,73,73,73,73,73,73,73,73,73)),
    (1,'east',5,2118,422,1451,1110,
     (57,128,200,274,350,429,510,594,679,769,859,953,1055),
     (192,181,173,166,157,146,136,128,118,108,99,87,73)),
    (1,'east',4,2118,422,1451,1110,
     (83,153,226,302,378,458,538,622,712,800,893,988),
     (304,299,291,287,278,270,265,256,247,241,233,224)),
    (1,'west',5,995,807,609,1015,
     (89,161,238,314,392,474,557,642,729,820,912),
     (213,204,196,188,178,168,159,150,139,131,121)),
    (1,'west',4,995,807,609,1015,
     (113,187,262,341,420,502,585,671,759,850),
     (365,358,352,344,338,329,322,315,306,299))]


def run(model):
    meta,read=read_model(model)
    part=next(p for p in meta['parts'] if p['key']=='south_headers')
    v=read(part)[0].reshape(-1,8,3)
    corners=np.stack([v[:,:,0].min(1),v[:,:,1].min(1),v[:,:,2].max(1)],1)
    controls=[[],[]];lower=[[],[]];analysis=[]
    assert len(corners)==70
    for k,side,j,x0,y0,w,W,xx,yy in OBS:
        g=GATES[k]
        pixel=(np.column_stack([xx,yy])*w/W+[x0,y0])/(2 if k else 1)
        m=corners[(corners[:,0]>0)==(side=='east')]
        keep=(m[:,2]>20.) if j==5 else (m[:,2]>16.)&(m[:,2]<20.)
        points=m[keep]
        points=points[points[:,0].argsort()]
        assert len(points)==len(pixel)
        # Inverse interpolation in this elevation between its actual
        # first and last positions. Use an extended bracket at both ends.
        xs=np.linspace(points[0,0]-6,points[-1,0]+6,2049)
        line=np.column_stack((xs,np.repeat(points[:1,1:],len(xs),axis=0)))
        est=np.interp(pixel[:,0],project(g[-1],line)[:,0],xs)
        p=np.polyfit(np.arange(len(est)),est,1)
        analysis.append(dict(view=g[1],wing=side,level=j,first_x=float(p[1]),pitch_m=float(p[0]),
                            modeled_pitch_m=round(float(np.diff(points[:,0]).mean()),4)))
        for i,(q,uv) in enumerate(zip(points,pixel)):
            (controls if j==5 else lower)[k].append(
                (f'{side}.{j}.{i+1}',part['key'],q.tolist(),uv.round(4).tolist()))
    grid=assess(model,GATES,np.concatenate([g[-1] for g in GATES]),controls,lower,None,pad=.081)
    return dict(inversions=analysis,photo=grid)


def validate(result):
    for k,r in enumerate(result['photo'].values()):
        assert r['fit']['count']==24 and r['other']['count']==[12,22][k]
        assert all(p['snap_m']<.001 for p in r['rows'])
        assert all(r[side]['rms_px']<[9.,18.][k] for side in ('fit','other'))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(result['inversions'])
    if args.strict:validate(result)
