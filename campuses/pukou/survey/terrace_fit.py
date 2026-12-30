"""Image-space checks on the west hill. Record image coordinates only.

Manually traced on the NJU VR panorama tiles. Rig G comes from upper_fit,
3-05 left, and V from the Lixing solution, 3-01 left. Camera orientation
and building datums stay fixed when fitting the side streets.
"""
import numpy as np
import lixing as l
import upper as u
from upper_fit import rigs
from backcourt_fit import crop
from platform_fit import camera_matrix,project,backproject

# Horizontal scanline readings in a further crop of G at (356,316),
# enlarged by 1.62. Upper foliage obscures both curbs by the last pair.
SCAN=((203,283,790),(260,326,704),(322,393,610),(400,456,510),
      (454,516,420),(498,554,360),(548,598,290))
HEIGHT=(4.29,4.754,5.311,5.677,5.833,6.025,6.106)
BUMP=((379,486),(425,486))


def cameras():
    src=rigs(u.AIR,u.WEST)
    src["V"]=crop(l.EYE,"left",2560,0,0,.38)
    return src


def initial():
    G=cameras()["G"]
    pts=np.array([[[a,y],[b,y]] for a,b,y in SCAN])/1.62+[356,316]
    return pts,np.array([backproject(*G,pair,2,z) for pair,z in zip(pts,HEIGHT)])


def edges(tri):
    pairs=tri[:,[0,1,1,2,2,0]].reshape(-1,2,3)
    _,idx,count=np.unique(np.sort(pairs,axis=1),axis=0,return_index=True,return_counts=True)
    return pairs[idx[count==1]]


def check(tri):
    """Intersect a horizontal image row with the projected pavement edges.

    Exclude turnouts by looking only at the edge of the trunk. Some
    measurements at the bottom of a path are necessarily one-sided.
    """
    from terraces import center
    pts,xyz=initial()
    outline=edges(tri)
    x,y,_=outline.transpose(2,0,1)
    v=y-center(9,x)
    uv=project(camera_matrix(*cameras()["G"]),outline)
    widths=[]
    for pair in pts:
        row=[]
        for side,(tx,ty) in zip([-1,1],pair):
            a,b=uv.transpose(1,2,0)
            mask=(((a[1]<=ty)&(ty<b[1]))|((b[1]<=ty)&(ty<a[1])))&(np.min(v*side,axis=1)>.895)
            if not mask.any():
                row.append(None)
                continue
            k=(ty-a[1,mask])/(b[1,mask]-a[1,mask])
            delta=a[0,mask]+k*(b[0,mask]-a[0,mask])-tx
            row.append(float(delta[np.argmin(abs(delta))]))
        widths.append(row)
    error=np.array([d for row in widths for d in row if d is not None])
    if len(error)<10:raise ValueError(("Missing curbs",widths))
    return dict(prior_m=xyz.round(4).tolist(),edge_px=widths,count=len(error),
                rms_px=float(np.mean(error**2)**.5),max_px=float(max(abs(error))))
