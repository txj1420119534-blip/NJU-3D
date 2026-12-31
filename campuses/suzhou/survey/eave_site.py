"""Assemble the returning eave, hollow soffit and two skylights on N8."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import eave_mesh as mesh
import eave_lining as lining
import eave_section as section
from hill_site import source,require,read,coat,digest

PRIOR='68a44b9d53deeaca4eefc29a525a398ef14d325d37d94adefbdd9f8db193d7b9'
TITLE='suzhou eave'


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PRIOR,'prior hill')
    data,get=source(site,prior)
    parent=read(prior/'campus.json')
    tab,info=mesh.tables(get,data['materials'])
    tab[lining.KEY],ceiling=lining.revise(get(lining.KEY))
    old=rev.parts(data)
    k=mesh.GUTTER
    old[k]=dict(group='01_nanyong',key=k,asset_id=f'suzhou_bld_{k}_01',
                label='南雍楼 | 主采光带内返、沟盖板和种植收边',tags=[8],lod=0)
    rows={}
    keys=tab.keys()|rev.parts(parent).keys()
    for k,tag in old.items():
        if k not in keys:continue
        row=tab[k] if k in tab else get(k)
        rows[k]=(dict(tag,instances=len(row[-1])),row)
    require(len(rows)==38 and rows.keys()==keys,'eave inventory')
    extra=dict(parent['attributes'],workset=TITLE)
    extra['field_steps']['return_panes']=info['previous']
    extra['eave']=dict(start=section.START,end=section.END,base=section.BASE,
                       knots=section.FOLDS,main=info['faces'],oak=ceiling['rows'],
                       kept_lamps=info['lamp_faces'],provisional=True)
    provenance=[__file__,mesh.__file__,lining.__file__,section.__file__]
    rev.publish(site,prior,folder,rows,extra,dict(glazing=info,lining=ceiling),
                [coat.MATERIAL],provenance,check)


def inspect(mode,site,folder,out,tool,spp,include):
    import hill_views
    with TemporaryDirectory(dir=out.parent,prefix='eave-') as temporary:
        model=Path(temporary)/'model'
        rev.expand(site,folder,model)
        if mode=='probe':
            import hill_sample
            hill_sample.build(model,tool.parent,include,out)
        elif mode=='roof':
            import shaft_views
            shaft_views.capture(model,tool,hill_views.return_coat.tool(tool),out,spp)
        else:
            gate=hill_views.return_coat.tool(tool)
            hill_views.capture(model,None,gate,out,spp,tool)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for task in ('stage','check','roof','views','probe'):
        cmd=sub.add_parser(task)
        if task in ('stage','check'):
            keys='site prior folder'
        else:
            keys='site folder out tool'
            cmd.add_argument('--spp',choices=[4,9,16],type=int,default=4)
            cmd.add_argument('--include',required=task=='probe',type=Path)
        for k in keys.split():cmd.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    if args['mode'] in ('stage','check'):stage(check=args.pop('mode')=='check',**args)
    else:inspect(**args)
