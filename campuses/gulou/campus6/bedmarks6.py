"""North court planting plan, new paving clearances and inferred lamp positions."""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lawn6 import Ground,T,A,drawing,read
from avenues import boundaries

# Axis offsets are in the North frame. Each record is a stand-in for a
# cluster in VR59 and two unrectified, independent school photographs.
# A canopy width is an envelope, not a measured trunk diameter.
BEDS={
    'screen':[
       (-24.63,-18.41,11.88,8.65,'round'),
       (-15.26,-17.864,9.22,8.14,'round'),
       (-10.045,-18.623,8.35,6.36,'round'),
       (10.943,-17.823,11.195,8.13,'round'),
       (19.26,-17.845,9.29,8.01,'round'),
       (28.36,-18.03,10.405,8.166,'lace'),
    ],
    'canopy':[
       (-28.55,-25.06,11.352,8.52,'round'),
       (-23.36,-24.937,12.342,8.12,'round'),
       (-17.88,-25.17,10.128,7.692,'round'),
       (-16.91,-28.08,6.509,8.81,'round'),
       (-12.46,-25.115,11.052,8.327,'round'),
       (-7.96,-24.995,9.944,7.346,'round'),
       (-4.135,-25.753,12.47,7.271,'lace'),
       (3.052,-25.19,13.626,7.02,'lace'),
       (7.883,-27.19,14.352,8.648,'spire'),
       (11.721,-24.821,9.076,7.718,'round'),
       (17.422,-27.466,8.122,7.525,'round'),
       (21.174,-26.742,8.512,7.204,'round'),
       (22.696,-24.824,12.736,7.847,'lace'),
       (26.883,-27.143,13.534,7.729,'round'),
    ],
    'opposite':[
       (-26.24,-67.285,12.47,8.84,'round'),
       (-22.304,-70.145,12.66,10.379,'round'),
       (-16.279,-69.48,14.23,9.051,'round'),
       (-9.042,-69.68,13.51,8.615,'round'),
       (-4.671,-68.376,14.911,7.816,'lace'),
       (2.567,-67.266,14.221,6.98,'spire'),
       (10.143,-70.568,12.62,9.168,'round'),
       (18.375,-69.945,14.02,9.415,'round'),
       (23.746,-68.06,13.938,8.872,'round'),
    ]}
# Reuse the previous crowns in gaps outside the two photographed lawn panels.
MOVES={
    'tree_0073':(12.116,-27.371),'tree_0203':(-26.228,-27.136),
    'tree_0204':(-20.164,-27.253),'tree_0205':(19.8,-68.263),
    'tree_0047':(27.617,-63.342),'tree_0049':(26.886,-68.255),
    '05_yew_000':(-4.371,-24.096),'05_yew_001':(1.918,-24.493),
    '05_yew_003':(4.721,-24.601),'05_yew_004':(-4.442,-27.116),
    '05_yew_005':(2.294,-26.657),'hedge_060':(28.014,-25.379)}
# Existing single-head lights were distributed across the grass. Keep their
# IDs, but reseat them along the side paths, in the shade of the new border.
OLD_LIGHTS={16:(-32.279,-43.414),17:(28.413,-43.387),19:(28.47,-48.898),
            41:(-32.278,-57.749),42:(28.394,-57.636),18:(-5.069,-73.64),
            221:(-31.87,-72.636),222:(9.332,-73.963)}
MULTI=[(-3.592,-27.721),(2.981,-27.63)]


