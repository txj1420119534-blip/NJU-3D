"""Separate the monument inspection from ordinary pedestrian routes.

The usual stride limits and issue records remain unchanged. Reconstruct
the three foot tracks from the same path tangents as film.cpp. A high
step must be upward, at one of the two specific southern noses in order,
with both measured stone surfaces present at the surveyed levels.
"""
import numpy as np


def inspect(star,pts,aim,frames,floor,materials,limit):
    if not star or len(star)!=5 or len(star[3])!=4:
        raise ValueError("P72 star geometry required for plinth assessment")
    x,y,z,rings,_=star
    radius,height=np.asarray(rings).T
    if (not np.allclose([x,y,z],[2.5,-73.9,-3.54],atol=.001,rtol=0.)
            or not np.allclose(radius,[7.54,6.077,3.811,2.356],atol=.001,rtol=0.)
            or not np.allclose(height,[.053,.367,.681,.995],atol=.001,rtol=0.)):
        raise ValueError("Reassess the plinth against the survey before use")
    direction=aim[:,:2]-pts[:,:2]
    unit=direction/np.linalg.norm(direction,axis=1)[:,None]
    right=unit[:,::-1]*[1.,-1.]
    crossings=[]
    for i,offset in enumerate((-.19,0.,.19)):
        xy=pts[:,:2]+right*offset-(x,y)
        dist=np.linalg.norm(xy,axis=1)
        selected=np.flatnonzero(np.abs(np.diff(floor[:,i]))>limit)+1
        if len(selected)!=2:raise ValueError("Expected exactly two large rises per foot track")
        for j,k in enumerate(selected,1):
            foot=xy[k-1:k+1]
            r=dist[k-1:k+1]
            levels=floor[k-1:k+1,i]-z
            mat=materials[k-1:k+1,i].tolist()
            if (not np.all(np.abs(foot[:,0])<.314) or not np.all(foot[:,1]<0.)
                    or not r[0]>r[1] or r[0]<radius[j]-.004 or r[1]>radius[j]+.003
                    or np.max(np.abs(r-radius[j]))>.058
                    or np.max(np.abs(levels-height[j-1:j+1]))>.011
                    or not .301<levels[1]-levels[0]<.326
                    or not all(q in ("star_tile0","star_tile1","star_tile2","star_tile3",
                                     "star_lip","star_rim","dryjoint") for q in mat)):
                raise ValueError(f"Unmatched plinth step at frame {frames[k]}, track {i}")
            crossings.append(dict(offset_m=offset,ring=j,frame=int(frames[k]),
                                  radius_m=r.round(5).tolist(),above_base_m=levels.round(5).tolist(),
                                  xy_m=(foot[-1]+(x,y)).round(5).tolist(),stone=mat))
    return dict(ordinary_walk=False,reason="Monument inspection, two high ledges",
                expected_rise_m=.314,crossings=crossings)
