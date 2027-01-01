"""Check G09 across the screen and against other pitch and stand markings."""
from argparse import ArgumentParser
from math import radians,sin,cos,tan
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import veil_track as track
import standwest as joint
from civic import xyz
from veil_track import frame,read_model,require,digest,jsonfile

# Uncalibrated grid, native G09 pixel indices. The additional half pixel
# in measured() converts the stored column index to a raster centre.
SEAMS=[
    1023,1045,1069,1093,1116,1140,1163,1186,1212,1234,1258,1282,1306,1330,1354,1377,
    1401,1425,1448,1472,1496,1520,1544,1568,1592,1616,1640,1664,1688,1710,1734,1760,
    1783,1807,1830,1853,1877,1901,1925,1949,1974,1999,2024,2048,2071,2093,2116,2139,
    2162,2185,2208,2230,2253,2276,2298,2322,2346,2376,2399,2425,2452,2476,2499,2524,
    2549,2573,2596,2619,2643,2667,2690,2715,2739,2762,2786,2810,2833,2857,2881,2905,
    2929,2952,2976,3001,3024,3048,3072,3095,3119,3143,3167,3191,3214,3238,3263,3287,
    3309,3333,3357,3381,3405,3427,3448]
PHOTO='91efa78f88002c229b9bb2055e85a239acc6f2a508b5d79f2df1208cf2b6e6c2'
GATE=(4485,2000)
RATIO=4485./1470.
INDEX=np.arange(103)
THROAT=abs(INDEX-51)<=11
TRAIN=~THROAT & (INDEX%4!=0) & (INDEX<102)
BASE=np.r_[frame.AIR,frame.GRASS,frame.SCREEN,frame.CANOPY,frame.STAND]


def measured(photo=None):
    if photo:
        from PIL import Image
        from scipy.ndimage import gaussian_filter1d
        from scipy.signal import find_peaks
        require(digest(photo)==PHOTO,'reference')
        with Image.open(photo) as im:
            require(im.size==GATE,'G09 dimensions')
            strip=np.asarray(im.convert('L'),dtype=float)[1000:1250]
        row=gaussian_filter1d(-strip.mean(0),1.25)
        positions=find_peaks(row[1002:3450],distance=17)[0]+1002
        require(np.array_equal(positions,SEAMS),'G09 boundary candidate list')
    require(len(SEAMS)==103 and np.diff(SEAMS).min()>20,'panel sequence')
    return np.array(SEAMS)+.5


def dividers(points,ids):
    mask=ids[:,1]>=5
    require(np.array_equal(ids[mask],[(i,j) for i in range(102) for j in range(5,18)]),'grid order')
    p=points[mask].reshape(102,13,4,3)
    left=p[:,:,[0,3]].mean(2)
    right=p[:,:,[1,2]].mean(2)
    joints=np.concatenate((left[:1],(left[1:]+right[:-1])*.5,right[-1:]))
    # Ten shared rows, clear of the two cut-outs, roof and low canopy.
    return joints[:,1:11]


def columns(c,mesh):
    xy=(joint.g09(c,mesh.reshape(-1,3))+[0.,joint.CUT])*RATIO
    return xy.reshape(103,10,2)[:,:,0].mean(1)


def ground(c):
    result=[]
    for key,p,q,w,reserved in joint.predictions(c):
        if key.startswith('G_'):
            result.extend(np.delete((p-q)/w,reserved,axis=0).ravel())
    require(len(result)==32,'ground training')
    return np.array(result)


def solve(mesh,observed,weight=15.):
    def residual(params):
        c=BASE.copy()
        c[9:18]=params
        return np.r_[ground(c),(params-BASE[9:18])/joint.SIGMA[9:18],
                     (columns(c,mesh)-observed)[TRAIN]/weight]
    fit=least_squares(residual,BASE[9:18],x_scale='jac')
    require(fit.success and np.isfinite(fit.x).all(),'fit failed')
    c=BASE.copy()
    c[9:18]=fit.x
    return c


def camera(c):
    x,y,z,az,el,lens,u,v,roll=c[9:18]
    anchor=frame.FIELD
    look=xyz(anchor,x+60*cos(radians(az)),y+60*sin(radians(az)),z+60*tan(radians(el)))
    return dict(eye=list(xyz(anchor,x,y,z)),target=list(look),lens=36*lens/1470.,
                roll=roll,ortho=0,offset=[u/1470.-.5,v/1470.-1000./4485])


def metrics(c,mesh,observed,pose):
    forecast=columns(c,mesh)
    errors=forecast-observed
    original=joint.residuals(c)
    world=track.apply(mesh,pose)
    image=track.project(camera(c),world,GATE)[:,:,0].mean(1)
    require(np.max(abs(forecast-image))<.002,'world camera')
    def stats(mask):
        a=errors[mask]
        return dict(count=len(a),rms=round(float(np.sqrt(np.mean(a*a))),4),
                    bias=round(float(np.mean(a)),4),maximum=round(float(np.max(abs(a))),4))
    return dict(fit=stats(TRAIN),held=stats(~TRAIN & ~THROAT),throat=stats(THROAT),
                overall=stats(np.ones(len(INDEX),bool)),ground=original['G'],aerial=original['V'],
                ends=errors[[0,102]].round(4).tolist(),camera=c[9:18].round(8).tolist(),
                pose=camera(c))


def readings(site,photo=None):
    d,get=read_model(site)
    points,pose,ids,_=track.panels(d,get)
    mesh=dividers(points,ids)
    observed=measured(photo)
    records={}
    for weight,key in ((None,'original'),(30.,'loose'),(15.,'balanced'),(3.,'tight')):
        c=BASE.copy() if weight is None else solve(mesh,observed,weight)
        records[key]=metrics(c,mesh,observed,pose)
    require([a['aerial'] for a in records.values()]==[records['original']['aerial']]*4,
            'fixed flight and solids')
    prior=records['original']
    published=d['cameras']['FieldWestPhoto']
    for key,row in prior['pose'].items():
        require(np.allclose(row,published[key],rtol=0,atol=1.e-7),key)
    return records


def run(site,out,photo):
    data=readings(site,photo)
    evidence=dict(views=data,photo=PHOTO,verified=photo is not None,
                  script=digest(Path(__file__)),site=digest(site/'campus.json'))
    jsonfile(out,evidence)
    require(track.read(out)==evidence,'readback')
    for key,values in data.items():
        print(key,values['overall'],values['held'],values['ground']['held'],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--photo',type=Path)
    run(**vars(cli.parse_args()))
