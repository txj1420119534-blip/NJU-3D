"""Local assets, anchors and exact reassembly instructions.

All generated subassemblies use a named, true origin. Store the forward axis
as a local presentation convention, not as a measured entry-door position.
"""
from collections import defaultdict
from math import cos,sin,hypot,pi
from pathlib import Path
import json
import numpy as np
from geometry import PLACES,AXIS,wing,rotate
from check import apply


NAMES={
    1:'office',2:'auditorium',3:'teaching',4:'library',5:'service',
    6:'clinic',7:'east_service',8:'nanyong',9:'tianshu',10:'wenzheng',11:'yuanhe',
    12:'research_1',13:'research_2',14:'research_3',15:'research_4',16:'vivarium',
    17:'east_a',18:'east_b',19:'west_a',20:'west_b',21:'innovation',
    22:'zhi',23:'ren',24:'yong',25:'cheng',26:'pu',27:'qin',28:'zhen',29:'pool',
    30:'gym',31:'activities',32:'west_sport',33:'east_sport',34:'community',35:'forum',
    37:'canteen_17',38:'canteen_18',39:'canteen_19',41:'retail_water',
    44:'east_gate',45:'southeast_gate',46:'south_gate',47:'west_gate',48:'north_gate',
    49:'tram_1',50:'tram_2',51:'scholars',52:'lakeside',54:'east_garden',55:'west_garden',
    56:'violet',57:'lookout'}
OWNERS={'east_forecourt':9,'east_basketball':33,'east_housing_court':23,
        'west_basketball':32,'west_tennis':32,'residence_courts':25,'innovation_cafe':21,
        'yong_post':24,'post_letters':24}
EAST_PIVOTS={8:(0.,0.),9:(-17.65,57.),10:(2.8875,124.04),11:(-29.,158.),44:(58.,57.)}
UNNUMBERED={'bank_hall':'北渠 · 变电站外壳','bank_shed':'北渠 · 垃圾站外壳'}
NORTH_PIVOTS={23:(0.,2.03),24:(-82.21,122.26),37:(54.91,42.83)}
FORWARD={8:(0,1),9:(1,0),11:(1,0),44:(1,0),30:(-1,0),32:(1,0),33:(0,1),35:(0,-1)}
DEFAULT=(0.,0.,0.,0.)

# Transfer the views of small forms as well as the complete survey volumes.
# These are intentionally cropped. They do not replace any framing checks.
DETAILS={
    'east_gate':'GateF42 GateEye GateBrick',
    'southeast_gate':'SEPlate SEArm SEApproach',
    'south_gate':'SouthBooth SouthWalk SouthEntry',
    'west_gate':'WestPlate WestArm WestApproach',
    'north_gate':'NorthPlate NorthClose NorthDesk',
    'tram_1':'StationBoard StationSouth StationCanopy',
    'tram_2':'StationName StationFace StationPath',
    'scholars':'GroveLetter GroveSeat GroveFall',
    'lakeside':'LodgeBank LodgeSeat LodgePurlin',
    'east_garden':'GardenERoof GardenEMoon GardenEBridge GardenERoom',
    'west_garden':'GardenWBank GardenWMoon GardenWBridge GardenWRoom',
    'violet':'VioletEntry VioletHall VioletSeat',
    'lookout':'PineFront PineCarve PineRear'}


def local_pose(t,anchor=DEFAULT):
    x,y,z,a,k=map(float,t)
    X,Y,Z,A=anchor
    return (*rotate(x-X,y-Y,-A),z-Z,a-A,k)


def local_point(p,anchor):
    return local_pose([*p,0.,1.],anchor)[:3]


def world_pose(t,anchor):
    x,y,z,a,k=t
    X,Y,Z,A=anchor
    u,v=rotate(x,y,A)
    return X+u,Y+v,Z+z,A+a,k


