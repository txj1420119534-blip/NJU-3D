"""Render and validate the full sets of N8 studio views and detail frames."""
import argparse
import json
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parent))
from exchange8 import settings
from fixtures import check
import details
import plates
import repeats


def run(args):
    with settings(args.model,use_bpy=False) as (data,read,_):
        if args.step=='studio':
            plates.main(args)
        elif args.step=='details':
            details.main(args)
        else:
            check(not args.keys,'repeat always covers all six groups')
            extra={'tianshu':['Detail_PorchF818','Detail_GardenHole','Detail_TianshuHall'],
                   'wenzheng':['Detail_PorchDoor','Detail_Wenzheng']}
            doc=repeats.compare(args.tool,data,read,args.jobs,additional=extra)
            with args.out.open('x') as f:json.dump(doc,f,indent=1,allow_nan=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('step',choices=('studio','details','repeat'))
    for q in ('tool','model','out'):ap.add_argument(q,type=Path)
    ap.add_argument('--keys',nargs='+')
    ap.add_argument('-w','--width',type=int,default=1280)
    ap.add_argument('-s','--samples',type=int,default=9)
    ap.add_argument('-j','--jobs',type=int,default=2)
    run(ap.parse_args())
