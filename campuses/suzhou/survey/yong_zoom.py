"""Re-render a 960 x 288 off-axis window on the original image plane."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import yong_views as scene
from revision import require

BOX=(132,330,960,288)


def cameras(key,model):
    require(key=='heads','crop name')
    views,(W,H)=scene.cameras('bend',model)
    x,y,w,h=BOX
    for k,p in views.items():
        require('offset' not in p and p['ortho']==0 and p['roll']!=0,k)
        f=p['lens']*W/w
        dx=(.5*W-x)/w-.5
        dy=(.5*H-y-.5*h)/w
        # Check equal angular offsets in rolled camera coordinates, including
        # non-centred subpixel locations, before casting fresh 3D rays.
        for a,b in ((.5,.5),(w-.5,.5),(w-.5,h-.5),(.5,h-.5),(63.1,88.8)):
            old=np.array([x+a-.5*W,.5*H-y-b])*36./(p['lens']*W)
            new=np.array([a-w*(.5+dx),.5*h+w*dy-b])*36./(f*w)
            require(np.max(abs(old-new))<1e-12,'sensor crop')
        p.update(offset=[dx,dy],lens=f)
    return views,[w,h]


def run(**kwargs):
    with patch.object(scene.loggia_views,'cameras',cameras):
        scene.loggia_views.capture(key='heads',**kwargs)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','folder','exe','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--spp',type=int,choices=[4,16,36,64],default=36)
    cli.add_argument('--scratch',type=Path)
    run(**vars(cli.parse_args()))
