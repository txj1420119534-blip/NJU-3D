"""North gable bundle. All readings are pixels, at the stated gate sizes.

The camera estimates in river_frame are frozen. Re-solve here with the
enlarged G08 crop and two independently read sides of the back wing, then
report the residuals *at the stored gates* on actual mesh vertices. Only the
first middle/lower header in each view contributes to the parameter solve.
"""
from pathlib import Path
import argparse
import json
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from forumfit import project
from river_frame import FIXED,VIEWS
from link_frame import VIEWS as LINKS
from photogates import assess
from geometry import read_model

A=[(117.5,117.5),(172.5,136.5),(221.5,154.5),(265.5,170.5),(305.5,184.5),(342.5,197.5),
   (375.5,209.5),(406.5,220.5),(434.5,230.5),(460.5,239.5)]
G=[(452.3,114.3),(494.3,135.7),(531.,153.),(565.7,170.3),(595.,184.3),(621.,197.),
   (645.,209.),(667.,219.),(687.,229.7),(705.,238.3),(722.3,247.),(737.7,256.3)]

# NE and NW roof edges, soffit and foot, roof edge and first five blades,
# first displaced opening and lower opening, east jamb of service opening.
AT=[(76,75),(810,279),(76,329),(76,470),(718,328),(719,336),(752,346),
    (778,354),(802,362),(822,368),(154,201),(117,263),(249,430)]
GT=[(420,72),(985,274),(420,313),(420,444),(1021,304),(1021,312),(1031,322),
    (1039,331),(1045,338),(1051,345),(483,193),(453,250),(550,408)]
FT=[(146,393),(654,392),(146,505),(146,566),(351,507),(354,516),(388,516),
    (423,516),(457,516),(491,516),(175,440),(160,471)]


def crop(points):
    return ((np.asarray(points)*(2040/1230)+[324,1952])*1070/5472).tolist()


F=crop([(295,75),(360,75),(425,74),(489,74),(554,73),(618,73),(682,73),
        (747,72),(810,72),(874,72),(937,71),(1001,70)])
MIDDLE=[
    [(277,223),(369,249),(452,272),(527,293),(596,312),(658,329),(716,345),(768,360)],
    [(275,141),(367,177),(450,210),(524,240),(592,265),(653,289),
     (707,309),(757,329),(803,348),(846,364)],
    [(405,175),(470,175),(534,174),(598,174),(662,174),(726,173),
     (790,172),(853,172),(917,172),(980,172)]]
LOW=[
    [(211,341),(310,362),(399,382),(480,398),(551,414),(619,426),(680,438),(736,451),(787,461)],
    [(207,287),(307,317),(396,342),(476,365),(548,385),(613,403),(670,421),
     (723,436),(773,448),(818,461),(858,474)],
    [(363,278),(428,278),(493,277),(557,277),(622,277),(686,277),
     (749,276),(812,275),(876,275),(939,274),(1002,273)]]


def grid(i,pixels):
    if i==0:return (np.asarray(pixels)*.5+[67,103]).tolist()
    if i==1:return ((np.asarray(pixels)*504/908+[628,234])/1.5).tolist()
    return crop(pixels)


def local_px(pix,left,top,scale):
    return (np.array(pix,dtype=float)*scale+[left,top]).tolist()


# On A14 / G15 use the right-hand shoulder of each header on the return wall.
NWA=local_px([(465,100),(403,114),(344,128),(288,141),(235,152),(185,164),(138,175)],618,268,1/3)
NWG=(np.array(local_px([(572,91),(506,106),(445,118),(387,132),(333,143),(281,155),(234,165)],1134,396,.5))/1.5).tolist()
NWF=(np.array(local_px([(305,106),(382,105),(459,105),(536,105),(613,104),(690,103)],2976,1919,1204/825))*1070/5472).tolist()


def targets(i,params):
    H,P,X,Y,Z,B,W,h,z,m,w,A0,T,U0,V,D,S,J,E,R=params
    U=[A,G,F][i]
    Xs=[(P-3.*j,-21.597,H) for j in range(len(U))]
    Xs+=[(59.96,-21.576,24.382),(T,U0,V),(59.96,-21.598,8.963),
         (59.735,-21.669,.0),(X,Y,Z)]
    Xs+=[(X-B-j*W,Y-.126,h) for j in range(5)]
    Xs+=[(P-2,-21.597,m),(P,-21.597,z)]
    if i!=2:Xs.append((w,-21.67,A0))
    t=np.array(U+[AT,GT,FT][i])
    s=[1.65]*len(U)+[2.66,4.,2.41,3.4 if i!=2 else 28.,3.58]
    s+=[3.44 if i!=1 else 3.24]*5+([2.83,2.83,6.74] if i!=2 else [3.5,3.5])
    nw=[NWA,NWG,NWF][i]
    Xs+=[(T-E*(i==2)-R*j*(i==2),U0-D*(i!=2)-S*j*(i!=2),J) for j in range(len(nw))]
    return Xs,np.vstack([t,nw]),np.r_[s,[3.01]*len(nw)]


