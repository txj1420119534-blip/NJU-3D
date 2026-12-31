"""Re-render the same six gates on the revised campus. Include sign exit and return."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import crest_site as crest
import garden_review
import return_coat
from garden_review import LIT,write,digest,require,render_set,shot
from tread_survey import fit
from crown_render import crop

PICKS=(1,3,6,8,10,12)


def shots(mode):
    high=fit()['views']
    selected=(3,5,1,6,8,10,12,2,4) if mode=='full' else PICKS
    cameras={f'Rise{i:02}':shot(high[i-1]['pose']) for i in selected}
    require({k:cameras[k] for k in garden_review.rise()}==garden_review.rise(),'matched gate')
    if mode=='glass':
        return {k:crop(v,(960,540),(592,24,368,288)) for k,v in cameras.items()},(368,288)
    if mode=='full':
        cameras.update({k:v for k,v in garden_review.fixed().items() if k in ('F7000','F7100','Eye')})
    return cameras,(960,540)


def shoot(site,work,tool,out,mode,spp):
    proof=return_coat.tool(tool)
    manifest=crest.read(work/'assembly.json')
    views,dims=shots(mode)
    out.mkdir()
    write(out/'poses.json',views)
    with TemporaryDirectory(dir=out,prefix='campus-') as temp:
        model=Path(temp)/'full'
        data=crest.expand(site,work,model)
        scene=digest(model/'campus.json')
        lenses=Path(temp)/'lens'
        lenses.mkdir()
        (lenses/'mesh.bin').symlink_to((model/'mesh.bin').resolve())
        write(lenses/'campus.json',dict(parts=data['parts'],materials=data['materials'],cameras=views))
        result=render_set(lenses,tool,out/'views',views,dims,spp)
        require(digest(model/'mesh.bin')==manifest['mesh'] and proof==return_coat.tool(tool)
                and digest(model/'campus.json')==scene,'input changes')
        write(out/'review.json',dict(mode=mode,sha256=manifest['mesh'],scene=scene,
              poses=digest(out/'poses.json'),light=LIT,images=result,spp=spp,
              renderer=proof,script=digest(Path(__file__))))
        print('capture',mode,len(result),digest(out/'review.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','work','tool','out'):cli.add_argument(key,type=Path)
    cli.add_argument('mode',choices=('full','matched','glass'))
    cli.add_argument('spp',type=int,choices=[4,9,16,25])
    shoot(**vars(cli.parse_args()))
