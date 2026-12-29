"""Join a 32 m regional height field to the fine campus exterior grid."""
from math import hypot

import numpy as np

from frame import HERE,load


def outside(p,s):
    relief=load(HERE/"relief.json")
    X,Y=s.X,s.Y
    left,bottom,right,top=map(int,(X[0],Y[0],X[-1],Y[-1]))
    z=np.asarray(relief["z"],float)
    d=relief["step"]
    assert not d%s.step
    xx=np.arange(z.shape[1])*d+relief["x"]
    yy=np.arange(z.shape[0])*d+relief["y"]
    assert left in xx and right in xx and bottom in yy and top in yy
    rim=set()
    vertex=[];lookup={}
    faces=[];material=[]
    for j,y in enumerate(yy):
        for i,x in enumerate(xx):
            if left<x<right and bottom<y<top:continue
            a=min(right,max(left,x));b=min(top,max(bottom,y))
            u=min(1.,hypot(a-x,b-y)/112.)
            u*=u*(3-2*u)
            h=z[j,i] if u>=1 else s.z(a,b)*(1-u)+z[j,i]*u
            lookup[x,y]=len(vertex)
            vertex.append((float(x),float(y),float(h)))
    for j,y in enumerate(yy[:-1]):
        for i,x in enumerate(xx[:-1]):
            if left<=x<right and bottom<=y<top:continue
            corners=[(x,y),(x+d,y),(x+d,y+d),(x,y+d)]
            ids=[]
            for (a,b),(u,v) in zip(corners,corners[1:]+corners[:1]):
                ids.append(lookup[a,b])
                # Triangulate the transition strip with the exact fine-grid
                # edge knots. This avoids both skirts and open T junctions.
                horizontal=b==v and b in (bottom,top) and left<=min(a,u)<right
                vertical=a==u and a in (left,right) and bottom<=min(b,v)<top
                if not (horizontal or vertical):continue
                rim.add((a,b))
                for k in range(s.step,d,s.step):
                    r=a+(u-a)*k//d;t=b+(v-b)*k//d
                    rim.add((r,t));ids.append(len(vertex))
                    vertex.append((int(r),int(t),s.z(r,t)))
            h=sum(vertex[k][2] for k in ids)/len(ids)
            mat="terrain"+str(round(11*max(0.,min(1.,(h+4)/66))))
            if len(ids)>4:
                center=len(vertex);vertex.append((x+d/2,y+d/2,h))
                f=[(center,a,b) for a,b in zip(ids,ids[1:]+ids[:1])]
            else:
                a,b,c,e=ids
                f=[(a,b,c),(a,c,e)]
            faces.extend(f);material.extend([mat]*len(f))
    assert len(rim)==2*(len(X)+len(Y)-2)
    from materials import MAT
    p.add(vertex,faces,"outer")
    p.materials[-len(material):]=[MAT[m] for m in material]
    # Far beyond the measured ring a low neutral ground plane closes the view.
    p.top(-304,0,-52.7,17800,17800,"outer")
    print("Regional DEM",len(vertex),len(faces),"shared boundary knots",len(rim),flush=True)
