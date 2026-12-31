"""Flag standing figures facing nearby objects for visual review."""
import argparse
import csv
from math import cos,pi,sin
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from people import read_model
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'film'))
from frame import prepare


def inspect(site,work,pick):
    data,read=read_model(site)
    owners=[('',-1)]
    lines=[]
    people=[]
    keep=[]
    for p in data['parts']:
        key=p['key']
        if not key.startswith(('sitting_','canteen_17_guest_','person_')):
            owners.extend((key,i) for i in range(p['instances']))
            keep.append(p)
        if not key.startswith('person_'):continue
        for i,(x,y,z,a,s) in enumerate(read(p)[3].astype(float)):
            people.append((key,i,x,y,z,a,s))
            for r in (0.,pi/2,-pi/2,pi,pi/4,-pi/4):
                u,v=cos(a+r),sin(a+r)
                for h in (.144,.489,.974,1.55):
                    t=z+s*h
                    lines.append(f'1 1 {x} {y} {t} {x+u} {y+v} {t} 34 0 0 0\n')
    # Use the same surface numbering as the complete edge test. Each
    # 1 x 1 perspective frame evaluates just its central ray, including glass.
    bare=work/'architecture.txt'
    prepare(site,bare,dict(data,parts=keep))
    if bare.read_bytes()!=(work/'bare.txt').read_bytes():
        raise ValueError('model or masked layout changed')
    proc=subprocess.run([pick,site/'mesh.bin',bare,'1'],input=''.join(lines).encode(),
                        capture_output=True,check=True)
    fmt=[('id','<u4'),('dist','<f4'),('back','<u4'),('d','<f4')]
    hits=np.frombuffer(proc.stdout,dtype=fmt).reshape(len(people),6,4)
    if len(people)!=478 or not np.isfinite(hits['dist']).all():raise ValueError('inventory')
    flagged=0
    with (work/'heading.csv').open('x') as dst:
        w=csv.writer(dst)
        w.writerow(['name','index','x','y','z','yaw','scale','ankle','knee','chest','eye',
                    'ankle_m','knee_m','chest_m','eye_m','left_m','right_m','back_m',
                    'forward_left_m','forward_right_m','flag'])
        for rec,row in zip(people,hits):
            distances=np.where(row['id'],row['dist'],1.e4)
            labels=['.'.join(str(v) for v in owners[u]) if u else '' for u in row[0]['id']]
            flag=min(distances[0,1:])<.75 or distances[0,0]<.65
            flagged+=int(flag)
            w.writerow([*rec,*labels,*distances[0],*distances.min(axis=1)[1:],int(flag)])
    print(len(people),'standing',len(lines),'rays',flagged,'for review')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('pick',type=Path)
    inspect(**vars(parser.parse_args()))
