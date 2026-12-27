"""Analytic gait in metres, for clothed adult background pedestrians.

The foot target is planted in path arc-length rather than translated with the
pelvis. Tune the stride, check the contact report and keep these extras out of
portrait shots. Body-local +X points along the walk. +Y is the wearer's left.
"""

import numpy as np

PI = np.pi


def unit(v):
    m = np.linalg.norm(v,axis=-1,keepdims=True)
    if np.min(m)<1e-8:
        raise ValueError('Collapsed gait basis')
    return v/m


def extend(x):
    return np.asarray(x)[...,None]


def xyz(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)


def tri(a,b,la,lb,bend):
    # Determinate two-link chain with prescribed knee/elbow side.
    d=b-a
    e=unit(d)
    dist=np.linalg.norm(d,axis=-1)
    l=(la*la-lb*lb+dist*dist)/(2*dist)
    r=la*la-l*l
    if np.min(r)<-1e-5:
        raise ValueError(f'Gait target outside range {dist.min():.3f}..{dist.max():.3f} m')
    q=unit(bend-e*np.sum(e*bend,axis=-1,keepdims=True))
    return a+extend(l)*e+extend(np.sqrt(np.maximum(r,0)))*q


def smooth(x):
    s=np.clip(x,0,1)
    return s*s*(3-2*s)


def swing(p, beta):
    # Translation, vertical displacement and pitch. Lift on toe-off,
    # heel-strike just ahead of the hip and smooth heel-to-toe transfer.
    z=np.clip((p-beta)/(1-beta),0,1)
    v=np.sin(PI*z)
    return smooth(z), .115*v*v*(1.22-.44*z), .275*v*v*(2*z-1)*2.


def walk(dist,sample,phase=0,stride=1.275,beta=.56):
    """Return part anchors, targets, and contact constraints along a path."""
    t=dist/stride+phase
    centre,fwd,left,up=sample(dist)
    psi=2*PI*t
    sway=.029*np.sin(psi+.05)
    bob=.019*np.cos(2*psi-PI)
    twist=.078*np.cos(psi)
    pelvis=centre+extend(.892+bob)*up+extend(sway)*left
    shoulders=pelvis+.493*up+.036*fwd-extend(sway*.58)*left
    neck=shoulders+.072*up+.009*fwd
    parts={'body':(pelvis,shoulders),'head':(neck,neck+up*.195)}
    floor={}
    for side,key in ((1,'L'),(-1,'R')):
        p=(t+(.5 if side<0 else 0))%1.
        u,h,roll=swing(p,beta)
        footd=dist+stride*(.5*beta-p+u)
        toe,fx,fy,fz=sample(footd)
        ground=toe+side*.093*fy
        ankle=ground+extend(.088+h)*fz
        hip=pelvis+.093*side*left+side*extend(.096*twist)*fwd
        knee=tri(hip,ankle,.452,.451,fwd+.049*side*left)
        front=fx*extend(np.cos(roll))+fz*extend(np.sin(roll))
        parts[key+'Thigh']=(hip,knee)
        parts[key+'Calf']=(knee,ankle)
        parts[key+'Shoe']=(ankle,ankle+front*.23)
        floor[key]=(p<beta,ground,roll)
        shoulder=shoulders+side*(.192*left-extend(.182*twist)*fwd)
        # Opposite arm swings forward as supporting leg goes back.
        arc=-side*np.cos(psi-.17)
        wrist=shoulder+extend(.084+.222*arc)*fwd+side*.057*left-extend(.525-.074*arc**2-.028*arc)*up
        elbow=tri(shoulder,wrist,.306,.279,-fwd+side*.29*left)
        parts[key+'Sleeve']=(shoulder,elbow)
        parts[key+'Wrist']=(elbow,wrist)
    return parts,floor
