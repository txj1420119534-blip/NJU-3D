"""Resolve the west wall independently of the pitched roof.

V124 is read from (2180,1200) at 1.1x on the west, (2180,1010)
at 0.7x on the south. V125 starts at (3000,817), at 1.3x.
G02 is 672 x 448. Hold out individual endpoints within the local fit,
not entire photos. The fixed roof and sensors were fitted previously.
"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from auditoriumfit import G02,FX,CX
from geometry import SCALE,read_model
from clubfit import stats
from photogates import command
from check import apply
from visibility import hits
from hall_frame import panel,FLIGHTS,WALL,WING,CENTRE,DEPTH,WIDTH,HEIGHT
from civic import OFFICE,PODIUM
from forumfit import project

ORIG=np.array([(CENTRE[0]-OFFICE[0])*SCALE,(OFFICE[1]-CENTRE[1])*SCALE,-PODIUM])


def picture(j,pts):
    _,_,gate,c=FLIGHTS[j]
    s=gate[0]/3840.
    p=np.asarray(pts)
    full=project(c,np.c_[p[:,1],-p[:,0],p[:,2]]+ORIG)
    return (full/s-([2180.,1010.] if j==0 else [3000.,817.]))*(.7 if j==0 else 1.3)


# Paired features across the centre of the western screen. Only the
# height of the upper edge is legible in G02 for the last pair.
HOLD_G=[0,3,6,9]
HOLD_V=[5,9]
OBS0=np.array([[(267.,133.),(745.,345.)],[(351.,184.),(687.,328.)],[(348.,318.),(681.,460.)],
               [(201.,484.),(443.,595.)],[(201.,549.),(443.,657.)],
               [(139.,385.),(598.,591.)]])
G=np.array(G02)[:,3:].reshape(-1,2,2)
G=np.vstack((G,np.array([[[np.nan,282.],[np.nan,282.]]])))
U0=np.array([77.75272,3.189,331.742,   17.1,-27.5,16.8,    11.5,-27.,16.6, 9.6,   8.0,-40.00,5.,1.4,  18.,-36.4,7.])
SD=np.array([4.8,.41,9.8,   1.51,4.84,.8,     1.8,4.93,.63,1.03,   2.,8.,1.8,1.14,  2.61,3.8,1.1])


def axes(t):
    a,b,c,i,j,h,k,w,y,z,z0,m,n,o=t[3:]
    return np.array([[(sign*x,y,z) for sign in (-1,1)] for x,y,z in [
              (DEPTH/2,-WIDTH/2,HEIGHT),(a,b,c),(i,j,h),(i,j,k),(w,y,z),(w,y,z0),(m,n,o)]])


def axres(t):
    p=axes(t)
    fl=picture(0,p[1:].reshape(-1,3)).reshape(-1,2,2)*1.1/.7-[0.,209.]
    g=[CX,t[2]]+(p[:,:,[0,2]]-[0,t[1]])*[FX,-FX]/(t[0]+p[:,:,1:2])
    return fl-OBS0[:6],g-G[:7]


def correction(t):
    a,b=axres(t)
    return np.r_[(t-U0)/SD,(np.delete(a.reshape(12,2),HOLD_V,axis=0).ravel()/7.),
                np.delete(b[:6].reshape(12,2),HOLD_G,axis=0).ravel()/1.44,b[6:7,:,1].ravel()/3.]


# South wing. Western and eastern eaves, glass and upper deck.
P0=np.array([29.3,-21.389,19.1,17.5,27.82,-20.66,18.326,4.398,8.073,31.12,-24.81,23.63])
P1=np.array([1.88,2.21,2.027,.79,1.88,2.,2.,.973,1.25,1.79,2.6,2.1])
VF=np.array([[686,363],[1017,256],[679,501],[1009,394],[683,456],[1011,354],[693,522],[1119,407]])
VS=np.array([[551,354],[853,365],[552,449],[849,459],[550,421],[850,433],[506,476],[890,493]])


def south(t):
    x,y,v,z,l,s,e,c,w,k,a,b=t
    return [(x,y,z),(x,v,z),(l,s,c),(l,e,c),(l+.6,s,w),(l+.6,e,w),(k,a,c),(k,b,c)]


def sf(t):
    a=south(t)
    return np.r_[(t[4]-t[0]+1.21)/.39,(t[5]-t[1]-.811)/.25,(t[6]-t[2]+.792)/.25,
                 (t-P0)/P1,(picture(0,a)-VF).ravel()/6.5,(picture(1,a)-VS).ravel()/5.6]


def solve():
    a=least_squares(correction,U0,loss='soft_l1',f_scale=1.8).x
    b=least_squares(sf,P0,loss='soft_l1',f_scale=1.8).x
    assert np.allclose(a,WALL,rtol=0.,atol=.00001)
    assert np.allclose(b,WING,rtol=0.,atol=.00001)
    return a,b


def run(model,out=None,tool=None,spp=4):
    t,v=solve()
    meta,read=read_model(model)
    lookup={p['key']:p for p in meta['parts']}
    def readback(name,points):
        mesh,f,m,poses=read(lookup[name])
        distance,idx=cKDTree(mesh).query(points)
        assert distance.max()<.00006,(name,distance)
        return mesh[idx],apply(mesh[idx],poses[0])
    def sight(key,points):
        eye=meta['cameras'][key]['eye']
        return [(i,p['part'],round(float(p['foreground_m']),3))
                for i,p in enumerate(hits(meta,read,eye,points,pad=.35)) if p['blocked']]
    west,w=readback('auditorium',axes(t)[1:].reshape(-1,3))
    strip,s=readback('hall_wings',south(v))
    assert np.allclose(w,[panel(*p) for p in west],rtol=0.,atol=.0001)
    assert np.allclose(s,[panel(*p) for p in strip],rtol=0.,atol=.0001)
    # Return both aerial checks to their native pixel scale.
    a=picture(0,west)/.7-OBS0.reshape(12,2)/1.1-[0.,190.]
    b=picture(0,strip)/.7-VF/.7
    c=picture(1,strip)/1.3-VS/1.3
    answer=dict(wall=stats(a),held=stats(a[HOLD_V]),south_124=stats(b),south_125=stats(c),
                west_occluded=sight('HallOblique',w),south_occluded=sight('HallOblique',s),
                south_125_occluded=sight('HallLakeFlight',s))
    print('Auditorium wall',*(round(answer[k]['rms'],2) for k in
          ('wall','held','south_124','south_125')),flush=True)
    print('Occluded',answer['west_occluded'],answer['south_occluded'],answer['south_125_occluded'])
    assert max(answer[k]['rms'] for k in ('wall','south_124','south_125'))<20.
    return answer


if __name__=='__main__':
    command(run)
