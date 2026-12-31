"""Compare actual instance arrays with individually placed SJ01 records.

One local model at a time. The reference renderer receives a separate record
for every pose, forcing the flat mesh path without a second executable.
Use the RGB pixel stream before image encoding.
"""
from collections import Counter
from pathlib import Path
import argparse,json,sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from plates import render,bundles,read_model


def separate(data,asset):
    table={p['key']:p for p in data['parts']}
    entries=[]
    parts=[]
    for j,c in enumerate(asset['pieces']):
        k=c['key']
        # Only the lookup key changes. The binary offset, indices, order
        # of materials, pose and every mesh coordinate are kept verbatim.
        alias=f'copy_{j}_{k}'
        parts.append(dict(table[k],key=alias))
        entries.append(dict(c,key=alias))
    return dict(data,parts=parts),dict(asset,pieces=entries)


def compare(tool,data,read,jobs,*,additional=None):
    library=bundles(data,read)
    table={p['key']:p for p in data['parts']}
    report={}
    extra=additional or {}
    for key in ('east_gate','ren','yong','canteen_17',*extra):
        a=library[key]
        counts=Counter(p['key'] for p in a['pieces'])
        arrays={k:n for k,n in counts.items() if n>=2 and n*table[k]['faces']>=2048}
        if not arrays:raise ValueError(('no repeated geometry',key))
        cams=['Asset_View','Asset_Front','Asset_Left']
        if key=='east_gate':cams+=['Detail_GateF42','Detail_GateEye']
        cams.extend(extra.get(key,()))
        plain,one=separate(data,a)
        A=render(tool,data,read,a,480,4,jobs,cams)
        B=render(tool,plain,read,one,480,4,jobs,cams)
        tests={}
        for cam in cams:
            x,y=np.asarray(A[cam],float),np.asarray(B[cam],float)
            error=abs(x-y)
            mae=float(error.mean());rmse=float(np.sqrt((error**2).mean()))
            large=int((error.max(axis=2)>12).sum())
            tests[cam]=dict(mean_rgb=mae,rmse_rgb=rmse,pixels_over_12=large)
            if min(x.std(),y.std())<3 or mae>.8 or rmse>3.5:
                raise ValueError(('check repeated transform, normal and visibility',key,cam,tests[cam]))
        report[key]=dict(counts=arrays,triangles=a['triangles'],views=tests)
        print(key,len(arrays),sum(arrays.values()),len(cams),max(t['rmse_rgb'] for t in tests.values()),flush=True)
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('tool',type=Path)
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    ap.add_argument('-j','--jobs',type=int,default=4)
    args=ap.parse_args()
    result=compare(args.tool,*read_model(args.model),args.jobs)
    with args.report.open('x') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
