"""N8 full HD landing edit with a level gaze across the inside of the turn.

The source camera fixes, exposure, placement and output rate stay locked.
A render has its own directory and manifest even if the 720p test is present.
"""
from argparse import ArgumentParser
from contextlib import ExitStack,contextmanager
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import landing
import landing_parts as parts

HD=(1920,1080)
PITCH=0.


@contextmanager
def variant():
    """Only change the local render's pitch, raster and edition stamp."""
    base=parts.edition
    def edition(out,threads):
        e=base(out,threads)
        e['sources']['balcony.py']=landing.digest(HERE/'balcony.py')
        return dict(e,tilt=PITCH,raster=list(HD))
    with ExitStack() as stack:
        for module in (landing,parts):
            stack.enter_context(patch.object(module,'SIZE',HD))
        stack.enter_context(patch.object(landing,'LIFT',PITCH))
        stack.enter_context(patch.object(parts,'edition',edition))
        yield


def compare(scene,poses):
    check=landing.require
    earlier=landing.landing(scene)
    before=earlier[landing.FIRST-1:landing.LAST]
    check(len(before)==len(poses)==552,'chapter coverage')
    changed=[]
    maximum=0.
    for i,(a,b) in enumerate(zip(before,poses,strict=True),landing.FIRST):
        check(a==dict(b,target=a['target']),('camera moved',i))
        y0,t0,d0=landing.angles(a)
        y,t,d=landing.angles(b)
        check(abs(y-y0)<1.e-8 and abs(d-d0)<1.e-8,('pan or focus',i))
        if 1941<=i<=2011:
            check(abs(t)<1.e-8 and abs(t0-34)<1.e-8,('horizontal',i))
        if a!=b:
            changed.append(i)
            maximum=max(maximum,t0-t)
    check(changed==list(range(1858,2119)) and abs(maximum-34)<1.e-8,'pitch envelope')
    return len(changed)


def run(root,renderer,out,threads,stop,check):
    scene=landing.read(root/'site/campus.json')
    with variant():
        cams,expected=landing.source(root,renderer,scene)
    print('pitch-only changes vs 720p',compare(scene,cams),flush=True)
    with variant():
        parts.run(root,renderer,out,None,threads,stop,check)
        record=landing.read(out/'path.json')
        landing.require(cams==landing.read(out/'cameras.json') and
                        all(record[k]==v for k,v in expected.items()),'path or format')
        if stop==23:
            landing.require(parts.read(out/'parts.json')['setup']==parts.digest(out/'edition.json'),
                            'manifest')
        print('limits',record['limits'],'max degrees/s',record['maximum_deg_s'],flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('root','renderer','out'):cli.add_argument(name,type=Path)
    cli.add_argument('-j','--threads',choices=range(1,5),type=int,default=2)
    cli.add_argument('--stop',type=int,choices=range(24),default=23)
    cli.add_argument('--check',action='store_true')
    run(**vars(cli.parse_args()))
