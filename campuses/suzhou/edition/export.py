"""Produce the complete revised campus and all its individual static assets.

The complete archive can be retained with --full. Otherwise it is an
intermediate used to produce and verify a lossless portable supplement.
"""
from argparse import ArgumentParser,Namespace
from contextlib import nullcontext
import json
from pathlib import Path
import resource
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import installed
import pack_views
import glb
import restore
import finishes
from installed import check,digest,save,read,exchange8,edition,ROOT

BASE='dad0dcf5299172a1d614c195cbd9b3004bd6c73c586afbb306e5d471493e659a'
OUTPUT='Suzhou-Edition.pyz'


def full_export(site,delta,target):
    data,streams,changes,receipt=edition(site,delta)
    with exchange8.settings(site,use_bpy=False),finishes.static(glb):
        groups=glb.bundles(data,streams)
        check(len(groups)==76,'individual assets')
        active={k:row['id']+'.glb' for k,row in groups.items()
                if any(piece['key'] in changes for piece in row['pieces'])}
        print('targeted',sorted(active),flush=True)
        options=Namespace(only_individual=False,only_campus=False)
        with ZipFile(target,'x',compression=ZIP_DEFLATED,compresslevel=5) as archive:
            count=glb.delivery(options,data,streams,groups,lambda name:glb.Member(archive,name))
            check(count==77,'export coverage')
    return active,receipt


def run(site,delta,base,out,scratch,full):
    actual=digest(base)
    # Rebuilding the same 77 GLBs changes the outer ZIP timestamps.
    # Accept that case only after matching every uncompressed GLB.
    proof=read(ROOT/'evidence/exchange-n8.json')
    source={k:x['sha256'] for k,x in proof['files'].items() if k.endswith('.glb')}
    with ZipFile(base) as prior:
        manifest=json.loads(prior.read('manifest.json'))
        check(len(source)==77 and source=={e['name']:e['sha256'] for e in manifest['entries']},
              'N8 GLBs required')
    out.mkdir()
    patch=out/OUTPUT
    with (nullcontext(out) if full else
          TemporaryDirectory(dir=scratch or out,prefix='sz-export-')) as tmp:
        complete=Path(tmp)/'Suzhou-Edition.zip'
        affected,receipt=full_export(site,delta,complete)
        doc=pack_views.pack(base,complete,patch,receipt)
        check(source=={e['name']:e['base_hash'] for e in doc['files']
                       if e['name'].endswith('.glb')},'N8 contents mismatch')
        log=pack_views.summary(doc)
        print('archive',log,flush=True)
        hashes=restore.restore(patch,base)
        check(hashes=={e['name']:e['hash'] for e in doc['files']},'independent replay')
        allowed={'Suzhou.glb','manifest.json','catalog.json',*affected.values()}
        check(len(doc['files'])==80 and set(log['changed'])<=allowed and
              'Suzhou.glb' in log['changed'],'unexpected change to unrelated members')
        with ZipFile(complete) as archive:
            manifest=json.loads(archive.read('manifest.json'))
            campus=manifest['entries'][0]
            check(campus['name']=='Suzhou.glb' and
                  campus['sha256']==hashes['Suzhou.glb'] and
                  all(campus[k]==receipt['summary'][k] for k in
                      ('instances','triangles','unique_triangles')) and
                  campus['meshes']==receipt['summary']['parts'],'inventory')
            save(out/'manifest.json',manifest)
        rec=dict(assembly=receipt,base=actual,original_zip=actual==BASE,
                 patch=digest(patch),size=patch.stat().st_size,
                 changed=affected,content=hashes,summary=log,unpacked_manifest=hashes['manifest.json'],
                 archive_bytes=complete.stat().st_size,retained=bool(full),
                 code={p.name:digest(p) for p in map(Path,(__file__,installed.__file__,
                    pack_views.__file__,restore.__file__,glb.__file__,exchange8.__file__,
                    finishes.__file__))})
        save(out/'export.json',rec)
        check(read(out/'export.json')==rec and digest(base)==actual,'output and base')
        print('patch',rec['size'],rec['patch'],'peak MiB',
              round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','delta','base','out'):cli.add_argument(k,type=Path)
    cli.add_argument('--scratch',type=Path)
    cli.add_argument('--full',action='store_true',help='also retain the complete ZIP')
    run(**vars(cli.parse_args()))
