"""Exercise the camera, pixel and obstruction checks independently of the UI.

Only use synthetic hashes before the final pair set exists. With --complete,
repeat the same tests on the actual two galleries and both render records.
"""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pairing import match,NOTES
from revisit import verify_plan,lens,same_gate,read,require,by_gate,gate,verify_batch
from records import BASE,digest


def exercise(base,root,plan,complete):
    specs,identity=verify_plan(base,root,plan)
    projections=read(plan/'survey.json')['views']
    require(NOTES.keys()==specs.keys() and len(NOTES)==19,'camera inventory')
    if complete:
        pairs=read(root/'revisit/index.json')
        gallery=read(root/'gallery/index.json')
        entries={i['camera']:i for i in gallery['items']}
        require(pairs['gallery']==digest(root/'gallery/index.json') and
                pairs['preflight']==digest(plan/'survey.json'),'gallery version')
        for dims,keys in by_gate(specs).items():
            folder=root/'earlier'/gate(dims)
            verify_batch(pairs['preflight'],identity,specs,keys,folder,read(folder/'run.json'),
                         digest(BASE/'film/preview.cpp'))
    failed=0
    def reject(fn,reason):
        nonlocal failed
        try:fn()
        except ValueError:failed+=1
        else:raise ValueError(('accepted',reason))
    for k,spec in specs.items():
        row=deepcopy(projections[k])
        if complete:
            row=pairs['items'][k]
            item=entries[k]
        else:
            # Construct a metadata fixture. This does not synthesize any images.
            file=k+'.jpg'
            capture=dict(rgb24_sha256='fixture',**{v:spec[v] for v in ('width','height','samples')})
            item=dict(camera=k,file=file,pose=deepcopy(spec['pose']),sha256='fixture',capture=capture)
            row.update(file=file,after='fixture',current_rgb24='fixture',
                       change=dict(pixels=capture['width']*capture['height'],over16=0,
                                   mean_abs=0.,max_channel=0))
        match(k,row,item,projections[k])
        original=lens(spec['pose'])
        same_gate(spec,original)
        for j in range(len(original.split())):
            bad=original.split()
            bad[j]=str(float(bad[j])+.00001)
            reject(lambda:same_gate(spec,' '.join(bad)),(k,'changed camera',j))
        reject(lambda:same_gate(spec,original+' 0'),(k,'extra field'))
        for field in ('width','height','samples'):
            reject(lambda:match(k,{**row,field:row[field]+1},item,projections[k]),(k,field))
        for field in ('after','file','current_rgb24'):
            reject(lambda:match(k,{**row,field:'wrong'},item,projections[k]),(k,field))
        wrong=deepcopy(row)
        wrong['pose']['eye'][2]+=.001
        reject(lambda:match(k,wrong,item,projections[k]),(k,'pose'))
        bad={**row,'earlier':{**row['earlier'],'close':row['earlier']['pixels']}}
        reject(lambda:match(k,bad,item,{**projections[k],'earlier':bad['earlier']}),(k,'rays'))
        bad={**row,'change':{**row['change'],'over16':row['change']['pixels']+1}}
        reject(lambda:match(k,bad,item,projections[k]),(k,'changed pixels'))
    print('real pairs' if complete else 'metadata fixtures',len(specs),'rejected',failed)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('base','root','plan'):cli.add_argument(k,type=Path)
    cli.add_argument('--complete',action='store_true')
    exercise(**vars(cli.parse_args()))
