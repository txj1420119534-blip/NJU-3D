"""Twelve independent footprints. Do not merge the stepped research terraces."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'landmarks'))
import prepare

SELECT=(
    ('northwest','研发楼西组','r14736889'),
    ('northeast','研发楼东组','r14736890'),
    ('dispatch','监控中心及运输中心','r6990640'),
    ('hospital','左涤江医院','r8455051'),
    ('relations','国际关系学院','w1107314692'),
    ('quantum','量子材料微结构研究中心','w448907848'),
    ('annex25','公寓25栋旁附楼','w448907849'),
    ('glasshouse','花房','w608727896'),
    ('service1','山麓附楼北段','w881594571'),
    ('service2','山麓附楼南段','w881594572'),
    ('service3','山麓小楼','w974593089'),
    ('imaging','实验动物影像中心','w974593090'),
)


def select(vectors):
    index={k:vectors[k] for k in ('crs','origin','origin_id','attribution','license','source_sha256')}
    rows={q['id']:q for q in vectors['items']}
    groups=[]
    plates={}
    for key,name,code in SELECT:
        p=prepare.plate(rows[code])
        groups.append(dict(key=key,name=name,collection='xl_upland_'+key,ids=[code],level_ids=[code],
                           anchor=p['anchor'],yaw=p['yaw']))
        plates[key]=p
    index['groups']=groups
    return dict(index=index,plates=plates)


if __name__=='__main__':
    src,dest,index=map(Path,sys.argv[1:])
    data=select(json.loads(src.read_text(encoding='utf8')))
    prepare.write(dest,data)
    prepare.write(index,data['index'])
