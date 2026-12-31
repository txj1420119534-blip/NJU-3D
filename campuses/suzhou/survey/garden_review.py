"""Revisit the stair after shifting masonry and planting, without changing the lens."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import crown_site,garden_site,tread_survey
from band_render import render_set,LIT,TRIAL,require,write,digest,gates
from stair_replay import shot

REVISED='63bbc9697e642997facb2a5c3aafcf1b0622a6dbeb428a649ff5b91890a8f996'


def rise():
    views=tread_survey.fit()['views']
    return {f'Rise{k:02}':shot(views[k-1]['pose']) for k in (1,3,6,8,10,12)}


def fixed():
    views,dims=gates()
    items={k:views[k] for k in ('F7200','Over','Eye','F7100','F7000','F6900')}
    require(all(dims[k]==(960,540) for k in items),'matching originals')
    return items


def stamp(tool):
    src=json.loads((tool.parent/'build.json').read_bytes())
    require(digest(tool)==src['renderer'] and src['script']==digest(HERE/'reflectance.py'),
            'renderer binding')
    return src


def render(site,source,work,tool,out,label,spp):
    engine=stamp(tool)
    shots=rise() if label!='fixed' else fixed()
    version=TRIAL if label=='prior' else REVISED
    out.mkdir()
    with TemporaryDirectory(dir=out,prefix='temporary-') as tmp:
        model=Path(tmp)/'packed'
        if label=='prior':
            data=crown_site.expand(site,source,model)
        else:
            data=garden_site.expand(site,source,work,model)
        require(version==digest(model/'mesh.bin'),'input')
        root=Path(tmp)/'lens'
        root.mkdir()
        (root/'mesh.bin').symlink_to((model/'mesh.bin').resolve())
        write(root/'campus.json',dict(parts=data['parts'],materials=data['materials'],cameras=shots))
        write(out/'poses.json',shots)
        result=render_set(root,tool,out/'views',shots,(960,540),spp)
        require(version==digest(model/'mesh.bin') and engine==stamp(tool),'asset changes')
        write(out/'review.json',dict(mode=label,sha256=version,light=LIT,
               poses=digest(out/'poses.json'),images=result,spp=spp,renderer=engine,
               script=digest(Path(__file__))))
        print('review',label,len(shots),digest(out/'review.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','source','work','tool','out'):cli.add_argument(k,type=Path)
    cli.add_argument('label',choices=['prior','revised','fixed'])
    cli.add_argument('spp',type=int,choices=[4,9,16,25])
    render(**vars(cli.parse_args()))
