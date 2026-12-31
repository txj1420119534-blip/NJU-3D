"""Western wing study. The interior side keeps the general clear path."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eave_render
import hill_views
import revision
from slot_site import verify,require,digest,read
from slot_filter import FINISH
from slot_optics import STUDY


def convert(source):
    def vec(v):
        return 'V{'+','.join(f'{k:.5f}f' for k in v)+'}'
    selector='int classroom=-1;'
    weights=[]
    for i,(name,R,g,T) in enumerate(FINISH):
        require(len(R)==len(T)==3 and 0<g<1 and all(x>0 and y>0 and x+y<1
                for x,y in zip(R,T,strict=True)),'tint')
        selector+='\n        if(key=="'+name+'")classroom='+str(i)+';'
        weights.append('if(m.classroom=='+str(i)+'){\n'
                       f'                    a=R*({vec(R)}*(1.f-fr)+V{{1,1,1}}*({g:.5f}f*fr));\n'
                       f'                    tr={vec(T)}*(1.f-fr);\n'
                       '                }')
    old='if(m.lowerPane&&hit0.outside){'
    case=('if(m.classroom>=0&&hit0.outside){\n                '+
          '\n                '.join(weights)+'\n            }else '+old)
    changes=[('bool lowerPane=false;int roof=-1;', 'bool lowerPane=false;int roof=-1,classroom=-1;'),
             ('int roof=-1;\n        if(key==',selector+'\n        int roof=-1;\n        if(key=='),
             ('key=="return_coat",roof});','key=="return_coat",roof,classroom});'),(old,case)]
    text=source
    for a,b in changes:
        require(text.count(a)==1,a)
        text=text.replace(a,b)
    undo=text
    for a,b in reversed(changes):
        require(undo.count(b)==1,'ambiguous edit')
        undo=undo.replace(b,a)
    require(undo==source,'scope')
    return text


def tool(path):
    info=read(path.parent/'build.json')
    require(info['before']==STUDY and info['renderer']==digest(path) and
            info['script']==digest(Path(__file__)) and info['weights']==FINISH and
            info['palette']==digest(HERE/'slot_filter.py') and
            info['after']==digest(path.parent/'study.cpp'),'glass tool')
    return info


def build(study,include,out):
    base=eave_render.tool(study/'panes')
    require(base['after']==STUDY,'still renderer')
    text=convert((study/'study.cpp').read_text())
    out.mkdir()
    src=out/'study.cpp'
    with src.open('x') as f:f.write(text)
    exe=out/'panes'
    subprocess.run(['g++',*base['flags'],'-I'+str(include),src,'-l:libembree4.so.4','-o',exe],check=True)
    doc=dict(before=STUDY,after=digest(src),renderer=digest(exe),weights=FINISH,
             compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
             flags=base['flags'],script=digest(Path(__file__)),palette=digest(HERE/'slot_filter.py'))
    require(eave_render.tool(study/'panes')==base and src.read_text()==text,'changed source')
    revision.write(out/'build.json',doc)
    require(tool(exe)==doc,'build record')
    print('classroom light',digest(out/'build.json'),flush=True)


def views(site,folder,study,out,spp):
    verify(site,folder)
    receipt=tool(study/'panes')
    with TemporaryDirectory(dir=out.parent,prefix='slot-') as tmp:
        model=Path(tmp)/'model'
        revision.expand(site,folder,model)
        hill_views.capture(model,None,receipt,out,spp,study/'panes')
        require(tool(study/'panes')==receipt,'tool during render')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    cmd=sub.add_parser('build')
    for k in ('study','include','out'):cmd.add_argument(k,type=Path)
    cmd=sub.add_parser('views')
    for k in ('site','folder','study','out'):cmd.add_argument(k,type=Path)
    cmd.add_argument('--spp',choices=(4,9,16),default=4,type=int)
    args=vars(cli.parse_args())
    (build if args.pop('mode')=='build' else views)(**args)
