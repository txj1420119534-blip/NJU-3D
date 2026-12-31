"""Extract the portable numeric receipt. Keep source images out of the project."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stair_replay import identity,read_model,digest,write,MODEL,SCENE,require
from stair_pass import check,WEB,BEFORE,AFTER
from stair_frame import PATCH


def read(path):
    return json.loads(path.read_bytes())


def control(site,folder,walk):
    identity(site)
    result=read(folder/'measure.json')
    actual=read(walk/'trial.json')
    receipt=read(walk/'walk.json')
    design=actual['design']
    check(actual)
    require(receipt==dict(verified=digest(walk/'trial.json'),cases=24),'walk report')
    for name,sha in result['sources'].items():
        require(digest(HERE/name)==sha,('fit code',name))
    for name,sha in actual['scripts'].items():
        require(digest((HERE if name.startswith('stair_') else WEB)/name)==sha,('controller',name))
    require(result['scene']==design['scene']==SCENE and result['mesh']==design['mesh']==MODEL and
            result['study']==design['study']!=MODEL,'edition mismatch')
    require(result['hold']==[69.36,70.36] and len(result['t'])==7 and len(result['flights'])==2 and
            result['controls']['n']==103 and result['calibration']['n']==46,'incomplete fit')
    data,streams=read_model(site)
    for p in data['parts']:
        if p['key'] not in PATCH:
            continue
        k=p['key']
        u=PATCH[k](streams(p)[0])
        require(hashlib.sha256(u.tobytes()).hexdigest()==design['parts'][k]['sha256'],k)
    doc=dict(source=result['source'],seconds=result['t'],held=result['hold'],
             survey=digest(folder/'measure.json'),actions=receipt['verified'],
             cameras=result['controls'],lights=result['calibration'],landings=result['landings'],
             sensitivity=[dict(rows=r['shift'],offset=r['pose_delta']) for r in result['perturbations']],
             candidates=[dict(rows=r['offset'],all_points=r['all_points']) for r in result['flights']],
             jamb={k:dict(xyz=v['xyz'],F72=v['F'][-1],A15=v['A15'])
                   for k,v in result['jamb']['scenarios'].items()},
             A15_fit=result['jamb']['control'],mesh=MODEL,scene=SCENE,study=result['study'],
             changes=design['parts'])
    for name,poses in [('before',BEFORE),('after',AFTER)]:
        row=result[name]
        group=row['plates']
        survey=row['visible']
        require(group['fit']['n']==26 and group['test']['n']==13 and
                row['vertical_contact_error_m']['n']==48 and
                row['vertical_contact_error_m']['peak']<.000002 and
                min(row['gaps_m'])>.06,'supports')
        require(set(row['independent'])=={'A13','A15','V127'},'cross-check')
        direct=actual[name]['rows']
        require(len(direct)==12 and
                min(r['minimum'] for r in direct[:6])>.385,'paths')
        doc[name]=dict(centres=poses.tolist(),feet=row['vertical_contact_error_m'],
                       edge_m=row['gaps_m'],fit=group['fit'],test=group['test'],outside=group['outside'],
                       visible=survey['test'],blocked=survey['blocked'],lights=row['lights'],
                       oblique={k:v['displacement'] for k,v in row['independent'].items()},
                       walking=dict(contacts=actual[name]['stream'],cases=len(direct),
                                    step_count=sum(r['count'] for r in direct[:6]),
                                    length_m=direct[0]['distance'],max_step_m=max(r['maxZ'] for r in direct[:6]),
                                    clearance_m=min(r['minimum'] for r in direct[:6]),
                                    stops_m={r['name']:r['distance'] for r in direct[6:] if r['count']<r['total']}))
    require(doc['after']['test']['rms']<doc['before']['test']['rms'] and
            doc['after']['outside']==doc['after']['blocked']==0,'board fit')
    return doc


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for field in ('site','measure','walk','out'):
        parser.add_argument(field,type=Path)
    args=parser.parse_args()
    report=control(args.site,args.measure,args.walk)
    write(args.out,report)
    print(digest(args.out),report['after']['walking'])
