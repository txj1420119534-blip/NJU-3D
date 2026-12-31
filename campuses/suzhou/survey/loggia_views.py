"""Shoot three Ren facades and the sheltered deck from the whole campus."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import court_views
import hinge_light
from ren_frame import site as world
from revision import read,require

GATES=('RenPhoto','RenBend','RenWall','RenSide')
EXTRA=[
    ('RenUpper','甲栋 · 角窗与顶层百叶',(29.3,-15.21,20.17),(20.,-5.54,19.43),23.8),
    ('RenSouth','丙栋 · 露台与连廊',(-5.364,20.18,9.66),(-7.25,36.29,12.28),18.58),
    ('RenPlatform','丙栋 · 架空露台',(-7.46,31.42,6.15),(-1.06,39.,6.12),17.18),
    ('RenCorner','丙栋 · 东墙外望',(7.1,28.3,12.64),(-3.1,38.9,15.82),17.95),
    ('RenRowE','戊栋 · 南面',(-36.54,58.12,15.62),(-50.07,79.77,16.71),17.4),
    ('RenBackC','丙栋 · 背街',(-29.1,70.5,10.3),(-27.45,50.,14.31),16.1)]


def cameras(key,site):
    source=read(site/'campus.json')['cameras']
    a={k:source[k] for k in GATES}
    def point(x,y,z):return [*world(x,y),z]
    for k,label,p,q,f in EXTRA:a[k]=dict(label=label,eye=point(*p),target=point(*q),lens=f,ortho=0)
    groups=dict(bays=tuple(a),front=GATES,deck=tuple(a)[4:])
    return {k:a[k] for k in groups[key]},[1152,648]


def capture(site,folder,key,out,exe,spp,scratch=None):
    require(read(folder/'assembly.json')['summary']['parts']==1138,'complete scene')
    with (patch.object(court_views,'cameras',lambda name:cameras(name,site)),
          patch.object(court_views,'TemporaryDirectory',
                       lambda dir:TemporaryDirectory(dir=scratch or dir,prefix='sz-loggia-')),
          patch.object(court_views.slot_render,'tool',hinge_light.tool)):
        court_views.capture(site,folder,exe,key,out,spp,False)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('key',choices=['bays','front','deck'])
    for k in ('site','folder','exe','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--spp',type=int,choices=[4,9,16],default=4)
    cli.add_argument('--scratch',type=Path,help='Parent for temporary expanded mesh only')
    capture(**vars(cli.parse_args()))
