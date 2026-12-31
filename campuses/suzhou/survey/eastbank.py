"""Optional 10 m Sentinel-2 repeat check for the roofs across the river.

Sampling the RGB mean on 2 m profiles helps locate broad bands. It does
not make a 2 m image. Do not derive floor counts or footprints from this.
© OpenStreetMap contributors, ODbL 1.0. See survey/NOTICE.txt.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.signal import find_peaks
import shapely as sh

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT.parent/'campus')]
from pitches import WINDOW,DAYS
from surroundings import records,polygon,FIT

ID=896835035


def frame():
    w,=[r for r in records('landuse') if r['id']==ID]
    if w['rev']!=3 or w['kind']!='residential' or 'levels' in w:
        raise ValueError('review the parcel')
    site=polygon(w['p'])
    q=np.asarray(site.minimum_rotated_rectangle.exterior.coords)
    d=np.diff(q,axis=0)
    v=d[np.argmin(np.linalg.norm(d,axis=1))]
    v=v*np.sign(v[0])/np.linalg.norm(v)
    return site,q[:-1].mean(0),np.array([v,[-v[1],v[0]]])


def bands(tiles):
    site,ctr,basis=frame()
    E,N,size,n=WINDOW
    out=dict(way=ID,centre_m=ctr.round(4).tolist(),
             axes=basis.round(6).tolist(),dates={})
    # Two patches. Avoid the bridge and the mixed southern tip.
    windows={'west':(-90,-13,-165,123),'east':(10,50,-99,123)}
    for day in DAYS:
        src=tiles/('S'+day+'.png')
        with Image.open(src) as p:
            a=np.asarray(p,dtype=float)
        if a.shape!=(n,n,3):raise ValueError(day)
        row=dict(sha256=sha256(src.read_bytes()).hexdigest())
        for key,(left,right,bottom,top) in windows.items():
            y=np.arange(top,bottom-1,-2)
            x=np.arange(left,right,5)
            i,j=(ctr+np.stack(np.meshgrid(x,y),axis=-1)@basis).transpose(2,0,1)
            ok=sh.contains_xy(site,i,j)
            col=(i+FIT['E0']-E)/size-.5
            line=(N-j-FIT['N0'])/size-.5
            rgb=map_coordinates(a.mean(2),[line,col],order=1)
            v=(ok*rgb).sum(1)/ok.sum(1)
            peaks=find_peaks(v,distance=9,prominence=9)[0]
            dark=find_peaks(-v,distance=9,prominence=9)[0]
            row[key]=dict(light_m=y[peaks].tolist(),dark_m=y[dark].tolist())
        out['dates'][day]=row
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tiles',type=Path)
    p.add_argument('output',type=Path)
    ns=p.parse_args()
    data=bands(ns.tiles)
    with ns.output.open('x') as f:f.write(json.dumps(data,indent=1)+'\n')
    for k,v in data['dates'].items():print(k,v['west'],v['east'])
