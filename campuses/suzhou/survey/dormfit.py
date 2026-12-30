"""Read the roof silhouettes, visible window runs and the G13 west end.
Only V124.75 shows the very top of Zhen A. Transfer it with a local
affine fit, not a second independent flight. Crops exclude all image data.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from residence import plan_rows,VILLAGE,TARGET,LENS
from pu_frame import ORIGIN,AIR,STEP,CAP
from geometry import SCALE,read_model,GRID,rotate
from civic import xyz
from courtfit import image
from forumfit import project
from clubfit import stats
from pufit import hidden
from photogates import command

# x2250 then x2400, y0. Both 1230 pixels wide, read at width 1200.
OLDER=np.array([[406,128],[655,140],[415,115],[675,117],[110,225],[386,234],
                [120,198],[398,206],[444,271],[697,279],[576,376],[840,386],
                [724,484],[995,496],[336,518],[652,528]])
LATER=np.array([[354,59],[625,70],[364,42],[646,45],[30,161],[337,171],
                [38,129],[346,140],[395,211],[665,221],[531,322],[817,333],
                [687,445],[982,456],[268,478],[612,491]])


def transfer(a):
    return np.c_[np.ones(len(a)),a]@np.linalg.lstsq(
        np.c_[np.ones(len(OLDER)),OLDER],LATER,rcond=None)[0]


# Main SW, main SE, optional recessed east return, NW and NE (held).
# Window axis in unit pitches, pixel centres down the visible strip.
OBS={
 '28a':(14,(*transfer([[114,62],[381,69]]),None,*transfer([[123,36],[389,44]])),
        2,[8,24,41,58,74,91,108,124]),
 '27b':(15,((354,59),(625,70),(648,70),(364,42),(646,45)),
        .25,[80,98,115,132,150,167,185,202,219,236,253,271,288]),
 '27c':(11,((30,161),(337,171),None,(38,129),(346,140)),
        2,[187,204,222,240]),
 '27d':(11,((395,211),(665,221),(694,222),(402,181),(692,187)),
        2,[237,255,273,291,309,327,344,362,380,398]),
 '26c':(10,((531,322),(817,333),(841,334),(541,293),(840,294)),
        2,[350,369,387,406,425,443]),
 '25a':(8,((687,445),(982,456),(1007,456),(698,411),(1004,412)),
        2,[474,493,512,531,550,570,589,607]),
 '25b':(8,((268,478),(612,491),None,(279,438),(617,451)),
        2,[505,525,544,563,583,602,621,641])}
# Keep the north returns inside the curved roads and the side of the gables.
LIMIT={'28a':(278.4,272.),'27b':(347.87,182.6),'27c':(287.36,139.78),
       '27d':(359.56,111.4),'26c':(394.6,38.),'25a':(421.41,-32.55),
       '25b':(350.9,-65.94)}


def village(q):
    dx,dy,dz=np.subtract(TARGET,VILLAGE)
    pose=[(VILLAGE[0]-253)*SCALE,(452.-VILLAGE[1])*SCALE,VILLAGE[2],
          np.degrees(np.arctan2(-dy,dx)),np.degrees(np.arctan2(dz,np.hypot(dx,dy)*SCALE)),
          25*LENS,450.,300.]
    return project(pose,q)


def dims(k):
    n,c,w,u,v,a,b,d,e=next(r for r in plan_rows() if str(r[0])+r[1]==k)
    x=(u-253.)*SCALE
    y=(452.-v)*SCALE
    return x-a/2,x+a/2,y-b/2,y+b/2,y+b/2+d,y+b/2+e


def readback(k,q):
    l,r,y,m,a,b,h,recess=q
    n,obs,i,ys=OBS[k]
    ext=obs[2] is not None
    pitch=(r-recess-l)/(7.5 if ext else 8.5)
    Q=[(l,y,h),(r-recess,y,h)]
    if ext:Q.append((r,y+1.36,h))
    Q.extend([(l,a,h),(r,b,h)])
    u=np.array([p for p in obs if p is not None])
    S=[(l+i*pitch,y,h-CAP-j*STEP) for j in range(len(ys))]
    delta=image(AIR,Q)-u*1.025-[2400.,0.]
    win=image(AIR,S)[:,1]-np.array(ys)*1.025
    return delta,win,Q,S


def prior(k):
    n,obs,_,_=OBS[k]
    h=4.72+CAP+STEP*(n-.5)
    return np.array([*dims(k),h,4.94 if obs[2] is not None else 0.])


def cost(k,q):
    l,r,y,m,a,b,h,extra=q
    delta,win,corners,_=readback(k,q)
    px=(village([corners[-2],corners[0]])-[[374.,51.],[635.,52.]]).ravel() if k=='25a' else []
    pitch=(r-extra-l)/(7.5 if OBS[k][1][2] else 8.5)
    return np.r_[(q-prior(k))/[5.2,5.2,3.17,3.9,4.14,4.14,.674,.514],
                 (m-y-18.52)/.425,(pitch-7.303)/.137,
                 (a-m-prior(k)[4]+prior(k)[3])/1.29,(b-m-prior(k)[5]+prior(k)[3])/1.71,
                 delta[:-1].ravel()/3.1,win[::2]/2.17,np.array(px)/2.05]


def fit(k):
    a=prior(k)
    e,f=LIMIT[k]
    low=a-[13.,10.,10.,10.,10.,10.,.95,.97]
    high=a+[13.,13.,10.,10.,10.,10.,.95,.97]
    high[1]=e
    high[5]=f
    if k=='27c':high[4]=f
    if a[-1]==0:low[-1],high[-1]=-.0000001,.0000001
    return least_squares(lambda q:cost(k,q),np.clip(a,low,high),
                         bounds=(low,high)).x.round(6)


def run(model,out=None,tool=None,spp=4):
    from dorm_frame import BLOCKS
    from village import check
    from visibility import hits
    meta,read=read_model(model)
    fitted=[];holds=[];even=[];odd=[]
    names=[];points=[];nearest=[]
    report=dict(transfer_px=stats((transfer(OLDER)-LATER)*1.025),blocks={})
    for k,(rows,*b) in BLOCKS.items():
        q=fit(k)
        assert np.allclose(q,b,rtol=0,atol=.00001) and rows==OBS[k][0]
        df,dy,corners,lights=readback(k,q)
        part=next(p for p in meta['parts'] if p['key']=='dorm_'+k[:2]+'_'+k[-1])
        v,_,_,poses=read(part)
        u,t,h,a,s=poses[0]
        assert abs(a-GRID)<.00001 and s==1.
        for i,c in enumerate(corners):
            x,y,z=xyz(ORIGIN,*c)
            offset=(*rotate(x-u,y-t,-a),z-h)
            nearest.append(float(np.linalg.norm(v-offset,axis=1).min()))
            names.append(k+'_roof_'+str(i))
            points.append(c)
        if k=='25a':
            ends=[corners[-2],corners[0]]
            report['west_end_px']=stats(village(ends)-[[374.,51.],[635.,52.]])
            report['west_end_hidden']=[v['part'] for v in hits(
                meta,read,meta['cameras']['Village']['eye'],[xyz(ORIGIN,*p) for p in ends],
                pad=.692) if v['blocked']]
        for i,c in enumerate(lights):
            names.append(k+'_window_'+str(i))
            points.append(c)
        fitted.extend(df[:-1])
        holds.append(df[-1])
        even.extend(dy[::2]);odd.extend(dy[1::2])
        report['blocks'][k]=dict(parameters=q.tolist(),corners=stats(df),window_y=stats(dy))
    covered=hidden(meta,read,'DormProof',AIR,ORIGIN,(2193.,-66.,1456.,819.),points)
    report.update(used=stats(fitted),NE=stats(holds),even=stats(even),odd=stats(odd),
                  hidden=[(names[i],key,d) for i,key,d in covered],rays=len(names),
                  nearest_m=nearest,site=check(model))
    print('dorm',[(k,round(report[k]['rms'],3)) for k in ('used','NE','even','odd')],
          'mesh',round(max(nearest),3),'hidden',len(covered),flush=True)
    assert max(nearest)<.44 and report['NE']['rms']<6. and report['odd']['rms']<4.
    return report


if __name__=='__main__':
    command(run)
