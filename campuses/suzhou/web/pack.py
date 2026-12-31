"""Package the editable metric geometry into an offline WebGL 2 walk.

The full static meshes stay available to floor probes. Distance selection
only changes what is drawn. No network, server, JS library or texture files.
"""
from pathlib import Path
import argparse
import base64
import gzip
import hashlib
import io
import json
from math import pi,sin,cos
import sys

import numpy as np
import shapely as sh

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'campus'))
from geometry import read_model,PLACES,mapped,SURVEY,wing
from check import tri,apply

KINDS=['plain','stone','brick','paving','paint','timber','metal','glass','clear',
       'water','asphalt','lawn','leaf','roof','tile','lamp','sport','turf','soil','terrazzo','veilglass','perforated','taihu','silver_frit']
THRESHOLDS=np.array([0,.0025,.033,.19,1.2,6.5],float)


def terse(o):
    return json.dumps(o,ensure_ascii=False,separators=(',',':'))


def canopy(v,ma,bark,tier):
    """Use connected trunks even when a crown occupies only a few pixels."""
    low,hi=v.min(0),v.max(0)
    cx,cy,_=(low+hi)*.5
    sx,sy,_=(hi-low)*.5
    height=hi[2]-low[2]
    vertices,faces,cols=[],[],[]
    # Four faces keep the distant trunk visible against the bright grass.
    r=min(.176,.026*height)
    vertices.extend([(r,0,low[2]),(-r,0,low[2]),(0,r,low[2]),(0,-r,low[2]),
                     (cx*.26,cy*.26,low[2]+height*.65)])
    faces.extend([(0,2,4),(2,1,4),(1,3,4),(3,0,4)])
    cols.extend([bark]*4)

    def crown(x,y,z,dx,dy,dz,phase,n):
        k=len(vertices)
        vertices.extend([(x,y,z-dz),(x+.093*dx,y-.148*dy,z+dz)])
        for j in range(n):
            theta=phase+2*pi*j/n
            wiggle=1+.133*cos(3*theta+phase)
            vertices.append((x+dx*cos(theta)*wiggle,y+dy*sin(theta)*wiggle,z+.227*dz*sin(3*theta)))
        for j in range(n):
            a,b=k+2+j,k+2+(j+1)%n
            faces.extend([(k,b,a),(k+1,a,b)])
            cols.extend([ma[0],ma[(j%2)+1]])
    if tier==1:
        crown(cx,cy,low[2]+height*.70,.70*sx,.65*sy,.30*height,1.1,7)
        for j in range(5):
            a=1.257*j+.64
            crown(cx+sx*.51*cos(a),cy+sy*.48*sin(a),low[2]+height*(.56+.08*sin(3*a)),
                  sx*.48,sy*.52,height*(.22+.04*cos(a)),a+.29,5)
    else:
        crown(cx,cy,low[2]+height*.64,sx,sy,.36*height,.52,6)
    return np.array(vertices,'<f4'),np.array(faces,'<u4'),np.array(cols,'<u4')


def draw_data(raw,p,v,t,m,ins,palette,far=0,indicator=None):
    # Index a vertex once for each material it carries. A continuous prefix
    # of each index stream retains the largest faces at each distance.
    if not 1<=len(palette)<=65536:raise ValueError('palette outside mesh u16 range')
    # This key exists only while deduplicating. The browser still receives
    # four colour/kind bytes per vertex, independent of palette size.
    bits=max(8,(len(palette)-1).bit_length())
    dtype=np.uint64 if len(v)>1<<(32-bits) else np.uint32
    keys=t.astype(dtype,copy=False)<<bits
    keys|=m.astype(dtype,copy=False)[:,None]
    unique,reindex=np.unique(keys,return_inverse=True)
    del keys
    vertex=unique>>bits
    pos=v[vertex]
    rgba=palette[unique&((1<<bits)-1)]
    packed=np.empty((len(pos),4),'<f4')
    packed[:,:3]=pos
    packed.view('u1')[:,12:]=rgba
    offset=raw.tell()
    raw.write(packed.tobytes())
    io_size=2 if len(pos)<65536 else 4
    ids=reindex.reshape(-1,3).astype('<u2' if io_size==2 else '<u4')
    area=.5*np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)
    clear=(palette[m,3]==8)|(palette[m,3]==20)|(palette[m,3]==21)|(palette[m,3]==23)
    slices=[]
    for marked in (False,True):
        eligible=np.flatnonzero(marked==clear)
        order=eligible[np.argsort(-area[eligible],kind='stable')]
        start=raw.tell()
        if far or p['group']=='08_land':
            counts=[len(order)*3]*len(THRESHOLDS)
        else:
            counts=(3*np.searchsorted(-area[order],-THRESHOLDS,side='right')).tolist()
        slices.append([start-offset-len(pos)*16,counts])
        raw.write(ids[order].tobytes())
    index_bytes=raw.tell()-offset-len(pos)*16
    raw.write(bytes(-raw.tell()%4))
    poses=raw.tell()
    raw.write(ins.astype('<f4').tobytes())
    part=dict(key=p['key'],group=p['group'],offset=offset,n=len(pos),idx=io_size,
              slices=slices,bytes=index_bytes,poses=poses,instances=len(ins),
              bounds=[v.min(0).tolist(),v.max(0).tolist()],proxy=far)
    if indicator:
        # Vertices are sorted by (source vertex, material) in the packed
        # stream. Preserve all material duplicates of each source segment.
        spans=[]
        for ch,a,b in indicator['spans']:
            lo,hi=np.searchsorted(vertex,[a,b]).tolist()
            if lo>=hi:raise ValueError((p['key'],'empty indicator segment',ch))
            spans.append([ch,lo,hi])
        part['indicator']=dict(indicator,spans=spans)
    return part


