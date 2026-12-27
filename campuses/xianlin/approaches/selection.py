"""Eight south-west lab footprints and four pedestrian access cuts, in campus XY."""
import json
from pathlib import Path
import sys
import shapely as sh
from shapely.geometry import shape

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'landmarks'))
import prepare

LABS=['w99814407','w99814403']+['w'+str(i) for i in range(608727876,608727882)]
STAIRS={'w187478940':False,'w194512375':True,'w187478943':False,'w194512374':True}
WIDTH=4.8


def select(data):
    ctx=json.loads((HERE.parent/'survey/context/vectors.json').read_text(encoding='utf8'))
    if data['origin']!=ctx['origin']:
        raise ValueError('Inconsistent map origins')
    rows={q['id']:q for q in data['items']+ctx['items']+ctx['extensions']}
    buildings=[prepare.plate(rows[q]) for q in LABS]
    cuts=[]
    for key,reverse in STAIRS.items():
        road=shape(rows[key]['geometry'])
        if reverse:
            road=sh.reverse(road)
        ring=sh.orient_polygons(road.buffer(WIDTH/2,cap_style='flat'))
        cuts.append(dict(id=key,axis=list(road.coords),ring=list(ring.exterior.coords)[:-1]))
    index={k:data[k] for k in ('crs','origin','origin_id','attribution','license','source_sha256')}
    first=buildings[0]
    group=dict(key='experiment',name='基础实验楼',collection='xl_approaches_experiment',
               ids=LABS,level_ids=LABS,anchor=first['anchor'],yaw=first['yaw'])
    index.update(groups=[group],absolute=['xl_approaches_metro','xl_approaches_passage'],
                 cuts=[q['ring'] for q in cuts],context_skip=['w187486133'])
    return dict(index=index,buildings=buildings,stairs=cuts)


if __name__=='__main__':
    source,data,index=map(Path,sys.argv[1:])
    result=select(json.loads(source.read_text(encoding='utf8')))
    prepare.write(data,result)
    prepare.write(index,result['index'])