def plan(court,master,stock,dest):
    dest.mkdir(parents=True,exist_ok=False)
    ground=Ground(read(court/'metric.json'))
    garden=read(master/'garden.json')
    original=read(stock/'plants.json')
    def xy(u,v):return T@[u,v]
    def point(u,v):
        p=xy(u,v)
        return np.round([*p,ground.sample([p])[0]],6).tolist()
    def kind(u,v):
        w,i=ground.sample([xy(u,v)],True)
        s=ground.surface
        return s['materials'][s['index'][i[0]]]
    def bed(u,v):
        value=kind(u,v)
        if value not in ('lawn','green'):raise ValueError(('Paving conflict',u,v,value))
        return point(u,v)
    relocate={}
    for tag,(u,v) in MOVES.items():
        key='gulou_veg_'+tag
        if key not in original:raise KeyError(key)
        p=bed(u,v)
        relocate[key]=p
        if key in garden['transplant']:
            garden['transplant'][key]['xyz']=p
    trees=[]
    for band,records in BEDS.items():
        for i,(u,v,h,d,label) in enumerate(records):
            trees.append(dict(band=band,xyz=bed(u,v),uv=[u,v],form=label,
                         height=h,width=d,turn=float((i*2.399963+v*1.7394+u)%math.tau)))
    candidates=np.array([p['uv'] for p in trees])
    old=[]
    for key,b in original.items():
        if 'tree_' not in key:continue
        at=relocate.get(key,garden['transplant'].get(key,{}).get('xyz',b['at']))
        old.append(np.array(at[:2])@T)
    n=len(trees)
    pts=np.vstack((candidates,old,MULTI))
    dist=np.linalg.norm(candidates[:,None,:]-pts[None,:,:],axis=-1)
    dist[np.arange(n),np.arange(n)]=np.inf
    if np.min(dist)<1.231:
        i,j=map(int,np.unravel_index(dist.argmin(),dist.shape))
        raise ValueError(('Roots',pts[i],pts[j],dist[i,j]))
    lamps=garden['lamps']
    lamp_moves={}
    for j,(u,v) in OLD_LIGHTS.items():
        p=bed(u,v)
        was=np.array(lamps['after'][j])[:2]
        dz=p[2]-ground.sample([was])[0]
        lamp_moves[j]=[*(p[:2]-was),dz]
        lamps['after'][j]=p[:2]
        lamps['delta'][j]+=float(dz)
    added=[bed(*a) for a in MULTI]
    region,materials=drawing()
    # Add the raised granite only within the rim. Offsetting out into the
    # border leaves enough room for the 77 mm stone and its mitres.
    seam=materials['walk'].buffer(.071).boundary.intersection(region.buffer(-.037))
    world=sh.transform(seam,lambda p:p@T.T)
    replacement=boundaries(ground,world,.969)
    lines=sh.linestrings(np.asarray(replacement).reshape(-1,2,3)[:,:,:2]@T)
    ledge=materials['walk'].buffer(.038)
    if sh.intersects(lines,ledge).any():raise ValueError('Raised granite in walk')
    s,t,u,v=region.bounds
    edging=dict(bounds=[s,t,u,v],angle=A,stones=replacement)
    clear=materials['walk'].distance(sh.MultiPoint(candidates))
    if clear<.55:raise ValueError(('Curb',clear))
    strip=materials['walk'].union(materials['rim']).buffer(.059)
    sh.prepare(strip)
    # The old scatter batches contain groups of four blades or four faces
    # of a fallen leaf. Relocate whole groups, including every wind key.
    # Remain within the photographic court. Keep the same terrain datum.
    uvgrid=np.mgrid[-32:28:.119,-74.85:-24.13:.119].reshape(2,-1).T
    turf=materials['lawn'].buffer(-.267)
    sh.prepare(turf)
    safe=uvgrid[sh.intersects_xy(turf,*uvgrid.T)]
    tree=cKDTree(safe)
    rng=np.random.default_rng(1959)
    jobs={};ds={}
    with np.load(stock/'scatter.npz') as arch:
        for k in arch.files:
            if 'fallen' in k:continue
            count=20 if k.endswith('turf') else 12
            uv=arch[k]@T
            mask=sh.intersects_xy(strip,*uv.T).reshape(-1,count).any(1)
            groups=uv.reshape(-1,count,2)[mask]
            base=groups.mean(1)
            nearest=tree.query(base,k=70)[1]
            new=safe[nearest[np.arange(len(base)),rng.integers(0,70,len(base))]]
            new+=rng.uniform(-.044,.044,size=new.shape)
            move=new-base
            travelled=np.linalg.norm(move,axis=1)
            test=(groups+move[:,None,:]).reshape(-1,2)
            if sh.intersects_xy(strip,*test.T).any():raise ValueError('Still on paving')
            shift=ground.sample(new@T.T)-ground.sample(base@T.T)
            jobs[k]=np.c_[np.flatnonzero(mask),move@T.T,shift]
            ds[k]=dict(count=int(mask.sum()),size=count,max_m=round(float(max(travelled)),4))
    with (dest/'grass.npz').open('xb') as f:np.savez_compressed(f,**jobs)
    report=dict(trees=trees,edit=relocate,centreline_lamps=added,lights=lamp_moves,edging=edging,
         new_planting=len(trees),min_spacing=float(dist.min()),min_walk=float(clear),
         turf=ds,
         ground=hashlib.sha256((court/'metric.json').read_bytes()).hexdigest())
    for key,item in [('beds',report),('garden',garden)]:
        with (dest/f'{key}.json').open('x') as f:json.dump(item,f,ensure_ascii=False,allow_nan=False)
    print(len(replacement),{k:v for k,v in report.items() if k not in ('trees','lights','edit','edging')},flush=True)


if __name__=='__main__':plan(*map(Path,sys.argv[1:]))