def polished(floors,xyz):
    """Keep actual upward floor triangles. Exclude risers and small tops."""
    a=xyz[:,1]-xyz[:,0]
    b=xyz[:,2]-xyz[:,0]
    area=np.cross(a,b)[:,2]*.5
    flat=(area>1.e-5)&(np.ptp(xyz[:,:,2],axis=1)<.0001)
    for z in np.unique(xyz[flat,0,2]):
        sel=flat&(xyz[:,0,2]==z)
        if area[sel].sum()<14.:continue
        tri=xyz[sel,:,:2].reshape(-1,6)
        floors.setdefault(round(float(z),4),[]).extend(tri.round(4).tolist())


def pack_assets(model,contacts_only=False):
    data,read=read_model(model)
    pal=np.array([[int(color[j:j+2],16) for j in (0,2,4)]+
                  [KINDS.index(key if key in ('terrazzo','veilglass','perforated','taihu','silver_frit') else kind)]
                   for key,color,r,kind in data['materials']],dtype='u1')
    bark=next(i for i,row in enumerate(data['materials']) if row[0]=='bark')
    payload=io.BytesIO()
    draws=[]
    footprints=[]
    floors={}
    lifts=data['meta'].get('lifts',[])
    codes={row[0]:pal[i].tolist() for i,row in enumerate(data['materials'])}
    indicators={item['car']:dict(item.pop('indicator'),on=codes['light'],off=codes['inside'])
                for item in lifts if 'indicator' in item}
    for p in data['parts']:
        v,f,ma,ins=read(p)
        t=tri(f)
        m=np.r_[ma,ma[f[:,2]!=f[:,3]]]
        draws.append(draw_data(payload,p,v,t,m,ins,pal,indicator=indicators.get(p['key'])))
        if not contacts_only and len(ins)==1:
            receiver=t[pal[m,3]==19]
            if len(receiver):polished(floors,apply(v,ins[0])[receiver])
        if p['key'].startswith('leaf_'):
            leaf=ma[pal[ma,3]==12]
            colors,counts=np.unique(leaf,return_counts=True)
            colors=np.resize(colors[counts.argsort()[::-1]],3)
            for tier in (1,2):
                vf,tf,mf=canopy(v,colors,bark,tier)
                proxy=draw_data(payload,p,vf,tf,mf,ins,pal,tier)
                # Match selection spheres at tier changes. A mismatch would
                # briefly draw two trees or none at the threshold.
                proxy['bounds']=draws[-1]['bounds']
                draws.append(proxy)
        if p['group'][:2] in ('01','02','03','04','05','06','11') and len(ins)==1:
            a=apply(v,ins[0])
            if a[:,2].max()<5 or a[:,2].min()>11:continue
            area=sh.convex_hull(sh.multipoints(a[a[:,2]>4,:2]))
            if area.area<150:continue
            footprints.append(np.array(area.simplify(2).exterior.coords).round(1).tolist())
    if contacts_only:
        return dict(parts=draws,cameras=data['cameras'],lifts=lifts),payload.getvalue()
    sys.path.insert(0,str(BASE))
    from study_data import associate,studies
    marks=[]
    meta=data['meta']
    for key,gate in meta.get('photo_gates',{}).items():
        if key in data['cameras']:data['cameras'][key]['gate']=gate
    if 'arrivals' not in meta:
        raise ValueError('Rebuild the full campus with its 59 standing views.')
    for i,p in PLACES.items():
        arrival=meta['arrivals'][str(i)]
        assert arrival['key'] in data['cameras']
        marks.append(dict(id=i,name=p['name'],kind=p['kind'],grade=p['confidence'],
                          walk=arrival['key'],stop=arrival['title'],
                          xy=[round(x,3) for x in mapped(i)]))
    roads=[np.array(a['points'])[:,:2][::2].round(1).tolist() for a in meta['routes_xy']]
    shores=[np.array(a['pts']).round(1).tolist() for a in meta['shores']]
    reflectors=[[float(a['z']),np.array(a['pts'])[:,:2].round(2).tolist()] for a in meta['shores']]
    if 'swimming' in meta:
        tank=meta['swimming']
        reflectors.insert(0,[float(tank['level']),np.array(tank['reflection']).round(2).tolist()])
    if 'oval_water' in meta:
        pond=meta['oval_water']
        reflectors.insert(0,[float(pond['level']),np.array(pond['reflection']).round(3).tolist()])
    if 'forecourt' in meta:
        x,y,X,Y=meta['forecourt']['pool']
        reflectors.insert(0,[.108,[wing(u,v) for u in np.linspace(x,X,5) for v in np.linspace(y,Y,12)]])
    # Explicit poses are shared with both movie and .blend. Do not spline
    # through a wall at a cut or while moving between bookmarks.
    route=[[round(x,5) for x in [*r['eye'],*r['target'],r['lens']]] for r in data['route']]
    assets=studies(data,read)
    associate(marks,assets)
    header=dict(format=1,materials=KINDS,parts=draws,chapters=meta['chapters'],fps=meta['fps'],lifts=lifts,
                cameras=data['cameras'],reflectors=reflectors,floors=sorted(floors.items(),reverse=True),
                marks=marks,route=route,summary=data['summary'],studies=assets,
                shafts=meta['courts'],map=dict(buildings=footprints,roads=roads,shores=shores),
                notice=(SURVEY/'NOTICE.txt').read_text(),model=hashlib.sha256((model/'mesh.bin').read_bytes()).hexdigest())
    size=payload.tell()
    header['bytes']=size
    return header,payload.getvalue()


