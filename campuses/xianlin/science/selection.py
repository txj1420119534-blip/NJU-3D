"""Assemble the campus science groups on their exact shared projected XY."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'landmarks'))
import prepare
sys.path.insert(0,str(HERE))
import dorms

GROUPS = {
    'environment': ('环境学院', 'r2534398 608727831 608727832'),
    'chemistry': ('化学化工学院', 'r9602132 r8460599 609088084 609088085 609088086 609088087 609088088 609088090 609088091 609088092'),
    'atmosphere': ('大气科学学院', '188126258 r9602133 r9602134 r2534125 608727907'),
    'life': ('生命科学学院', 'r9602129 r9602130 r9602131 r2534362 188139262 188139265 188139266'),
    'medicine': ('基础医学中心', 'r2534361 448907867'),
    'engineering': ('现代工程与应用科学学院', 'r8461730 882834621 882834622'),
}


def select(data):
    records = {row['id']:row for row in data['items']}
    selected = {}
    groups = []
    for key,(name,raw) in GROUPS.items():
        ids = [i if i[0]=='r' else 'w'+i for i in raw.split()]
        for code in ids:
            if code in selected or records[code]['kind']!='building':
                raise ValueError(code)
            selected[code] = prepare.plate(records[code])
        base = selected[ids[0]]
        groups.append(dict(key=key, name=name, collection='xl_science_'+key, ids=ids,
                           level_ids=ids, anchor=base['anchor'], yaw=base['yaw']))
    towers,info = dorms.locate(records)
    groups.append(info)
    index = {k:data[k] for k in ('crs','origin','origin_id','attribution','license','source_sha256')}
    index.update(groups=groups,planes='metres, world XY, Z=0 local finished ground')
    return dict(index=index, buildings=selected, towers=towers, entries={})


if __name__=='__main__':
    src, stages, index = map(Path,sys.argv[1:])
    result = select(json.loads(src.read_text(encoding='utf8')))
    prepare.write(stages,result)
    prepare.write(index,result['index'])
    for row in result['buildings'].values():
        print(row['id'],len(row['loops'])-1,row['tags'])
