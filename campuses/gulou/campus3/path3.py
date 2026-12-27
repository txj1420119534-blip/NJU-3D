"""C1 shot in local metres. Sight-lines independent of the tangent, all frames physical poses."""
import math, json, sys
from pathlib import Path
from scipy.interpolate import PchipInterpolator

FPS=24
def path(metric,folder):
    raw=json.loads(metric.read_text())
    gx,gy=next(q[1:] for q in raw['report']['gates'] if q[0]=='汉口路门')
    ht=raw['gate_z'][[q[0] for q in raw['report']['gates'] if q[0]].index('汉口路门')]
    def gate(t,u,v,z,yaw,pitch,f=23):
        return [t,gx+.993735*u-.111766*v,gy+.111766*u+.993735*v,ht+z,yaw,pitch,f]
    a=next(t['pose'][2] for t in raw['buildings'] if t['asset']=='north')
    def hall(t,u,v,z,yaw,pitch,f=20):
        return [t,u*math.cos(a)-v*math.sin(a),u*math.sin(a)+v*math.cos(a),z,math.degrees(a)+yaw,pitch,f]
    rows=[
        gate(0,3,-19,1.65,14,8.5,26),gate(1,.96,-15,1.74,10,9,24),
        gate(2.7,0,-4,2.21,6.7,5,21),gate(3.24,0,0,2.45,6.6,2,21),
        gate(4.7,0,12,2.79,6.3,2,21.5),gate(5.7,0,24,4.35,6,3,22),
        [7,-36,-294,11,-5,-7,23],[9,-39,-241,38,-19,-23,24],
        [10.8,-24,-198,44,-20,-25,25],[12.6,3,-155,33,-6,-20,24],
        [14.6,17,-117,19,8,-10,23],[16.5,14,-89,10.4,10,-3,22],
        hall(18.5,-1.5,-66,5,-1,6,22),hall(21,-1.5,-44,2.1,0,12,22),
        hall(23.25,-1.3,-29,1.72,-2.3,11,20),
        hall(25,-.28,-20,1.66,-1.6,5,19),hall(26.4,0,-15.5,1.76,0,3,18.6),
        hall(27.75,0,-12.48,2.53,0,.3,18.5),
        hall(28.35,0,-11.25,2.58,0,0,18.5),hall(30,0,-7.4,2.59,0,2,19.5),
        hall(32,0,-3.02,2.61,-8,3,20.5),hall(33,0,-1.27,2.61,-30,2,21),
        hall(35,.10,.39,2.58,-116,0,21),hall(37,0,1.06,2.52,-178,0,21.4),
        hall(38,0,1.12,2.51,-180,0,21.4)]
    curve=PchipInterpolator([r[0] for r in rows],[r[1:]for r in rows])
    poses=[list(curve(t/FPS)) for t in range(FPS*38)]
    with (folder/'shot.json').open('x') as out:
        json.dump(dict(fps=FPS,controls=rows,units='m / yaw from +Y towards -X, pitch degrees, lens mm (36 mm sensor)',poses=poses),out)
    with (folder/'poses.txt').open('x') as out:
        for r in poses:print(*r,file=out)

if __name__=='__main__':
    path(*map(Path,sys.argv[1:]))
