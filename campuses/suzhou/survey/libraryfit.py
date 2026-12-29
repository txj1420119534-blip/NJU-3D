"""West library. Hold the joint campus aerial solution fixed.

V125 is the same raw drone frame as WestFlight. Three other cameras have
unknown focal lengths. Use aperture corners and eaves from two gallery
views and a second video sequence. Low supports are kept for cross-checks.
"""
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from geometry import SCALE
from civic import OFFICE,PODIUM
from hall_frame import FLIGHTS
from forumfit import project


PLAN=(424.,838.)
GATES=[('V125','LibraryFlight',(1920,1080)),('G04','LibraryShade',(922,612)),
       ('G03','LibraryNight',(912,608)),('V135','LibraryPass',(1536,864))]
PARAM=dict(
    cx=(-1.,2.86),cy=(0.,2.78),platform_w=(82.81,2.),platform_d=(75.43,3.7),
    sill=(11.66,1.33),bottom=(13.1,1.71),top=(37.12,2.34),roof=(42.04,1.82),
    wing=(69.43,2.41),half_d=(33.41,2.19),frame=(22.35,1.46),
    glass=(19.41,1.57),edge=(29.98,1.03),
    eave=(69.21,2.46),eave_d=(68.51,2.95),rise=(.61,.34),
    lightwell_w=(28.581,1.67),lightwell_d=(31.19,2.07),
    passage=(14.66,.896),fascia=(2.294,.46))
CAMERAS=[
    [(0.,-147.26,1.716,90.,4.82,631.6,461.,392.),
     (1.7,33.,.47,.79,5.,176.,6.,55.)],
    [(0.,-186.,1.67,90.,21.75,361.,456.,305.),
     (1.38,24.,.44,1.,4.,90.,5.,8.)],
    [(14.7,-98.,1.68,102.,11.68,614.,768.,432.),
     (11.,31.,.47,11.7,7.,201.,8.,11.)]]
START=np.array([x for x,y in PARAM.values()]+[x for v,w in CAMERAS for x in v])
SIGMA=np.array([y for x,y in PARAM.values()]+[y for v,w in CAMERAS for y in w])


def points(p):
    dx,dy,W,D,L,b,h,H,S,d,T,G,E,R,RD,rise,U,V,B,band=p[:len(PARAM)]
    # The upper block includes the freestanding shading fins. Sight lines
    # to the two outer corners are not interchangeable with glass edges.
    geo={}
    for k,j in [(-1,'l'),(1,'r')]:
        for n,key,x,y,z in [
          ('roof','library_roof',R/2,-RD/2,H),
          ('rear','library_roof',R/2,RD/2,H),
          ('well_s','library_roof',U/2,-V/2,H-.65),
          ('well_n','library_roof',U/2,V/2,H-.65),
          ('high','library_screen',S/2,-d,h),
          ('low','library_screen',S/2,-d,b),
          ('spine','library_screen',E,-d,h-.15),
          ('toe','library_screen',E+1.38,-d,b+.13),
          ('pane','library_screen',G/2,-d+1.671,h-3.77),
          ('glass','library_screen',G/2,-d+1.671,b+2.196),
          ('frame','library_screen',T/2,-d,h-3.519),
          ('front','library_screen',T/2,-d,b),
          ('porch','library_base',W/2,-D/2,L),
          ('soffit','library_base',W/2,-D/2,L-band),
          ('pillar','library_base',W/2-.521,-D/2+.449,.061),
          ('entry','library_base',B/2,-D/2+.449,L-band),
          ('foot','library_base',B/2,-D/2+.449,.061)]:
            geo[n+'_'+j]=(key,(k*x,y,z))
        for i in (2,5,10):
            x=B*.5+(W*.5-.521-B*.5)*i/12
            geo['pier'+str(i)+'_'+j]=('library_base',(k*x,-D*.5+.449,L-band))
    for n,key,y,z in [('ridge','library_roof',-RD/2,H-rise),
                     ('cornice','library_screen',-d,h-.41),
                     ('plinth','library_base',-D/2,L),
                     ('door','library_base',-D/2,L-band),
                     ('shade','library_screen',-d,b),
                     ('head','library_screen',-d,h-3.519)]:
        geo[n]=(key,(0.,y,z))
    return geo


def camera_pose(p):
    dx,dy=p[:2]
    base=np.array([(PLAN[0]-OFFICE[0])*SCALE+dx,(OFFICE[1]-PLAN[1])*SCALE+dy,-PODIUM])
    drone=np.array(FLIGHTS[1][3])
    drone[:3]-=base
    return np.r_[drone,p[len(PARAM):]]


def guide(p):
    return PLAN[0]+p[0]/SCALE,PLAN[1]-p[1]/SCALE


CROPS=[((1420,807),930/981,.5),((957,800),2374/1120,922/4288),
       ((2050,2280),1470/685,912/5568),((1250,707),1630/807,.4)]
