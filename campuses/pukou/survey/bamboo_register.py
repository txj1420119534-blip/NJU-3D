"""Register the east side of Jinling Avenue to four distant panoramas.

The P25 / P26 system preserves the exact relationship of the components
within each forecourt. Projects of the clinic and the bamboo ridge use
different camera stations for the same photographs. Estimate a transfer
without refitting those cameras here. See notes/bamboo.md for uncertainties.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import dining as d
import residence as r
import yun
from platform_fit import camera_matrix,project

# Use the same camera station for all faces and all crops from a panorama.
# (station in yun.stations, face, crop X, crop Y, width, height, zoom)
VIEWS={
    "north":(2,"back",512,6656,1536,1536,.53),
    "south":(2,"front",2560,7168,1536,1536,.54),
    "gate":(2,"front",4096,7168,2048,1536,.48),
    "g17":(2,"floor",3584,0,1536,1536,.62),
    "g18":(2,"floor",3584,1536,2560,2048,.50),
    "g19":(2,"floor",5632,4608,2560,2560,.37),
    "across":(6,"back",7168,4096,1536,1536,.55),
    "corner":(6,"left",512,4096,1536,1024,.67),
    "upper":(1,"left",6656,5120,2048,1536,.48),
    "pair":(1,"left",4608,5120,2048,1024,.52),
    "trio":(1,"left",512,5120,2560,1024,.64),
    "roof":(1,"left",2560,5120,2048,1024,.61),
    "park":(0,"left",2560,5120,1536,1024,.62),
    "yard":(0,"left",1536,5120,1024,1024,.62),
    "lower":(0,"left",0,5120,1536,1024,.69),
    "over":(0,"left",512,5120,2048,1024,.54),
    "far":(0,"back",7680,5120,768,512,.82),
}

# NW/SW/etc. are the corners of the sloping roof. N and S are the high
# flat sections at the back, new across all hypotheses. The exposed north
# end is not always the same feature as the trim of the last side window.
# The second column is a visual uncertainty multiplier per group.
READINGS={
    "north":(1.14,[(21,"S",238,577),(21,"N",292,431),(21,"NE",239,466)]),
    "south":(1.,[(16,"S",540,348),(16,"N",610,536),(16,"NE",680,612)]),
    "gate":(1.,[(16,"SW",444,71),(16,"NW",597,238),(17,"SW",865,531)]),
    "g17":(1.,[(17,"S",332,292),(17,"N",477,599),(17,"SE",400,253),(17,"NE",571,674)]),
    "g18":(1.,[(18,"S",646,258),(18,"N",766,502),(18,"SE",669,217),(18,"NE",829,553)]),
    "g19":(1.,[(15,"NE",363,387),(15,"LNE",481,386),(19,"SE",567,721)]),
    "across":(1.39,[(21,"S",330,293),(21,"N",504,307),(21,"NE",561,362)]),
    "corner":(1.27,[(21,"NW",359,391)]),
    "upper":(1.05,[(21,"SW",49,149),(21,"S",305,307),(21,"N",532,324),
                     (21,"SE",252,331),(21,"NE",561,356)]),
    "pair":(1.04,[(19,"S",72,227),(19,"N",254,240),(19,"SE",41,252),
                   (19,"NE",296,276),(19,"NW",342,112),(20,"N",896,286),
                   (20,"S",683,271),(20,"SE",641,303),(20,"NE",931,322),(20,"NW",820,141)]),
    "trio":(1.03,[(16,"S",108,85),(16,"N",232,99),(16,"NE",294,132),(16,"NW",837,9),
                  (17,"S",517,116),(17,"N",654,128),(17,"NE",716,163),(17,"NW",1199,34),
                  (18,"S",972,157),(18,"N",1126,165),(18,"NE",1184,200),(18,"NW",1599,55)]),
    "roof":(1.03,[(15,"NE",936,323),(15,"SE",169,256),(15,"LNE",998,267),
                  (15,"LSE",195,204),(15,"LNW",1136,146),(15,"BN",639,265),(15,"BS",397,247)]),
    "park":(1.32,[(20,"NW",319,180),(20,"NE",97,309),(20,"N",66,281),
                  (21,"NW",630,199),(21,"NE",459,338),(21,"S",308,302),(21,"N",427,311)]),
    "yard":(1.37,[(19,"NE",385,284),(19,"S",240,249),(19,"N",344,256)]),
    "lower":(1.86,[(16,"NW",347,91),(17,"NW",609,108),(17,"NE",132,207),
                   (17,"N",93,196),(18,"NW",884,131),(18,"NE",468,247),(18,"N",421,225),
                   (18,"S",320,218)]),
    "over":(1.52,[(15,"NE",598,252),(15,"SE",232,220),(15,"LNE",644,229),
                   (15,"LSE",279,190),(15,"LNW",861,150),(15,"BN",467,224),(15,"BS",335,216)]),
    "far":(1.86,[(16,"S",337,130),(16,"N",428,156),(16,"NE",482,195)]),
}

# Corners given in the old, internally consistent grid in metres.
def marker(i,tag):
    if i==15:
        return {"NE":(d.DEPTH,d.HALF,d.WALL),"SE":(d.DEPTH,-d.HALF,d.WALL),
                "BN":(d.BACK_X,d.BACK_Y,d.BACK_Z),"BS":(d.BACK_X,-d.BACK_Y,d.BACK_Z),
                "LNE":(d.SIDE_END,d.SIDE_Y,d.SIDE_Z),"LSE":(d.SIDE_END,-d.SIDE_Y,d.SIDE_Z),
                "LNW":(d.SIDE_X,d.SIDE_Y,d.SIDE_Z)}[tag]
    x,y,h,sign,crown,length,w=r.survey_wing(i)
    if len(tag)==1:
        offset={18:-.563,19:.56}.get(i,0.)
        return x+length+3.04,y+offset+(6.55 if tag=="N" else -6.55),h+2.47
    return x+length*(tag[1]=="E"),y+w*(.5 if tag[0]=="N" else -.5),h


def matrices(views=VIEWS):
    out={}
    cams=yun.stations()
    for key,(i,face,x,y,w,h,s) in views.items():
        z=.5*yun.VIEWS[i][2]
        out[key]=camera_matrix(cams[i],face,((z-x)*s,(z-y)*s,z*s))
    return out


def windows(scale=.6,views=VIEWS,prefix="east"):
    """Repeatable crop and camera for a rendering in the common frame."""
    out={}
    cams=yun.stations()
    for key,(i,face,x,y,w,h,s) in views.items():
        ref,_,n,*_=yun.VIEWS[i]
        edge,x0,y0,x1,y1=(round(q*s*scale) for q in (n,x,y,x+w,y+h))
        if not 0<=x0<x1<=edge or not 0<=y0<y1<=edge:raise ValueError(key)
        out[prefix+key.capitalize()]=(ref,"d" if face=="floor" else face[0],cams[i],edge,
                                     x0,y0,x1-x0,y1-y0)
    return out

def adjust(q,x,y,z):
    """One translation, or a horizontal similarity and a linear roof trend.

    Do not apply the roof trend to the road or the thresholds. P26
    estimated the heights of each group independently of the terrain.
    """
    a,b=q[:2]
    if len(q)==2:return x+a,y+b,z
    if len(q)!=6:raise ValueError(len(q))
    turn,scale,level,grade=q[2:]
    u,v=(x-24.)*.01,y*.01
    return (x+a+turn*v+scale*u,y+b+scale*v-turn*u,z+level+grade*v)


class Transfer:
    def __init__(self):
        self.pieces=[]
        mats=matrices()
        for key,(weight,pts) in READINGS.items():
            i=VIEWS[key][0]
            f=.5*yun.VIEWS[i][2]*VIEWS[key][-1]
            xyz=np.array([marker(number,tag) for number,tag,_,_ in pts])
            uv=np.array([values for _,_,*values in pts])
            # Use the same denominators in all trials. Equivalent
            # transverse offsets depend on depth and on the visual weight.
            base=np.array([d.world(*pt) for pt in xyz])
            m=mats[key]
            dist=base@m[2,:3]+m[2,3]
            if np.any(dist<=0):raise ValueError(("behind camera",key))
            same=np.array([len(tag)!=1 for _,tag,*_ in pts])
            self.pieces.append((key,i,xyz,uv,m,(dist/(weight*f))[:,None],same))

    def errors(self,q,*,only=None,omit=None,matched=False):
        for key,i,xyz,obs,m,factor,same in self.pieces:
            if i==omit or (only is not None and i!=only):continue
            world=d.world(*adjust(q,*xyz.T))
            errors=project(m,np.column_stack(world))-obs
            if matched:
                yield key,errors[same],factor[same]
            else:
                yield key,errors,factor

    def offset(self,q,**kw):
        return np.concatenate([(e*k).ravel() for _,e,k in self.errors(q,**kw)])

    def fit(self,n,omit=None):
        r=least_squares(lambda p:self.offset(p,omit=omit),np.zeros(n),loss="soft_l1",f_scale=.65)
        if not r.success:raise ValueError(r.message)
        return r.x

    def stats(self,q,**kw):
        offset=self.offset(q,**kw)
        return dict(points=len(offset)//2,weighted_rms=round(float(np.mean(offset**2)**.5),5),
                    pixel_rms={k:round(float(np.mean(e**2)**.5),2) for k,e,_ in self.errors(q,**kw)
                               if len(e)})


def solve():
    trial=Transfer()
    original=np.zeros(2)
    q=trial.fit(6)
    from east_grid import FIT
    np.testing.assert_allclose(q,FIT,atol=1.e-6)
    result=dict(parameters=q.round(8).tolist(),unmoved=trial.stats(original,matched=True),
                translation=trial.stats(trial.fit(2)),aligned=trial.stats(q),
                matched=trial.stats(q,matched=True),validation={})
    for i in sorted({v[0] for v in VIEWS.values()}):
        ref=yun.VIEWS[i][0]
        part=trial.fit(6,i)
        result["validation"][ref]=dict(parameters=part.round(8).tolist(),
            original=trial.stats(original,only=i,matched=True),
            shift=trial.stats(trial.fit(2,i),only=i),transfer=trial.stats(part,only=i),
            matched=trial.stats(part,only=i,matched=True))
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    report=solve()
    with args.report.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,allow_nan=False)
    print("transfer",report["parameters"])
    print("same points",report["unmoved"]["points"],report["unmoved"]["weighted_rms"],
          report["matched"]["weighted_rms"])
    for name,row in report["validation"].items():
        print(name,*[(k,row[k]["weighted_rms"]) for k in ("original","matched","shift","transfer")])
