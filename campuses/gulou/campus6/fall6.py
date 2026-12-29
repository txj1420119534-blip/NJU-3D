"""Short 3D platanus flights under the arch and along the main avenue.

Metric streets. A prescribed leaf roll drives projected area and crosswind lift.
Integrate quadratic drag at 192 Hz, then constrain the airborne end to the
street triangulation. This is an illustrative autumn gust, not a wind survey.
The same world-space triangle fans and poses can be baked in Blender.
"""
from pathlib import Path
from math import pi,sin,cos,tau
from random import Random
import argparse,sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from contour import Ground
from travelling6 import digest,FPS,optical

# Local origin at the vein knot, Y along the midrib. Tuck the rear lobes.
FAN=[(0.,0.,.093),(-.116,-.274,-.012),(-.426,-.409,-.117),(-.437,-.328,-.064),
     (-.786,-.348,-.132),(-.688,-.144,-.068),(-.711,.021,-.019),(-.536,.022,.041),
     (-.549,.204,.004),(-.948,.421,-.202),(-.772,.466,-.157),(-.723,.603,-.146),
     (-.543,.483,-.073),(-.267,.427,.021),(-.214,.687,.015),(-.12,.653,.039),
     (.02,1.096,-.14),(.105,.89,-.023),(.206,.912,-.008),(.221,.589,.046),
     (.294,.466,.038),(.614,.719,-.107),(.641,.63,-.128),(.921,.554,-.172),
     (.675,.287,-.043),(.678,.131,-.037),(.461,.056,.056),(.68,-.112,-.03),
     (.582,-.161,-.064),(.75,-.33,-.17),(.415,-.29,-.078),(.293,-.367,-.092),
     (.084,-.227,.018),(.016,-.261,.023),(-.054,-.975,-.036),(-.076,-.971,-.036),
     (-.009,-.26,.023)]
FACES=[(0,i+1,i) for i in range(1,33)]+[(0,36,33),(0,1,36),(36,34,33),(36,35,34)]
# release time, transverse and longitudinal coordinates of the crown in the T17 frame,
# release above local street and circumradius. Offsets from OSM, not the camera.
# Underside intersections observed at 21 of 2,541 probe positions on the full assembly.
FALL=[
   (15.31, -3.885, 24.845, 8.93809, 0.067),
   (16.4, -3.515, 12.16, 10.34179, 0.091),
   (19.12, 1.95, 36.055, 9.52814, 0.066),
   (20.62, -5.245, 18.855, 7.27911, 0.075),
   (21.4, -5.7, 30.39, 8.33171, 0.068),
   (21.18, -0.343, 24.485, 9.00902, 0.082),
   (22.08, -3.17, 38.45, 8.77618, 0.083),
   (23.76, -3.81, 26.18, 8.22895, 0.069),
   (23.79, -4.478, 68.58, 7.97504, 0.095),
   (24.16, -2.43, 87.225, 9.34706, 0.073),
   (24.9, -3.713, 76.27, 8.76, 0.086),
   (26.32, -6.51, 107.455, 9.01188, 0.091),
   (26.14, 1.1, 95.54, 8.86489, 0.064),
   (27.04, 1.495, 127.16, 10.35574, 0.068),
   (27.73, -4.637, 73.679, 8.98469, 0.096),
   (29.5, -3.465, 91.17, 9.28608, 0.074),
   (30.02, -4.108, 83.42, 8.5205, 0.084),
   (29.73, 1.583, 86.47, 8.22332, 0.061),
   (30.33, 0.509, 115.984, 8.95957, 0.071),
   (31.04, -6.73, 94.47, 7.98381, 0.083),
   (32.5, -1.0, 100.5, 10.67626, 0.074),
]
PALETTE=[(.592,.228,.036),(.816,.347,.039),(.798,.505,.053),(.843,.435,.068),
         (.57,.14,.02),(.695,.365,.054)]


def az(x):return np.array((cos(x),sin(x),0.))
def xy(u,v):return np.array((-30.3599,-342.8585,0.))+u*az(.15625)+v*az(.15625+pi*.5)
UP=np.array((0.,0.,1.))


