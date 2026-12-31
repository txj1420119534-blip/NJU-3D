"""Export or reopen the n8 assembly, with the matching lights and local cameras.

Keep the historical compiler reproducible. The two new lighting functions and
the camera catalogue apply only to this invocation, including GLB re-lighting.
"""
import argparse
from contextlib import contextmanager,ExitStack
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.append(str(Path(__file__).resolve().parent))
from fixtures import DETAILS,RIG,catalog,check,revision,schedule


def install(items):
    def build(make):
        for row in items:
            obj=make(row['name'],*row['point'],*row['span'],row['watts'],sky=row['sky'])
            obj['fixture']=row['name']
            obj['mount']=row['origin']
            obj['strip_index']=row['index']
            obj['light_kind']=row['kind']
            obj['estimated_photometry']=True
    return build


@contextmanager
def settings(site,*,use_bpy):
    data,read=revision(site)
    rooms=schedule(data,read)
    with ExitStack() as ctx:
        check(not set(catalog.DETAILS).intersection(DETAILS),'camera catalogue changed')
        ctx.enter_context(patch.dict(catalog.DETAILS,DETAILS))
        if use_bpy:
            import blender
            for key in RIG:
                ctx.enter_context(patch.object(blender,key+'_light',install(rooms[key])))
        yield data,read,rooms


def run(site,command,out,source=None,keys=None,relight=False):
    require_input=command in ('read-blend','read-glb')
    check(bool(source)==require_input,'specify --source only for read-blend or read-glb')
    check(not relight or command=='read-glb','--relight requires read-glb')
    check(keys is None or len(set(keys))==len(keys),'duplicate key')
    if keys:
        check(command!='campus','campus takes no asset keys')
        check('campus' not in keys or require_input,'campus key is only for readback')
    if out.exists():raise FileExistsError(out)
    with settings(site,use_bpy=command!='glb'):
        if command=='glb':
            import glb
            glb.main(argparse.Namespace(model=site,out=out,keys=keys,
                                         only_individual=bool(keys),only_campus=False))
        elif command in ('parts','campus'):
            import blender
            assets=None if command=='campus' else keys or []
            check(command!='campus' or out.name=='Suzhou.blend','save campus as Suzhou.blend')
            blender.main(argparse.Namespace(model=site,file=out,assets=assets,
                                             active=None,groups=None))
        else:
            import verify
            check(hasattr(verify,'campus_views'),'need exchange/verify.py')
            verify.main(argparse.Namespace(model=site,out=out,src=source,keys=keys,
                                           blend=command=='read-blend',relight=relight))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('command',choices=['parts','campus','glb','read-blend','read-glb'])
    p.add_argument('out',type=Path)
    p.add_argument('--source',type=Path)
    p.add_argument('--keys',nargs='+')
    p.add_argument('--relight',action='store_true')
    run(**vars(p.parse_args()))
