"""Build a still/alternate-take renderer. Keep the N8 film untouched.

The ambient broadening is restricted to front faces of the named sheets.
The opposite face stays on the existing interior ray path.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys
import subprocess

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from eave_palette import SHEETS,FINISHES
from hill_views import return_coat,require,write,digest
from revision import read

PREVIOUS='2551c81a2af914d4cb2d5376aeb47ff5f14c572ec903102a8e8197b0dcaf53d8'
OLD='if(key=="veilglass"||key=="return_coat")kind=COATED;'


def terms():
    match=['int roof=-1;']
    for i,(name,_,_,_) in enumerate(SHEETS.values()):
        match.append('if(key=="'+name+'")roof='+str(i)+';')
    match.append(OLD.replace('if(','if(roof>=0||'))
    coeff='static constexpr V finish[]={' + ','.join(
        '{'+','.join(f'{x:.4f}f' for x in params)+'}'
        for _,_,_,params in SHEETS.values())+'};'
    reflected='inline V reflected(V p,V d)'
    call='V R=reflected(at+n*.009f,reflect(d,n));'
    return [
        ('bool lowerPane=false;', 'bool lowerPane=false;int roof=-1;'),
        (OLD,'\n        '.join(match)),
        ('key=="return_coat"});','key=="return_coat",roof});'),
        (reflected,coeff+'\ninline V reflected(V p,V d,int roof=-1)'),
        ('if(!hit(p,d,h,1,955))return sky(d,true);',
         '''if(!hit(p,d,h,1,955)){
        V c=sky(d,true);
        if(roof>=0)c=mix(c,V{.821f,.881f,.94f},finish[roof].x);
        return c;
    }'''),
        ('return fog(c,d,h.dist);',
         '''c=fog(c,d,h.dist);
    return roof<0?c:mix(c,V{.461f,.553f,.625f},finish[roof].y);'''),
        (call,'int panel=hit0.outside?m.roof:-1;\n            '+call.replace('d,n));','d,n),panel);')),
        ('tr=V{.91f,.952f,.975f}*(1-f);',
         'tr=V{.91f,.952f,.975f}*(1-f);\n                if(panel>=0)tr=tr*finish[panel].z;'),
    ]


def convert(original):
    text=original
    ops=terms()
    for old,new in ops:
        require(text.count(old)==1,old)
        text=text.replace(old,new)
    undo=text
    for old,new in reversed(ops):
        require(undo.count(new)==1,'reversible study')
        undo=undo.replace(new,old)
    require(undo==original,'scope')
    return text


def build(study,include,folder):
    base=return_coat.tool(study/'panes')
    require(base['after']==PREVIOUS,'still source')
    text=convert((study/'study.cpp').read_text())
    folder.mkdir()
    src=folder/'study.cpp'
    with src.open('x') as f:f.write(text)
    renderer=folder/'panes'
    flags=base['flags']
    subprocess.run(['g++',*flags,'-I'+str(include),src,'-l:libembree4.so.4','-o',renderer],check=True)
    record=dict(before=PREVIOUS,after=digest(src),renderer=digest(renderer),
             compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
             flags=flags,script=digest(Path(__file__)),sheets=FINISHES,
             palette=digest(HERE/'eave_palette.py'))
    require(return_coat.tool(study/'panes')==base and src.read_text()==text,'study changed')
    write(folder/'build.json',record)
    require(tool(renderer)==record,'toolchain')
    print('four finishes',digest(folder/'build.json'),flush=True)


def tool(path):
    info=read(path.parent/'build.json')
    require(info['before']==PREVIOUS and info['renderer']==digest(path)
            and info['script']==digest(Path(__file__)) and info['palette']==digest(HERE/'eave_palette.py')
            and info['after']==digest(path.parent/'study.cpp') and info['sheets']==FINISHES,
            'finish renderer')
    return info


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('study','include','folder'):cli.add_argument(k,type=Path)
    build(**vars(cli.parse_args()))
