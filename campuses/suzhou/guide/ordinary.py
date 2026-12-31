"""Publish or reapply just the measured 24-link correction on N8.

An exact source is required. Overlay changes the existing via arrays in
place in memory. Stops, numbering, topology and the step-free network stay
separate. The target output file must not exist.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from walking_pairs import MODEL,NETWORK,TARGET,digest,require,load,write


def restore(graph,revision):
    require(digest(graph)==revision['source']==NETWORK and revision['graph']==TARGET,'network')
    data=load(graph)
    require(data['model']==revision['model']==MODEL and len(data['stops'])==59 and
            len(data['edges'])==102,'parent scene')
    updates={(e['a'],e['b']):e for e in revision['edits']}
    require(len(updates)==len(revision['edits'])==24,'correction count')
    for e in data['edges']:
        k=e['a'],e['b']
        if k in updates:
            new=updates.pop(k)
            require(set(e)==set(new)=={'a','b','via'} and e!=new,'empty change')
            e['via']=new['via']
    raw=json.dumps(data,allow_nan=False,separators=(',',':')).encode('ascii')
    require(not updates and sha256(raw).hexdigest()==TARGET,'route drift')
    return raw


def publish(before,after,base,interim,last):
    src=before/'pathways.json'
    dst=after/'pathways.json'
    applies=load(after/'changes.json')
    changes=[]
    for p,q in zip(load(src)['edges'],load(dst)['edges'],strict=True):
        require((p['a'],p['b'])==(q['a'],q['b']),'order')
        if p!=q:changes.append(q)
    require([[e['a'],e['b']] for e in changes]==applies['changed'],'selected edges')
    reports=[]
    for k,(folder,mode) in enumerate(zip([base,interim,last],['source','interim','accepted'])):
        file=folder/'receipt.json'
        doc=load(file)
        require(doc['model']==MODEL and doc['mode']==mode and len(doc['paths'])==204,'audit')
        if k!=1:
            direct=after if k else before
            require(doc['samples']==digest(direct/'verify.txt')
                    and doc['graph']==digest(direct/'pathways.json'),'contacts')
        record={a:doc[a] for a in ('graph','mode','samples','below','affected','steps','verified',
                                  'digest','minimum')}
        record['proof']=digest(file)
        reports.append(record)
    require([r['below'] for r in reports]==[66,10,0] and doc['steps']==426306 and
            doc['minimum']['closest']['m']>.1851,'clearance result')
    people=doc['figures']
    doc=dict(model=MODEL,source=NETWORK,graph=TARGET,edits=changes,choices=applies['choices'],
             scans=reports,figure=dict(tested=people['figures'],nearest=people['nearest'][0]),
             code={k:digest(HERE/k) for k in ('ordinary.py','walking_scan.py','walking_strip.cpp',
                   'strip.cpp','recenter.py','recenter_select.js','recenter_routes.py')})
    require(restore(src,doc)==dst.read_bytes(),'round trip')
    return doc


def main():
    cli=ArgumentParser(description=__doc__)
    jobs=cli.add_subparsers(dest='task',required=True)
    rebuild=jobs.add_parser('restore')
    export=jobs.add_parser('publish')
    for k in ('before','after','base','interim','last','out'):export.add_argument(k,type=Path)
    for k in ('base','out'):rebuild.add_argument(k,type=Path)
    rebuild.add_argument('--patch',type=Path,default=HERE/'ordinary.json')
    a=cli.parse_args()
    if a.task=='publish':
        doc=publish(a.before,a.after,a.base,a.interim,a.last)
        write(a.out,doc)
        require(load(a.out)==doc,'receipt')
    else:
        buf=restore(a.base,load(a.patch))
        with a.out.open('xb') as f:f.write(buf)
        require(digest(a.out)==TARGET,'output')
    print(digest(a.out))


if __name__=='__main__':main()
