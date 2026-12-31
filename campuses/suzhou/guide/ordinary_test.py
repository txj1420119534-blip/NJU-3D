"""Negative controls for the N8 ordinary-route patch and swept body."""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from ordinary import restore,require,load,TARGET,digest
from hashlib import sha256


def controls(root,patch,scanner):
    cases=0
    src=root/'pathways.json'
    update=load(patch)
    require(sha256(restore(src,update)).hexdigest()==TARGET,'positive')
    def reject(test):
        nonlocal cases
        try:restore(src,test)
        except ValueError:cases+=1
        else:raise AssertionError('damaged edit accepted')
    for key in ('model','source','graph'):
        reject(dict(update,**{key:'0'*64}))
    edits=update['edits']
    reject(dict(update,edits=edits[:-1]))
    reject(dict(update,edits=edits[::-1][:-1]+[edits[1]]))
    reject(dict(update,edits=[dict(edits[0],a=90),*edits[1:]]))
    for edge in range(len(edits)):
        p=deepcopy(update)
        p['edits'][edge]['via'][0][0]+=.003
        reject(p)
    for content,reason in [('1 1 0 0 1.63','journey header'),
                            ('1 0 0 0 1.63\n1 2 .035 0 1.63','ordinary stride'),
                            ('1 0 0 0 1.63\n1 1 .106 0 1.63','ordinary stride'),
                            ('1 0 0 0 1.63\n1 1 .05 0 1.86','ordinary stride'),
                            ('1 0 0 0 1.63','incomplete route'),
                            ('1 0 0 a 1.63','point')]:
        result=subprocess.run([scanner,'unused','unused'],input=content.encode('ascii'),
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        require(result.returncode==1 and result.stderr.decode().strip()==reason and
                not result.stdout,'motion control')
        cases+=1
    require(cases==36,'coverage')
    print('rejected',cases,'corrupt inputs',digest(patch))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('root','patch','scanner'):cli.add_argument(key,type=Path)
    args=cli.parse_args()
    controls(**vars(args))
