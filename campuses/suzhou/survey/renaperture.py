"""Check the east openings of Ren B, D and F, using the assembled meshes.

The data below are estimated in frontal planes in F (roll removed). A
thresholded run can be split by a highlight or obscured by the canteen.
Only whole runs were retained. These are fitting residuals, not survey ties.
"""
from math import cos,sin
from pathlib import Path
import argparse
import sys
import json
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import read_model
from check import apply,tri,shaft
from ren import REN,THETA,YONG
from ren_frame import site
from visibility import hits


# Heights descending from the highest occupied floor. Horizontal offsets
# start at the tower centre, positive north in the residence court grid.
HEADS={
    'B':('RenTurnB',[29.19,25.56,21.88,18.16,14.53,10.82,7.14]),
    'D':('RenTurnA',[29.09,25.42,21.75,18.07,14.4,10.73]),
    'F':('RenTurnE',[29.09,25.38,21.71,17.95,14.28,10.52])}
AXES={
    'B':('RenTurnA',[
        [-18.67,-15.,-11.31,-7.64,-3.92,-.23,3.46,7.16,10.85,14.58],
        [-17.90,-14.02,-10.31,-6.61,-2.94,.75,4.42,8.14,11.83,15.52]]),
    'D':('RenTurnA',[
        [-18.87,-15.11,-11.45,-7.53,-4.02,-.19,3.36,7.17,10.76,14.45],
        [-18.10,-14.20,-10.51,-6.80,-3.09,.56,4.27,7.90,11.65,15.22]]),
    'F':('RenTurnE',[
        [-17.95,-14.26,-10.61,-6.55,-3.31,.69,3.96,7.92,11.24,14.86],
        [-17.20,-13.32,-9.65,-6.02,-2.38,1.29,4.90,8.53,12.15,15.76]])}
# Compare the top row of F again from the first three earlier frames.
# The threshold selected eleven runs on D. Do not select ten by hand.
OTHER={
    'RenTurnA':[-18.51,-14.70,-11.01,-7.30,-3.61,.08,3.75,7.46,11.13,14.82],
    'RenTurnB':[-18.70,-14.86,-11.15,-6.98,-3.75,-.04,3.67,7.36,11.03,14.72],
    'RenTurnC':[-18.68,-14.90,-11.24,-6.88,-3.86,-.15,3.54,7.23,10.92,14.61]}


def residual(model,observations):
    delta=np.asarray(model)-observations
    return dict(n=int(delta.size),rms_m=round(float(np.sqrt(np.mean(delta**2))),4),
                max_m=round(float(np.abs(delta).max()),4),signed_m=delta.round(3).tolist())


def read_opening(v,f,mat,names):
    faces=v[f[mat==names.index('cloud')]]
    # The pair of tall jambs bounds the wide portion of the aperture.
    edges=faces[(np.ptp(faces[:,:,1],axis=1)<1.e-5)&(faces[:,0,1]<0)]
    ends=[(q[:,0].min(),q[:,0].max(),q[:,2].max()) for q in edges if np.ptp(q[:,2])>2]
    (_,lo,z),(hi,_,other)=sorted(ends)
    assert 2.3<hi-lo<2.6 and abs(z-other)<.001
    nib,=[q for q in edges if .9<np.ptp(q[:,0])<1.1 and 1.<np.ptp(q[:,2])<1.3]
    left=nib[:,0].mean()<(lo+hi)*.5
    open_half=(hi-.52 if left else lo+.52)
    # Check one ray through the deep upper part, two through the lower
    # part. Exclude the glass balustrade, keep opaque rear glazing in place.
    q=v[tri(f[mat!=names.index('clear')])][:,:,[0,2,1]]
    depth=shaft(q,(-2.,0.,2.,3.))
    assert depth((lo+hi)*.5,1.84)[0]>1.21
    assert depth(open_half,.74)[0]>1.21
    assert depth(nib[:,0].mean(),.74)[0]<0.
    return ((lo+hi)*.5,edges[0,0,1],z),bool(left),bool(names.index('renochre') in mat)


