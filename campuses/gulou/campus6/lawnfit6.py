"""Read the summer path and grade below the reconstructed camera.

Calibrate in x/y pixel centres using the unscaled 960 x 720 W47 raster from
photographs6.csv. The calibration uses only these points and real campus
facets. It must not be used as a topographic survey. The local frame below
is right handed (east along facade, towards the tower, up), in metres.
"""
from pathlib import Path
import argparse,json,sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry6 import Stage
from resection6 import geometry
from travelling6 import digest

# Rectilinear path from pavement joints to the bottom of the picture.
# Measurements alternate between grass and kerb by a few pixels.
EDGES=[(626,421,629),(640,390,670),(660,350,743),(680,313,811),(705,266,889)]
# Very approximate adult heights only. No silhouettes or faces are stored.
LEVELS=[(489,616,545),(523,616,544),(604,620,534),(651,621,513),(681,610,564)]
ANGLE=np.arctan2(.15805,.98743)
E,N=np.cos(ANGLE),np.sin(ANGLE)
BASIS=np.array([[E,N,0.],[-N,E,0.],[0.,0.,1.]])


class Camera:
    def __init__(self,pose):
        self.values=np.array(pose.split(),float)
        self.pos=BASIS@self.values[:3]
        yaw,pitch=np.deg2rad(self.values[3:5])
        yaw-=ANGLE
        self.fwd=np.array([-np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)])
        self.right=np.array([np.cos(yaw),np.sin(yaw),0])
        self.up=np.cross(self.right,self.fwd)
        self.f=960*self.values[5]/36.
        self.K=np.array([self.right,self.up,self.fwd])

    def direction(self,x,y):
        return self.fwd+(x-479.5)/self.f*self.right-(y-359.5)/self.f*self.up

    def image(self,p):
        x,y,z=np.moveaxis((p-self.pos)@self.K.T,-1,0)
        return np.stack([479.5+self.f*x/z,359.5-self.f*y/z],axis=-1)


class Ground:
    """Select actual projected faces. Index in 2 metre tiles for local queries."""
    def __init__(self,s):
        v,t,_=geometry(s,'gulou_ground_court_06')
        self.v=v@BASIS.T
        mesh,=[i for i,z in enumerate(s.parts) if z['name']=='gulou_ground_court_06']
        t=t.astype(int)
        self.slots=s.geo[mesh][2]
        self.faces=self.v[t]
        self.s=s
        self.id=mesh
        self.lo=self.faces.min(1)
        self.hi=self.faces.max(1)
        self.area=np.flatnonzero((self.lo[:,0]<40)&(self.hi[:,0]>-40)&
                                 (self.lo[:,1]<-12)&(self.hi[:,1]>-91))
        self.blocks={}
        for k in self.area:
            a,b=np.floor(self.lo[k,:2]/2).astype(int)
            c,d=np.floor(self.hi[k,:2]/2).astype(int)
            for i in range(a,c+1):
                for j in range(b,d+1):self.blocks.setdefault((i,j),[]).append(k)
        self.cache={}

    def point(self,x,y,slot=False):
        tile=(int(x//2),int(y//2))
        if tile not in self.cache:
            index=np.array(self.blocks[tile])
            v=self.faces[index]
            x1=np.concatenate([v[:,:,:2],np.ones_like(v[:,:,:1])],axis=2)
            m=abs(np.linalg.det(x1))>1.e-9
            self.cache[tile]=(index[m],np.linalg.inv(x1[m]),v[m,:,2])
        index,inv,heights=self.cache[tile]
        w=np.einsum('j,ijk->ik',(x,y,1.),inv)
        use=np.nonzero(w.min(1)>-1.e-7)[0]
        if not len(use):raise ValueError(('Unresolved floor',x,y))
        z=np.einsum('ij,ij->i',w[use],heights[use])
        if slot:return float(z.max()),int(self.slots[index[use[z.argmax()]]])
        return float(z.max())

    def trace(self,o,d):
        # Two-sided ray against grade and edges, including horizontal joins.
        a,b,c=self.faces[self.area].transpose((1,0,2))
        edge=b-a;side=c-a
        q=np.cross(d,side)
        det=np.einsum('ij,ij->i',edge,q)
        div=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1.e-9)
        s=o-a
        u=div*np.einsum('ij,ij->i',s,q)
        m=np.cross(s,edge)
        v=div*(m@d)
        t=div*np.einsum('ij,ij->i',side,m)
        good=(t>0)&(u>=0)&(v>=0)&(u+v<=1)
        if not good.any():return None
        return o+d*float(t[good].min())


def calibrate(s,fit):
    if fit['scene']!=digest(s.src/'survey.geo'):raise ValueError('Surface mismatch')
    ground=Ground(s)
    output={}
    for row in fit['solutions']:
        cam=Camera(row['pose'])
        key=row['id']
        edges=[]
        for y,u,v in EDGES:
            a,b=[ground.trace(cam.pos,cam.direction(x,y)) for x in (u,v)]
            if a is None or b is None:continue
            edges.append(dict(at=y,left=a.tolist(),right=b.tolist(),width=float(b[0]-a[0])))
        adults=[]
        for x,y,top in LEVELS:
            p=ground.trace(cam.pos,cam.direction(x,y))
            if p is None:continue
            ray=cam.direction(x,top)
            head=cam.pos+ray*((p[1]-cam.pos[1])/ray[1])
            adults.append(dict(foot=p.tolist(),height=float(head[2]-p[2])))
        print(key,'edge width',np.round([q['width'] for q in edges],2),
              'height',np.round([q['height'] for q in adults],2))
        print('points',np.round([[q['left'][0],q['right'][0],q['left'][1]] for q in edges],2))
        print('feet',np.round([q['foot'] for q in adults],2))
        output[key]=dict(edges=edges,figures=adults)
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['stage','fit','dest']:p.add_argument(name,type=Path)
    o=p.parse_args()
    fit=json.loads(o.fit.read_text())
    result=calibrate(Stage(o.stage),fit)
    with o.dest.open('x') as dst:
        json.dump(dict(resection=digest(o.fit),raster=[960,720],readings=result),dst,indent=2,allow_nan=False)
