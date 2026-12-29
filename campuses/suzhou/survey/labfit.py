"""Desk and aisle checks using the southeast room meshes, independent of routes."""
import sys
from pathlib import Path
import argparse
import json
import numpy as np

sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'campus'),str(Path(__file__).resolve().parent)]
from geometry import read_model,AXIS
from check import apply,tri,wing_mesh,shaft
from visibility import hits


def run(model):
    data,streams=read_model(model)
    # The room shell includes the floor, facade and projecting corner posts.
    parts={p['key']:p for p in data['parts'] if p['key'].startswith('lab_')
           or p['key'] in ('nanyong_windows','nanyong_slabs')}
    points=[]
    for p in parts.values():
        vs,fs,ma=wing_mesh(streams(p))
        faces=vs[tri(fs)]
        low,hi=faces.min(1),faces.max(1)
        keep=np.all((hi>[18.,-148.2,5.193])&(low<[59.59,-129.98,9.517]),axis=1)
        points.append(faces[keep])
    area=np.vstack(points).astype(float)
    probe=shaft(area,(18.,-148.2,59.59,-129.98))
    contacts=[]
    blocked=[]
    displays=streams(parts['lab_station'])[-1]
    chairs=streams(parts['lab_swivel'])[-1]
    room=dict(data,parts=[p for k,p in parts.items() if k.startswith('lab_')])
    c,s=np.cos(AXIS),np.sin(AXIS)
    lengths=[]
    monitor=np.array([(-.021,0.,1.14)]+[(-.021,y,h) for y in (-.251,.251) for h in (1.005,1.271)])
    for i,(seat,desk) in enumerate(zip(chairs,displays,strict=True)):
        x,y,z=seat[:3]@np.array([[c,-s,0],[s,c,0],[0,0,1.]])
        support=probe(x,y)
        contacts.append(float(np.min(abs(support-z))))
        eye=apply(np.array([[-.033,0.,1.209]]),seat)[0]
        targets=apply(monitor,desk)
        sight=hits(room,streams,eye,targets,pad=.017)
        lengths.append(sight[0]['distance_m'])
        for j,h in enumerate(sight):
            if h['blocked']:blocked.append((i,j,h['part']))
    routes=[]
    for x,X in ((25.926,39.317),(42.411,56.733)):
        for d in (143.361,146.779):
            for offset in (-.315,0.,.315):
                routes.extend((u,-d+offset) for u in np.linspace(x,X,69))
        for t in (x,X):
            for offset in (-.33,0.,.33):
                routes.extend((t+offset,-d) for d in np.linspace(137.25,146.78,49))
    for d in (136.92,137.276,137.631):
        routes.extend((x,-d) for x in np.linspace(22.641,56.753,172))
    head=[];faults=[]
    for x,y in routes:
        arr=probe(x,y)
        floors=arr[abs(arr-5.25)<.029]
        overhead=arr[arr>5.293]
        if len(floors) and len(overhead):
            clearance=overhead[0]-floors[-1]
            head.append((clearance,x,y))
            if clearance>=2.1:continue
        faults.append([x,y,arr[:6].tolist()])
    return dict(seats=len(chairs),max_support_error_m=round(max(contacts),6),
                eye_screen_m=[float(min(lengths)),float(max(lengths))],
                rays=len(chairs)*5,blocked=len(blocked),examples=blocked[:10],samples=len(routes),
                min_headroom_xy_m=np.round(min(head),4).tolist(),errors=len(faults),locations=faults[:10])


def validate(r):
    assert r['seats']==64 and r['max_support_error_m']<.01
    assert r['rays']==320 and not r['blocked']
    assert not r['errors'] and r['min_headroom_xy_m'][0]>=2.1


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    r=run(args.model)
    out=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)
    if args.output:
        with args.output.open('x') as f:f.write(out+'\n')
    print(out)
    if args.strict:validate(r)
