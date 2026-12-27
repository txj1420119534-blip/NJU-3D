"""Derive ambience and music cue envelopes from camera names at 24 fps.

No external recordings. For automation the CSV fields agree with score.py.
"""
from pathlib import Path
import argparse
import csv
import json
from math import sin,cos


def controls(edit):
    fps=edit['fps']
    for j,f in enumerate(edit['frames']):
        c=edit['cuts'][f['cut']]
        name=c['name']
        t=j/fps
        # Excerpts may begin halfway along the axis or late in the sunset.
        # Keep the original environmental transition and score the new edit.
        local=f.get('source_shot_seconds',(j+1-c['start'])/fps)
        intro=name.startswith('Rail') or name=='Metro'
        water=name in ('Bridge','LotusBank','Afterglow','XianlinNight','du_fins') or name.startswith('XXH_')
        jet=bool(f.get('fountain'))
        outside=1.-float(f.get('indoor',False))
        street=outside*float(intro or name in ('JinDaWalk','Gold2','Inscription','Life_Cheng',
                                              'Life_Canteen','OfficeWide','Xingyun2025'))
        if name=='AxisToLibrary':
            street=max(0.,1.-local/51.)
        day=f.get('day',{'day':0.,'gold':1.,'dusk':2.,'blue':3.}[f.get('mood','day')])
        night=max(0.,min(1.,(day-1.47)*.92))
        music=.524+.126*sin(.071*t+.34)+.198*cos(.139*t)
        if jet:
            music=.934
        elif name=='Afterglow':
            music=.45+.43*local/13.
        elif t<18:
            music=.25
        elif not outside:
            music*=.627
        elif name=='XianlinNight':
            music=.67-.284*local/9.
        yield (outside,max(outside*float(water),float(jet)),float(jet),street,night,music)


def write(edit,path):
    with path.open('x',newline='') as out:
        rd=csv.writer(out)
        rd.writerow(['outside','water','jets','street','night','music'])
        for row in controls(edit):
            rd.writerow([format(x,'.6f') for x in row])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('edit',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    write(json.loads(a.edit.read_text()),a.output)
