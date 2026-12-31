"""Complete garden overlay. The only assembly parent is the N8 campus."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import eave_channel as drain
import eave_inner as lining
import eave_palette as finish
from eave_pixels import SAMPLES
from revision import digest,require,read


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==SAMPLES,'eave parent')
    base=read(prior/'campus.json')
    data,get=rev.model(site,prior)
    tabs=finish.panels(data,get)
    row,stats=drain.construct()
    tabs[drain.GUTTER],inside=lining.extend(row)
    rows={}
    for k,tag in rev.parts(base).items():
        values=tabs[k] if k in tabs else get(k)
        rows[k]=(tag,values)
    require(len(rows)==38 and tabs.keys()<=rows.keys(),'replacement keys')
    extra=dict(base['attributes'],workset='suzhou silver')
    extra['eave'].update(channel=stats['profile'],new_plants=stats['plants'],
                         ribs=inside,finishes=finish.SHEETS)
    palette=base['append']+finish.FINISHES
    provenance=[__file__,drain.__file__,lining.__file__,finish.__file__]
    rev.publish(site,prior,folder,rows,extra,dict(gutter=stats,inside=inside),palette,provenance,check)


def render(kind,site,folder,tool,out,spp):
    import hill_views
    import shaft_views
    import eave_render
    stamp=eave_render.tool(tool)
    with TemporaryDirectory(dir=out.parent,prefix='silver-') as tmp:
        model=Path(tmp)/'model'
        data=rev.expand(site,folder,model)
        require(data['materials'][-4:]==finish.FINISHES and
                data['meta']['workset']=='suzhou silver','finish inventory')
        if kind=='views':hill_views.capture(model,None,stamp,out,spp,tool)
        else:shaft_views.capture(model,tool,stamp,out,spp)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    mode=cli.add_subparsers(dest='kind',required=True)
    for k in ('stage','check','views','roof'):
        sub=mode.add_parser(k)
        if k in ('stage','check'):keys='site prior folder'
        else:
            keys='site folder tool out'
            sub.add_argument('--spp',type=int,choices=[4,9,16],default=4)
        for key in keys.split():sub.add_argument(key,type=Path)
    args=vars(cli.parse_args())
    if args['kind'] in ('stage','check'):stage(check=args.pop('kind')=='check',**args)
    else:render(**args)
