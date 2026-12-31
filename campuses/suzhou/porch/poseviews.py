"""Re-render matched inspection views of the final seating and enamel."""
import argparse
import json
from math import cos,sin
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from gardencheck import Audit
from assemble import digest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'film'))
from frame import run


def cameras(m):
    out={}
    turns={(k,i):r for k,i,u,v,r in m.meta['meta']['readers']['transforms']}
    def at(name,key,row,xyz,aim,lens):
        x,y,z,a,scale=map(float,m.data(key)[3][row])
        if key.startswith('person_'):a-=turns.get((key,row),0.)
        def place(q):
            u,v,h=q
            return [x+scale*(u*cos(a)-v*sin(a)),y+scale*(u*sin(a)+v*cos(a)),z+h*scale]
        out[name]=dict(eye=place(xyz),target=place(aim),lens=lens)

    out['Frame1857']=m.meta['route'][1856]
    out['PondG14']=m.meta['cameras']['PondG14']
    at('StepReader','sitting_2',0,(1.50,-2.12,.74),(.04,0,.67),27.)
    at('Knee','sitting_2',0,(1.10,-1.47,.39),(.28,0,.32),43.)
    at('TianshuDesk','sitting_0',0,(.52,-2.32,1.16),(.38,.12,.72),26.)
    at('TianshuReaders','sitting_0',1,(1.94,2.48,1.63),(.31,-.57,.78),29.)
    at('TianshuLap','sitting_1',0,(.67,1.98,.87),(.19,0.,.76),24.)
    at('ArcTable','sitting_1',6,(2.11,-1.85,1.36),(.51,0.,.55),25.)
    at('LunchBoard','sitting_2',8,(.86,-2.56,1.24),(.35,0.,.72),29.)
    at('LunchFrame','sitting_2',8,(1.23,-2.14,.37),(.49,0.,.38),34.)
    at('CommunityDesk','sitting_2',7,(.23,2.78,1.59),(.26,0.,.77),31.)
    at('CommunityLap','sitting_3',7,(.46,1.88,.59),(.39,0.,.63),24.)
    at('LunchTray','canteen_17_guest_1',1,(.94,1.91,1.02),(.37,0.,.81),26.)
    at('TrayHands','canteen_17_guest_1',1,(.80,1.09,1.26),(.4,0.,.89),39.)
    at('LectureChair','sitting_0',7,(.94,-2.06,.98),(.21,0.,.77),23.)
    at('WestDesk','sitting_3',5,(1.73,-1.69,.7),(.24,0.,.76),24.)
    at('CycleWheel','person_2',1,(1.69,-2.27,.98),(-.18,0.,.89),25.)
    at('ReadingLift','person_3',21,(-1.2,-1.66,.76),(.13,0.,.39),31.)
    at('LiftWait','person_3',21,(-1.72,2.79,1.42),(.14,0.,.88),27.)
    at('StackSide','person_3',21,(-1.44,-2.24,1.27),(.14,0.,.84),24.)
    at('PostDesk','person_3',3,(-.48,-2.69,1.53),(.24,0.,.85),24.)
    at('EastDesk','person_6',1,(-.48,2.37,1.38),(.24,0.,.83),22.)
    at('PuFoot','person_6',8,(-.97,-2.64,1.3),(.21,0.,.85),24.)
    at('Servicedesk','person_5',22,(-.28,-2.52,.98),(.36,0.,.89),23.)
    at('PlantEdge','person_6',14,(1.96,-2.16,.94),(.18,0.,.89),25.)
    at('PondBook','court_letters',0,(20.54,58.032,.863),(16.912,57.,.624),52.)
    at('PondFace','court_letters',0,(27.,57.,.458),(16.912,57.,.475),50.)
    return out


def prepare(base,model,target):
    new=Audit(model)
    shots=cameras(new)
    target.mkdir()
    with (target/'views.json').open('x') as f:
        f.write(json.dumps(shots,indent=1)+'\n')
    for label,root in [('a',base),('b',model)]:
        info=json.loads((root/'campus.json').read_text())
        splice=json.loads((root/'splice.json').read_text())
        if (splice['mesh']!=digest(root/'mesh.bin') or splice['preview']
                or splice['catalogue']!=digest(root/'campus.json')
                or info['route'][1856]!=shots['Frame1857']
                or info['cameras']['PondG14']!=shots['PondG14']):
            raise ValueError('wrong revision or sight line')
        folder=target/label
        folder.mkdir()
        # A hard link avoids another copy. Only the auxiliary camera index
        # is specific to this job. It is not an exchange payload.
        (folder/'mesh.bin').hardlink_to((root/'mesh.bin').resolve())
        with (folder/'campus.json').open('x') as f:
            f.write(json.dumps(dict(info,cameras=shots),ensure_ascii=False)+'\n')
        with (folder/'source.json').open('x') as f:
            f.write(json.dumps({k:splice[k] for k in ('mesh','catalogue')})+'\n')
    print('gates',len(shots))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('model',type=Path)
    p.add_argument('target',type=Path)
    p.add_argument('tool',type=Path)
    p.add_argument('-w','--width',type=int,default=416)
    p.add_argument('-s','--samples',type=int,default=2)
    p.add_argument('-j','--threads',type=int,default=1)
    p.add_argument('--only',nargs='+')
    p.add_argument('--preview',action='store_true',help='only the final model')
    args=p.parse_args()
    prepare(args.base,args.model,args.target)
    chosen=args.only or list(json.loads((args.target/'views.json').read_text()))
    for label in (['b'] if args.preview else ['a','b']):
        run(argparse.Namespace(out=args.target/(label+'-render'),model=args.target/label,
            tool=args.tool,cameras=chosen,width=args.width,samples=args.samples,
            threads=args.threads,sun=1.,ambient=1.,exposure=1.,motion=False,movie=False))
