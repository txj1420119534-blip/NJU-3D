"""Two consecutive (different views) aerial observations at the west campus.

V124 is read at 1080 × 608. V125 uses a 64% crop starting at native
(1980,416), mapped back into an uncropped 1920 × 1080 camera gate.
Horizontal locations are tied to M1. Heights have regularising priors.
"""
from math import cos,sin,radians
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from geometry import SCALE
from civic import OFFICE

TEACH=(546.1,655.76)
CAM=[
    ('V124','CivicFlight',(1080,608),
     [-237.,-323.,151.,50.,-22.6,1748.,540.,304.],[119.,132.,56.,12.,7.,671.,5.,5.]),
    ('V125','CampusFlight',(1920,1080),
     [-260.,-890.,341.,90.,-17.8,2838.,960.,540.],[89.,270.,102.,8.,5.,1120.,9.,9.])]
PRIORS=dict(
    arm=(50.62,1.77),mid=(-44.3,1.96),width=(19.59,1.21),depth=(62.29,1.48),
    eave=(14.31,.75),plinth=(3.66,.65),offset_x=(0.,2.1),offset_y=(0.,2.3),
    cx=(5.51,1.55),cy=(6.51,1.18),radius=(43.46,1.6),inside=(19.68,1.31),
    angle=(78.8,3.51),inner=(75.56,4.84),c_top=(16.61,1.07),d_top=(10.83,.93),
    crown=(23.71,1.73),flank=(21.97,1.26))
START=np.array([x for row in CAM for x in row[3]]+[x for x,y in PRIORS.values()])
SIGMA=np.array([x for row in CAM for x in row[4]]+[y for x,y in PRIORS.values()])


def campus(x,y,z):
    return x+(TEACH[0]-OFFICE[0])*SCALE,y-(TEACH[1]-OFFICE[1])*SCALE,z


def pairs(v):
    arm,mid,w,d,h,dz,dx,dy,cx,cy,R,r,alpha,beta,hc,hd,H,F=v
    rows=[[],[]]
    def put(key,part,q,a,b,sig=4.):
        if a:rows[0].append((key,part,q,a,sig))
        if b:
            u,v=b
            rows[1].append((key,part,q,(round(990+u/1.28,3),round(208+v/1.28,3)),sig*.8))
    front=[
        ('sw',(-34.458,-10.204,15.925),(272,188),(866,226)),
        ('se',(34.458,-10.204,15.925),(521,131),(1121,234)),
        ('nw',(-34.458,9.614,15.925),(222,164),(866,204)),
        ('ne',(34.458,9.614,15.925),(474,99),(1117,214))]
    for s,q,a,b in front:put('office_'+s,'office_roof',q,a,b,4.43)
    put('cap_sw','office_tower',(-6.83,-12.71,29.215),(389,106),(969,187),3.)
    put('cap_se','office_tower',(6.83,-12.71,29.215),(437,94),(1022,189),3.)
    put('cap_nw','office_tower',(-6.83,.7,29.215),(346,93),(969,172),3.)
    put('gable','office_tower',(0,-10.68,32.35),(405,85),(995,167),3.)
    put('wall_se','office_wall',(30.68,-9.57,1.14),(510,196),(1100,290))
    put('wall_sw','office_wall',(-30.68,-9.57,1.14),None,(878,283))
    put('porch_w','office_porch',(-6.24,-20.71,6.),(415,225),(968,280),3.)
    put('porch_e','office_porch',(6.24,-20.71,6.),(458,212),(1014,283),3.)
    put('foot_w','office_porch',(-5.39,-19.92,1.14),(415,243),(973,293))
    put('foot_e','office_porch',(5.39,-19.92,1.14),(453,231),(1010,295))
    for sign in (-1,1):
        west=sign<0
        key='office_west' if west else 'office_east'
        a=[(382,313),(449,291),(184,232),(244,207)] if west else [
           (771,204),(837,184),(573,118),(629,104)]
        b=[(756,295),(827,297),(757,224),(831,227)] if west else [
           (1154,312),None,(1149,242),None]
        for j,(u,v) in enumerate(((-1,-1),(1,-1),(-1,1),(1,1))):
            q=(sign*arm+w*u/2,mid+v*d/2,h)
            put(key+'_'+str(j),key,q,a[j],b[j],4.56)
        for j,u in enumerate((-1,1)):
            q=(sign*arm+u*(w*.5-.279),mid-d*.5+1.674,.117-dz)
            a=[(365,405),(441,376)] if west else [(759,281),(825,263)]
            b=[(753,366),(824,368)] if west else [(1161,378),None]
            put(key+'_base'+str(j),key,q,a[j],b[j],5.)
    def school(*q):return campus(q[0]+dx,q[1]+dy,q[2]-dz)
    def arc(t,rad,k,z):
        a=radians(t)
        return school(cx+rad*cos(a),k*(cy+rad*sin(a)),z)
    # Inner and outer ends of the two fan roofs. The two pavilions
    # have different profiles in both aerial observations.
    for k,high,tag in [(1,hc,'lecture_c'),(-1,hd,'lecture_d')]:
        put(tag+'_far',tag,arc(alpha,R,k,high),
            None if k>0 else (270,402),(650,205) if k>0 else (633,329),3.74)
        put(tag+'_near',tag,arc(beta,r,k,high),
            (24,273) if k>0 else (173,375),(627,225) if k>0 else (619,304),3.74)
        put(tag+'_base',tag,arc(alpha,R,k,.19),
            None if k>0 else (270,447),(647,270) if k>0 else (633,377),4.6)
    for k,(a,b) in enumerate([(-124.08,-62.72),(-39.92,-62.72),
                              (-124.08,62.72),(-39.92,62.72)]):
        put('wing_'+str(k),'west_school',school(a,b,F),None,
            [(95,263),(413,278),(148,145),(439,155)][k],5.31)
    put('wing_se','west_school',school(-39.92,-62.72,.196),None,(407,376),5.)
    for k,(x,y) in enumerate([(-37.72,-60.27),(-28.62,-60.27),(-37.72,60.27),(-28.62,60.27)]):
        put('clerestory_'+str(k),'west_hall',school(x,y,H),
            [(63,416),(118,405),None,None][k],[(420,279),(454,281),(446,154),(482,154)][k],4.72)
    put('arcade_base','west_hall',school(-24.3,-60.27,6.27),(137,495),(474,356),4.)
    return rows


