"""Compile the revised Suzhou 01 as independent editable .blend projects.

Use 'campus' to write one self-contained full campus and 'parts' for the
local-origin buildings. To avoid duplicating the N8 master, library.py
can also build a separately verified, relative-link composite.
"""
from argparse import ArgumentParser,Namespace
from contextlib import contextmanager
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import finishes
from installed import edition,exchange8,check,read,save,digest,ROOT
import blender
import bpy
import catalog
import verify
from finish_test import validate

AFFECTED={'nanyong','ren','yong','east_gate','ren_jia','ren_bing','ren_wu',
          'yong_jia','yong_yi','yong_bing'}
PICK='Suzhou.blend'
NOTICE=ROOT/'survey'/'NOTICE.txt'


@contextmanager
def model(site,delta):
    check(bpy.app.version[:3]==(4,5,16),'Blender 4.5.16')
    data,streams,changes,receipt=edition(site,delta)
    with (exchange8.settings(site,use_bpy=True),finishes.editable(blender,data['materials'])):
        yield data,streams,changes,receipt


def affected(changes):
    return AFFECTED|({'gym'} if 'west_veil' in changes else set())


def groups(data,streams,changes):
    assets=catalog.bundles(data,streams)
    found={k for k,a in assets.items() if any(v['key'] in changes for v in a['pieces'])}
    check(len(assets)==76 and found==affected(changes),'asset coverage')
    return assets


def check_finish(scene,standalone=True):
    used={m for o in scene.objects if o.type=='MESH' for m in o.data.materials}
    names={m.name:m for m in used}
    check(len(names)==len(used) and all(m.use_nodes for m in used),'material names or nodes')
    seen=[]
    for key in finishes.PANES:
        name='suzhou_mat_'+key+'_01'
        if name not in names:continue
        validate(names[name],key)
        seen.append(key)
    if standalone:check(not bpy.data.libraries,'unexpected external dependency')
    check(scene.unit_settings.system=='METRIC' and scene.unit_settings.scale_length==1,'metric')
    return dict(materials=len(names),coatings=seen)


def paths(assets,scope,changes):
    if scope=='campus':return {'campus':PICK}
    if scope=='changes':return {k:a['id']+'.blend' for k,a in assets.items() if k in affected(changes)}
    if scope=='inherited':return {k:a['id']+'.blend' for k,a in assets.items() if k not in affected(changes)}
    check(scope=='parts','scope')
    return {k:a['id']+'.blend' for k,a in assets.items()}


def build(site,delta,out,scope,reuse=None):
    check(not out.exists() and not out.is_symlink(),'new folder required')
    with model(site,delta) as (data,streams,changes,receipt):
        assets={} if scope=='campus' else groups(data,streams,changes)
        files=paths(assets,scope,changes)
        retained={}
        if reuse:
            note=read(reuse/'projects.json')
            check(scope==note['scope']=='changes' and
                  note['assembly']['exchange']==read(delta/'campus.json')['prior']
                  =='4a21c2d2f707cb98639eb34a52f03b91aa849fbb330c10421db09f3a03b721ee'
                  and set(files)==AFFECTED|{'gym'} and set(note['projects'])==AFFECTED and
                  note['compiler']==digest(Path(blender.__file__)) and
                  note['shaders']==digest(Path(finishes.__file__)) and note['notice']==digest(NOTICE)
                  and note['blender']==bpy.app.version_string,'prior project selection')
            retained=note['projects']
        out.mkdir()
        args=Namespace(groups=None,active=None)
        log={}
        for k,name in files.items():
            path=out/name
            if k in retained:
                origin=reuse/name
                info=retained[k]
                check(not origin.is_symlink() and info['file']==name and
                      info['bytes']==origin.stat().st_size and digest(origin)==info['sha256'],
                      'prior asset '+k)
                os.link(origin,path)
                log[k]=info
                continue
            blender.compile_file(data,streams,path,args,asset=assets.get(k))
            log[k]=dict(file=name,sha256=digest(path),bytes=path.stat().st_size,
                        **check_finish(bpy.context.scene))
        if assets:catalog.save(out/'catalog.json',assets)
        if reuse:check(digest(out/'catalog.json')==digest(reuse/'catalog.json'),'same placement')
        with (out/'NOTICE.txt').open('xb') as f:f.write(NOTICE.read_bytes())
        proof=dict(scope=scope,assembly=receipt,projects=log,blender=bpy.app.version_string,
                   script=digest(Path(__file__)),shaders=digest(Path(finishes.__file__)),
                   compiler=digest(Path(blender.__file__)),notice=digest(NOTICE))
        if reuse:proof.update(inherited=digest(reuse/'projects.json'),linked=sorted(retained))
        save(out/'projects.json',proof)
        check(read(out/'projects.json')==proof,'record')
        print('projects',len(files),sum(row['bytes'] for row in log.values()),flush=True)


def reopen(site,delta,out,scope,source):
    with model(site,delta) as (data,streams,changes,receipt):
        assets={} if scope=='campus' else groups(data,streams,changes)
        selected=paths(assets,scope,changes)
        if scope=='inherited':
            evidence=read(ROOT/'evidence/exchange-n8.json')['files']
            origin={name:evidence[name]['sha256'] for name in selected.values()}
        else:
            record=read(source/'projects.json')
            check(record['assembly']==receipt and record['scope']==scope and
                  set(selected)==set(record['projects']),'projects')
            origin={k['file']:k['sha256'] for k in record['projects'].values()}
        checks={}
        def inspect(file,*args,**kwargs):
            report=actual(file,*args,**kwargs)
            checks[file.name]=check_finish(bpy.context.scene)
            return report
        actual=verify.verify
        with (patch.object(verify,'read_model',lambda folder:(data,streams)),
              patch.object(verify,'verify',inspect)):
            verify.main(Namespace(model=site,src=source,out=out,keys=list(selected),
                                  blend=True,relight=False))
        log=read(out/'checks.json')
        seen={row['filename']:row['sha256'] for row in log['items']}
        check(len(log['items'])==len(selected) and origin==seen and set(checks)==set(seen),
              'authoring file identity')
        if scope!='inherited':
            check(all(checks[name][field]==record['projects'][k][field]
                      for k,name in selected.items() for field in ('coatings','materials')),
                  'retained shaders')
        if scope in ('changes','campus','parts'):
            check(set().union(*(s['coatings'] for s in checks.values()))==finishes.PANES.keys(),
                  'active panes')
        doc=dict(scope=scope,files=seen,checks=digest(out/'checks.json'),assembly=receipt,
                 finishes=checks,script=digest(Path(__file__)),reader=digest(Path(verify.__file__)))
        save(out/'projects.json',doc)
        print('verified projects',len(checks),digest(out/'projects.json'),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='job',required=True)
    for mode in ('build','reopen'):
        p=sub.add_parser(mode)
        scopes=['campus','parts','changes']+(['inherited'] if mode=='reopen' else [])
        p.add_argument('scope',choices=scopes)
        for k in ('site','delta','out'):p.add_argument(k,type=Path)
        if mode=='reopen':p.add_argument('source',type=Path)
        else:p.add_argument('--reuse',type=Path,help='hardlink verified survey files, build gym only')
    args=vars(cli.parse_args())
    (build if args.pop('job')=='build' else reopen)(**args)
