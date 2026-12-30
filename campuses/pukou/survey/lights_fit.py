"""1-22 upper cube. Estimate the diagonal spacing of the wooden ceiling trays."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import basis
from lecture_site import FRAME


def solve(height=7.057):
    a,b,h,*angles=FRAME
    eye,right,fwd,up=basis((a,-b,h,*angles))

    def xy(p,z=height):
        d=(np.asarray(p)-320.)/320.
        rays=up+right*d[:,0,None]+fwd*d[:,1,None]
        return (eye+(z-h)*rays/rays[:,2,None])[:,:2]

    # Lamps on the two cropped coffer halves by the stage are offset.
    # Do not use them to estimate the pitch.
    index=np.array([(-3,-1),(3,-1),(-2,0),(2,0),(-1,1),(1,1),(0,2)],float)
    uv=[(12,365),(611,292),(123,447),(529,392),(229,540),(436,516),(350,625)]
    lights=xy(uv)
    spacing=np.sum((lights-lights.mean(axis=0))*index)/np.sum((index-index.mean(axis=0))**2)
    centre=(lights-spacing*index).mean(axis=0)
    residual=np.linalg.norm(lights-centre-spacing*index,axis=1)
    rim=xy([(66,450),(120,392),(185,448),(131,524)])
    return dict(lamp_z=height,offset=centre.tolist(),step=spacing,pitch_m=spacing*np.sqrt(2.),
                edge_m=np.linalg.norm(rim-np.roll(rim,1,axis=0),axis=1).mean(),
                fit_n=len(index),median_m=np.median(residual),peak_m=residual.max(),
                corners_m=xy([(68,338),(552,278)],6.42).tolist(),
                vents_m=xy([(119,352),(507,301)],7.031).tolist(),
                bridge_m=xy([(96,425),(551,389),(105,517),(552,470)],6.274).tolist(),
                projector_m=xy([(328,555)],5.91).tolist())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    args=p.parse_args()
    with args.out.open("x") as f:
        json.dump([solve(z) for z in (7.057,6.92,7.21)],f,indent=2)
