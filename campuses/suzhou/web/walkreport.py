"""Check the campus-wide reports as a set, including the lift actually used."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json


def require(ok,why):
    if not ok:raise ValueError(why)


def summarize(folder):
    hashes={}
    def report(name):
        data=(folder/(name+'.json')).read_bytes()
        hashes[name]=hashlib.sha256(data).hexdigest()
        return json.loads(data)
    full=report('walk-full')
    starts=set(full['starts'])
    checks=full['checks']
    index={row['key']:row for row in checks}
    require(len(checks)==len(index)>=2484,'partial test set or duplicate names')
    require(len(starts)==len(full['starts']),'duplicate starting camera')
    require(all(r['ok'] and r['steps']>0 and r['steps']<=r['total'] for r in checks),'walk failure')
    for i in range(1,60):
        require(f'At{i:02d}' in starts,('no ground at',i))
        for suffix in ('','_roll'):
            case=index[f'arrival_{i:02d}'+suffix]
            require(case.get('support') and case.get('atStart_m',1)<.001,case)
            require(bool(case.get('stepFree'))==bool(suffix) and case['steps']==case['total'],case)
    passed=[r for r in checks if r['steps']==r['total']]
    blocked=[r for r in checks if r['steps']<r['total']]
    free=[r for r in passed if r.get('stepFree')]
    require(len(blocked)>=621 and len(passed)>=1863 and len(free)>=1197,'missing walks')
    require(max(r['maxStep'] for r in free)<=.02801,'step-free rise')
    for prefix,route in [('third','third_west'),('club','club_top')]:
        for suffix in ('','_back'):
            for key in (route,prefix+'_seat_inner',prefix+'_seat_outer'):
                row=index[key+suffix]
                require(row.get('stepFree') and row['steps']==row['total'],row)
            row=index[prefix+'_seat_contact'+suffix]
            require(row.get('stepFree') and row['steps']<row['total'] and
                    row['contact_m']<=row['limit_m']<=.575,row)
    stats=dict(cases=len(checks),starts=len(starts),complete=len(passed),
               stopped=len(blocked),localized=sum('contact_m' in r for r in blocked),
               step_free_complete=len(free),step_free_stopped=sum(bool(r.get('stepFree')) for r in blocked),
               max_step_free_m=max(r['maxStep'] for r in free),arrival_pairs=59)

    lifts={}
    for key,label,expected in [
        ('access','garden',dict(west=6,north=4,well=4,report=6,south=6)),
        ('access-library','reading',dict(library=8,stacks=6)),
        ('access-platforms','reading',dict(library=8,stacks=6)),
        ('access-seventeen','canteen',dict(seventeen=2))
    ]:
        doc=report(key)
        rides=Counter(e['lift'] for e in doc['events'] if e['riding'])
        require(label in doc and rides==expected and doc['rides']==sum(rides.values()),
                (key,label,'unexpected lift circuit',rides))
        journey=[e for e in doc['events'] if e['riding']]
        mid=len(journey)//2
        levels=['1']+[e['to'] for e in journey]
        require(levels==levels[::-1] and levels[mid]==dict(garden='2',reading='8',canteen='2')[label]
                and [e['lift'] for e in journey[:mid]]==[e['lift'] for e in journey[mid:]][::-1],
                (key,'unexpected landing order',levels))
        require(doc['locked_doors']==doc['calls']>0 and doc['max_step_m']<=.02801 and
                abs(doc['ascent_m']-doc['descent_m'])<.002 and
                abs(doc['walk_m']-2*doc['outbound_m'])<.003,key)
        if label=='canteen':
            require(doc['otherCalls']==doc['calls']==2,'missing remote calls')
        lifts[key]={k:v for k,v in doc.items() if k!='events'}
        lifts[key]['cars']=rides
    require(lifts['access-platforms']['walk_m']>lifts['access-library']['walk_m']+1700,
            'platform detours missing')
    film=report('film-walk')
    require(film['failures']==0 and film['takes']==47 and film['frames']==5016,'film walk')
    pairs={(r['key'],r['reverse']) for r in film['checks']}
    require(len(pairs)==len(film['checks'])==2*film['takes'] and
            all((name,not reverse) in pairs for name,reverse in pairs) and
            all(r['ok'] and r['frames']==r['steps'] for r in film['checks']),'film return walks')
    fig=report('figures')
    require(fig['instances']==len(fig['checks'])==559 and fig['seated']==81 and
            not fig['failures'],'people')
    return dict(walk=stats,lifts=lifts,film={k:v for k,v in film.items() if k!='checks'},
                people={k:v for k,v in fig.items() if k!='checks'},reports=hashes)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    summary=summarize(args.directory)
    print(summary['walk'])
    print('lift rides',sum(v['rides'] for v in summary['lifts'].values()))
    with args.out.open('x') as fp:json.dump(summary,fp,indent=1,ensure_ascii=False)
