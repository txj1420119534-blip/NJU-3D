"""Rain coda. Nine autonomous night dollies in Gulou's ENU grid.

The trajectory is independent of the morning camera, including the exposure
clock. Run negative_check and negative_report.py on this particular path.
"""
import sys,argparse,json,math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from travelling6 import digest

# key, caption, frames, physical start / arc control / end in metres,
# focus point(s) for gaze, lens range, focus pull, f-stop, exposure, on foot.
# Heights below pedestrian level are dollies, not accessible routes.
MOVES=[
    ('south','门灯',108,
        [(-20.19,-366.83,-8.96),(-23.05,-365.96,-8.70),(-26.22,-365.36,-7.91)],
        [(-30.53,-344.79,-6.27),(-30.26,-344.69,-5.72)],
        [27.57,27.57],[8.23,22.41,21.21],2.56,.605,False),
    ('under','灯下',72,
        [(-29.91,-349.08,-7.84),(-30.37,-346.98,-7.73),(-30.9,-344.57,-7.67)],
        [(-33.60,-324.61,-5.94),(-36.34,-311.36,-4.33)],
        [26.92,26.92],[6.41,26.74],2.71,.607,True),
    ('mirror','一洼天光',96,
        [(-35.46,-286.18,-7.67),(-34.06,-286.06,-7.54),(-32.45,-285.97,-7.26)],
        [(-23.61,-284.535,-8.63),(-20.74,-283.67,-6.75)],
        [34.62,35.04],[7.52,11.91],2.52,.60,False),
    ('stacks','最后一排灯',96,
        [(-38.54,-282.16,-6.42),(-39.47,-283.23,-6.39),(-40.07,-285.11,-6.46)],
        [(-13.45,-281.82,-1.46),(-13.43,-283.13,-2.62)],
        [24.71,23.15],[24.73,26.94],2.83,.56,True),
    ('plane','梧桐夜路',84,
        [(-41.44,-285.54,-6.95),(-41.85,-283.49,-7.13),(-42.42,-281.08,-6.86)],
        [(-51.32,-227.02,-4.98),(-50.63,-226.91,-3.99)],
        [34.68,36.74],[14.23,37.28],2.44,.647,False),
    ('colonnade','穿堂风',84,
        [(-66.51,-162.48,-5.17),(-65.54,-161.07,-5.12),(-64.44,-159.83,-4.89)],
        [(-66.25,-146.12,-2.28),(-65.84,-146.22,-2.22)],
        [27.49,25.14],[15.83,13.06],3.02,.716,True),
    ('auditorium','檐口的余晖',96,
        [(14.29,-96.59,-2.81),(15.43,-98.33,-2.91),(16.99,-100.11,-3.14)],
        [(-19.21,-103.51,1.64),(-19.43,-103.31,3.24)],
        [38.4,36.91],[34.61,37.01],3.74,.577,True),
    ('crest','飞檐',84,
        [(6.49,-24.28,28.71),(4.81,-25.29,28.17),(3.12,-25.69,27.24)],
        [(1.25,-9.45,28.31),(1.78,-9.43,27.27)],
        [48.28,45.93],[15.73,16.55],2.08,.495,False),
    ('home','北园晚钟',144,
        [(3.21,-52.38,5.95),(7.08,-59.62,2.31),(10.29,-69.64,-.94)],
        [(.41,-6.39,16.11),(.61,-5.41,14.92),(.68,-5.54,13.93)],
        [20.67,25.31],[43.83,61.85],3.21,.627,False)
]


def path(p,s):
    v=np.array(p,dtype=float)
    if v.ndim==1:v=v[:,None]
    while len(v)>1:v=(1.-s)*v[:-1]+s*v[1:]
    return v[0]


def shoot(stage,dest,widen=False):
    frames=[];allcuts=[]
    for i,(key,title,count,pos,target,mm,focus,stop,ev,floor) in enumerate(MOVES):
        if widen and key=='crest':
            # Retain the close first frame, then reveal the finial above
            # the star before the cut to the whole facade in the lawn shot.
            target=[(1.25,-9.45,28.31),(1.495,-8.31,29.047),(1.442,-8.09,29.691)]
            mm=[48.28,39.14,34.48]
        first=len(frames)
        for frame in range(count):
            u=frame/(count-1)
            s=.445*u+.555*u*u*(3-2*u)
            eye=path(pos,s)
            direction=path(target,s)-eye
            yaw=math.degrees(math.atan2(-direction[0],direction[1]))
            pitch=math.degrees(math.atan2(direction[2],np.linalg.norm(direction[:2])))
            lens=path(mm,s)[0]
            pull=min(1.,u*1.43)
            if key=='south':pull=min(1.,u*2.7)
            rack=1./path(1./np.asarray(focus),pull*pull*(3.-2.*pull))[0]
            frames.append([*eye,yaw,pitch,lens,rack,stop,ev,-.094,.985,len(frames)/24,1.,1.,1.,i])
        seg=np.asarray(frames[first:])
        speeds=np.linalg.norm(np.diff(seg[:,:3],axis=0),axis=1)
        spin=np.linalg.norm(np.diff(seg[:,3:5],axis=0),axis=1)
        if speeds.max()*24>5.41 or spin.max()*24>13.175:raise ValueError(('Camera motion',key,speeds.max()*24,spin.max()*24))
        allcuts.append(dict(name=key,title=title,first=first,frames=count,stop=len(frames),seconds=count/24,
            distance_m=round(float(np.sum(speeds)),5),max_mps=round(float(np.max(speeds)*24),5),
            max_degrees_s=round(float(np.max(spin)*24),5),radius=.132,floor=floor,
            probes=[first,first+count//2,len(frames)-1]))
    if len(frames)!=864:raise ValueError('36 second clock')
    dest.mkdir(parents=True,exist_ok=False)
    for label,a in [('camera',frames),('proof',[frames[j] for r in allcuts for j in r['probes']])]:
        with (dest/(label+'.txt')).open('x') as f:np.savetxt(f,a,fmt=['%.8f']*15+['%d'])
    record=dict(rig=digest(stage/'rig.json'),hash=digest(dest/'camera.txt'),proof=digest(dest/'proof.txt'),
                fps=24,frames=len(frames),shots=allcuts,duration=len(frames)/24,
                eye_metres=round(sum(t['distance_m'] for t in allcuts if t['floor']),4),
                title='雨歇',format='Gulou VI · Evening')
    with (dest/'edit.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(len(allcuts),'shots',len(frames),'frames',round(sum(t['distance_m'] for t in allcuts),3),'m',record['hash'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for tag in ['stage','dest']:p.add_argument(tag,type=Path)
    p.add_argument('--widen',action='store_true',help='reveal the complete north gable before the last cut')
    args=p.parse_args()
    shoot(args.stage,args.dest,args.widen)
