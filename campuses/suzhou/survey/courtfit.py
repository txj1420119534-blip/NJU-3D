"""Field calibration at t=272.70 of the campus film (the original 3840 x 2160).
Recheck the emitted white line endpoints, rather than just the input parameters.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from check import apply
from photogates import command
from twofit import metrics
from visibility import hits
from west_court_frame import FLIGHT,PITCH,NORTH,DOORS
from forumfit import project
from geometry import GRID,rotate,read_model
from stand_frame import DX,FIELD,ORIGIN
from scipy.optimize import least_squares
from civic import xyz
# V272.70, 3840 x 2160. Corners, halfway line, penalty rectangles, goals.
EDGE=np.array([(48,152),(996,80),(393,699),(1407,617),(214,416),(1194,339),
             (242,136),(807,95),(295,216),(864,173),(603,682),(1203,633),(543,591),(1136,543),
             (397,124),(651,105),(415,150),(671,130),(767,668),(1040,646),(748,637),(1018,615),
             (472,83),(577,76),(849,625),(960,616)])+[1200.,657.]
GROUND=[(x,y,-.014) for y in (52.435,-52.435,0.) for x in (-33.945,33.945)]
for a,b in [(20.16,16.5),(9.16,5.5)]:
    GROUND.extend((x,i*y,-.014) for i in (1.,-1.) for y in (52.4,52.4-b)
                  for x in (-a,a))
GROUND.extend((x,y,2.44) for y in (52.42,-52.42) for x in (-3.66,3.66))
HOLD=[4,7,8,10,13,14,15,18,19,20,23,24]
def image(camera,pts):
    return project(camera[:8],pts,roll=camera[8])
def ud(c,pts):return image(c,np.array(pts)-[DX,0.,0.])
def fly():
    c0=np.array([-287.,-1206.,453.,76.6,-20.,18990.,1920.,1080.,.0])
    scale=np.array([114.,510.,175.,6.,6.,7022.,31.,31.,.012])
    def cost(c):
        d=image(c,GROUND)-EDGE
        return np.r_[(c-c0)/scale,np.delete(d,HOLD,axis=0).ravel()/2.215]
    return least_squares(cost,c0).x

# NW,NE,SW,SE in V272.70, crop x515 y225 at 1.2x.
BASKET=np.array([(40,108),(276,92),(126,253),(365,236),
                 (328,89),(565,72),(417,233),(659,216),
                 (631,67),(866,51),(726,211),(967,195),
                 (148,293),(388,276),(235,445),(478,428),
                 (441,272),(682,255),(534,424),(780,407),
                 (749,250),(990,233),(847,401),(1094,383)])/1.2+[515.,225.]
# Five 1..5 from west to east, upper and lower visible endpoints.
TENNIS=np.array([(108,181),(245,169),(314,286),(349,160),(485,149),
                 (420,276),(1197,87),(1250,134),(288,215),(375,206)])/ .8+[1230.,1450.]
# Toe of each pale door frame at the NW corner.
TOE=np.array([(57,148),(294,128),(535,108),(768,88),(997,70)])/ .8+[1230.,1450.]

# Interleave fitting and check corners. The three nets use a height prior.
B_GATE=[1,2,4,7,9,10,12,15,17,18,20,23]
T_GATE=[2,3,7,9]
def baskets(c,z=-.006):
    a,b,d,n,s=c
    return [(x+u,y+v,z) for y in (n,s) for x in (a,b,d)
            for v in (14.,-14.) for u in (-7.5,7.5)]
def courts(c,z=-.004):
    x,k,y=c
    return [(x+i*k+u,y+v,h) for i,u,v,h in [
            (0,-5.485,11.885,z),(0,5.485,11.885,z),(0,5.485,-11.885,z),
            (1,-5.485,11.885,z),(1,5.485,11.885,z),(1,-5.485,-11.885,z),
            (4,5.485,11.885,z),(4,6.12,0.,1.045),
            (0,6.12,0.,1.045),(1,-6.12,0.,1.045)]]
def determine(camera):
    def inv(q):
        b=ud(camera,baskets(q[:5]))-BASKET
        t=ud(camera,courts(q[5:]))-TENNIS
        return np.r_[np.delete(b,B_GATE,axis=0).ravel(),np.delete(t,T_GATE,axis=0).ravel()]
    return least_squares(inv,[73.,91.,110.,152.,117.,73.,19.2,-113.]).x

def readback(meta,read):
    x,y=rotate(1.,0.,-GRID)
    basis=np.array([[x,y,0.],[-y,x,0.],[0.,0.,1.]])
    clouds={}
    origin=xyz(ORIGIN,0.,0.,0.)
    for row in meta['parts']:
        key=row['key']
        if key not in ('west_field','west_hoop_lines','west_serve','west_tennis',
                       'west_serve_lines'):continue
        v,f,m,t=read(row)
        clouds[key]=np.concatenate([(apply(v,a)-origin)@basis for a in t])
    def measured(names,coords):
        cloud=np.concatenate([clouds[key] for key in names])
        d,i=cKDTree(cloud).query(coords)
        assert max(d)<.125,(names,d)
        return cloud[i]
    p=measured(['west_field'],np.array(GROUND)+[DX,0.,0.])
    b=measured(['west_hoop_lines'],baskets(PITCH[:5]))
    t=measured(['west_serve','west_serve_lines'],courts(PITCH[5:]))
    doors=measured(['west_tennis'],[(x,NORTH,-.04) for x in DOORS])
    return p,b,t,doors


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    lens=fly()
    assert max(abs(lens-FLIGHT))<.006
    assert max(abs(determine(lens)-PITCH))<.0001
    p,b,t,door=readback(meta,read)
    view=meta['cameras']['CourtFlight']
    eye=xyz(FIELD,*lens[:3])
    assert np.linalg.norm(np.subtract(eye,view['eye']))<.0001
    assert abs(view['lens']-lens[5]*36./3840)<.0001
    az,el=np.radians(lens[3:5])+[GRID,0.]
    delta=np.subtract(view['target'],eye)
    assert np.allclose(delta/np.linalg.norm(delta[:2]),
                       [np.cos(az),np.sin(az),np.tan(el)],atol=.00001)
    assert abs(view['roll']-lens[8])<1.e-6
    assert np.allclose(view['offset'],(lens[6:8]-[1920.,1080.])/3840.)
    # This recheck is separate from the solution. Thin light masts,
    # hoops, moving equipment and tree guards may obstruct a ground line.
    full=np.vstack([p,b,t,door])
    test=hits(meta,read,eye,[xyz(ORIGIN,*a) for a in full],pad=.399)
    occluded=[(i,u['part'],round(float(u['foreground_m']),3))
              for i,u in enumerate(test) if u['blocked']]
    def error(a,obs,used):
        return metrics(ud(lens,a)-obs,used)
    result=dict(camera=FLIGHT,layout=PITCH,
                calibration=metrics(image(lens,GROUND)-EDGE,HOLD),
                field=error(p,EDGE,HOLD),basket=error(b,BASKET,B_GATE),
                tennis=error(t,TENNIS,T_GATE),doors=(ud(lens,door)-TOE).round(2).tolist(),
                occluded=occluded,visible=sum(not a['blocked'] for a in test))
    print('blue courts',result,flush=True)
    assert result['field']['held']<2.6 and result['basket']['held']<2.5
    assert result['tennis']['held']<4.
    return result


if __name__=='__main__':
    command(run)
