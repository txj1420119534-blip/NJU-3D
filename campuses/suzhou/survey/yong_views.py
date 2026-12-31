"""Render the river bend from F, the three facades, entrances and backs."""
from argparse import ArgumentParser
from math import radians,cos,sin,tan
from pathlib import Path
from unittest.mock import patch
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import loggia_views
from yong_camera import solve,xyz
from ren_frame import site as world
from revision import read

GATES=('RenBend','YongNorth','YongRiver','YongStreet','RenPostDesk','RenClinicDesk')
DETAIL=[
    ('YongFront','勇园甲 · 南面',0,(20.,-37.,22.8),(20.,0.,22.8),16.2),
    ('YongStepsB','勇园乙 · 竖窗',1,(-7.,-13.,31.4),(5.8,0.,33.1),19.57),
    ('YongShade','勇园丙 · 顶层与窗头',2,(43.15,-10.,38.23),(33.14,0.,37.48),25.41),
    ('YongTurn','勇园甲 · 取件点外',0,(33.,-14.,1.66),(25.,0.,6.68),15.58)]


def cameras(key,model):
    if key=='bend':
        views={}
        for i in (52,53):
            (x,y,z,az,el,f,r),_=solve(i)
            az,el=radians(az),radians(el)
            p=world(x,y)
            q=world(x+40.*cos(az),y+40.*sin(az))
            views['Yong'+str(i)]=dict(eye=[*p,z],target=[*q,z+40.*tan(el)],
                                       lens=36.*f/1920.,roll=radians(r),ortho=0)
        return views,[1920,1080]
    base=read(model/'campus.json')['cameras']
    views={k:base[k] for k in GATES}
    def place(i,u,t,z):
        a,b,_=xyz(i,u,0.)
        c,d,_=xyz(i,u+1.,0.)
        return [*world(a-t*(d-b),b+t*(c-a)),z]
    for k,label,i,p,q,f in DETAIL:
        views[k]=dict(label=label,eye=place(i,*p),target=place(i,*q),lens=f,ortho=0)
    if key=='detail':views={k:views[k] for k,*_ in DETAIL}
    return views,[1152,648]


def capture(**kwargs):
    with patch.object(loggia_views,'cameras',cameras):
        loggia_views.capture(**kwargs)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('key',choices=['bend','detail','court'])
    for k in ('site','folder','exe','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--spp',type=int,choices=[4,9,16],default=4)
    cli.add_argument('--scratch',type=Path)
    capture(**vars(cli.parse_args()))
