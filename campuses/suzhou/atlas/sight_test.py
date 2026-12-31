"""Check real survey rows and render records. Change only in-memory reports."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from evidence import Reports
from records import require,read
from sight import inspect,verify


def test(root,number):
    data=read(root/'site/campus.json')
    qa=root/'qa'
    records=Reports(root)
    shots=[]
    for i,entry in enumerate(data['meta']['chapters'][:number],1):
        files=list((root/'film').glob(f"{i:02}_{entry['key']}_*/verified.json"))
        require(len(files)==1,'use the final verification for multiple takes')
        shots.append(dict(**entry,file=files[0].parent.name+'/shot.mp4',**read(files[0])))
    survey=verify(records,data,shots)
    require(survey['covered']==shots[-1]['last'],number)
    folder='poses' if 'horizon' in data['meta'] else 'probe'
    table=records.read(folder+'/summary')
    with (qa/folder/'probe.csv').open() as f:
        rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
    # A minimum straddling a threshold can round to an acceptable value.
    cases=[(rows[3],k,v) for k,v in [('near',.28999999),('front',2.24999999),
        ('front_min',.58999999),('leaves',.5000001),('focus_leaves',.333341),
        ('closest_material',-2),('frame',3),('down',float('inf')),('up',float('nan'))]]
    cases.extend([(table[7]['results'],'leaves_at',1),
                  (table[6]['motion'],'length_m',-2.),
                  (table[3],'last',table[4]['last']),
                  (table[8]['results'],'where',6330),(table[2],'key',table[4]['key'])])
    for record,k,bad in cases:
        orig=record[k]
        record[k]=bad
        try:inspect(data,table,rows)
        except ValueError:pass
        else:raise AssertionError(('missed',k))
        finally:record[k]=orig
    inspect(data,table,rows)
    print(root.name,'rejected',len(cases),'checked',number,'takes',survey['covered'],
          'frames in movie, camera limits for',survey['frames'],survey['limits'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--takes',type=int,default=59,choices=range(1,60))
    args=p.parse_args()
    test(args.root,args.takes)