def loss(p):
    output=list((p-START)/SIGMA)
    for j,samples in enumerate(pairs(p[16:])):
        points=[x[2] for x in samples]
        error=project(p[8*j:8*j+8],points,trial=True)-np.array([x[3] for x in samples])
        output.extend((error/np.array([x[4] for x in samples])[:,None]).ravel())
    return output


def solve():
    fit=least_squares(loss,START,loss='soft_l1',f_scale=1.69)
    assert fit.success
    return fit.x


def hall_check():
    from civic import PODIUM
    from auditorium import CENTRE
    from hall_frame import WIDTH, DEPTH, HEIGHT
    out=[[],[]]
    for label,(x,y),a,b in zip(
        ('sw','se','ne','nw'),
        [(-WIDTH/2,-DEPTH/2),(WIDTH/2,-DEPTH/2),(WIDTH/2,DEPTH/2),(-WIDTH/2,DEPTH/2)],
        [(846,421),(1044,361),(855,282),(666,344)],
        [(885,413),(1111,423),(1104,362),(886,351)]):
        q=(x+(CENTRE[0]-OFFICE[0])*SCALE,y-(CENTRE[1]-OFFICE[1])*SCALE,HEIGHT-PODIUM)
        for j,mark in enumerate((a,(round(990+b[0]/1.28,3),round(208+b[1]/1.28,3)))):
            out[j].append(('hall_'+label,'hall_roof',q,mark))
    return out


def report(model,out,tool=None,spp=6):
    from geometry import read_model
    from photogates import assess
    vec=solve()
    keys={p['key'] for p in read_model(model)[0]['parts']}
    controls=pairs(vec[16:])
    full='lecture_c' in keys
    if not full:
        controls=[[r for r in view if r[1].startswith('office_')] for view in controls]
    check=hall_check()
    fitted=assess(model,CAM,vec,controls,check,OFFICE,.41,out=out,tool=tool,spp=spp)
    # Show the cost of suppressing the step, both before and after refitting
    # all other parameters. The comparison uses image marks, not the priors.
    def planar(v):
        return np.insert(v,21,0.)
    trial=least_squares(lambda v:loss(planar(v)),np.delete(vec,21),loss='soft_l1',f_scale=1.69)
    assert trial.success
    metrics={}
    for name,p in [('two_levels',vec),('no_step',planar(np.delete(vec,21))),
                   ('no_step_refit',planar(trial.x))]:
        stats={}
        for j,view in enumerate(pairs(p[16:])):
            q=project(p[8*j:8*j+8],[s[2] for s in view])
            d=q-np.array([s[3] for s in view])
            feet=[i for i,s in enumerate(view) if 'office_' in s[0] and '_base' in s[0]]
            def rms(a):return round(float(np.sqrt((a*a).sum(axis=1).mean())),3)
            stats[CAM[j][0]]=dict(rms_px=rms(d),arm_base_px=rms(d[feet]),n=len(d))
        metrics[name]=stats
    print(metrics)
    return dict(guide=OFFICE,extended_mesh_check=full,observations=metrics,
        parameters=dict(zip(PRIORS,vec[16:].round(5).tolist())),views=fitted)


if __name__=='__main__':
    from photogates import command
    command(report)
