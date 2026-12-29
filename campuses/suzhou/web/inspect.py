"""Drive the browser's actual collision code along several measured local walks."""
import argparse
import json
from math import hypot,sin,pi
from pathlib import Path
import subprocess
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pack import pack_assets,terse,BASE
from geometry import wing
from ridge import height,trail


def tests():
    def track(key,points,stop=False):
        poses=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            n=int(hypot(b[0]-a[0],b[1]-a[1])/.2)+1
            for u in np.linspace(0.,1.,n,endpoint=False):
                p=[q*(1-u)+r*u for q,r in zip(a,b)]
                poses.append([*wing(*p[:2]),p[2]+1.63])
        poses.append([*wing(*points[-1][:2]),points[-1][2]+1.63])
        return dict(key=key,poses=poses,stop=stop)
    curved=[]
    for i in range(69):
        f=i/68
        z=5.25*min(1,i/32)+4.27*max(0,min(1,(i-38)/26))
        curved.append((9.01+1.65*sin(f*2*pi-.4),-96.9+38.4*f,z))
    return [
        track('threshold',[(0,2.,.015),(0,-29.,0)]),
        track('colonnade',[(-16.8,16.,0),(-16.8,33.,0)]),
        track('east_stair',[(64.,-85.,0),(60.2,-85.,0),(39.3,-85.,4.05),(17.56,-85.,4.05)]),
        track('sky_stair',[(18.05,-85.,4.05),(17.56,-85.,4.05),(4.36,-85.,height(85)+.57),
                           (1.49,-85.,height(85)),(-4.,-85.,height(85))]),
        track('field_steps',[(-4.1,-165.,0),(-4.1,-138.,height(138))]),
        track('field_return',[(-4.1,-138.,height(138)),(-4.1,-165.,0)]),
        track('roof',[(trail(d),-d,height(d)+.055) for d in np.arange(137.8,5.,-.67)]),
        track('classroom',[(8.44,-33.4,0),(8.44,-32.77,0),(8.44,-20.,5.25),(8.44,-15.1,5.25)]),
        track('av_studio',[(-11.42,-49.66,5.2),(-.33,-49.66,5.25),(10.55,-49.66,4.55)]),
        track('curved_stair',curved),
        track('lower_garden',[(14.43,-67.45,0),(14.43,-70,0),(14.43,-80.3,-4.91),
                              (14.43,-85.9,-4.91)]),
        track('moon_gate',[(-6.08,-21.44,0),(-6.08,-34.21,0)]),
        track('west_1',[(-7.58,-31.,0),(-47.7,-31.,0)]),
        track('west_2',[(-7.58,-67.,0),(-47.7,-67.,0)]),
        track('west_3',[(-7.58,-103.,0),(-47.7,-103.,0)]),
        track('east_1',[(13.13,-49.,0),(40.5,-49.,0)]),
        track('east_2',[(13.13,-121.,0),(40.5,-121.,0)]),
        track('west_lecture_a',[(-45.,-13.21,0),(-50.45,-13.21,0),(-50.45,-16.41,0),
                                (-53.46,-16.41,0)]),
        track('west_lecture_b',[(-45.,-85.2,0),(-51.,-85.2,0),(-51.,-80.65,0),
                                (-55.46,-80.65,0)]),
        track('west_deck',[(-46.8,-49.21,5.25),(-51.46,-49.21,5.25),
                           (-51.46,-58.54,5.25),(-58.21,-58.54,5.25)]),
        track('east_wall',[(0,-6.,0),(20.,-6.,0)],True),
        track('mirror_pool',[(31.,48.,.025),(17.,48.,.025)],True)]


def main(args):
    meta,raw=pack_assets(args.model,contacts_only=True)
    spec=terse(dict(meta=meta,tests=tests())).encode('utf8')
    src='\n'.join((BASE/(n+'.js')).read_text() for n in ('draw','walk','inspect'))
    out=subprocess.run(['node','-e',src],input=len(spec).to_bytes(4,'little')+spec+raw,
                       stdout=subprocess.PIPE,check=True)
    results=json.loads(out.stdout)
    if args.report:
        with args.report.open('x') as f:json.dump(results,f,indent=2,ensure_ascii=False)
    for q in results['checks']:print(q)
    print('walkable starts',len(results['starts']))
    if not args.explore:
        assert all(q['ok'] for q in results['checks'])


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--report',type=Path)
    ap.add_argument('--explore',action='store_true')
    main(ap.parse_args())
