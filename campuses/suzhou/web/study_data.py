"""Range references into the same static mesh as the walk and GLB exports."""
from collections import defaultdict
from math import cos,sin
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'campus'))
from catalog import bundles


def associate(marks,rows):
    """Keep a building and a location in that building distinguishable."""
    hosts={36:('yuanhe','yuanhe_dining'),40:('innovation','innovation_cafe'),
           42:('ren','ren_yard'),43:('yong_jia','yong_post')}
    context={53:'west_garden',58:'lookout',59:'zhi'}
    by_key={a['key']:a for a in rows}
    direct={a['id']:a['key'] for a in rows if a['id'] and not a['unit']}
    for p in marks:
        n=p['id']
        if n in hosts:
            key,piece=hosts[n]
            if not any(k==piece for k,_,_ in by_key[key]['ranges']):
                raise ValueError(('missing programme',n,key,piece))
            p.update(study=key,relation='host')
        elif n in context:
            p.update(study=context[n],relation='nearby')
        else:
            p.update(study=direct[n],relation='primary')
        if p['study'] not in by_key:raise ValueError(('missing building',n,p['study']))


def stops(data,row):
    """Draw in asset axes but keep the eyes in the same campus frame as a walk."""
    meta=data['meta']
    lifts={q['key']:q for q in meta['lifts']}
    key=row['key']
    if key in ('tianshu','wenzheng') and data['meta'].get('porch',{}).get('garden'):
        from entry_walk import inventory
        levels=inventory(data)
        if key not in levels:return
        X,Y,Z,a=row['anchor']
        row['levels']=[h-Z for h in levels[key]]
        points=[]
        targets={
            'tianshu':('TianshuRead','TianshuStair','GardenName','GardenDoor',
                       'GardenBridge','GardenRail','TianshuHall'),
            'wenzheng':('Wenzheng','WenzhengHall')}
        for k in targets[key]:
            cam=data['cameras'][k]
            x,y,z=cam['eye']
            z-=1.63
            label=cam['label'].replace(' | ',' · ').split(' · ')[-1]
            points.append(dict(title=label,ref=k,xyz=[x,y,z],target=cam['target'],
                               local=[(x-X)*cos(a)+(y-Y)*sin(a),(y-Y)*cos(a)-(x-X)*sin(a),z-Z]))
        if key=='wenzheng':
            from geometry import wing
            x,y=wing(-20.39,121.46)
            z=levels[key][1]
            points.append(dict(title='二层长廊西端',xyz=[x,y,z],
                               target=[*wing(-9.,121.46),z+1.29],
                               local=[(x-X)*cos(a)+(y-Y)*sin(a),(y-Y)*cos(a)-(x-X)*sin(a),z-Z]))
        row['landings']=points
        return
    groups={'nanyong':('west','north','south','report','well'),
            'library':('library','stacks'),'canteen_17':('seventeen',)}
    if key not in groups:
        return
    X,Y,Z,a=row['anchor']
    dots=[]
    for lk in groups[key]:
        shaft=lifts[lk]
        x,y=shaft['xy']
        # Alight outside the moving doors. The lift will only respond
        # within 4.15 m of the shaft in front of this exact landing.
        t=shaft['angle']
        offset=2.87 if lk=='well' else 3.63
        ex,ey=x+offset*cos(t),y+offset*sin(t)
        for label,z in zip(shaft['labels'],shaft['levels'],strict=True):
            dots.append(dict(title=shaft['label'],lift=lk,storey=label,
                             xyz=[ex,ey,z],target=[x,y,z+1.34]))
    preset={
        'nanyong':('ReportWing','ParkGrid','ParkEast','ReportRear','Foyer',
                   'BambooInside','ReportScreen','Study','LabBoard','ArcLook',
                   'LinkNorth','LinkSouth','SpineNorth'),
        'library':('LibraryFoyer','LibraryLight','LibraryLanding','LibraryRead'),
        'canteen_17':('MealHall','MealTruss','MealUpper')
    }
    for k in preset[key]:
        cam=data['cameras'][k]
        x,y,z=cam['eye']
        title=cam['label'].split(' · ')[-1]
        dots.append(dict(title=title,ref=k,xyz=[x,y,z-1.63],target=cam['target']))
    for point in dots:
        x,y,z=point['xyz']
        point['local']=[(x-X)*cos(a)+(y-Y)*sin(a),(y-Y)*cos(a)-(x-X)*sin(a),z-Z]
    row['landings']=dots
    up=lifts[groups[key][0]]['levels']
    row['levels']=[z-Z for z in up]
    if key=='nanyong':
        below=lifts['report']['levels']
        row['below']=[('B2',below[0]-Z),('车库',meta['garage']['level']-Z),
                      ('下沉',lifts['well']['levels'][0]-Z),('B1',below[1]-Z)]
        row['ridgeTop']=meta['nanyong_floor_m'][-1]-Z
        # The two small cuts occupy a fraction of the full campus building.
        # These are only local framing windows. They never discard geometry.
        x,y=zip(*meta['well'],strict=True)
        row['windows']={'B2':[-24.,-165.,23.,-83.],
                        '下沉':[min(x)-8,min(y)-7,max(x)+8,max(y)+9]}


def studies(data,read):
    result=[]
    for key,a in bundles(data,read).items():
        ranges=defaultdict(list)
        for item in a['pieces']:
            ranges[item['key']].append(item['source_index'])
        selection=[]
        for part,indices in ranges.items():
            if indices!=list(range(indices[0],indices[-1]+1)):
                raise ValueError(('non-contiguous asset',key,part))
            selection.append([part,indices[0],indices[-1]+1])
        row=dict(key=key,title=a['title'],id=a['map_id'],forward=a['forward'],
                 anchor=a['anchor'],bounds=a['bounds_m'],ranges=selection,
                 triangles=a['triangles'],instances=len(a['pieces']),unit='alternate_of' in a)
        stops(data,row)
        if key=='nanyong':
            names={'west_north':'西北院','west_mid':'西中院','west_south':'西南院',
                   'east_north':'东北院','east_mid':'东中院','east_south':'东南院',
                   'ridge_light':'中央光廊'}
            row['courts']=[[names[c['name']],*c['local_xy']] for c in data['meta']['courts']]
        result.append(row)
    return result
