"""Pack the camera-indexed, panoramic walk into one self-contained HTML page."""
from pathlib import Path
import sys,math,json,base64,argparse,hashlib,itertools
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rotunda6 import catalogue,FACES
from apron6 import BASIS,edges,parts
from stills6 import read,digest
import numpy as np


def sign(p,a,b):
    return (a[0]-p[0])*(b[1]-p[1])-(b[0]-p[0])*(a[1]-p[1])


def cross(a,b,c,d):
    return sign(a,b,c)*sign(a,b,d)<0 and sign(c,d,a)*sign(c,d,b)<0


def dist(p,a,b):
    d=math.dist(a,b)
    if d<.005:return math.dist(p,a)
    t=sum((p[i]-a[i])*(b[i]-a[i]) for i in [0,1])/(d*d)
    return math.dist(p,[x+min(1,max(0,t))*(y-x) for x,y in zip(a,b)])


def leaders(centres):
    # Fit 12 legible pins around dense, sometimes neighbouring stations.
    def score(p,c,placed):
        if min(c[0]-18,c[1]-18,522-c[0],554-c[1])<0:return math.inf
        clearance=min([100]+[math.dist(c,a) for a in centres])
        spacing=min([100]+[math.dist(c,a) for a in placed.values()])
        if clearance<23 or spacing<36:return math.inf
        charge=(math.dist(p,c)-38.)**2*.006
        for a in centres:
            if math.dist(p,a)>6:charge+=max(0,9.-dist(a,p,c))**2
        for j,d in placed.items():
            q=centres[j]
            charge+=max(0,23.-dist(c,q,d))**2+max(0,23.-dist(d,p,c))**2
            if cross(p,c,q,d):charge+=300
        return charge
    def options(p):
        for r in (40,52,64,76,90,104,120,142):
            for i in range(24):
                a=math.tau*i/24.
                yield [round(p[0]+r*math.cos(a),2),round(p[1]+r*math.sin(a),2)]
    pins={}
    sequence=sorted(range(len(centres)),key=lambda i:sum(math.dist(centres[i],a)<61 for a in centres),reverse=True)
    for _ in range(2):
        for i in sequence:
            pins.pop(i,None)
            p=centres[i]
            best=min(options(p),key=lambda c:score(p,c,pins))
            if math.isinf(score(p,best,pins)):raise ValueError('Insufficient label space')
            pins[i]=best
    for i,j in itertools.combinations(pins,2):
        if (math.dist(pins[i],pins[j])<36 or cross(centres[i],pins[i],centres[j],pins[j])
                or dist(pins[i],centres[j],pins[j])<16 or dist(pins[j],centres[i],pins[i])<16):
            raise ValueError(('Pin collision',i,j))
    return [p+pins[i] for i,p in enumerate(centres)]


def plan(data,points):
    x,y=zip(*data['outline'])
    s=min(490/(max(x)-min(x)),507/(max(y)-min(y)))
    def xy(a):
        return [round(270+s*(a[0]-(min(x)+max(x))*.5),2),
                round(278-s*(a[1]-(min(y)+max(y))*.5),2)]
    layers=[]
    def draw(clr,rings):
        path=''
        for r in rings:
            v=[xy(k) for k in r]
            if len(v)<3:continue
            path+='M'+' '.join(f'{a},{b}' for a,b in v)+'Z'
        if path:layers.append([clr,path])
    draw('#416054',[data['outline']])
    for key,color in [('lawn','#537866'),('walk','#a69a7e'),('asphalt','#263d36'),('pond','#40757a')]:
        draw(color,[ring for poly in data['areas'][key] for ring in poly])
    draw('#ac7056',data['sports'])
    draw('#d1c7a7',[b['ring'] for b in data['buildings'] if not b['hero']])
    draw('#f2bf86',[b['ring'] for b in data['buildings'] if b['hero']])
    return dict(layers=layers,scale=round(100*s,3)),leaders([xy(p) for p in points])


def encode(path,expect):
    if digest(path)!=expect:raise ValueError(('Image changed',path))
    return base64.b64encode(path.read_bytes()).decode('ascii')


