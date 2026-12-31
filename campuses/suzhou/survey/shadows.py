"""Broad roof centres and sun-shadow tests for the southeastern blocks.

The angular estimates are hypotheses, not a count of individual towers.
Optional local Sentinel-2 L2A visual windows: see notes/horizon.md.
No private imagery or link to any resident is required by the model.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

# Upper-left external corner in EPSG:32651, 10 m TCI pixels.
ORIGIN=(251720,3471200)
# Approximate (u,v), length in pixels, provisional floor count.
# The tall outer edge is readable in G08, the rest is an estimate based on
# roof pitches and shadows. Do not instantiate units from the window count.
WEST=[
    (60.,37.8,5.4,17),(54.,41.9,3.3,15),(59.,43.8,4.6,14),
    (64.,43.,3.5,15),(68.8,44.4,4.5,15),(52.7,49.3,3.3,15),
    (57.5,51.3,4.5,14),(62.,48.1,4.,14),(67.,49.3,4.3,14),
    (64.2,53.4,4.,13),(68.9,54.9,3.5,14),
    (53.3,58.2,4.,15),(58.4,61.6,3.,13),(64.1,58.4,3.,14),
    (68.8,61.2,3.5,13),(50.1,66.4,3.8,13),(56.,66.6,3.5,13),
    (62.4,66.9,3.5,12),(49.5,72.8,3.5,12),(56.,72.6,4.,12)]
EAST=[
    (79.6,41.8,3.8,14),(84.6,42.9,3.7,15),(90.,44.5,4.,15),(95.,45.9,3.,14),
    (79.6,47.6,3.9,14),(85.,48.8,4.3,14),(90.3,50.2,4.,14),(95.,51.4,3.,14),
    (79.5,53.3,3.8,15),(85.,54.1,4.1,14),(89.8,55.4,3.6,14),
    (79.4,58.8,3.9,14),(85.,59.8,3.7,14),(90.4,61.3,3.8,14),
    (85.2,64.4,4.2,13),(90.8,66.1,3.9,14)]
# Product id, sun azimuth and sun elevation at tile scale. 31 July 2026
# is overcast here despite a low overall cloud percentage. Exclude it.
SCENES=[
    ('S2B_51RTQ_20261014_0_L2A',159.06348,48.59847),
    ('S2A_51RTQ_20261110_0_L2A',163.38242,40.12130),
    ('S2A_51RTQ_20261130_0_L2A',163.51986,35.48200),
    ('S2A_51RTQ_20261220_0_L2A',161.71329,33.17844),
    ('S2C_51RTQ_20261228_0_L2A',160.64033,33.04289)]


def observe(base):
    out={}
    for scene,azimuth,elevation in SCENES:
        path=base/('city-'+scene.split('_')[2]+'.png')
        with Image.open(path) as im:img=np.asarray(im,float)
        if img.shape!=(145,156,3):raise ValueError(path)
        d=img.mean(2)
        az=np.radians(azimuth+1.364)
        along=1./np.tan(np.radians(elevation))
        dx=-np.sin(az)*along
        dy=np.cos(az)*along
        summary={}
        for name,group,slope in [('w',WEST,.108),('e',EAST,.26)]:
            for j,(u,v,width,_) in enumerate(group):
                # Average a narrow strip across the direction of the sun.
                ds=np.linspace(-width*.31,width*.31,7)
                h=np.arange(-10.,86.,5.)
                x=u-.5+dx*h[:,None]*.1+ds
                y=v-.5+dy*h[:,None]*.1+ds*slope
                values=map_coordinates(d,[y,x],order=1).mean(1)
                mark=values[:5].max()
                dark=values[5:11].min()
                # A jump can be caused by the adjacent roof, water,
                # trees, vignetting or a change in the ground material.
                rise=np.flatnonzero(values[8:]>=dark+.34*(mark-dark))
                recovery=None if not len(rise) else int(h[8+rise[0]])
                summary[name+str(j)]=[round(float(mark-dark),2),recovery]
        out[scene]=dict(file_sha256=sha256(path.read_bytes()).hexdigest(),
                        shadow_dx_dy_m=[round(dx,4),round(dy,4)],contrast_and_scale=summary)
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    results=observe(args.folder)
    with args.out.open('x') as fp:fp.write(json.dumps(results,indent=1)+'\n')
    for name in ['w0','w1','w11','w15','w18','e0','e1','e2']:
        print(name,[v['contrast_and_scale'][name] for v in results.values()])
