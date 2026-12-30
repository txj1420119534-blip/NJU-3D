"""Multi-view registration of #37, with housing-only poses at two times.

Coordinates read independently from the last turn of F at a width of
1200 px. Calibrate the first three cameras jointly with 17 dimensions.
For the last two use only the other buildings as camera controls.
"""
from math import cos,sin,tan,radians
from pathlib import Path
import sys
import json
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply,tri,shaft
from geometry import read_model,rotate
from forumfit import project
from ren import REN,YONG,THETA
from ren_frame import site
from seventeen_frame import GATES,DIM,DECK,stair_xy,stair_z,FLIGHT,LAND
from visibility import hits


def house(i,side):
    name,x,y,w,d,a,n,m,z=(REN+YONG)[i]
    if a==90:w,d=d,w
    return np.r_[x+w/2*(1 if 'e' in side else -1),y+d/2*(1 if 'n' in side else -1),z]


# se, ne, nw parapets, in REN+YONG order. Hidden endpoints are left blank.
OBS=[
    {1:[(117,570),(319,424),(382,405)],3:[(436,388),(608,268),None],5:[(622,281),(762,183),None],8:[(753,156),(799,122),None]},
    {1:[(172,535),(280,452),(368,420)],3:[(424,394),(581,291),(606,286)],5:[(621,285),(793,175),None],8:[(793,130),(858,85),None]},
    {1:[None,(289,411),(370,388)],3:[(425,371),(500,350),(564,327)],5:[(620,310),(853,244),(883,236)],8:[(955,119),(1143,36),None]},
    {1:[(201,508),(277,453),(357,421)],3:[(416,396),(556,309),(585,300)],5:[(618,289),(808,174),None],8:[(826,113),(913,56),None]},
    {1:[(252,452),(275,438),(358,407)],3:[(415,384),(513,340),(567,319)],5:[(615,301),(841,201),(851,198)],8:[(899,100),(1040,23),None]}]


def UV(p,q):
    return project(p[:8],q,trial=True,roll=p[8])


def marks(i):
    out={}
    for j,pts in OBS[i].items():
        for key,px in zip(['se','ne','nw'],pts):
            if px is not None:out[f'{j}{key}']=(house(j,key),px)
    return out


GUESS=np.array([[108,78,22,187,1,379,600,337.5,-.582],
    [92,97,24,200,1,379,600,337.5,-.535],[64,133,33,229,-4,379,600,337.5,-.289],
    [84,108,26,211,-1,379,600,337.5,-.495],[70,126,32,221,-3,379,600,337.5,-.41]])
# st, sb and se, sn are the outer and inner ends of the southern
# roof. ne and nw are the northern ends of the northern roof. SE, NE
# are the visible platform corners. CT and NT are below the two apex
# observations of the central roof. wc is the inner return at its north.
POINTS={
    'st':[(444,621),(378,638),(314,570),(346,636),(318,604)],
    'sb':[(476,529),(432,541),(378,510),(407,545),(382,532)],
    'se':[(686,384),(626,443),(444,545),(569,488),(480,540)],
    'sn':[(680,376),(644,422),(516,509),(611,452),(541,499)],
    'ne':[(864,243),(891,268),(864,491),(903,306),(888,411)],
    'nw':[None,None,(899,450),(891,300),(902,383)],
    'SE':[(718,436),(652,502),(463,601),(596,545),(504,596)],
    'NE':[(882,281),(911,316),(878,566),(921,362),(903,481)],
    'NT':[(786,362),(760,416),(605,576),(726,462),(648,543)],
    'CT':[(707,420),(662,471),(508,569),(618,511),(543,558)],
    'apex':[(685,392),(639,442),(489,535),(595,480),(519,525)],
    'apexN':[(762,321),(742,366),(587,517),(705,406),(627,487)],
    'wc':[(745,311),(741,358),(648,484),(723,390),(674,453)],
}


