"""Fit rear stair enclosures using independent high and ground stations.

Distances are metres. The school panorama cube convention is
(X, -Y, Z, clockwise degrees from north, pitch, roll). Aerial control
uses the fixed stations of bamboo_register. Fit the feet, door and hood
in local dining coordinates, independently of the mesh generator.
"""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
from platform_fit import camera_matrix,project
import bamboo_register as br
import dining as d
import residence as r
import yun
import rear

FL=r.GRADE_E+6*r.RISE_E
# 2-11_b 5120 px. Detail at 530,1845 at 65%, wide view at 19%.
# Lower tread noses on their south side, toe cap, upper cap, end of cap,
# door corners and front edge of white hood.
HEAD_OBS=[[307,480],[284,502],[260,525],[233,548],[206,572],[177,598],[147,626],[116,657]]
WALL_OBS=[[68,576],[112,576],[504,576],[545,576]]
DOOR_OBS=[[444,159],[645,157],[452,465],[646,455]]
DOOR_RAIL=[[272,406],[301,406],[646,406],[675,406]]
DOOR_END=[[367,398],[397,398],[709,399],[735,399]]
WHITE_OBS=[[295,8],[642,5],[296,102],[640,101]]

# Common stair return projection, half width, depth to bottom riser,
# going, clear width, side cap width, lower & upper cap heights,
# clear opening, door frame height, hood projection, width, fascia,
# soffit, vertical centre of the bands relative to a floor landing.
START=np.array([3.03,6.55,3.191,.29,2.45,.248,.637,.556,1.59,2.56,1.18,2.55,.663,2.774,-.125,
                # 2-11 / 2-12 / 3-10 eye, enclosure centre shift, foot level.
                70.26,63.71,1.94,90.,.69,-.166,-.564,.33,
                62.47,-42.39,1.86,96.,.27,.18,.561,.396,
                64.52,-165.65,2.26,94.8,.56,-.04,-.556,.606, 3.05,6.5,3.07,6.52,.083])
STD=np.array([.24,.37,.341,.023,.159,.023,.076,.048,.104,.14,.125,.162,.084,.138,.061,
              2.48,1.55,.22,2.55,.87,.8,.468,.193,
              1.86,1.84,.246,1.84,.812,.694,.465,.194,
              1.67,1.68,.317,2.18,.68,.58,.461,.241,.254,.43,.254,.43,.054])
ENDS={i:r.wing(i) for i in range(16,22)}
AERIAL=br.matrices()
# Detail inset of the east end of house 19 on 2-17_d.
AERIAL["north19"]=camera_matrix(yun.stations()[2],"floor",
        ((4352-6565)*.78,(4352-6146)*.78,4352*.78))
HIGH=[(name,AERIAL[name],i,tag,np.array([u,v]),f)
      for name,(f,obs) in br.READINGS.items() for i,tag,u,v in obs
      if i!=15 and len(tag)==1]


def shift(q,i):
    return {18:q[21],19:q[29],21:q[37]}.get(i,0.)


def crown(q,i,t,current=True):
    x,y,h,_,_,length,_=ENDS[i]
    side=1. if t=="N" else -1.
    if not current:
        # P63 vertical returns. Both had the same membrane.
        return d.world(x+length-2.779+1.597+1.5995,y+side*(4.738+3.669),h+2.554)
    lead,width=shape(q,i)
    return d.world(x+length+lead,y+shift(q,i)+side*width,h+2.47)


def shape(q,i):
    if i>=19:return q[39:41] if i==19 else q[41:43]
    return q[:2]


