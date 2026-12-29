"""VR35r. Reconstruct the striped crossing to the former library.
GIS pass. Preserve the original triangulation beneath this local layer.
"""
from pathlib import Path
import sys,json
import numpy as np
import shapely as sh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from avenues import BOULEVARD,frame,paved_mesh,Ground,boundaries,foot
from stands6 import box
from travelling6 import digest


def read(f):return json.loads(f.read_text())


def revise(src,stock,name):
    raw=read(src/'metric.json')
    street=read(src/'garden.json')
    register=read(src/'stands.json')
    ground=Ground(raw)
    X,V=frame(BOULEVARD)
    def rect(x,y,w,d):return box(X([x,y]),BOULEVARD[2],w/2,d/2)
    def local(x):return np.array([*(X(x)),float(ground.sample([X(x)])[0])])
    # Heights and framing in metres. A single clear tree pit leaves six
    # metres between the nearest large trunk and the near edge of the sign.
    shift={'tree_1796':(6.86,53.186),'tree_0705':(5.878,49.616),
           'tree_1695':(13.745,50.647),
           '05_maple_021':(6.711,62.879),'05_mondo_135':(7.551,62.847),
           '05_azalea_071':(12.416,64.25),'05_mondo_234':(12.119,65.619),
           '05_maple_049':(13.26,49.609),'05_mondo_051':(7.72,50.8),
           '05_mondo_053':(5.566,50.716),'05_mondo_058':(6.776,50.703)}
    pos={k:street['transplant'].get(k,{}).get('xyz',v['at'])
         for k,v in read(stock/'plants.json').items()}
    detail={}
    for key,uv in shift.items():
        key='gulou_veg_'+key
        loc=local(uv)
        detail[key]=dict(previous=pos[key],xyz=loc.tolist(),uv=uv)
        pos[key]=loc
    green=sh.MultiPoint([p[:2] for p in pos.values()])
    lights=sh.MultiPoint(np.asarray(street['lamps']['after'])[:,:2])
    path=sh.Polygon(X([(5.048,51.902),(8.26,51.902),(12.079,51.005),(18.354,51.005),
           (20.113,50.487),(21.777,50.487),(21.777,63.741),
           (19.49,63.741),(11.396,62.92),(8.231,62.179),(5.048,62.179)]))
    pit=rect(*shift['tree_1796'],1.797,1.828)
    stone=path.difference(pit).difference(lights.buffer(.307)).difference(green.buffer(.539,quad_segs=8))
    # Leave a gently rising lip at the asphalt and preserve overland drainage.
    bands=sh.union_all([rect(5.442+1.557*j,57.15,.278,14.53) for j in range(11)]+[
        rect(13.998,57.174,13.71,.294)])
    inset=stone.intersection(bands)
    bg=stone.difference(inset)
    surfaces={k:paved_mesh(ground,g,.03) for k,g in [('pad_rib',inset),('pad_main',bg)]}
    delta=sum(abs(item['area']-item['planned']) for item in surfaces.values())
    if delta>.05:raise ValueError(('Inlay',delta))
    if stone.intersection(sh.union_all([foot(o) for o in raw['buildings']])).area>.0001:raise ValueError('Building')
    old=np.asarray(street['surfaces']['strip']['points']).reshape(-1,3,3)
    islands=sh.polygons(old[:,:,:2])
    inside=sh.intersects(islands,path)
    mask=sh.union_all(islands[inside]).difference(path)
    strip=paved_mesh(ground,mask,.089)
    strip['points'].extend(old[~inside].reshape(-1,3).tolist())
    if not strip['points']:raise ValueError('Grass')
    kerbs={}
    for k in ('street','slow','garden'):
        segments=np.asarray(street['kerbs'][k]).reshape(-1,2,3)
        drop=sh.intersects(sh.linestrings(segments[:,:,:2]),path.buffer(.109))
        kerbs[k]={'remove':np.flatnonzero(drop).tolist(),'prior':len(segments)}
    grass=np.asarray(street['tufts'])
    tufts=sh.intersects(sh.points(grass[:,:2]),path.buffer(.085))
    # Do not change any parked bicycle. Check swept handlebar widths again.
    lamps=[]
    for u in register['objects']:
        hx,hy=(.887,.305) if u['type'].startswith('cycle') else ((.251,.252) if u['type']=='bin' else (.877,.327))
        f=box(u['at'][:2],u['rotation'],hx,hy)
        if u['type'].startswith('cycle') and path.intersects(f):raise ValueError('Tyre under plaza')
        for k,p in detail.items():
            lamps.append((f.distance(sh.Point(p['xyz'][:2])),k,u['type']))
    trunks={k:sh.Point(p[:2]) for k,p in pos.items() if k.startswith('gulou_veg_tree_')}
    space=min((trunks[k].distance(trunks[j]),k,j) for k in detail if k in trunks for j in trunks if k!=j)
    if min(lamps)[0]<.4 or space[0]<2.:raise ValueError((min(lamps),space))
    # Sample the clear approach at each 1/4 m station and at both shoulders.
    section=sh.LineString(X([[5.1,57.12],[21.65,57.12]])).buffer(1.585,cap_style=2)
    if not stone.covers(section):raise ValueError('Break in the approach')
    report=dict(court_m2=round(stone.area,4),bands_m2=round(inset.area,4),
                grade_area_error_m2=round(delta,7),width_test_m=3.17,from_m=5.1,to_m=21.65,
                kerbs={k:len(r['remove']) for k,r in kerbs.items()},moved=len(detail),
                furniture=round(min(lamps)[0],4),nearest_tree=round(space[0],4),grass=int(tufts.sum()))
    print(report,flush=True)
    with name.open('x') as f:json.dump(dict(edition='VR35',report=report,plants=detail,
        parents={k:digest(src/(k+'.json')) for k in ['metric','garden','stands']},
        surfaces=surfaces,strip=strip['points'],kerbs=kerbs,tufts=np.flatnonzero(tufts).tolist(),
        border=boundaries(ground,pit.boundary,.62)),f,ensure_ascii=False,allow_nan=False)


if __name__=='__main__':revise(*map(Path,sys.argv[1:]))