def strip(h):
    u,v,w,l,a,b,c,d,deck,j,k,m,cc,cd,e,f,g=h
    F=np.array([u,v,a])
    D=np.array([u-(l-v)*w,l,b])
    W=D-[j,0,b-c]
    A=F-[j,0,a-c]
    V=np.r_[k,m,d]
    def lower(q):return q*np.array([1,1,0.])+[-.44,-.185,deck]
    return dict(st=F,sb=A,se=D,sn=W,ne=V,nw=V-[j,0,d-c],SE=lower(D),NE=lower(V),
                                                    CT=np.r_[cc,cd,deck],NT=np.r_[cc-(e-cd)*w,e,deck],
                                                    apex=np.r_[cc+.82,cd,f],apexN=np.r_[cc+.82-(e-cd)*w,e,g],
                                                    wc=np.r_[cc+.82-(e-cd)*w-j,e,c])


# M2-derived priors with provisional heights, plate and metalwork offsets.
H0=np.array([65.32,40.97,.346,78.50,6.,12.,10.95,12.,3.99,10.88,26.25,120.06,45.48,78.50,94.6,10.,11.6])
S0=np.array([1.24,1.36,.022,1.,1.2,.95,.93,1.,.42,.58,1.11,1.05,1.32,1.67,1.88,1.12,1.])


def camera_error(i,p):
    X,U=map(np.array,zip(*marks(i).values()))
    return np.r_[((UV(p,X)-U)/3.).ravel(),(p-GUESS[i])/[15,16,6,12,8,22,5,5,.066]]


def solve():
    cams=[least_squares(lambda p:camera_error(j,p),GUESS[j],loss="soft_l1").x for j in range(5)]
    def delta(x):
        h=x[27:]
        est=strip(h)
        d=[]
        for i,p in enumerate(x[:27].reshape(3,9)):
            d.extend(camera_error(i,p))
            for k,v in est.items():
                pt=POINTS[k][i]
                if pt:d.extend((UV(p,[v])[0]-pt)/4.2)
        return np.r_[d,(h-H0)/S0]
    res=least_squares(delta,np.r_[np.array(cams[:3]).ravel(),H0],loss='soft_l1')
    assert res.success
    return list(res.x[:27].reshape(3,9))+cams[3:],res.x[27:]


# Read the finished triangles. Point names are kept distinct from keys of
# exported subassemblies so reassigning a part cannot hide a missing tip.
OWNER=dict(st='south_roof',sb='south_roof',se='south_roof',sn='south_roof',
           ne='north_roof',nw='north_roof',SE='deck',NE='deck',CT='deck',
           NT='deck',apex='bridge_roof',apexN='bridge_roof',wc='bridge_roof')
DORM={1:'dorm_23_b',3:'dorm_23_d',5:'dorm_23_f',8:'dorm_24_c'}


