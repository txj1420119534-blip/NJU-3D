"""Follow a second reflection where the sloping glass sees the clerestory.

This is a daylight approximation for the fast CPU renderer. It does not
change the materials of the frozen scene, film or exchange files.
"""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import slot_render
import hinge_views
from revision import digest,read,write,require

PARENT='2a0e4417f8fd7d04433a69fb283ed5644714b358ddf1b852aab838a74a2ee222'
WEIGHT=.75


def convert(source):
    head='V trace(V p,V d,Seed &rng){'
    call='V R=reflected(at+n*.009f,reflect(d,n),panel);'
    helper="""inline V upper_return(V o,V d,int panel){
    V base=reflected(o,d,panel);
    if(panel!=0)return base;
    Hit next;
    if(!hit(o,d,next,3,955)||!next.outside||material[next.mat].roof!=2)
        return base;
    float edge=std::pow(1.f-clamp(-dot(next.n,d)),5);
    V pt=o+d*next.dist+next.n*.009f;
    V bounce=reflected(pt,reflect(d,next.n),2);
    constexpr float w=WEIGHTf;
    return mix(base,bounce,w+(1.f-w)*edge);
}
""".replace('WEIGHT',f'{WEIGHT:.6f}')
    use=call.replace('reflected','upper_return')
    require(source.count(head)==source.count(call)==1 and 'upper_return' not in source,'base')
    src=source.replace(head,helper+head).replace(call,use)
    require(src.replace(use,call).replace(helper,'')==source,'light changes')
    return src


def tool(exe):
    doc=read(exe.parent/'build.json')
    require(doc['before']==PARENT and doc['renderer']==digest(exe) and
            doc['script']==digest(Path(__file__)) and doc['weight']==WEIGHT and
            doc['after']==digest(exe.parent/'study.cpp'),'second reflection tool')
    return doc


def build(study,include,out):
    base=slot_render.tool(study/'panes')
    require(base['after']==PARENT,'first reflection')
    src=convert((study/'study.cpp').read_text())
    out.mkdir()
    code=out/'study.cpp'
    with code.open('x') as f:f.write(src)
    exe=out/'panes'
    subprocess.run(['g++',*base['flags'],'-I'+str(include),code,'-l:libembree4.so.4','-o',exe],check=True)
    doc=dict(before=PARENT,after=digest(code),renderer=digest(exe),weight=WEIGHT,
             compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
             flags=base['flags'],script=digest(Path(__file__)))
    require(slot_render.tool(study/'panes')==base and code.read_text()==src,'source changed')
    write(out/'build.json',doc)
    require(tool(exe)==doc,'renderer proof')
    print('upper return',digest(out/'build.json'),flush=True)


def render(key,site,folder,exe,out,spp):
    with patch.object(slot_render,'tool',tool):
        if key in ('exterior','inside','court'):
            hinge_views.court_views.capture(site,folder,exe,key,out,spp,False)
        else:
            hinge_views.capture(key=key,site=site,folder=folder,exe=exe,out=out,spp=spp)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    cmd=sub.add_parser('build')
    for k in ('study','include','out'):cmd.add_argument(k,type=Path)
    cmd=sub.add_parser('render')
    cmd.add_argument('key',choices=list(hinge_views.SERIES)+['apron','exterior','inside','court'])
    for k in ('site','folder','exe','out'):cmd.add_argument(k,type=Path)
    cmd.add_argument('--spp',type=int,choices=[4,9,16],default=4)
    args=vars(cli.parse_args())
    (build if args.pop('mode')=='build' else render)(**args)