def flight(index,ground):
    t0,u,v,h,r=FALL[index]
    rng=Random(795317+index*333)
    phase=rng.random()*tau
    roll=rng.uniform(5.46,8.96)
    spin=rng.uniform(.55,1.18)*rng.choice((1.,-1.))
    drag=rng.uniform(5.14,8.64)
    pitch=rng.uniform(.39,.804)
    p=xy(u,v)
    p[2]=h+float(ground.sample([p[:2]])[0])
    vel=az(.417)*.175-UP*.103
    positions=[]
    rotation=[]
    color=PALETTE[rng.randrange(len(PALETTE))]
    for n in range(8*FPS*14):
        t=n/(8*FPS)
        a=roll*t+phase+.362*sin(t*2.7+.53*phase)
        theta=.161+phase*.17+spin*t+.478*sin(.816*t+phase)
        tilt=pitch*sin(a)+.083*cos(1.6*a)
        x,y=az(theta),az(theta+pi*.5)
        along=y*cos(tilt)+UP*sin(tilt)
        normal=UP*cos(tilt)-y*sin(tilt)
        bank=.481*cos(a*.67+phase)
        side=x*cos(bank)+normal*sin(bank)
        normal=normal*cos(bank)-x*sin(bank)
        if not n%8:
            rotation.append(np.stack([side,along,normal]))
            positions.append(p.copy())
        air=az(.21+.376*sin(.517*t+phase))*(.639+.231*sin(1.077*(t0+t)+.23*phase))
        air+=UP*(.139*sin(1.614*t+phase))
        diff=air-vel
        speed=np.linalg.norm(diff)
        comp=np.dot(normal,diff)
        acc=(diff*(speed*.36)+normal*(.69*comp*abs(comp)))*drag-UP*9.80665
        vel+=acc/(8*FPS)
        p+=vel/(8*FPS)
        if p[2]<-11:break
    positions=np.array(positions)
    rotation=np.array(rotation)
    # Street heights include the raised asphalt over the base triangles.
    surface=ground.sample(positions[:,:2])+.021
    height=positions[:,2]-surface
    stop=int(np.flatnonzero(height<=.01)[0])
    extent=max(abs(z) for _,_,z in FAN)*r
    landing=positions[stop].copy()
    landing[2]=surface[stop]+extent+.003
    # Ease down the last centimetres without a discontinuity of rotation.
    for i in range(stop-9,stop+1):
        w=np.clip((.24-height[i])/.236,0.,1.)
        w=w*w*(3.-2.*w)
        side=rotation[i,0].copy();side[2]=0.
        side/=np.linalg.norm(side)
        dst=np.stack((side,np.cross(UP,side),UP))
        q=(1-w)*rotation[i]+w*dst
        q[0]/=np.linalg.norm(q[0])
        q[2]=np.cross(q[0],q[1]);q[2]/=np.linalg.norm(q[2])
        q[1]=np.cross(q[2],q[0])
        rotation[i]=q
        positions[i]=(1-w)*positions[i]+w*landing
    positions[stop]=landing
    start=round(t0*FPS)
    return start,positions[:stop+1],rotation[:stop+1],r,color


def pose_points(f,index,p,axes,r,c):
    return [f,index,*p,*axes.ravel(),r,*c]


def bake(src,cut,out):
    out.mkdir(exist_ok=False,parents=True)
    ground=Ground(json.loads((src/'metric.json').read_text()))
    script=json.loads((cut/'edit.json').read_text())
    shots={t['name']:t for t in script['shots']}
    if any(k not in shots for k in ('arch','canopy','avenue')):raise ValueError('Avenue edit only')
    camera=np.loadtxt(cut/'camera.txt')
    if script['hash']!=digest(cut/'camera.txt'):raise ValueError('Stale edit')
    first=shots['arch']['first'];last=shots['avenue']['stop']
    if first!=540 or last!=870:raise ValueError('Retiming requires new release times')
    report=[]
    rows=[]
    for i in range(len(FALL)):
        start,p,axes,r,c=flight(i,ground)
        hist=[]
        close=1e4
        for f in range(start,last):
            j=min(f-start,len(p)-1)
            if f<first-1:continue
            row=pose_points(f,i,p[j],axes[j],r,c)
            rows.append(row)
            pos,right,forward,up=optical(camera[f])
            delta=p[j]-pos
            close=min(close,np.linalg.norm(delta))
            dist=np.dot(delta,forward)
            if dist<=.17:continue
            u,v=(np.dot(delta,right),np.dot(delta,up))
            x,y=np.array([u,-v])*camera[f,5]*2048/(36.*dist)+[1024,432]
            if 0<x<2048 and 0<y<864:
                hist.append([f,round(float(x),2),round(float(y),2),round(2*r*camera[f,5]*2048/(36*dist),2)])
        if close<1.14:raise ValueError(('Lens contact',i,close))
        item=dict(index=i,first=start,land=start+len(p)-1,frames=len(hist),
                  min_dist=round(close,3),max_diameter=max([h[3] for h in hist],default=0),image=hist)
        report.append(item)
        print(i,item['land'],len(hist),item['min_dist'],item['max_diameter'])
    with (out/'drop.txt').open('x') as file:
        print('GULOU06',len(FAN),len(FACES),len(rows),file=file)
        for pt in FAN:print(*pt,file=file)
        for t in FACES:print(*t,file=file)
        for row in sorted(rows):print(*row[:2],*(f'{v:.8f}' for v in row[2:]),file=file)
    data=dict(first=first,stop=last,tracking=report,script=script['hash'],
              geometry=digest(src/'metric.json'),flight=digest(out/'drop.txt'))
    with (out/'gust.json').open('x') as fd:json.dump(data,fd,indent=1,allow_nan=False)


if __name__=='__main__':
    bake(*map(Path,sys.argv[1:]))