def clearance(parts,read):
    def probe(key):
        V,F,M,_=read(parts['canteen_17'+key])
        return shaft(V[tri(F)],(6.,31.,76.,131.))
    steps,deck=probe('_steps'),probe('_deck')
    from seventeen_frame import ENTRY,LIFT
    assert not len(deck(*LIFT))
    edges=[]
    for start in (0.,FLIGHT+LAND):
        for j in range(12):
            t=start+(j+.5)*FLIGHT/12
            xy=stair_xy(t)
            z=stair_z(start+j*FLIGHT/12)
            assert not len(deck(*xy)),xy
            heights=steps(*xy)
            assert len(heights),xy
            edges.append(float(min(abs(heights-z))))
    assert max(edges)<.0001
    spans=[]
    for k in ('south','north'):
        v,f,m,_=read(parts['canteen_17_'+k+'_shades'])
        spans.append(len(m)//30)
    return dict(flights=2,risers=len(edges),riser_m=round((DECK-ENTRY)/24,5),
                error_mm=round(1000*max(edges),5),sunshades=spans)


def stats(rows):
    err=np.array([r['error'] for r in rows])
    clear=[r['error'] for r in rows if not r['occlusion']['blocked']]
    return dict(count=len(rows),rms=round(float(np.mean(err**2)**.5),3),
                max=round(float(err.max()),3),visible=len(clear),
                visible_rms=round(float(np.mean(np.square(clear))**.5),3) if clear else None)


def run(model):
    meta,read=read_model(model)
    index={p['key']:p for p in meta['parts']}
    car=next(x for x in meta['meta']['lifts'] if x['key']=='seventeen')
    assert car['labels']==['1','2'] and len(car['doors'])==2
    deck=clearance(index,read)
    record=meta['meta']['seventeen']
    assert deck['sunshades']==[sum(row) for row in record['shades']]
    print('deck',deck,flush=True)
    cams,params=solve()
    assert np.max(abs(params-DIM))<.0001
    design=strip(DIM)
    origin=np.array([*site(0.,0.),0.])
    def rel(q):
        a,b,c=q-origin
        return np.array([*rotate(a,b,-THETA),c])
    buffer={}
    def nearest(owner,position):
        if owner not in buffer:
            v,_,_,tr=read(index[owner])
            assert len(tr)==1
            buffer[owner]=apply(v,tr[0])
        v=buffer[owner]
        q=np.array([*site(*position[:2]),position[2]])
        dist=np.linalg.norm(v-q,axis=1)
        return v[dist.argmin()],float(dist.min())
    frames={}
    for i,(key,sec,p) in enumerate(GATES):
        assert np.linalg.norm(cams[i]-p)<.0001
        cam=meta['cameras'][key]
        assert np.linalg.norm(rel(cam['eye'])-p[:3])<.002
        assert np.allclose(cam['offset'],(np.array(p[6:8])-[600.,337.5])/1200.)
        assert abs(cam['roll']-p[-1])<.00001
        assert abs(cam['lens']*1200/36.-p[5])<.01
        axis=rel(cam['target'])-p[:3]
        assert np.allclose(axis/58.,[cos(radians(p[3])),sin(radians(p[3])),tan(radians(p[4]))])
        rows=[]
        targets=[]
        def add(label,q,mark,owner,is_roof):
            point,gap=nearest(owner,q)
            assert gap<(.049 if is_roof else .65),(label,gap)
            estimate=UV(p,[rel(point)])[0]
            error=np.linalg.norm(estimate-mark)
            rows.append(dict(key=label,owner=owner,measured=mark,projected=estimate.round(2).tolist(),
                             error=round(float(error),3),local=rel(point).round(4).tolist(),
                             snap_m=round(gap,5),building=37 if is_roof else 24 if label[0]=='8' else 23))
            targets.append(point)
        for label,(q,mark) in marks(i).items():add(label,q,mark,DORM[int(label[0])],False)
        for k,q in design.items():
            if POINTS[k][i]:add(k,q,POINTS[k][i],'canteen_17_'+OWNER[k],True)
        obstructions=hits(meta,read,cam['eye'],targets,pad=.385)
        for row,occ in zip(rows,obstructions):row['occlusion']=occ
        main=stats([r for r in rows if r['building']==37])
        houses=stats([r for r in rows if r['building']!=37])
        print(key,main,houses,[q['key'] for q in rows if q['occlusion']['blocked']],flush=True)
        assert main['rms']<(6. if i<3 else 12.) and houses['rms']<6.
        frames[key]=dict(sec=sec,held_for_canteen=i>=3,gate=[1200,675],pose=p,roof=main,
                         controls=houses,points=rows)
    return dict(dim=DIM,arms=record,probes=deck,frames=frames)


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('report',type=Path)
    opt=ap.parse_args()
    result=run(opt.model)
    with opt.report.open('x') as out:json.dump(result,out,indent=2)