def ends(parts,read):
    # Look into the end wall along -X in each building's own coordinates.
    results={}
    for j,mark in ((1,'B'),(3,'D'),(5,'F'),(8,'YongC')):
        n,key=(23,mark.lower()) if j!=8 else (24,'c')
        top=(REN+YONG)[j][-1]
        w=(REN+YONG)[j][3]
        v,f,_,_=read(parts[f'dorm_{n}_{key}'])
        side=shaft(v[tri(f)][:,:,[1,2,0]],(-8.,4.6,8.,46.))
        if j==8:
            holes=[16.899,31.817]
            y=-6.272
        else:
            holes=[6.41,13.76,21.11,28.46]
            y={1:.708,3:.577,5:.459}[j]
        windows=[float(side(y,h)[-1]-w*.5) for h in holes]
        assert all(-.24<r<-.022 for r in windows), (mark,windows)
        assert side(y,holes[-1]+1.216)[-1]>w*.5
        assert side(4.013,top-1.)[-1]>w*.5+.07
        results[mark]=dict(heights_m=holes,recess_m=np.round(np.negative(windows),4).tolist())
    return results


def run(model):
    data,read=read_model(model)
    names=[t[0] for t in data['materials']]
    parts={p['key']:p for p in data['parts']}
    c,s=cos(THETA),sin(THETA)
    rotation=np.array([[c,-s,0],[s,c,0],[0.,0.,1.]])
    survey={k:[] for k in AXES}
    for k,p in parts.items():
        if not k.startswith('room_23_bay_east_'):continue
        v,f,ma,poses=read(p)
        aperture,left,warm=read_opening(v,f,ma,names)
        for pose in poses:
            world=apply(np.array([aperture]),pose)[0]
            x,y,z=(world-[*site(0,0),0.])@rotation
            j=min((1,3,5),key=lambda i:abs(x-REN[i][1]-REN[i][4]*.5))
            assert abs(x-REN[j][1]-REN[j][4]*.5)<.15
            survey[chr(65+j)].append((float(z),float(y-REN[j][2]),left,warm,world))
    result={}
    for mark,items in survey.items():
        assert len(items)==70
        items.sort(key=lambda q:(-q[0],q[1]))
        rows=np.array([entry[:4] for entry in items]).reshape(7,10,4)
        z,u,hand,warm=rows.transpose(2,0,1)
        assert np.all(hand[::2]==1) and np.all(hand[1::2]==0)
        assert np.allclose(np.diff(u),3.69,atol=.002)
        assert np.allclose(np.diff(z,axis=0),-3.675,atol=.002)
        height_view,h=HEADS[mark]
        axis_view,v=AXES[mark]
        dh=residual(z[:len(h)].mean(1),h)
        du=residual(u[:2],v)
        assert dh['rms_m']<.23 and du['rms_m']<.48,(mark,dh,du)
        sight=hits(data,read,data['cameras'][axis_view]['eye'],[r[4] for r in items[:20]],pad=.13)
        result[mark]=dict(rows=7,bays=10,warm_returns=int(warm.sum()),heads_m=z[:,0].round(3).tolist(),
             centers_m=u[:2].round(3).tolist(),height_view=height_view,height=dh,
             axis_view=axis_view,offset=du,blocked=sum(r['blocked'] for r in sight),sight=sight)
        print(mark,'head/axis RMS m',dh['rms_m'],du['rms_m'],'blocked heads',result[mark]['blocked'])
    earlier={key:residual(result['F']['centers_m'][0],q) for key,q in OTHER.items()}
    return dict(rooms=result,ends=ends(parts,read),other_frames=earlier)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    args=ap.parse_args()
    result=run(args.model)
    with args.report.open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