def ship(o):
    desk=o.gallery
    rec=read(desk/'index.json')
    cfg=rec['settings']
    nodes=catalogue(o.take)
    geo=read(o.plan)
    src=cfg['source']
    if (BASIS.tolist()!=rec['basis'] or FACES!=rec['faces']
            or [k['node'] for k in rec['nodes']]!=nodes or cfg['proof']!=o.proof
            or cfg['exposure']!='pinhole' or not 1<=o.start<=len(nodes)
            or not o.proof and (cfg['samples']<4 or cfg['side']<1024)
            or geo['edition']!=digest(o.take/'camera.txt') or src['cameras']!=geo['edition']
            or src['scene']!=geo['scene'] or src['sweep']!=digest(o.take/'sweep.json')
            or geo['epsg']!=32650 or len(geo['buildings'])!=131):raise ValueError('Camera and scene mismatch')
    pts=[]
    for n in nodes:
        eye=list(map(float,n['pose'].split()[:5]))
        if math.dist(eye,geo['cameras'][n['frame']][:5])>.0002:raise ValueError(('Camera centre',n['key']))
        pts.append(eye)
    mapdata,labels=plan(geo,pts)
    decks=[]
    seam=[]
    w=cfg['side']+cfg['border']*2
    for item,eye,pin in zip(rec['nodes'],pts,labels):
        node=item['node']
        path=desk/item['atlas']
        with Image.open(path) as im:
            if im.size!=(w*3,w*2) or im.mode!='RGB':raise ValueError('Plate size')
            samples=edges(parts(np.asarray(im),w),cfg['side'])
        means=[v[1] for v in samples]
        if max(means)>9. or sum(means)>37.:raise ValueError(('Seam',path,samples))
        seam.extend(means)
        thumb=path.with_name(path.stem+'-start.jpg')
        note=node['text']
        if node['name']=='rabe' and src.get('courtyard'):
            note='入口台阶上方是二层阳台。院落参照校方全景补建，尺度及院界含推定。'
        decks.append(dict(title=node['title'],text=note,frame=node['frame'],key=node['key'],
            map=pin,eye=eye,atlas=encode(path,item['sha256']),thumb=encode(thumb,item['thumbnail'])))
    packet=dict(start=o.start,border=cfg['border'],side=cfg['side'],samples=cfg['samples'],plan=mapdata,nodes=decks)
    try:
        shell=(HERE/'orbit6.html').read_text(encoding='utf8')
        js=(HERE/'orbit6.js').read_text(encoding='utf8')
        assert shell.count('__PANORAMA__')==shell.count('__ENGINE__')==1
        blob=json.dumps(packet,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
        html=shell.replace('__ENGINE__',js).replace('__PANORAMA__',blob)
        if o.out.suffix!='.html' or o.out.with_suffix('.json').exists():raise ValueError('New HTML file')
        with o.out.open('x',encoding='utf8') as f:f.write(html)
        decoded=json.loads(o.out.read_text(encoding='utf8').split('<script id="data" type="application/json">')[1].split('</script>')[0])
        for m,n in zip(decoded['nodes'],rec['nodes']):
            if hashlib.sha256(base64.b64decode(m['atlas'],validate=True)).hexdigest()!=n['sha256']:
                raise ValueError('Payload')
    finally:
        decks.clear()
    stats=dict(bytes=o.out.stat().st_size,sha256=digest(o.out),proof=o.proof,settings=cfg,
               atlas=digest(desk/'index.json'),map=digest(o.plan),pins=labels,nodes=len(nodes),start=o.start,
               seam_average=round(sum(seam)/len(seam),4),max_edge=max(seam),edges=len(seam))
    with o.out.with_suffix('.json').open('x') as f:json.dump(stats,f,indent=2,allow_nan=False)
    print(o.out,stats['bytes'],stats['sha256'],stats['seam_average'],stats['max_edge'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('gallery','take','plan','out'):p.add_argument(name,type=Path)
    p.add_argument('--start',type=int,default=2)
    p.add_argument('--proof',action='store_true')
    ship(p.parse_args())
