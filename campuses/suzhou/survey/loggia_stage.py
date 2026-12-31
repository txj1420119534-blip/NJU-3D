"""Install the measured Ren panels and recheck the campus packet, including the ridge."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import revision as rev
import hinge_stage
import loggia_mesh as mesh
import loggia_check as tests
import loggia_fit
import loggia_panels
from slot_site import triangles
from revision import digest,read,require,checked

PARENT='f12cd51590cd8b952e3c5a2fdb78fa253ad44410658aa0bca473efe9bb22d68f'
TITLE='suzhou south loggias'


def evidence(data,get):
    return checked(dict(ren=tests.inspect(data,get),ridge=hinge_stage.evidence(data,get)))


def verify(site,folder):
    data,get=rev.model(site,folder)
    packet=read(folder/'campus.json')
    receipt=read(folder/'assembly.json')
    require(data['meta']['workset']==TITLE and packet['prior']==PARENT and
            len(packet['parts'])==55 and receipt['exchange']==digest(folder/'campus.json') and
            receipt['summary']==data['summary'] and data['summary']['parts']==1138 and
            data['summary']['instances']==48688,'integrated scene')
    require(evidence(data,get)==read(folder/'tests.json')['checks'],'placement readback')
    return data,get


def stage(site,prior,folder,check):
    require(digest(prior/'campus.json')==PARENT,'curved fold packet')
    data,get=hinge_stage.verify(site,prior)
    packet=read(prior/'campus.json')
    attrs=deepcopy(packet['attributes'])
    attrs['workset']=TITLE
    tables=mesh.build(data,get,attrs)
    rows=rev.parts(packet)
    old=rev.parts(data)
    require(len(tables)==11 and set(tables).isdisjoint(rows),'ren inventory')
    for k,row in tables.items():
        tag=old[k]
        require(tag['group']==mesh.GROUP and tag['tags']==[23] and
                (k.startswith(mesh.FRONT) or tag['instances']==len(row[-1])),'scope')
        rows[k]=dict(tag,instances=len(row[-1]))
    simulated=dict(data,meta=dict(data['meta'],**attrs))
    def item(key):return tables[key] if key in tables else get(key)
    res=evidence(simulated,item)
    require(res['ridge']==read(prior/'tests.json')['checks'],'unchanged ridge')
    print('tested',[(k,d['rays'],d['triangles']) for k,d in res['ren'].items()],flush=True)
    stats=dict(checks=res,ren={k:triangles(v) for k,v in tables.items()})
    manifest={k:(descriptor,item(k)) for k,descriptor in rows.items()}
    rev.publish(site,prior,folder,manifest,attrs,stats,packet['append'],
                [__file__,mesh.__file__,tests.__file__,loggia_fit.__file__,loggia_panels.__file__],
                check)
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
    if mode=='test':hinge_stage.parent.parent.replay(**args,verify=verify)
    else:stage(**args,check=mode=='check')