def measurements(q):
    out={}
    def add(group,actual,marks,weight):
        diff=np.array(actual)-marks
        out[group]=diff.ravel(),np.asarray(weight)
    (lead,width,depth,go,clear,cap,low,high,door,doorh,brow,span,thick,hood,band)=q[:15]
    rim=np.array([-clear*.5-cap,-clear*.5,clear*.5,clear*.5+cap])
    for j,i in enumerate((18,19,21)):
        x,y,h,_,_,length,_=ENDS[i]
        lead,width=shape(q,i)
        face=x+length+lead
        state=q[15+8*j:23+8*j]
        eye=state[:6]
        dy,grade=state[6:]
        floor=(h-FL)/6
        z0=FL+band
        levels=[z0+k*floor for k in range(6)]
        def pt(u,v,z):
            return [face+u,y+dy+v,z]
        def record(name,points,uv,sigma,view="back"):
            matrix=cameras[view]
            add(str(i)+"/"+name,project(matrix,points),uv,sigma)
        add(str(i)+"/eye",[eye[2]-grade],[1.65],.12)
        if i==18:
            camera=camera_matrix(eye,"back",(486.4,)*3)
            near=camera_matrix(eye,"back",((2560-530)*.65,(2560-1845)*.65,2560*.65))
            cameras={"back":near,"wide":camera}
            def corners(u,w,base,top):
                return [pt(u,v,z) for z in (top,base) for v in (-w/2,w/2)]
            noses=[pt(depth-(7-k)*go,-clear*.5,FL-k*(FL-grade)/8.) for k in range(8)]
            record("edge",noses,HEAD_OBS,[3.62,1.47]*8)
            for key,u,z,obs in (("foot",depth,grade+low,WALL_OBS),
                                ("head",depth-7*go,FL+high,DOOR_RAIL),
                                ("return",.015,FL+high,DOOR_END)):
                record(key,[pt(u,v,z) for v in rim],obs,4.24)
            record("door",corners(.024,door,FL+q[43],FL+doorh),DOOR_OBS,[4.,4.]*2+[5.,9.]*2)
            record("hood",corners(brow,span,FL+hood,FL+hood+thick),WHITE_OBS,5.21)
            ends=[pt(0.,v,z) for z in levels[:5] for v in (-width,width)]
            edge=project(camera,ends)
            add("18/bands",edge[:,1],[494,493,384,383,272,270,158,157,46,43],2.37)
            add("18/limits",edge[[0,1,-2,-1],0],[22,497,17,494],2.69)
            add("18/outer",project(camera,[pt(-lead,8.396-dy,levels[k]) for k in (0,4)])[:,0],
                [575,573],4.376)
            record("corner",pt(0.,width,grade),[499,524],4.37,"wide")
            # Air station also sees the wall base and stair nose.
            a=[d.world(*pt(0.,width,grade)),d.world(*pt(depth,rim[0],grade+low))]
            add("over/18",project(AERIAL["g18"],a),[[705,661],[600,565]],14.)
            continue
        cameras={s:camera_matrix(eye,s,(460.8,)*3) for s in ("left","back","right")}
        def vanishing(left,right,back):
            obs=[project(cameras[s],p)[0] for s,p in
                 (("left",[0.,1.e7,0.]),("right",[0.,-1.e7,0.]),("back",[-1.e7,0.,0.]))]
            add(str(i)+"/vanishing",obs,[left,right,back],[7.,7.,8.])
        def line(u,v):
            return [pt(u,v,z) for z in levels[:4]]
        if i==19:
            # 2-12_l sees the south flank. A narrow joint precedes
            # the return to the larger sleeping rooms.
            record("south",line(0.,-width),[[303,481],[303,354],[302,229],[302,101]],
                   [4,2.4]*4,"left")
            record("return",line(-lead,-width),[[183,481],[183,353],[182,223],[182,92]],
                   [5,4.]*4,"left")
            record("toe",[pt(depth,rim[0],grade),pt(depth,rim[0],grade+low),
                          pt(.015,rim[0],FL+high)],[[417,493],[417,481],[339,454]],5.826,"left")
            record("hood",[pt(brow,-span/2,FL+hood+z) for z in (0.,thick)],
                   [[368,396],[368,376]],5.36,"left")
            def dining(name,x,y,top,bottom,marks,weights):
                record(name,[[x+d.DX,y+d.DY,z] for z in (top,bottom)],marks,weights,"right")
            dining("hall",d.DEPTH,d.HALF,d.WALL,.17,[[537,19],[544,506]],[7.,7.,8.,8.])
            dining("bay",d.BACK_X,d.BACK_Y,d.BACK_Z,d.TOP,[[429,223],[429,456]],[11.,27.,9.,11.])
            dining("junction",d.SIDE_END,d.SIDE_Y,d.WALL-2.52,d.TOP+.092,
                   [[799,39],[800,458]],[21.,16.,22.,16.])
            vanishing(411.,402.,404.)
            points=[crown(q,i,"S"),*(d.world(*pt(depth,v,grade+low)) for v in rim[::3])]
            add("over/19",project(AERIAL["north19"],points),[[472,487],[77,313],[113,386]],21.)
        else:
            record("north",line(0.,width),[[624,510],[624,360],[624,209],[625,59]],[4,2.6]*4,"right")
            record("seam",line(-lead,width),[[758,509],[758,360],[758,212],[758,65]],5.3,"right")
            # In the closer 3-10_r crop only three courses are visible.
            record("return",line(-lead,8.423-dy)[:3],[[868,523],[869,329],[869,143]],5.8,"right")
            record("toe",[pt(depth,rim[-1],grade),pt(depth,rim[-1],grade+low),
                          pt(.015,rim[-1],FL+high)],[[468,507],[468,486],[544,465]],6.76,"right")
            record("hood",[pt(brow,span/2,FL+hood+z) for z in (0.,thick)],
                   [[511,396],[511,377]],8.21,"right")
            vanishing(428.,425.,420.)
    for name,m,i,tag,uv,k in HIGH:
        add(f"air/{name}/{i}{tag}",project(m,crown(q,i,tag)),uv,9.*k)
    add("fit/ends",np.array([q[39]-q[0],q[40]-q[1],q[41]-q[0],q[42]-q[1]]),[0.]*4,[.184,.339,.183,.336])
    add("base",q,START,STD)
    return out