def select(asset,p,poses):
    """Slice only after reading the original, tightly packed stream."""
    if not asset or 'ranges' not in asset:return poses
    first,end=asset['ranges'][p['key']]
    if not 0<=first<end<=len(poses):raise ValueError((p['key'],first,end,len(poses)))
    return poses[first:end]


def assemble(n,name,label,anchor,fw,parts,streams,ranges=None):
    boxes=[];pieces=[];tris=0;maximum=0;placed=[]
    for p in parts:
        v,f,m,ins=streams(p)
        start,end=ranges[p['key']] if ranges else (0,len(ins))
        if not 0<=start<end<=len(ins):raise ValueError((p['key'],start,end,len(ins)))
        for i in range(start,end):
            pose=ins[i]
            q=local_pose(pose,anchor)
            rebuilt=world_pose(q,anchor)
            maximum=max(maximum,max(abs(float(x)-y) for x,y in zip(pose,rebuilt)))
            vs=apply(v,q)
            placed.append(vs)
            boxes.extend([vs.min(0),vs.max(0)])
            pieces.append(dict(key=p['key'],lod=p['lod'],source_index=i,pose=q))
            tris+=p['triangles']
    a,b=np.min(boxes,0),np.max(boxes,0)
    if maximum>1e-5:raise ValueError((name,maximum))
    bundle=dict(id=f'suzhou_bld_{name}_01',title=label,map_id=0 if n in UNNUMBERED else n,
        anchor=anchor,forward=[*fw,0],bounds_m=[a.tolist(),b.tolist()],
        pieces=pieces,triangles=tris,max_pose_roundtrip=maximum,
        perspective=framing(a,b,fw,n,placed))
    if ranges:bundle['ranges']=ranges
    return bundle,placed


def individual(data,streams,assets):
    """Alternate edits of particular buildings. Never add alongside their parents."""
    table={p['key']:p for p in data['parts']}
    for key,spec in data['meta'].get('residence_sets',{}).items():
        n=spec['place']
        ranges=spec['ranges']
        parts=[table[k] for k in ranges]
        name=NAMES[n]+'_'+spec['suffix']
        if name in assets:raise ValueError(('duplicate building',name))
        anchor=tuple(map(float,streams(table[key])[-1][0,:4]))
        fw=(0,-1)
        house,_=assemble(n,name,spec['title'],anchor,fw,parts,streams,ranges)
        sources={OWNERS.get(p['key'],p['tags'][0]) for p in parts}
        house.update(source_block=key,block_code=spec['code'],alternate_of=[
                     assets[NAMES[k]]['id'] for k in sorted(sources)])
        assets[name]=house


