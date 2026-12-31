"""Test a dielectric reflection on the recessed glazing, at unchanged exposure."""
from argparse import ArgumentParser
from pathlib import Path
from unittest.mock import patch
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import yong_zoom
import hinge_light
from revision import digest,read,write,require

PARENT='8b4ceda51cce9f328fb9ef251f1fbff870a5d4533910bc7aafcdefa1d6703f9c'
INDEX=1.5
F0=((INDEX-1.)/(INDEX+1.))**2
SOURCE='c=mix(A*(.37f*ao+.1f),R*V{.65f,.795f,.94f},.201f+.47f*fr);'


def convert(source):
    # One change of material response only. Count the actual instances so
    # an unsupported renderer without instance arrays fails explicitly.
    edits=[
        ('struct Group {','struct Group {\n    bool dorm=false;'),
        ('bool outside;','bool outside,dorm;'),
        ('uint64_t expanded=0;', 'uint64_t expanded=0;int balcony_count=0;'),
        ('group.poses.swap(tr);','''group.poses.swap(tr);
            if(key.rfind("room_24_bay_",0)==0){
                group.dorm=true;
                balcony_count+=c;
            }'''),
        ('verts.push_back({});','''if(balcony_count!=300)throw std::runtime_error("Yong count");
    verts.push_back({});'''),
        ('const auto &s=group.surfaces[r.hit.geomID];',
         'h.dorm=group.dorm;\n    const auto &s=group.surfaces[r.hit.geomID];'),
        (SOURCE,('''constexpr float first=VALUEf;
                float reflection=hit0.dorm?first+(1.f-first)*fr:.201f+.47f*fr;
                '''+SOURCE.replace('.201f+.47f*fr','reflection')).replace('VALUE',f'{F0:.7f}'))]
    out=source
    for old,new in edits:
        require(out.count(old)==1,old)
        out=out.replace(old,new)
    undo=out
    for old,new in reversed(edits):undo=undo.replace(new,old)
    require(undo==source,'unrelated changes')
    return out


def tool(exe):
    info=read(exe.parent/'build.json')
    require(info['before']==PARENT and info['renderer']==digest(exe) and
            info['script']==digest(Path(__file__)) and info['index']==INDEX and
            info['after']==digest(exe.parent/'study.cpp'),'glass renderer')
    return info


def build(study,include,out):
    base=hinge_light.tool(study/'panes')
    require(base['after']==PARENT,'hinge renderer')
    src=convert((study/'study.cpp').read_text())
    out.mkdir()
    code=out/'study.cpp'
    with code.open('x') as f:f.write(src)
    exe=out/'panes'
    subprocess.run(['g++',*base['flags'],'-I'+str(include),code,'-l:libembree4.so.4','-o',exe],
                   check=True)
    doc=dict(before=PARENT,after=digest(code),renderer=digest(exe),index=INDEX,
             compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
             flags=base['flags'],script=digest(Path(__file__)))
    require(hinge_light.tool(study/'panes')==base and code.read_text()==src,'source changed')
    write(out/'build.json',doc)
    require(tool(exe)==doc,'renderer proof')


def render(key,site,folder,exe,out,scratch):
    with patch.object(hinge_light,'tool',tool):
        if key=='heads':
            yong_zoom.run(site=site,folder=folder,exe=exe,out=out,spp=36,scratch=scratch)
        else:
            yong_zoom.scene.capture(site=site,key=key,folder=folder,exe=exe,out=out,
                                    spp=4,scratch=scratch)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    c=sub.add_parser('build')
    for k in ('study','include','out'):c.add_argument(k,type=Path)
    c=sub.add_parser('render')
    c.add_argument('key',choices=['heads','court','detail','bend'])
    for k in ('site','folder','exe','out'):c.add_argument(k,type=Path)
    c.add_argument('--scratch',type=Path)
    args=vars(cli.parse_args())
    (build if args.pop('mode')=='build' else render)(**args)
