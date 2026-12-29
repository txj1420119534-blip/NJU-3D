"""Alternate still camera placements in metres for the Gulou VI album.

The 24 fps sweep is not changed by these additional cameras. Input times are
absolute shutter indices, to keep the same leaf and bicycle phases.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest


def look(row,origin,aim,lens,focus_at,stop):
    d=aim-origin
    d=d/np.linalg.norm(d)
    q=row.copy()
    q[:3]=origin
    q[3]=np.degrees(np.arctan2(-d[0],d[1]))
    q[4]=np.degrees(np.arcsin(d[2]))
    q[5:8]=lens,d@(focus_at-origin),stop
    return q


def bicycles(edit,route,rows):
    if edit['hash']!=route['track']:raise ValueError('Mismatched cyclist')
    # Frame, distance behind, offset left, lens height, lens, framing,
    # aperture, extra exposure. Near the middle tree crowns keep enough of
    # the wet road in the image for a readable vanishing point.
    options=[
        (738,18.,2.1,1.54,42.,.163,2.32,.0),
        (738,10.6,-2.05,1.06,39.,-.205,2.52,.14),
        (738,12.1,3.07,.756,43.5,.177,2.06,.145),
        (741,15.3,1.86,1.19,53.,.167,2.28,.075),
        (752,16.5,-2.95,1.68,44.,-.203,2.41,.156),
        (766,11.4,-1.35,1.38,41.,-.161,2.8,.055),
        (800,17.6,1.85,1.09,52.,.158,2.44,.123),
        (839,20.4,-2.19,1.32,55.,-.138,2.67,.117),
        (646,12.8,1.82,1.11,38.,.142,2.18,.134),
        (686,14.4,-1.64,1.58,43.,-.16,2.53,.06)]
    result=[]
    for f,behind,left,height,lens,nudge,aperture,comp in options:
        x,y,z,base=np.asarray(route['grid'][f-route['frames'][0]]).T
        pos=base-behind*x+left*y+height*z
        subject=base+1.13*z
        aim=subject+(nudge*y+.083*z)*(36*behind/lens)
        g=look(rows[f],pos,aim,lens,subject,aperture)
        g[8]+=comp
        result.append(g)
    return result


def save(cut,ride,out):
    out.mkdir(exist_ok=False,parents=True)
    src=cut/'camera.txt'
    data=json.loads((cut/'edit.json').read_text())
    if data['hash']!=digest(src):raise ValueError('Track')
    rows=np.loadtxt(src)
    route=json.loads((ride/'route.json').read_text())
    items=bicycles(data,route,rows)
    np.savetxt(out/'ride.txt',items,fmt=['%.8f']*15+['%d'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('edit','ride','out'):p.add_argument(k,type=Path)
    opt=p.parse_args()
    save(opt.edit,opt.ride,opt.out)
