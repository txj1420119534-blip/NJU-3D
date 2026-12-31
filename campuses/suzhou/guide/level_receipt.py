"""Check both local browser sessions before publishing a compact record."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from level import WEB,require,write,digest,load


def titles(a):
    full='无台阶 · 54 东园 → 35 国际学术交流中心'
    sizes=a['widths']
    require([row['width'] for row in sizes]==[148,189,215,404] and
            all(row['over']==0 and row['caption'] in (full,'无台阶 54→35','54→35')
                for row in sizes),'route widths')
    expected=full if a['device']=='desktop' else '无台阶 54→35'
    for key,s in a['shots'].items():
        if key in ('linked','paused'):
            require(s['title']==expected and s['detail']==full and s['over']==0,'name hidden')
        else:
            require(not s['detail'],'stale title')
    require(not a['handed']['detail'],'manual mode tooltip')
    return dict(widths=sizes,detail=full)


def readback(app,proof,controls,gaze,test,screens,out):
    v=load(app/'level.json')
    d=load(proof/'verified.json')['matrix']
    r=load(controls)
    t=load(test)
    k=digest(proof/'verified.json')
    require(v['viewer']==digest(app/'Suzhou-Level.html') and v['script']==digest(WEB/'levelguide.js')
            and v['bearing']==digest(WEB/'bearing.js') and v['data']==t['script'],'source')
    require(v['base']==r['viewer']==t['viewer'] and r['count']==d['pairs']==v['pairs']
            and t['proof']==r['screened']==v['proof']==k and r['strides']==d['stride_count']
            and t['negative']==len(t['checks'])>=37 and r['graph']==d['graph']
            and r['refused']+r['count']==59**2 and r['invalid']>=9,'evidence')
    report=dict(edition=v,model=d['model'],proof=k,control=digest(controls),scan=digest(gaze),
                test=digest(test),negative=t['negative'],strides=r['strides'],metres=d['metres'],
                refused=r['refused'],extra=r['invalid'],minimum=d['minimum_m'],devices={})
    for platform in ('desktop','touch'):
        base=screens/platform
        a=load(base/'proof.json')
        b=a['table']
        require(a['source']==v['viewer'] and not a['errors'] and not a['network']
                and a['device']==platform and a['controls']==report['control']
                and a['scan']==report['scan'] and b['model']==report['model']
                and (b['tested'],b['blocked'],b['stations'])==(r['count'],r['refused'],v['stations']),
                'browser run')
        shots=a['shots']
        require(set(shots)=={'linked','paused','unsupported','preview','turn'},'cases')
        for name,s in shots.items():
            require(not s['gl'] and s['triangles']>1000 and digest(base/(name+'.png'))==s['sha256'],
                    'screenshot')
        require(shots['linked']['ids']==[54,55,35] and shots['paused']['travelled']>=2
                and not shots['paused']['running'] and not a['handed']['active']
                and not a['handed']['free'] and a['unavailable']['go']
                and a['planner']['from']==35 and a['planner']['to']==54,'controls')
        turn=shots['turn']
        require(turn['step']==275 and turn['inside'] and turn['lens']==21.5,'door')
        report['devices'][platform]=dict(browser=a['browser'],proof=digest(base/'proof.json'),
            shots={key:s['sha256'] for key,s in shots.items()},title=shots['linked']['title'],
            paused_m=shots['paused']['travelled'],eye=turn['eye'],yaw=turn['yaw'],
            software=turn['software'],step=turn['step'],**titles(a))
    for field in ('eye','yaw','step'):
        require(report['devices']['desktop'][field]==report['devices']['touch'][field],'turn')
    write(out,report)
    require(load(out)==report,'record differs')
    print('verified',out,digest(out))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for arg in ('app','proof','controls','gaze','test','screens','out'):
        cli.add_argument(arg,type=Path)
    readback(**vars(cli.parse_args()))
