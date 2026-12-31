"""Build the survey edition in order from the released Suzhou N8 site.

Run each script in a new, isolated interpreter. Only transient reconstructions
go under the scratch root. Preserve the original N8 site, logs and final output.
"""
from argparse import ArgumentParser
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from installed import MASTER,SCENE,check,digest,edition,read,save

SURVEY=HERE.parent/'survey'
RECIPE=HERE/'recipe.json'
VERSION='4e7829304ea88916aae438247bfe2c67670f25e06c5b49de7cb4e2be14f791a4'
ORDER=('native fold day terrace leaf crest hill eave silver grove branch slot court reveal '
       'heads bend orchard basin prism hinge loggia yong').split()


def verify_source(site):
    check(digest(site/'mesh.bin')==MASTER and digest(site/'campus.json')==SCENE,
          'use N8 from REBUILD.md')
    check(digest(RECIPE)==VERSION,'release table')
    recipe=read(RECIPE)
    check(list(recipe)==ORDER and
          digest(SURVEY/'crown_check.py')==recipe['fold']['report'],'release order')
    for key,item in recipe.items():
        check(digest(SURVEY/item['built_by'])==item['script'],'stage script '+key)
    return recipe


def inspect(path,expected,label):
    found={}
    for key,sha in expected.items():
        value=digest(path/key)
        check(value==sha,(label,key,'found',value,'expected',sha))
        found[key]=value
    return found


def verify(site,delta):
    recipe=verify_source(site)
    inspect(delta,recipe['yong']['files'],'latest')
    _,_,changes,receipt=edition(site,delta)
    check(len(changes)==66 and receipt['summary']['instances']==48688,'inventory')
    print('assembled',receipt,flush=True)
    return receipt


def execute(script,args,log):
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1')
    with log.open('xb') as dst:
        r=subprocess.run([sys.executable,'-I','-B','-u',SURVEY/script,*args],
                         stdout=dst,stderr=subprocess.STDOUT,env=env)
    check(r.returncode==0,('stage failed',script,r.returncode,log))


def arguments(key,site,folder,prev,paths,log,settings):
    if key in ('native','leaf'):return ['stage',site,folder]
    if key=='fold':
        proof=log/'solid.json'
        execute('crown_check.py',[site,prev,proof],log/'solid.log')
        check(digest(proof)==settings['solid'],'solid check')
        return ['stage',site,folder,'--parent',prev,'--proof',proof]
    if key=='day':return [site,prev,folder]
    if key=='crest':return ['stage',site,paths['day'],paths['terrace'],paths['leaf'],folder]
    return ['stage',site,prev,folder]


def build(site,out,scratch,compare,keep):
    table=verify_source(site)
    check(not (scratch and keep),'choose scratch or keep')
    check(not out.exists() and not out.is_symlink(),'choose a new output directory')
    if compare:verify(site,compare)
    out.mkdir(parents=True)
    log=out/'logs'
    log.mkdir()
    paths={}
    reports={}
    with ExitStack() as resources:
        temporary={}
        prev=None
        for step,key in enumerate(ORDER,1):
            mark=monotonic()
            settings=table[key]
            retain=keep or (key=='yong' and not compare)
            if retain:
                dst=out/key
            else:
                slot=resources.enter_context(ExitStack())
                root=slot.enter_context(TemporaryDirectory(dir=scratch or out,prefix='sz-'+key+'-'))
                dst=Path(root)/key
                temporary[key]=slot
            print(step,key,settings['built_by'],flush=True)
            args=arguments(key,site,dst,prev,paths,log,settings)
            execute(settings['built_by'],args,log/(key+'.log'))
            files=inspect(dst,settings['files'],key)
            report=dict(files=files,retained=retain,seconds=round(monotonic()-mark,3))
            reports[key]=report
            save(log/(key+'.json'),report)
            print(key,files['mesh.bin'],report['seconds'],'s',flush=True)
            paths[key]=dst
            prev=dst
            # Before crest, retain its three independent build inputs.
            needed={key}
            if key in ('day','terrace','leaf'):needed.update(('day','terrace','leaf'))
            for old in list(temporary):
                if old not in needed:temporary.pop(old).close()
        final=verify(site,prev)
        if compare:check(verify(site,compare)==final,'reference changed')
    receipt=dict(recipe=VERSION,script=digest(Path(__file__)),stages=reports,assembly=final,
                 compared=bool(compare),model=MASTER,scene=SCENE)
    save(out/'build.json',receipt)
    check(read(out/'build.json')==receipt,'build receipt')
    print('done',len(reports),sum(len(v['files']) for v in reports.values()),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='job',required=True)
    b=sub.add_parser('build')
    for k in ('site','out'):b.add_argument(k,type=Path)
    b.add_argument('--scratch',type=Path,help='parent for transient worksets')
    b.add_argument('--compare',type=Path,help='verify against an existing edition and keep logs only')
    b.add_argument('--keep',action='store_true',help='keep all regenerated stages for editing')
    v=sub.add_parser('verify')
    for k in ('site','delta'):v.add_argument(k,type=Path)
    args=vars(cli.parse_args())
    (build if args.pop('job')=='build' else verify)(**args)
