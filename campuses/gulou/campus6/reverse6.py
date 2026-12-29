"""Backlit still cameras for the avenue. Share the film's exact bicycle time."""
from pathlib import Path
import argparse,sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plates6 import look
from travelling6 import digest

# Absolute frame, metres ahead, metres left, camera height, lens in mm,
# horizontal and vertical composition offsets, f-number, stop compensation.
angles=[
    (552,13.6,-4.85,.94,37.,-.187,.120,2.44,.17),
    (598,17.4,-4.45,1.28,51.,.138,.077,2.75,.19),
    (628,15.1,-4.55,.79,44.,-.157,.102,2.32,.18),
    (666,22.5,-3.25,1.6,54.,.126,.060,3.15,.175),
    (706,21.1,-6.65,1.1,47.5,-.153,.077,2.95,.28),
    (738,18.6,-5.3,1.64,49.5,.136,.080,3.35,.143),
    (752,16.3,-4.27,.82,43.5,-.163,.068,2.87,.19),
    (781,14.45,-4.65,1.15,47.,-.16,.074,2.1,.15),
    (798,21.0,-6.15,1.67,52.5,-.14,.073,2.75,.21),
    (819,12.7,-4.85,.747,36.,.125,.101,2.43,.166),
    (836,16.3,-5.5,.91,41.,-.135,.097,2.7,.217),
    (855,23.6,-5.24,1.42,49.,.18,.086,3.52,.208),
]


def expose(data,rows,route,angles):
    if data['hash']!=route['track']:raise ValueError('Rider edit changed')
    for f,along,left,height,lens,u,v,aperture,stop in angles:
        x,y,z,base=np.asarray(route['grid'][f-route['frames'][0]]).T
        eye=base+along*x+left*y+height*z
        front=base+1.16*z
        side=np.cross(front-eye,[0,0,1])
        side/=np.linalg.norm(side)
        up=np.cross(side,front-eye)
        up/=np.linalg.norm(up)
        aim=front+(u*side+v*up)*(36*np.linalg.norm(front-eye)/lens)
        g=look(rows[f],eye,aim,lens,front,aperture)
        g[8:11]=[stop,.36,.957]
        g[12:15]=[.66,1.15,1.]
        if abs(g[11]-f/24)>1.e-5:raise ValueError('Shutter timing')
        yield g


def sheet(cut,bike,path):
    data=json.loads((cut/'edit.json').read_text())
    if data['hash']!=digest(cut/'camera.txt'):raise ValueError('Track')
    route=json.loads((bike/'route.json').read_text())
    rows=np.loadtxt(cut/'camera.txt')
    camera=list(expose(data,rows,route,angles))
    with path.open('x') as f:
        np.savetxt(f,camera,fmt=['%.8f']*15+['%d'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('cut','ride','out'):p.add_argument(k,type=Path)
    a=p.parse_args()
    sheet(a.cut,a.ride,a.out)
