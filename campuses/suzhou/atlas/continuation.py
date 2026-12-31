"""Finish the missing tail of one interrupted Cycles group in a separate folder.

Neither the original PNGs nor the original render log are ever opened for write.
A completion receipt is created only after the new records and pixels pass.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from records import BASE,digest,read,require


def prefix(folder,expected,rows):
    got=[r['view'] for r in rows]
    size=len(got)
    require(0<size<len(expected) and got==expected[:size],('not a proper prefix',got))
    require(not folder.is_symlink() and not (folder/'renders.jsonl').is_symlink(),'input link')
    return expected[size:]


def manifest(root,group,expected,rows,lead):
    folder=root/'cycles'/group
    missing=prefix(folder,expected,rows)
    require(re.fullmatch('take_[0-9]{2}',lead) and lead!='take_00',lead)
    job=folder/lead
    require(job.is_dir() and not job.is_symlink() and not (job/'renders.jsonl').is_symlink(),job)
    added=[json.loads(s) for s in (job/'renders.jsonl').read_text().splitlines()]
    require([r['view'] for r in added]==missing,('not the requested tail',lead))
    png={}
    for a in rows+added:
        key=a['view']
        p=(job if key in missing else folder)/(key+'.png')
        require(p.is_file() and not p.is_symlink() and p.stat().st_size==a['bytes'],p)
        png[key]=digest(p)
    meta=dict(group=group,folder=lead,finished=missing,project=digest(root/'blend/Suzhou.blend'),
              script=digest(BASE/'campus/render.py'),scene=digest(root/'site/campus.json'),
              original=digest(folder/'renders.jsonl'),second=digest(job/'renders.jsonl'),png=png)
    return meta,added


def verified(root,group,expected,rows,file):
    require(not file.is_symlink(),file)
    proof=read(file)
    current,added=manifest(root,group,expected,rows,proof['folder'])
    require(proof==current,'changed continuation')
    return added,{n:proof['folder'] for n in proof['finished']}


def finish(root,group,bpy,threads):
    from gallery import SETS,series,verify_source
    batch=SETS[group]
    data,source=verify_source(root)
    folder=root/'cycles'/group
    doc=folder/'continued.json'
    if doc.exists() or doc.is_symlink():raise FileExistsError(doc)
    logfile=folder/'renders.jsonl'
    rows=[json.loads(s) for s in logfile.read_text().splitlines()]
    missing=prefix(folder,batch.names(),rows)
    complete=[r['view'] for r in rows]
    series(root,group,data,complete)
    snapshot={p:digest(p) for p in [logfile,*[folder/(name+'.png') for name in complete]]}
    lead=next(f'take_{i:02}' for i in range(1,100) if not (folder/f'take_{i:02}').exists())
    job=folder/lead
    print('verified prefix',*complete,'render',*missing,flush=True)
    subprocess.run([bpy,'-I',BASE/'campus/render.py',root/'blend/Suzhou.blend',job,*missing,
                    *batch.options(),'-j',str(threads)],check=True)
    require(all(digest(p)==sha for p,sha in snapshot.items()),'changed prefix')
    proof,_=manifest(root,group,batch.names(),rows,lead)
    require(proof['scene']==source['scene'] and proof['project']==source['project'],'different inputs')
    # Use all the usual Cycles acceptance checks before publishing the pointer.
    trial=job/'review.json'
    with trial.open('x',encoding='utf8') as out:
        json.dump(proof,out,indent=1,ensure_ascii=False,allow_nan=False)
    series(root,group,data,trial=trial)
    with doc.open('xb') as out:out.write(trial.read_bytes())
    print('checked',len(series(root,group,data)),'views',digest(doc))


if __name__=='__main__':
    from gallery import SETS
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('group',choices=SETS)
    parser.add_argument('--bpy',type=Path,default=Path('.venv-bpy/bin/python'))
    parser.add_argument('-j','--threads',type=int,choices=range(1,5),default=2)
    finish(**vars(parser.parse_args()))