def bundles(data,streams):
    from ren_frame import site, ANGLE
    grouped=defaultdict(list)
    for p in data['parts']:
        tags=p['tags']
        n=OWNERS.get(p['key'],tags[0] if tags else None)
        # The water, island and shore pier are retained in the campus.
        if n==52 and p['key']!='lakeside':continue
        if n in NAMES:grouped[n].append(p)
        if p['key'] in UNNUMBERED:grouped[p['key']].append(p)
    assets={}
    entries=list(NAMES.items())+[(k,k) for k in UNNUMBERED if k in grouped]
    local_event=data['meta'].get('study')=='grove_event'
    if local_event:entries=[(51,'grove_event')]
    for n,name in entries:
        parts=grouped[n]
        if not parts:raise ValueError(name)
        anchor=tuple(map(float,streams(parts[0])[-1][0,:4]))
        if n in EAST_PIVOTS:anchor=(*wing(*EAST_PIVOTS[n]),0.,AXIS)
        if n in NORTH_PIVOTS:anchor=(*site(*NORTH_PIVOTS[n]),0.,AXIS+ANGLE)
        if n==13 and 'quad_two' in data['meta']:
            anchor=tuple(data['meta']['quad_two']['anchor'])
        if n==14 and 'quad_three' in data['meta']:
            anchor=tuple(data['meta']['quad_three']['anchor'])
        if n in (15,16) and 'quad_four' in data['meta']:
            anchor=tuple(data['meta']['quad_four'][str(n)])
        if n==52 and 'lize_lodge' in data['meta']:
            anchor=tuple(data['meta']['lize_lodge']['anchor'])
        if n==51 and 'grove_field' in data['meta']:
            from geometry import GRID,mapxy
            anchor=(*mapxy(*data['meta']['grove_field']['start']),
                    data['meta']['grove_field']['level'],GRID)
        if n==39 and 'refectory' in data['meta']:
            anchor=tuple(data['meta']['refectory']['anchor'])
        if n==6 and 'health' in data['meta']:
            from civic import xyz
            from geometry import GRID
            h=data['meta']['health']
            anchor=(*xyz(h['origin'],*h['anchor']),GRID)
        if n==48 and 'north_entry' in data['meta']:
            from civic import xyz
            from geometry import GRID
            e=data['meta']['north_entry']
            anchor=(*xyz(e['origin'],*e['anchor']),GRID+pi)
        if n==35 and 'forum_entry' in data['meta']:
            # Tower and halls were surveyed against building 21, but the
            # exchange asset should turn around its own entrance.
            from civic import xyz
            from tech_frame import CENTER
            from geometry import GRID
            anchor=(*xyz(CENTER,*data['meta']['forum_entry']['centre']),GRID)
        if n in (54,55) and 'garden_pair' in data['meta']:
            from civic import xyz
            from tech_frame import CENTER
            from geometry import GRID
            side='east' if n==54 else 'west'
            anchor=(*xyz(CENTER,*data['meta']['garden_pair'][side]['anchor']),GRID)
        fw=FORWARD.get(n,(0,-1))
        if n==56 and 'violet' in data['meta']:
            from geometry import GRID
            from violet_frame import pos
            g=data['meta']['violet']
            anchor=(*pos(g['x'],g['y'],g['level']),GRID)
            fw=(-1,0)
        label=UNNUMBERED[n] if n in UNNUMBERED else PLACES[n]['name']
        if n==52:label+=' · 双檐水亭与栈桥'
        ranges=None
        if n==44 and 'gate_planting' in data['meta']:
            garden=data['meta']['gate_planting']
            ranges={p['key']:[0,p['instances']] for p in parts}
            ranges.update(garden)
            parts=parts+[p for p in data['parts'] if p['key'] in garden]
        assets[name],placed=assemble(n,name,label,anchor,fw,parts,streams,ranges)
        a,b=map(np.asarray,assets[name]['bounds_m'])
        if n==37 and 'seventeen' in data['meta']:
            # The south door stays the front. Both long elevations run
            # obliquely across that grid and need their own parallel views.
            from seventeen_frame import SKEW
            assets[name]['elevations']=parallel(placed,(1.,SKEW,0.))
            assets[name]['elevations']['Asset_Court']=dict(
                label='宿舍侧斜视',**framing(a,b,fw,n,placed,reverse=True))
        if local_event:
            assets[name].update(id='suzhou_prop_grove_event_01',local_only=True,
                                title='院士林 · 2023 揭牌布置，独立参考件，位置未定')
    individual(data,streams,assets)
    for name,keys in DETAILS.items():
        if name not in assets:continue
        asset=assets[name]
        details={}
        for key in keys.split():
            c=data['cameras'].get(key)
            if not c:continue  # Partial studies have a smaller camera set.
            v={**c,'source_camera':key}
            for field in ('eye','target'):
                v[field]=list(local_point(c[field],asset['anchor']))
                a=world_pose((*v[field],0.,1.),asset['anchor'])[:3]
                if not np.allclose(a,c[field],atol=1e-8,rtol=0):
                    raise ValueError(('detail transform',key,a,c[field]))
            details['Detail_'+key]=v
        if details:asset['details']=details
    return assets


