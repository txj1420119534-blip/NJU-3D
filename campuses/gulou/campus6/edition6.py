"""Pick one verified, native negative per station, including the six retakes.

A batch may contain earlier, unretouched takes. Only the documented layer
or rider may change. Link pairs of PNGs and records without rewriting them.
The resulting directory works with both folio6 and journal6.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,json,os,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from folio6 import gather,read,sheet,digest,SHEET
from develop6 import garden,museum,arts


def replacements(o):
    sweep=read(o.take/'sweep.json')
    scene=sweep['geometry_sha256']
    cameras=sweep['poses_sha256']
    m=read(o.bike.with_suffix('.json'))
    if (m['track']!=cameras or m['rider']!=digest(o.bike) or
            not m['portrait_head'] or not m['grips'] or len(m['parts'])!=121 or
            m['drive']['links']!=100 or m['parts'][21:]!=[f'chain_{i:03d}' for i in range(100)]):
        raise ValueError('Use the geared portrait rider')
    return dict(track=('rider',m['rider']),
                lion=('brass',museum(o.brass,scene,cameras)),
                rabe=('courtyard',garden(o.courtyard,scene,cameras)),
                east=('arts',arts(o.arts,scene,cameras)),
                bottle=('blend',digest(o.room)))


def pick(o):
    expected=replacements(o)
    expected['return']=expected['track']
    active={pair[0] for pair in expected.values()}
    checked,ignored={},[]
    rows={r['name']:r for r in sheet(o.take)}
    for folder in o.batches:
        if not folder.is_dir():raise NotADirectoryError(folder)
        for record in sorted(folder.glob('*.json')):
            r=read(record)
            if 'pixel_sha256' not in r:continue
            key=r['name']
            src=r['source']
            if (key not in rows or r['proof'] or src['plates']!=digest(SHEET) or
                    any(r[k]!=v for k,v in rows[key].items()) or
                    record.name!=rows[key]['filename']+'.json' or r['file']!=record.with_suffix('.png').name):
                raise ValueError(('Unknown exposure',record))
            layer,identity=expected.get(key,('',None))
            if set(src).intersection(active)-{layer}:
                raise ValueError(('Layer outside intended view',record))
            if layer and src.get(layer)!=identity:
                ignored.append((record,r,layer))
                continue
            if key in checked:raise ValueError(('More than one candidate',key))
            if (r['mode']=='cycles')!=(key=='bottle'):raise ValueError(('Camera engine',key))
            checked[key]=(record,r)
    if set(rows)!=set(checked):
        raise ValueError(('Missing final prints',sorted(set(rows)-set(checked))))
    for record,old,layer in ignored:
        _,new=checked[old['name']]
        def common(s):return {k:v for k,v in s['source'].items() if k not in (layer,'renderer')}
        if (old['name']!='bottle' and common(old)!=common(new)) or any(
                old[k]!=new[k] for k in ('width','height','samples','pose','file')):
            raise ValueError(('Baseline mismatch',record))
    o.out.mkdir(parents=True)
    for key in rows:
        rec,r=checked[key]
        for p in (rec,rec.with_suffix('.png')):
            q=o.out/p.name
            os.symlink(os.path.relpath(p,o.out),q)
            if not p.samefile(q):raise ValueError(('Link',q))
    plates=gather(SimpleNamespace(take=o.take,album=[o.out],proof=False))
    print(json.dumps(dict(selected=len(plates),superseded=[p.stem for p,_,_ in ignored],
                          assets=expected),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('take','out','bike','room','courtyard','brass','arts'):
        parser.add_argument(name,type=Path)
    parser.add_argument('batches',type=Path,nargs='+')
    pick(parser.parse_args())
