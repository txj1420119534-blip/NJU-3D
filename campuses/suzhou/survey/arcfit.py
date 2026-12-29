"""Shift-corrected A26 and alternatives for the bottom three flights.

All observations are hand-read at the 1080 x 783 gate. Alternate lamp
centres and step noses are held out. The visible post axes, nearly upright,
constrain vanishing point and depth. Their far bases are behind other objects.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from photogates import assess,command
from ridge import height
from moon_frame import FIRST,PITCH,EAST

NOSING=np.array([(856,713),(831,687),(808,663),(789,644),(770,627),(753,611),
                 (737,595),(724,583),(710,572),(698,559),(688,550)])
LAMP=np.array([(88,434),(183,444),(240,450),(279,455),(307,458),(327,461),
               (344,462),(357,464),(367,465),(377,466),(383,467),(390,467),
               (396,468),(400,469),(404,469),(409,469)])
COLS=[233.,324.,365.,388.,403.]
EDGES=[(649,748),(856,729),(649,565)]
# first riser x,y, clear width, run, sconce x,y, pitch, drop, camera
INIT=np.array([9.14,-104.1,2.076,.333,4.515,-105.,1.,-2.,6.25,-108.2,3.53,82.4,0.,540,540.,554])
SIGMA=np.array([.9,.9,.081,.018,.1,1.,.13,.39,.85,1.,.135,3,.07,44,15.,22.])


def features(a,n=34):
    x,y,w,d,X,Y,D,H=a[:8]
    r=(5.25-.016)/n
    z=.016+12*r
    lamp=[[X,Y+k*D,height(-Y-k*D)+H] for k in range(len(LAMP))]
    posts=[[EAST,FIRST+(k-3)*PITCH,.0] for k in range(len(COLS))]
    stair=[[x+w/2-.002,y+k*d-.011,z+(k+1)*r] for k in range(len(NOSING))]
    left=[[x-w/2,y,z],[x+w/2,y,z],[x-w/2,y,z+1.395]]
    return lamp,posts,stair,left


def error(a,n):
    lamp,posts,stair,left=[project(a[8:],p,trial=True) for p in features(a,n)]
    return np.r_[(a-INIT)/SIGMA,(a[10]-(.016+12*(5.25-.016)/n)-1.55)/.121,
                 ((lamp-LAMP)[::2]/1.4).ravel(),(posts[:,0]-COLS)/2.,
                 (posts[0,1]-691)/3.2,((stair-NOSING)[::2]/1.5).ravel(),
                 ((left-EDGES)/[[3.,5.],[3.,3.],[7.,11.]]).ravel()]


def solve(n):
    fit=least_squares(error,INIT,args=(n,))
    assert fit.success
    return dict(total=n,half_sum_squares=round(fit.cost,3),solution=fit.x.round(5).tolist())


def run(model,out=None,tool=None,spp=6):
    from arc_frame import PHOTO
    fits=[solve(n) for n in (32,34,36)]
    a=fits[1]['solution']
    lamp,posts,stair,left=features(a)
    def samples(start):
        rows=[]
        for label,part,points,obs in [('sconce','ridge_veil',lamp,LAMP),('nosing','atrium_stair',stair,NOSING)]:
            for i in range(start,len(points),2):
                rows.append((label+str(i+1),part,points[i],obs[i].tolist()))
        return rows
    result=assess(model,[('A26','ArcShift',(1080,783))],a[8:],[samples(0)],[samples(1)],
                  None,pad=.044,out=out,tool=tool,spp=spp)
    assert np.max(np.abs(np.array(a[8:])-PHOTO))<.001
    assert max(row['snap_m'] for row in result['A26']['rows'])<.003
    return dict(views=result,alternatives=fits,post_u=COLS,
                projected_posts=project(a[8:],posts).round(1).tolist(),
                projected_ends=project(a[8:],left).round(1).tolist())


if __name__=='__main__':command(run)
