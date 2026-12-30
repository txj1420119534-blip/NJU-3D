"""Calibrate the second Huqiu carriageway and validate the clipped intersection.
Image gates are shared with slopefit. Only the west side alignment is varied.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
from math import sin,cos,radians,tan

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from road_frame import line
from slope_frame import FILM,VIEWS
from forumfit import project
from photogates import command,summarise
from check import wing_mesh,tri,shaft
from geometry import wing,read_model
from visibility import hits
from huqiu import PARAM,edge,AVE
from garage_drive import W,pos

# Read from detail crops. P34/36: grey edge u, seam u, red edge u, common v.
# In M44 each boundary has independent (u,v). Undo the crop transform in P.
M44=[
 [(269,510),(382,392),(457,312),(522,248),(596,173),(641,133)],
 [(54,534),(167,448),(251,386),(369,298),(438,246),(523,185),(598,131)],
 [(29,483),(109,428),(178,385),(252,338),(350,275),(456,207),(528,163),(596,116)]]
P34=[(218,86,32,694),(218,104,51,585),(221,119,69,511),(223,132,87,433),(224,148,107,354),
 (228,166,131,262),(230,181,154,180),(234,196,174,113),(235,210,195,47)]
P36=[(207,91,32,568),(221,114,58,487),(233,145,97,397),(249,179,139,316),(260,203,171,239),
 (271,229,203,171),(283,258,235,104),(294,280,267,45)]


def take(q,f,o):
    k=np.array(q)
    return [k[:,[j,3]]/f+o for j in range(3)]


P=[take(P34,1.5,[660,392]),take(P36,1.11,[550,405]),[np.array(m)*960/770+[0,400] for m in M44]]


def axis(p):
    d=np.arange(15.,130.)
    x,y=line(d,edge(d,p))
    V=np.c_[x,y,np.full(len(x),-.043)]
    return [V-np.array([line(90,u)[0]-line(90)[0],0.,0.]) for u in (0,p[3],p[3]+p[4])]


def dist(m,A):
    a=A[:-1]
    v=A[1:]-a
    q=m[:,None,:]-a
    t=np.clip((q*v).sum(2)/(v*v).sum(1),0.,1.)
    return np.linalg.norm(q-v*t[:,:,None],axis=2).min(axis=1)


def error(p):
    points=axis(p)
    data=[]
    for c,marks in zip(FILM,P):
        data.append([dist(m,project(c[:8],q[q[:,1]>c[1]+1.],roll=c[8])) for m,q in zip(marks,points)])
    return data


def solve():
    init=[-11.4,.005,.24,3.54,1.82]
    def r(p):
        return np.r_[np.concatenate([g[::2] for a in error(p) for g in a])/3.,
                     (p-init)/np.array([.384,.006,.33,.246,.171])]
    return least_squares(r,init,loss='soft_l1').x


def survey(model):
    meta,get=read_model(model)
    bykey={p['key']:p for p in meta['parts']}
    v,f,ma=wing_mesh(get(bykey['link_east_wood']))
    names=[m[0] for m in meta['materials']]
    grey=v[f[ma==names.index('asphalt')]]
    red=v[f[ma==names.index('jog')]]
    # The three boundary sets are read from the emitted ribbons, including
    # the common longitudinal seam and the last vertex before the junction.
    sets=[grey[:,[3,2]],grey[:,[0,1]],red[:,[0,1]]]
    def select(q):
        q=np.unique(q.reshape(-1,3),axis=0)
        q=q[(q[:,1]<-13.)&(q[:,1]>-130.)]
        q=q[q[:,1].argsort()]
        assert len(q)>34 and np.max(np.linalg.norm(np.diff(q,axis=0),axis=1))<3.5
        return q
    sets=[select(q) for q in sets]
    gates={}
    for c,(label,key,_,_),obs in zip(FILM,VIEWS,P):
        x,y,z,yaw,alt,*_=c
        look=np.array([cos(radians(yaw)),sin(radians(yaw)),tan(radians(alt))])
        rows=[]
        targets=[]
        for k,(axis,marks) in enumerate(zip(sets,obs)):
            A=axis[(axis[:,1]>y+1.)]
            uv=project(c[:8],A,roll=c[8])
            directions=np.diff(uv,axis=0)
            for i,m in enumerate(marks):
                t=np.clip(((m-uv[:-1])*directions).sum(1)/(directions**2).sum(1),0.,1.)
                distances=np.linalg.norm(m-uv[:-1]-t[:,None]*directions,axis=1)
                j=int(np.argmin(distances))
                a,b=A[j:j+2]
                da,db=([a,b]-np.array([x,y,z]))@look
                q=a+(b-a)*t[j]*da/((1.-t[j])*db+t[j]*da)
                targets.append([*wing(*q[:2]),q[2]])
                rows.append(dict(fit=i%2==0,edge=k,error_px=round(float(distances[j]),3),
                                 mark=m.round(1).tolist(),sample=q.round(3).tolist()))
        eye=meta['cameras'][key]['eye']
        for row,hit in zip(rows,hits(meta,get,eye,targets,pad=.23)):
            row['sight']=hit
        fit=summarise([r for r in rows if r['fit']])
        extra=summarise([r for r in rows if not r['fit']])
        gates[label]=dict(fit=fit,extra=extra,rows=rows)
        print(label,fit,extra)
        assert fit['rms_px']<7 and extra['rms_px']<7,label
    return gates


def seams(model):
    meta,get=read_model(model)
    edges=meta['meta']['huqiu']['cuts']
    spans={}
    buffers=[]
    bykey={p['key']:p for p in meta['parts']}
    def subset(k):
        v,f,m=wing_mesh(get(bykey[k]))
        # Only structural floor faces. Paint on top is 6 mm high and
        # must never hide a missing substrate at a ribbon boundary.
        mats=['asphalt']
        if k=='garage_drive':mats.append('ivory')
        if k=='link_east_wood':mats.append('jog')
        floor=[i for i,(name,*_) in enumerate(meta['materials']) if name in mats]
        buffers.append(v[tri(f[np.isin(m,floor)])])
        return v
    apron=subset('huqiu_apron')
    for key,stations in edges.items():
        if key=='cross_hill':stations=stations[1:]
        spans[key]=(subset('link_'+key),stations)
    spans['garage_drive']=(subset('garage_drive'),[[pos(0,-W),pos(0,W)]])
    vertical=shaft(np.vstack(buffers),(-115.,-151.,-74.,-119.))
    out=[]
    for key,(V,stations) in spans.items():
        for row in stations:
            samples=[]
            for v in row:
                for verts in (apron,V):
                    delta=np.linalg.norm(verts-(*v,AVE),axis=1).min()
                    assert delta<.0002,(key,v,delta)
            a,b=np.array([row[0],row[-1]])
            perp=(b-a)[::-1]*[-1,1]
            perp/=np.linalg.norm(perp)
            for u in np.linspace(.063,.937,21):
                for step in (-.043,-.006,.006,.043):
                    heights=vertical(*(a*(1.-u)+b*u+step*perp))
                    assert len(heights),(key,u,step)
                    samples.append(abs(heights[-1]-AVE))
            assert max(samples)<.002,(key,max(samples))
            out.append(dict(key=key,count=len(samples),max_height_delta_m=float(max(samples))))
    assert len(out)==6
    return out


def run(model,out=None,tool=None,spp=6):
    p=solve()
    assert np.allclose(p,PARAM,rtol=0.,atol=1.e-5)
    return dict(parameters=p.tolist(),junctions=seams(model),gates=survey(model))


if __name__=='__main__':command(run)
