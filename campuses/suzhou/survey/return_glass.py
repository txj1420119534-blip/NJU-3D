"""Removable two-storey pane continuation below the sloping sill.

South elevation study only. It is not a change to the pinned N8 campus.
"""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from crown import GLASS,TOE,LEFT,BACK,TOP,T


def continuation(m):
    # Red backing ends at Y -148.062 in this bay. Keep the coloured
    # panels behind and the independent wing corner at X=20.60.
    x=(18.061,19.46,20.528)
    levels=(5.313,9.52,TOE-.074)
    y=-148.126
    for i,X in enumerate(x):
        a=X if i==0 else X-.024
        b=X+.024
        m.slab('anodized',a,y-.034,b,y+.04,levels[0]-.02,levels[-1]+.02)
        m.slab('steel',a+.004,y-.04,b-.004,y-.034,levels[0]-.02,levels[-1]+.02)
    for j,h in enumerate(levels):
        for i,(a,b) in enumerate(zip(x,x[1:])):
            a+=.024
            b-=.024
            m.slab('iron',a,y-.03,b,y+.036,h-.017,h+.017)
            if j<2:
                mat='graphite' if j==1 else 'sky'
                m.slab(mat,a,y,b,y+.019,h+.017,levels[j+1]-.017)
    # Short horizontal shadow behind the junction between the folded
    # toe and the coated screen below it.
    m.slab('iron',18.103,BACK,20.524,y+.032,TOE-.053,TOE)
    # Concealed reveal above the western corner of the large glazed face.
    m.slab('steel',LEFT-.177,GLASS-.044,LEFT-.02,GLASS-.012,TOP-.463,TOP+.029)
    m.slab('steel',LEFT-.02,GLASS-.044,LEFT,GLASS-.012,TOP-T,TOP)
