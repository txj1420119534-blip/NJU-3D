"""Glass door graphics, Arts. Letter geometry only. Run with Blender 4.5.
A10671-08 and the university introduction, EA01. No logo or photo in the kit.
"""
import argparse,sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit import Edge,letters
from platefont6 import Lines


def make(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data={}
    for k,(text,x,z) in enumerate((('团结奋斗',-.407,1.951),('争先进位',.407,1.951),
                                    ('坐言起行',-.407,1.783),('应势而动',.407,1.783),
                                    ('南京大学',-.734,2.109))):
        shapes=Lines()
        edge=Edge(shapes,(0,0),(1,0))
        ink=[]
        for j,ch in enumerate(text):
            gold=k<4 and j==[2,2,3,3][k]
            if k==4:size,span=.043,.061
            elif gold:size,span=.130,.148
            else:size,span=.111,.148
            letters(edge,ch,x+(j-1.5)*span,z,.0,size,span,'enamel',stretch=.956)
            ink+=[int(gold)]*len(shapes.t[-1])
        p,t=map(np.concatenate,(shapes.p,shapes.t))
        if len(ink)!=len(t) or len(shapes.p)!=4:raise ValueError('Check letter shapes')
        p[:,1]=np.interp(p[:,1],(p[:,1].min(),p[:,1].max()),(-.0023,.00025))
        for suffix,val in [('p',p),('t',t),('ink',np.array(ink,dtype='u1')),('legend',np.array(text))]:
            data[str(k)+suffix]=val
        print(text,len(t),p.min(0),p.max(0),sum(ink))
    with out.open('xb') as f:np.savez_compressed(f,**data)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    make(cli.parse_args().out)