def solve(omit=()):
    def residual(q):
        return np.concatenate([e/w for name,(e,w) in measurements(q).items()
                               if not name.startswith(tuple(omit))])
    fit=least_squares(residual,START,x_scale="jac",loss="soft_l1",f_scale=1.5)
    if not fit.success:raise ValueError(fit.message)
    return fit.x


def stats(x):
    a=np.asarray(x,dtype=float).ravel()
    return dict(components=len(a),rms_component_px=round(float(np.mean(a*a)**.5),4),
                max_component_px=round(float(np.max(abs(a))),4))


def summary(q):
    def roofs(present):
        return [project(m,crown(q,i,t,present))-uv for name,m,i,t,uv,k in HIGH]
    diff=measurements(q)
    grouped={k:stats(r) for k,(r,_) in diff.items()
             if k!="base" and not k.startswith(("fit/","air/")) and not k.endswith("/eye")}
    return dict(old_roof=stats(roofs(False)),roof=stats(roofs(True)),views=grouped)


def report():
    q=solve()
    np.testing.assert_allclose(q,rear.Q,rtol=0.,atol=4.e-5)
    tests={}
    for name,skip in (("2-11",("18/",)),("2-12",("19/",)),("3-10",("21/",)),
                      ("upper",("air/","over/"))):
        v=solve(skip)
        diff=measurements(v)
        marks=np.hstack([r for k,(r,_) in diff.items() if k.startswith(skip) and not k.endswith("/eye")])
        stations={}
        for j,i in enumerate((18,19,21)):
            a=15+8*j
            stations[i]=dict(eye_3d_m=round(float(np.linalg.norm(q[a:a+3]-v[a:a+3])),4),
                             foot_m=round(float(v[a+7]-q[a+7]),4))
        change=[np.linalg.norm(np.array(crown(q,i,t))-crown(v,i,t)) for i in ENDS for t in ("N","S")]
        tests[name]=dict(**stats(marks),max_corner_m=round(float(max(change)),4),
                         stations=stations,going=round(float(v[3]),4),clear=round(float(v[4]),4))
    return dict(q=q.round(7).tolist(),stations_removed=tests,**summary(q))


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
