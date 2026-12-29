"""Ground profile of the west field, 2-20 front/down. Not a cadastral limit."""
from pathlib import Path
import argparse
import json
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import backproject
from residence import WINTER
from xiping import DIRT,DIAMOND,BASES

# First used row and column 15,6 and 13,6 on 8704. The other two
# crops start at (0,0) and (1024,0) on the 4352-pixel floor face.
A=WINTER,"front",(1792.*.41,-2816.*.41,4352.*.41)
B=WINTER,"front",(1792.*.41,-1792.*.41,4352.*.41)
C=WINTER,"floor",(2176.*.52,2176.*.52,2176.*.52)
D=WINTER,"floor",(1152.*.6,2176.*.6,2176.*.6)


def project_foot(cam,coords):
    return backproject(*cam,np.array(coords).reshape(-1,2),2,DIRT)[:,:2]


def solve():
    corner=project_foot(A,[1119,64,894,0])
    north=project_foot(B,[742,373,311,232,203,325,126,418])
    west=project_foot(A,[38,188,5,346,33,623])
    south=project_foot(D,[174,4,236,98,343,200,410,264,516,340,604,393,664,265])
    east=project_foot(A,[889,629,1010,334,1079,173])
    # Do not overstate the agreement at the seam. These are three
    # different work crops of the same registered panorama.
    near=np.array([west[-1],south[0],project_foot(C,[686,0])[0]])
    loop=np.vstack((corner,north,west[:2],np.mean(near,axis=0),south[1:],east))
    np.testing.assert_allclose(loop,DIAMOND,atol=.05)
    bases=project_foot(A,[1052,102,942,297,650,189])
    np.testing.assert_allclose(bases,BASES[:3],atol=.02)
    return dict(fence_m=loop.round(3).tolist(),seam_m=near.round(3).tolist(),
                seam_max_m=round(float(np.linalg.norm(near[None]-near[:,None],axis=2).max()),4),
                three_bases_m=bases.round(3).tolist(),fourth_estimated=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("out",type=Path)
    opt=ap.parse_args()
    with opt.out.open("x") as f:json.dump(solve(),f,indent=2)
