"""Read back all ten Ren pairs and show the two photo directions and deck."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from facade_pairs import digest,require,audit,publish
from loggia_views import cameras,hinge_light

MODELS=('d4046135639c53c103962d4aa8fb64770cb8d8e65ca66cbc66736ab7665e43e0',
        'e22977ed6ce76ed603373e189cca5ed72b5df14ce9d3cde94224266e88b31765')
VIEWS=[
    ('RenPhoto',None,'F51    甲栋在院路左侧，五排阳台的宽口逐层交错，窄口上下对齐。'),
    ('RenUpper',None,'甲栋    顶层百叶下的第二排窗转过东端墙，栏板后方是凹阳台。'),
    ('RenBend',(42,315,618,639),'F53    左下角是商业街。在它后面，丙栋的底排退到露台之上。'),
    ('RenPlatform',None,'丙栋    在露台上望向东侧，右边的廊桥通往丁栋方向。')]


def make(site,left,right,out):
    folders=(left,right)
    records=audit(folders,'bays',cameras('bays',site),MODELS,False)
    a,b=records
    require(a['gate']['script']==digest(Path(hinge_light.__file__)) and
            b['assembly']['exchange']=='8094e3c4d8b5626493c0fbddbd3b1526af5a1b57f3340db8591d490147d40d33'
            and len(a['poses'])==10,'version')
    publish(folders,'bays',records,
            ('原版     三栋各五排，洞口朝向一致','修订     逐层错开，丙栋下部做露台'),
            VIEWS,'仁园    /    从院路到架空露台',
            '两列使用同一组摄影机及日光。第三行取自全图左下部。'
            '层高、窗宽、栏板与露台按影像估计。','ren-loggias.jpg',out)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','left','right','out'):cli.add_argument(k,type=Path)
    make(**vars(cli.parse_args()))
