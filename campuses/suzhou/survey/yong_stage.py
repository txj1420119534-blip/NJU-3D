"""Append the three Yong south walls to the complete Ren and ridge build."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import loggia_stage as parent
import yong_mesh as mesh
import yong_check as tests
from slot_site import triangles
from revision import digest,read,require,checked

PARENT='8094e3c4d8b5626493c0fbddbd3b1526af5a1b57f3340db8591d490147d40d33'
TITLE='suzhou three turns at yong'


def evidence(data,get):
    return checked(dict(yong=tests.inspect(data,get),inherited=parent.evidence(data,get)))


def verify(site,folder):
    data,get=rev.model(site,folder)
    packet=read(folder/'campus.json')
    receipt=read(folder/'assembly.json')
    require(data['meta']['workset']==TITLE and packet['prior']==PARENT and
            len(packet['parts'])==66 and receipt['exchange']==digest(folder/'campus.json') and
            receipt['summary']==data['summary'] and data['summary']['parts']==1138 and
            data['summary']['instances']==48688,'integrated scene')
    require(evidence(data,get)==read(folder/'tests.json')['checks'],'placement readback')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'Ren and ridge model')
    data,get=parent.verify(site,prior)
    packet=read(prior/'campus.json')
    attrs=deepcopy(packet['attributes'])
    attrs['workset']=TITLE
    tables=mesh.build(data,get,attrs)
    rows=rev.parts(packet)
    old=rev.parts(data)
    require(len(tables)==11 and set(tables).isdisjoint(rows),'building inventory')
    for k,row in tables.items():
        tag=old[k]
        require(tag['group']==mesh.GROUP and tag['tags']==[24] and
                (k.startswith(mesh.FRONT) or tag['instances']==len(row[-1])),'scope')
        rows[k]=dict(tag,instances=len(row[-1]))
    # The public service units are separate assets attached at grade.
    # Keep the old tower positions, ground faces and all unrelated ranges.
    for i in range(3):
        name=mesh.block(i)
        require(tests.base(get(name))==tests.base(tables[name]),'changed base')
        previous=data['meta']['residence_sets'][name]['ranges']
        active=attrs['residence_sets'][name]['ranges']
        require(set(previous)==set(active) and
                all(active[k]==v for k,v in previous.items() if k not in tables),'shop ranges')
    simulated=dict(data,meta=dict(data['meta'],**attrs))
    def item(key):return tables[key] if key in tables else get(key)
    result=evidence(simulated,item)
    require(result['inherited']==read(prior/'tests.json')['checks'],'previous acceptance')
    print('Yong',[(k,d['rays'],d['triangles'],d['ground'][0])
                  for k,d in result['yong'].items()],flush=True)
    stats=dict(checks=result,yong={k:triangles(v) for k,v in tables.items()})
    manifest={k:(descriptor,item(k)) for k,descriptor in rows.items()}
    rev.publish(site,prior,folder,manifest,attrs,stats,packet['append'],
                [__file__,mesh.__file__,tests.__file__,mesh.fit.__file__,mesh.earlier.__file__,
                 mesh.bay.__file__],check)
    verify(site,folder)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest='mode',required=True)
    for name in ('stage','check','test'):
        cmd=sub.add_parser(name)
        fields='site folder dest' if name=='test' else 'site prior folder'
        for key in fields.split():cmd.add_argument(key,type=Path)
    args=vars(cli.parse_args())
    mode=args.pop('mode')
    if mode=='test':parent.hinge_stage.parent.parent.replay(**args,verify=verify)
    else:stage(**args,check=mode=='check')