def parallel(placed,direction):
    """Fit an opposed pair to the actual mesh in the desired plane."""
    f=np.array(direction,dtype=float)
    f/=np.linalg.norm(f)
    basis=np.stack([[f[1],-f[0],0.],f,[0.,0.,1.]],axis=1)
    bounds=[]
    for vertices in placed:
        q=vertices@basis
        bounds.extend((q.min(0),q.max(0)))
    lo,hi=np.min(bounds,0),np.max(bounds,0)
    aim=basis@((hi+lo)*.5)
    w,d,h=hi-lo
    width=float(max(w,h*16/9)*1.16)
    return {name:dict(label=label,target=aim.tolist(),eye=(aim+side*f*(d+30)).tolist(),
                      lens=35.,ortho=width)
            for name,label,side in (('Asset_River','临河长立面',1),('Asset_Return','靠宿舍一面',-1))}


def framing(a,b,fw,n,placed,reverse=False):
    """Focus the perspective on the projected geometry. Fit a 16:9 gate."""
    center=(a+b)*.5
    fw=np.array([*fw,0.])
    side=np.array([fw[1],-fw[0],0.])
    # Both sports grounds extend back along their presentation axis.
    front,lateral=(.596,.936) if n in (32,33) else (.89,.59)
    if n==37 and not reverse:front,lateral=.266,-1.077
    eye=center+np.linalg.norm(b-a)*(front*fw+lateral*side+[0.,0.,.736])
    forward=center-eye
    forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0.,0.,1.])
    right/=np.linalg.norm(right)
    basis=np.stack([right,np.cross(right,forward),forward],axis=1)
    lo=np.full(2,np.inf);hi=-lo
    for points in placed:
        p=(points-eye)@basis
        if np.min(p[:,2])<=.07:raise ValueError(('behind camera',n))
        uv=p[:,:2]/p[:,2:]
        lo=np.minimum(lo,uv.min(0));hi=np.maximum(hi,uv.max(0))
    width,height=hi-lo
    k=.875/max(width,height*16/9)
    shift=(hi+lo)*.5*k
    return dict(eye=eye.tolist(),target=center.tolist(),lens=float(k*36),
                offset=[-float(shift[0]),float(shift[1])])


def viewset(asset,*,details=False):
    a,b=np.array(asset['bounds_m']);center=(a+b)*.5
    fw=np.array(asset['forward'],float);right=np.array([fw[1],-fw[0],0.])
    size=float(np.linalg.norm(b-a))
    top=center+np.array([0,0,1.4])*size
    span=b-a
    top_width=max(span[0],span[1]*16/9)
    views={'Asset_View':dict(label=asset['title'],**asset['perspective'])}
    for key,label,direction in [('Front','正视',fw),('Back','背视',-fw),
                                ('Left','正视图左侧',right),('Right','正视图右侧',-right)]:
        width=max(abs(direction[1])*span[0]+abs(direction[0])*span[1],span[2]*16/9)
        eye=center+direction*size*1.19
        views['Asset_'+key]=dict(label=label,eye=eye.tolist(),target=center.tolist(),
                                 lens=35,ortho=float(width*1.16))
    views['Asset_Plan']=dict(label='俯视',eye=top.tolist(),target=center.tolist(),
                             lens=35,ortho=float(top_width*1.13))
    views.update(asset.get('elevations',{}))
    if details:views.update(asset.get('details',{}))
    return views


def save(path,assets):
    with path.open('x') as f:
        json.dump(dict(unit='m',up='+Z',frame='EPSG:32651 E/N offset',
            note='Place parent at (x,y,z), rotate around +Z by last anchor value in radians. '
                 'Forward denotes the local presentation side. Georeferencing is approximate.',
            selection='A building with alternate_of repeats exact instances of the listed groups. '
                      'Use an alternative on its own. Do not overlay it on these groups or the campus.',
            counts=dict(assets=len(assets),alternatives=sum('alternate_of' in a for a in assets.values()),parts=sum(len(a['pieces']) for a in assets.values())),
            bundles=assets),f,ensure_ascii=False,indent=2)
        f.write('\n')
