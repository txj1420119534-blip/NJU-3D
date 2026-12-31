"""Extents of the actual indexed elevations in camera space, metres.

Decode packed local positions and rotate each viewing axis into part
space. Only elevation batches are considered, including all placements.
"""
import numpy as np


def extents(scene,buffer):
    result={}
    for name,indices in scene["elevations"].items():
        pose=scene["cameras"][name]
        centre=np.array(pose["target"])
        delta=centre-np.asarray(pose["eye"])
        horizontal=np.linalg.norm(delta[:2])
        if horizontal<=0 or abs(delta[2])>1.e-7:
            raise ValueError("Expected a level facade view "+name)
        a,b=delta[1]/horizontal,-delta[0]/horizontal
        limits=[]
        for index in indices:
            mesh=scene["mesh"][index]
            raw=np.frombuffer(buffer,dtype="<u2",count=4*mesh["nv"],offset=mesh["v"])
            ins=np.frombuffer(buffer,dtype="<f4",count=6*mesh["n"],offset=mesh["inst"])
            # Use the horizontal extrema of the actual mesh. Projecting
            # axis-aligned bounding boxes can overestimate a rotated
            # gable's projected width by nearly a factor of two.
            xyz=raw.reshape(-1,4)[:,:2]*(np.asarray(mesh["span"][:2])/65535.)+mesh["origin"][:2]
            z=mesh["origin"][2]
            top=z+mesh["span"][2]
            dots={}
            for x,y,h,k,c,s in ins.reshape(-1,6).astype(float):
                if (c,s) not in dots:
                    q=xyz[:,0]*(a*c+b*s)+xyz[:,1]*(b*c-a*s)
                    dots[c,s]=q.min(),q.max()
                lo,hi=dots[c,s]
                offset=(x-centre[0])*a+(y-centre[1])*b
                limits.append((k*lo+offset,k*hi+offset,k*z+h-centre[2],k*top+h-centre[2]))
        left,right,low,high=np.array(limits).T
        result[name]=[float(x) for x in (-left.min(),right.max(),-low.min(),high.max())]
    return result
