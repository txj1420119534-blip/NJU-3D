"""Measure the projector's unobstructed interval on the existing screen.

Build one narrow virtual camera for each test direction and pass through
negative_check, then compare the first mesh hit against the screen instance.
"""
from pathlib import Path
import argparse,csv,json
import numpy as np


def sight(tray,rows,name):
    p=np.fromfile(tray/'slides.bin','<f4',count=14,offset=32)
    mid,y,z,bulb=p[:12].reshape(4,3).astype(float)
    w,h=p[-2:]
    x=mid-bulb
    samples=np.r_[np.linspace(-.499,-.466,6),np.linspace(-.458,.458,27),np.linspace(.466,.499,6)]
    vv=np.linspace(-.481,.481,53)
    if name=='screen':
        u,v=np.meshgrid(vv,samples)
        deltas=x+w*u.reshape(-1,1)*y+h*v.reshape(-1,1)*z
        eye=bulb
        cut=0
    elif name=='reverse':
        eye=rows[rows[:,-1]==44,:3]
        deltas=bulb-eye
        cut=1
    else:raise ValueError(name)
    length=np.linalg.norm(deltas,axis=1)
    out=np.zeros((len(length),16))
    out[:,:3]=eye
    out[:,3]=np.degrees(np.arctan2(-deltas[:,0],deltas[:,1]))
    out[:,4]=np.degrees(np.arcsin(deltas[:,2]/length))
    out[:,5:8]=np.column_stack((np.full(len(out),84),length,np.full(len(out),4)))
    out[:,10:15]=1.
    out[:,15]=cut
    return out


def run(tray,camera,report,mask):
    meta=json.loads((tray/'projection.json').read_text())
    c=np.loadtxt(camera)
    s=sight(tray,c,'screen')
    r=sight(tray,c,'reverse')
    if report.suffix=='.txt':
        with report.open('x') as f:
            np.savetxt(f,np.concatenate((s,r)),fmt=['%.10f']*15+['%d'])
        return
    with report.open() as f:rows=list(csv.DictReader(f))
    if len(rows)!=len(s)+len(r):raise ValueError('Report length')
    ok=np.array([int(row['centre_id'])==meta['screen'] and abs(float(row['centre'])-row0[6])<.005
            for row,row0 in zip(rows[:len(s)],s)])
    rev=np.array([float(row['centre'])-row0[6] for row,row0 in zip(rows[len(s):],r)])
    if not np.all(rev>0):raise ValueError('Lamp hidden from reverse')
    print('Reverse',len(r),'lens rays, min clearance to next hit',round(rev.min(),5))
    checks=ok.reshape(-1,53)
    print('Bottom-to-roller checks',checks.sum(axis=1).tolist())
    keep=checks[mask:-mask]
    if not keep.all():raise ValueError('Obstruction')
    print('Projected image',keep.size,'of',len(s),'test positions retained')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('tray',type=Path)
    p.add_argument('camera',type=Path)
    p.add_argument('report',type=Path)
    p.add_argument('--mask',type=int,default=3)
    a=p.parse_args()
    run(a.tray,a.camera,a.report,a.mask)
