"""Freeze the five museum headings as triangles using Blender 4.5.

VR34 documents colour, placement and layout. The words on the smaller
awards are readings aided by the Archive's description. No dates, seals
or signatures extrapolated from the small type at the foot of a panel.
"""
from pathlib import Path
import argparse,sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit import Edge,letters


class Lines:
    def __init__(self):
        self.p,self.t,self.index=[],[],0

    def add(self,label,vertices,triangles):
        if not triangles or label!='enamel':raise ValueError('Missing text outline')
        self.p.append(np.asarray(vertices,'<f4'))
        self.t.append(np.asarray(triangles,'<u4')+self.index)
        self.index+=len(vertices)


def make(dest):
    if dest.exists():raise FileExistsError(dest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arrays={}
    # Local X goes to the viewer's left. Positive relief approaches the
    # camera. Within each plate elevations are relative to the centre.
    rows=[
        [('南京大学',.063,.086,.122,1.069),('校史研究室',-.064,.082,.105,1.)],
        [('全国档案系统先进集体',.068,.053,.059,.965)],
        [('南京大学',.083,.094,.151,1.07),('档案馆',-.088,.093,.156,1.075)],
        [('科技事业单位档案管理',-.013,.066,.061,.786),('国家一级',-.095,.034,.063,1.)],
        [('江苏省',.094,.069,.141,1.),('爱国主义教育基地',-.011,.063,.076,.98)]]
    for k,titles in enumerate(rows):
        mesh=Lines()
        front=Edge(mesh,(0.,0.),(-1.,0.))
        for text,base,size,pitch,xscale in titles:
            letters(front,text,0,base,.00046,size,pitch,'enamel',stretch=xscale)
        p,t=map(np.concatenate,(mesh.p,mesh.t))
        # Standardise the extrusion rather than relying on font units. The
        # backs have to engage the metal, including the small second row.
        p[:,1]=np.interp(p[:,1],(p[:,1].min(),p[:,1].max()),(-.00037,.00141))
        txt=np.array([s[0] for s in titles])
        if len(mesh.p)!=sum(map(len,txt)) or len(t)<900 or t.max()>=len(p):
            raise ValueError('Check front outlines')
        if np.max(abs(p[:,0]))>.307 or np.max(abs(p[:,2]))>.161:raise ValueError('Outside border')
        for suffix,arr in (('p',p),('t',t),('words',txt)):arrays[str(k)+suffix]=arr
        print(k,' '.join(txt),len(mesh.p),p.min(0),p.max(0),len(t))
    with dest.open('xb') as f:np.savez_compressed(f,**arrays)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    make(parser.parse_args().out)
