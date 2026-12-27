"""Sample the native gravity trajectories for the motion renderer.

The editable .blend stores keyed surface filaments. Motion uses the same
pressures, locations and flight times, integrating the spray as a volume.
No footage, mesh snapshots or simulations are needed as input.
"""
from pathlib import Path
import argparse
import math
import struct
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'campus'))
import hydraulics as flow
import alignment

STREAMS = 9
SECTIONS = 64
RATE = 6


def main(output):
    emitters=list(flow.emitters(alignment.OFFSET))
    n=round(RATE*flow.PERIOD)
    count=len(emitters)
    cells=np.empty((n,count,STREAMS,SECTIONS+1,3),dtype='<f')
    colour=np.empty((n,count,3),dtype='<f')
    ref=np.asarray(emitters[0].location)
    ref[2]=flow.LEVEL
    c,s=math.cos(flow.YAW),math.sin(flow.YAW)
    R=np.array([[c,-s,0],[s,c,0],[0,0,1]],float)
    for frame in range(n+1):
        t=frame/RATE
        shot=np.empty_like(cells[0])
        rgb=np.empty_like(colour[0])
        for i,o in enumerate(emitters):
            rgb[i]=flow.colour(o,t)
            for k in range(STREAMS):
                step=flow.maxage(o,t,k)/SECTIONS
                p=np.asarray([flow.drop(o,t,j*step,k) for j in range(SECTIONS+1)])
                shot[i,k]=(p-ref)@R
        if frame==n:
            if not np.allclose(shot,cells[0],atol=1.e-5) or not np.allclose(rgb,colour[0]):
                raise ValueError('Choreography does not loop')
        else:
            cells[frame]=shot
            colour[frame]=rgb
    if not np.isfinite(cells).all() or not np.isfinite(colour).all():
        raise ValueError('Non-finite particles')
    pts=cells.reshape(-1,3)
    if abs(cells[:,:,:,0,2]-.08).max()>1.e-5 or abs(cells[:,:,:,-1,2]+.016).max()>.0001:
        raise ValueError('Fountain disconnected from water surface')
    with output.open('xb') as out:
        out.write(struct.pack('<8s4I6f',b'XLmist01',n,count,STREAMS,SECTIONS+1,*ref,c,s,flow.PERIOD))
        colour.tofile(out)
        cells.tofile(out)
    print('Cycle',flow.PERIOD,n,count,'bounds',pts.min(0).round(3),pts.max(0).round(3))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    main(p.parse_args().output)
