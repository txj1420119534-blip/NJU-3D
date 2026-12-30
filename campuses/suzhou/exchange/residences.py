"""Cross-check exact source instances in standalone buildings against the campus."""
from collections import Counter
from pathlib import Path
import argparse,json,sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model
from catalog import bundles,world_pose
from check import apply

# Model codes predate the facade lettering. Keep this separate schedule as
# a check on mislabeled deliveries. See residence.READINGS and ren.REN/YONG.
PLAN={
    22:('zhi','甲乙丙'),23:('ren','甲乙丙丁戊己'),24:('yong','甲乙丙'),
    25:('cheng','乙甲'),26:('pu','乙甲丙'),27:('qin','厅丙乙甲'),28:('zhen','甲'),
}
LETTERS=dict(zip('甲乙丙丁戊己厅',('jia','yi','bing','ding','wu','ji','waterside'),strict=True))


def inspect(data,read,assets):
    parts={p['key']:p for p in data['parts']}
    named={f'dorm_{n}_{chr(97+j)}':prefix+'_'+LETTERS[letter]
           for n,(prefix,letters) in PLAN.items() for j,letter in enumerate(letters)}
    anchors={name:a['source_block'] for name,a in assets.items() if 'source_block' in a}
    if anchors!={v:k for k,v in named.items()}:raise ValueError(('code schedule',anchors))
    parents={}
    for name,a in assets.items():
        if 'alternate_of' in a:continue
        for item in a['pieces']:
            ref=item['key'],item['source_index']
            if ref in parents:raise ValueError(('duplicate group entry',name,ref))
            parents[ref]=a['id']
    # A healthy extracted library completely covers the repeated masters.
    # No detached building owns the communal paths, gardens or cycle shelters.
    included=('ren_b_letters','ren_f_letters','yong_c_letters','east_service','clinic_letters',
              'yong_post','post_letters')
    expected={(k,i) for k,p in parts.items()
              if k.startswith(('dorm_','room_23_','room_24_','pu_unit_')) or k in included
              for i in range(p['instances'])}
    used=Counter()
    by_name={}
    for block,name in named.items():
        asset=assets[name]
        anchor=asset['anchor']
        if not np.allclose(anchor,read(parts[block])[-1][0,:4],atol=.000001,rtol=0):
            raise ValueError(('anchor',block,anchor))
        actual=set()
        total=0
        maxerror=0.
        for piece in asset['pieces']:
            key,i=piece['key'],piece['source_index']
            ref=key,i
            used[ref]+=1
            actual.add(parents[ref])
            p=parts[key]
            tr=read(p)[-1]
            # Check the back-transform on the corners of the local box as
            # well as the whole pose. For an affine transform the maximum
            # distance over the box is bounded by its corner distances.
            m=piece['pose']
            box=np.array(np.meshgrid(*zip(*p['bounds']))).reshape(3,8).T
            via=apply(apply(box,m),[*anchor,1.])
            direct=apply(box,tr[i])
            maximum=float(np.linalg.norm(via-direct,axis=1).max())
            maxerror=max(maxerror,maximum)
            if maximum>1.e-5 or not np.allclose(world_pose(m,anchor),tr[i],atol=1.e-6,rtol=0):
                raise ValueError(('misplaced',name,ref,maximum))
            total+=p['triangles']
        if set(asset['alternate_of'])!=actual or total!=asset['triangles']:
            raise ValueError(('group or mesh total',name))
        by_name[name]=dict(source=block,title=asset['title'],pieces=len(asset['pieces']),
                           groups=sorted(actual),triangles=total,corner_error_m=maxerror)
    if used!=Counter(expected):
        raise ValueError(('unassigned or repeated rows',list(expected-set(used))[:8],
                          list(set(used)-expected)[:8],[(k,i) for k,i in used.items() if i>1][:8]))
    return dict(buildings=len(by_name),instances=len(used),masters=len({k for k,i in used}),
                triangles=sum(q['triangles'] for q in by_name.values()),
                max_corner_m=max(q['corner_error_m'] for q in by_name.values()),entries=by_name)


def run(model):
    data,read=read_model(model)
    return inspect(data,read,bundles(data,read))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('model',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--catalog',type=Path)
    args=parser.parse_args()
    d,r=read_model(args.model)
    sets=json.loads(args.catalog.read_text())['bundles'] if args.catalog else bundles(d,r)
    report=inspect(d,r,sets)
    with args.out.open('x') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write('\n')
    print({k:v for k,v in report.items() if k!='entries'})