def solve():
    # Priors keep parallel edges identifiable. They are not measurement errors.
    initial=[22.61,57.94,27.95,4.66,9.952,.194,4.44,9.4,13.608,18.052,50.37,2.82,
             -12.847,-3.797,24.382,4.18,3.,22.752,2.03,3.]
    spread=[.116,.267,.768,.65,.27,.24,.066,.19,.151,.151,.56,.48,
            .047,.061,.086,.41,.044,.112,.122,.041]
    in0=np.r_[FIXED[0][-1],FIXED[1][-1],LINKS[1][-1],initial]
    s0=np.r_[[8.,9.,.676,12.,.26,139.,87.,57.],[9.,6.,.80,11.,.38,113.,87.,66.],
             [4.,6.,.891,5.,.67,12.,7.,7.],spread]
    def err(v):
        parts=[(v-in0)/s0]
        for i in range(3):
            X,t,s=targets(i,v[24:])
            d=project(v[8*i:8*i+8],X,trial=True)-t
            parts.append((d/s[:,None]).ravel())
        return np.concatenate(parts)
    return least_squares(err,in0).x


def run(model):
    v=solve()
    meta,read=read_model(model)
    part=next(p for p in meta['parts'] if p['key']=='court_headers')
    # Read all the red boxes independently of the masonry and the return.
    boxes=read(part)[0].reshape(-1,8,3)
    north=boxes[boxes[:,:,1].max(1)>-21.612]
    assert len(north)==38
    corners=north.max(1)
    courses=[]
    for h in (22.752,18.073,13.523):
        row=corners[abs(corners[:,2]-h)<.0015]
        row=row[row[:,0].argsort()[::-1]]
        assert np.allclose(row[0],[59.96,-21.597,h],atol=.002)
        assert np.allclose(np.diff(row[1:,0]),-3.,atol=.0005)
        courses.append(row[1:])
    assert [len(row) for row in courses]==[12,11,12]
    controls=[];check=[]
    for i,vw in enumerate(VIEWS):
        U=[A,G,F][i]
        base=[]
        def mark(row,index,uv):
            return (f'row{5-row}.{index+1}',part['key'],courses[row][index].tolist(),uv)
        for j,uv in enumerate(U):base.append(mark(0,j,uv))
        t=[AT,GT,FT][i]
        base.extend([('roof','court_shell',(59.96,-21.576,24.382),t[0]),
                     ('west','court_shell',(-12.847,-3.776,24.382),t[1]),
                     ('projection','court_shell',(59.96,-21.598,8.963),t[2]),
                     ('foot','court_shell',(59.735,-21.669,0.),t[3]),
                     ('eave','court_shell',(28.045,4.663,9.955),t[4])])
        for j in range(5):
            base.append((f'blade.{j+1}','court_shell',(27.761-j*4.476,4.537,9.359),t[5+j]))
        base.extend([mark(1,0,t[10]),mark(2,0,t[11])])
        if i<2:base.append(('service','court_shell',(50.294,-21.601,2.864),t[12]))
        for n,uv in enumerate((NWA,NWG,NWF)[i]):
            pt=((-14.782-3.*n,-3.797,22.853) if i==2 else (-12.847,-8.555-3.*n,22.853))
            base.append((f'west.window.{n+1}','court_west',pt,uv))
        other=[]
        for r,pixels in enumerate((MIDDLE[i],LOW[i]),1):
            for j,uv in enumerate(grid(i,pixels),1):other.append(mark(r,j,uv))
        controls.append(base)
        check.append(other)
    gates=np.concatenate([vw[-1] for vw in VIEWS])
    assert np.allclose(gates,v[:24],atol=.0001,rtol=.0)
    grid_report=assess(model,VIEWS,gates,controls,check,None,pad=.069)
    return dict(reestimate=v[:24].reshape(-1,8).round(5).tolist(),shape=v[24:].round(4).tolist(),
                outer_counts=[len(row)+1 for row in courses],photo=grid_report)


def validate(result):
    for k,r in enumerate(result['photo'].values()):
        assert r['fit']['count']==[30,32,30][k]
        assert r['other']['count']==[17,21,21][k]
        assert max(q['snap_m'] for q in r['rows'])<.015
        assert r['fit']['rms_px']<5. and r['other']['rms_px']<4.
    assert abs(result['shape'][6]-4.476)<.068


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    result=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
    print('shape',result['shape'])
    if args.strict:validate(result)
