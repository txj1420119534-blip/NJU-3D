"""Exercise receipt validation against the exported and re-opened models."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from evidence import Reports,read,require
from receipts import lighting,texture_maps


class Inputs(Reports):
    def __init__(self,root):
        super().__init__(root)
        self.cache={}

    def read(self,name):
        if name not in self.cache:self.cache[name]=super().read(name)
        return self.cache[name]


def run(root,mode):
    suffix='_site' if mode=='campus' else ''
    reports=Inputs(root)
    catalogue=read(root/'blend/catalog.json')['bundles']
    table={row['filename']:row for fmt in ('glb','blend')
           for row in reports.read(fmt+suffix+'/checks')['items']}
    audit=reports.read('lights'+suffix)
    key=next(iter(audit['scenes'][0]['rigs']))
    pair=audit['scenes'][0]['rigs'][key]
    uv=reports.read('uv'+suffix)
    summary=reports.read('khronos'+suffix+'/summary')
    lamps=reports.read('lamps3')
    def validate():
        lighting(reports,table,catalogue,mode)
        texture_maps(reports,table,mode)
    validate()
    cases=[
        (lamps,'estimated',False),
        (lamps,'scene','stale'),
        (lamps['lights'][key][0],'name','deleted'),
        (audit['scenes'][0],'sha256','wrong edition'),
        (pair,'corners',0),
        (pair['poses'],'count',0),
        (pair['checks'][0],'error_m',.001),
        (pair['checks'][0],'size_error_m',float('nan')),
        (pair['checks'][1],'fixture',pair['checks'][0]['fixture']),
        (pair['checks'][0],'corner_errors_m',[.1]*4),
        (uv,'mode','all'),
        (uv['assets'][0],'report_sha256','bad report'),
        (uv['assets'][0],'sha256','wrong asset'),
        (uv['assets'][0],'uv_untextured',-1),
        (uv['totals'],'instances',0),
        (summary['assets'][0],'warnings',1),
        (summary['assets'][0],'infos',-1),
        (summary,'truncated',True),
        (summary,'validator','unknown'),
        (table[uv['assets'][0]['name']],'meshes',-1),
    ]
    for i,(node,k,wrong) in enumerate(cases):
        before=deepcopy(node[k])
        node[k]=wrong
        try:validate()
        except ValueError:pass
        else:raise AssertionError(('undetected change',i,k))
        finally:node[k]=before
    validate()
    require(len(cases)==20,mode)
    print(mode,len(cases),'rejected',len(reports.known),'inputs OK')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('mode',choices=['individual','campus'])
    run(**vars(p.parse_args()))