def generate(args):
    if args.file.exists():raise FileExistsError(args.file)
    args.file.parent.mkdir(parents=True,exist_ok=True)
    meta,raw=pack_assets(args.model)
    guide=args.guide or BASE.parent/'guide'/'pathways.json'
    if guide.is_file():
        data=json.loads(guide.read_text())
        if (data['model']==meta['model'] and data['version']==1 and
                data['scene']==hashlib.sha256((args.model/'campus.json').read_bytes()).hexdigest()):
            meta['guide']=data
            from circuits import circuits
            from cutmap import floors
            meta['indoor']=circuits(meta)
            data3d,get=read_model(args.model)
            if data3d['meta'].get('porch',{}).get('garden'):
                from entry_walk import itineraries
                meta['indoor'].extend(itineraries(data3d))
            meta['cutmap']=floors(data3d,get,meta['studies'])
            print('ground network',len(data['stops']),'stops',len(data['edges']),'links',
                  hashlib.sha256(guide.read_bytes()).hexdigest())
        elif args.guide:
            raise ValueError('Model or camera coordinates changed. Rebuild and replay the walk network.')
        else:
            print('No matching ground network for this build')
    elif args.guide:
        raise FileNotFoundError(args.guide)
    blob=base64.b64encode(gzip.compress(raw,compresslevel=6,mtime=0)).decode()
    template=(BASE/'index.html').read_text()
    blocks={'CSS':(BASE/'style.css').read_text(),'DATA':terse(meta).replace('</','<\\/'),
            'RENDER':'\n'.join((BASE/f).read_text() for f in (
                'reflection.js','sectors.js','cover.js','recall.js','ambient.js','draw.js')),
            'STEP':'\n'.join((BASE/f).read_text() for f in ('walk.js','lifts.js','path.js','levelwalk.js')),
            'APP':'\n'.join((BASE/f).read_text() for f in (
                'planes.js','study.js','links.js','floorplan.js','levelui.js','guide.js','app.js')),
            'PAYLOAD':blob}
    for k,v in blocks.items():
        tag='@@'+k+'@@'
        assert template.count(tag)==1,k
        template=template.replace(tag,v)
    with args.file.open('x') as out:out.write(template)
    print('offline HTML',args.file.stat().st_size,'decoded',len(raw),'drawables',len(meta['parts']))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('file',type=Path)
    ap.add_argument('--guide',type=Path,help='Require this model-specific pathways.json')
    generate(ap.parse_args())
