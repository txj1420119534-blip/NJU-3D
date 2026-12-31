"""Compare daylight responses at fixed H4 geometry, camera and sun."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from facade_pairs import read,require,digest,audit,publish
from hinge_views import cameras
import hinge_light

MESH='d4046135639c53c103962d4aa8fb64770cb8d8e65ca66cbc66736ab7665e43e0'
VIEWS=[
    ('Lawn35',None,'F35    从连桥北侧看坡道，右边是斜玻璃与上层窗之间的折线。'),
    ('Lawn35',(560,24,960,249),'F35    斜面上原有的深色条带变浅，能看到上层窗格的倒影。'),
    ('Lawn22',(560,109,960,334),'F22    在桥下向北看，近端的黑色框线和上方暗檐仍然可见。'),
    ('Lawn75',(560,60,960,285),'F75    末段受树冠遮挡。二次反射只影响少数位置，这段的局部误差反而增大。')]


def make(left,right,scores,out):
    folders=(left,right)
    records=audit(folders,'fold',cameras('fold',None),(MESH,MESH),True)
    a,b=records
    stats=read(scores)
    require(stats['images']==[digest(f/'fold.json') for f in folders] and
            stats['model']==a['assembly'] and
            stats['script']==digest(HERE/'hinge_colour.py') and
            b['gate']['script']==stats['response']==digest(Path(hinge_light.__file__)) and
            b['gate']['weight']==stats['selected']==hinge_light.WEIGHT and
            a['gate']['after']==hinge_light.PARENT,'render pair')
    end=stats['sampled']['end']
    require(end[0]['mae']<end[1]['mae'],'check end caption')
    publish(folders,'fold',records,
            ('原版     只取第一层倒影','修订     追踪上层玻璃的第二次反射'),
            VIEWS,'南雍楼    /    斜窗里的倒影',
            '两列使用同一套整校模型、镜头和日光。首行是全幅，其余为等比局部。'
            '快速预览的反射权重来自影像估计。','hill-glint.jpg',out)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('left','right','scores','out'):cli.add_argument(k,type=Path)
    make(**vars(cli.parse_args()))
