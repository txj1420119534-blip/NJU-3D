"""Reversible film reflectors. Do not add props to the surveyed scene."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sight import transform


def spot(out,frame,from_point,target,power,reach,cosine):
    T=transform(frame)
    p=np.array(T(from_point))
    n=np.array(T(target))-p
    n/=np.linalg.norm(n)
    print(*(f'{f:.8f}' for f in [*p,*power,reach,*n,cosine]),file=out)


def bounce(original,path):
    """Add a warm white bounce from two positions under the trees."""
    with path.open('x') as out:
        out.write(original.read_text().rstrip()+'\n')
        # Same grid and rotation as monuments.py. The reflectors only
        # affect surfaces close to the stone lintel and the wall base.
        wall=(26.52,-233.28,-7.565,.153)
        for i in (-1,1):
            spot(out,wall,(.715+i*1.34,-3.57,1.163),(.765+i*.811,-.41,1.75),
                 (2.27,2.096,1.845),6.73,.832)


if __name__=='__main__':bounce(*map(Path,sys.argv[1:]))