OBS=[
 dict(roof=[223,240,724,258],rear=[299,97,784,112],
      well_n=[418,135,622,145],well_s=[393,203,595,208],
      low=[220,439,723,459],high=[219,269,726,284],
      frame=[396,298,557,304],front=[394,450,553,460],
      porch=[178,466,769,492],entry=[418,494,519,499]),
 dict(roof=[119,29,996,33],ridge=[557,37],high=[119,88,997,91],
      low=[114,405,1001,408],spine=[187,91,929,94],toe=[155,402,959,405],
      pane=[436,139,680,140],glass=[433,377,682,377],
      frame=[418,136,699,136],front=[415,406,702,407],
      plinth=[557,423],door=[557,456],entry=[464,456,652,456]),
 dict(roof=[120,49,568,50],ridge=[342,53],high=[117,80,573,81],
      low=[104,256,585,258],spine=[152,81,536,82],toe=[127,254,559,256],
      pane=[280,106,409,107],frame=[271,105,417,106],front=[266,256,422,257],
      glass=[277,240,413,241],plinth=[343,266],door=[343,295],
      entry=[291,295,395,295]),
 dict(roof=[57,114,738,32],high=[56,155,741,81],low=[55,386,768,372],
      spine=[104,152,681,89],toe=[83,381,730,366],
      pane=[276,167,466,149],frame=[263,165,482,146],glass=[282,354,483,346],
      front=[268,375,498,370],plinth=[369,388],door=[369,416],
      entry=[293,416,446,413])]
HELD=[
 dict(foot=[418,549,519,555],pillar=[177,547,763,568],spine=[256,269,692,285],
      toe=[248,438,706,458],pier2=[379,493,562,500],pier5=[316,491,622,503]),
 dict(foot=[464,593,651,593],head=[558,137],shade=[558,406],
      pier2=[389,456,726,456],pier5=[276,456,840,456],pier10=[89,456,1029,456]),
 dict(foot=[288,370,399,370],head=[342,106],shade=[344,256]),
 dict(foot=[294,533,454,537],head=[373,156],shade=[379,372],
      pier2=[236,418,505,413],pier5=[152,418,602,411])]


def marks(data):
    def label(obs,i):
        crop,scale,factor=CROPS[i]
        result={}
        for kind,vs in obs.items():
            for xy,j in zip(np.reshape(vs,(-1,2)),[''] if len(vs)==2 else ['_l','_r']):
                result[kind+j]=np.round((xy*scale+crop)*factor,3).tolist()
        return result
    return [label(t,i) for i,t in enumerate(data)]


FIT=marks(OBS)
CHECK=marks(HELD)
WITH_FEET=[dict(d) for d in FIT]
VALIDATE=[dict(d) for d in CHECK]
for view,check in zip(WITH_FEET,VALIDATE):
    for key in ('foot_l','foot_r'):
        view[key]=check.pop(key)


def samples(p,observations):
    feature=points(p)
    return [[(key,*feature[key],pix) for key,pix in items.items()] for items in observations]


def residuals(p,observations=FIT):
    poses=camera_pose(p).reshape(-1,8)
    return [project(camera,[q[2] for q in rows],trial=True)-np.array([q[3] for q in rows])
            for rows,camera in zip(samples(p,observations),poses)]


def loss(p,include_feet):
    prior=(p-START)/SIGMA
    vals=[prior,[(p[5]-p[4]-1.596)/.42,(p[7]-p[6]-4.51)/.658,
                 (p[10]-p[11]-2.856)/.35,(p[13]-p[8]+.44)/.826]]
    for a,f in zip(residuals(p,WITH_FEET if include_feet else FIT),(2.587,1.531,.778,3.27)):
        vals.append(a.ravel()/f)
    return np.concatenate(vals)


def solve(include_feet=True):
    fit=least_squares(loss,START,args=(include_feet,),loss='soft_l1',f_scale=1.64)
    assert fit.success
    return fit.x



def evaluation(p):
    def summary(row):
        return dict(count=len(row),rms_px=round(float(np.sqrt(np.mean(np.sum(row*row,axis=1)))),3))
    return dict(guide=np.round(guide(p),5).tolist(),parameters=dict(zip(PARAM,p.round(5).tolist())),
                pixels={view[0]:dict(upper=summary(a),foot=summary(b[-2:]),independent=summary(c))
                        for view,a,b,c in zip(GATES,residuals(p,FIT),residuals(p,WITH_FEET),residuals(p,VALIDATE))})


def columns(v,f,ma):
    # Read centre marks on the caps of the slender brick columns. The
    # remaining surfaces and the envelope corners still use actual vertices.
    from geometry import COLOR
    quads=v[f[ma==COLOR['bluebrick']]]
    q=quads[np.ptp(quads[:,:,2],axis=1)<.003]
    centres=q.mean(axis=1)
    return np.vstack((v,centres))


def run(model,**kwargs):
    from photogates import assess
    from geometry import read_model
    from library_frame import CENTER
    p=solve()
    initial=solve(False)
    assert np.linalg.norm(np.subtract(guide(p),CENTER))<.001
    separate=any(q['key']=='library_roof' for q in read_model(model)[0]['parts'])
    def rows(data):
        return [[(label,'library_screen' if (part=='library_roof' and not separate) else part,q,mark)
                 for label,part,q,mark in view] for view in samples(p,data)]
    views=assess(model,GATES,camera_pose(p),rows(WITH_FEET),rows(VALIDATE),
                 CENTER,.64,features={'library_base':columns},**kwargs)
    return dict(separate_roof=separate,without_column_feet=evaluation(initial),
                with_column_feet=evaluation(p),views=views)


if __name__=='__main__':
    from photogates import command
    command(run)
