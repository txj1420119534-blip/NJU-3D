"""Road profile at Xuefu Road. Image observations only. See notes/frontage.md.

Use the two gate cameras as surveyed in P17. Triangulate pole and signal
positions before considering the grade. Do not infer width from the far
curb in one image without a relative elevation datum.
"""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0,str(Path(__file__).resolve().parent))
import entrance
import stations as s
from platform_fit import basis,camera_matrix,project

# Same two panorama stations as P17. The abscissae on the stripe and
# curb are individual samples on a line, not stereo correspondences.
EDGES=[
 ("right",909.,[[2,705],[100,657],[200,603],[300,549],[400,496]]),
 ("left",909.,[[600,506],[700,563],[800,620],[902,674]]),
 ("front",1088.,[[6,812],[200,820],[400,821],[600,826],[820,836],[1061,845]]),
 ("right",909.,[[642,488],[695,494],[770,502],[852,510],[903,515]]),
 ("left",909.,[[5,474],[98,465],[180,458],[280,447]]),
 ("back",1165.,[[7,661],[127,658],[237,652],[435,641],[580,639],[698,633],[811,628],[981,619],[1111,613],[1155,609]])]


def line_errors(params,cam):
    y,width,slope,delta=params
    answer=[]
    for i,(face,n,points) in enumerate(EDGES):
        matrix=camera_matrix(cam,face,(n*.5,)*3)
        far=i>2
        a=y-s.GATE-width*far
        z=.094+delta*far
        p=np.array([[-140.,a-140*slope,z],[140.,a+140*slope,z]])
        u,v=project(matrix,p)
        x,h=np.asarray(points).T
        answer.append(u[1]+(v[1]-u[1])*(x-u[0])/(v[0]-u[0])-h)
    return answer



# A and B correspondences. Right and left B windows have a 1024 px
# vertical offset, and the right one has a 1024 px horizontal offset.
# These pixel readings use the entire 909 and 1165 px cube faces in A.
# East is image right on the front face and left on the reverse face.
PAIRS=[
 ("lamp.upper_banner","back",(281,544),(332,423)),
 ("lamp.lower_banner","back",(282,592),(332,440)),
 ("red.light","back",(957,468),(577,409)),
 ("red.bottom","back",(962,504),(577,424)),
 ("relay.box","back",(736,532),(499,424)),
 ("east.base","right",(657,481),(950,194)),
 ("east.arm","right",(656,422),(946,80)),
 ("east.light","right",(559,419),(764,81)),
 ("east.counter","right",(605,422),(845,87)),
 ("east.lamp","right",(631,476),(850,194)),
 ("west.base","left",(446,443),(389,179)),
 ("west.arm","left",(446,383),(390,54)),
 ("west.light","left",(351,380),(201,51)),
 ("west.counter","left",(394,381),(290,52)),
 ("west.tip","left",(440.2,443.9),(345,184)),
 ("west.camera","left",(614,385),(468,80)),
 ("west.cctv","left",(276,398),(110,81)),
 ("west.far","left",(306,401),(248,91))]


def stereo(a=s.A,b=s.B,pairs=PAIRS):
    rows={}
    for key,face,qa,qb in pairs:
        back=face=="back"
        if not back:
            qb=np.array(qb)/.68+(1024 if face=="right" else 0,1024)
        def beam(pose,uv,width):
            e,r,f,u=basis(pose,face)
            x,y=np.array(uv)*2/width-1.
            return e,f+x*r-y*u
        c,r=beam(a,qa,1165 if back else 909)
        e,u=beam(b,qb,909 if back else 2560)
        t,k=np.linalg.lstsq(np.array([r,-u]).T,e-c,rcond=None)[0]
        if min(t,k)<=0:raise ValueError("Ray behind camera "+key)
        x=c+t*r
        y=e+k*u
        rows[key]=np.r_[(x+y)*.5,np.linalg.norm(x-y)]
    return rows


def offsets(rows):
    # One vote per pole. Exclude the cantilevered head and timer.
    poles=[["lamp.upper_banner","lamp.lower_banner"],["red.light","red.bottom"],
           ["relay.box"],["east.base","east.arm"],["east.lamp"],["west.cctv"],["west.far"]]
    return np.array([-np.mean([rows[k][1] for k in group])-45. for group in poles])


def far_b(pose,params):
    near,width,slope,delta=params
    cm=camera_matrix(pose,"back",(454.5,)*3)
    u,v=project(cm,[[-90.,near-s.GATE-width-90*slope,.094+delta],
                    [90.,near-s.GATE-width+90*slope,.094+delta]])
    a,h=np.array([[8,474],[68,473],[133,472],[195,470],[244,469],
                  [632,462],[697,461],[766,460],[845,459],[902,458]]).T
    return u[1]+(v[1]-u[1])*(a-u[0])/(v[0]-u[0])-h


def adjust(model,width=None,second=False):
    """Fit grade given width. With width omitted, constrain grade to zero."""
    def errors(p):
        params=p[:4]
        a=p[4:10]
        b=p[10:]
        point=np.r_[a,b,model[12:]]
        r=np.concatenate(line_errors(params,a))
        prior=[(u-w)/sig for _,u,w,sig,test in entrance.points(point) if not test]
        second_view=far_b(b,params)/2.1 if second else []
        datum=params[3]/.008 if width is None else (params[1]-width)/.008
        return np.r_[r/2.4,second_view,datum,(params[2]+.006)/.02,params[3]/.7,prior,
                     (point[:12]-model[:12])/np.tile([.06,.074,.025,.167,.216,1.2],2)]
    p0=np.r_[-439.,width or 32.,0.,.6 if width else 0.,model[:12]]
    out=least_squares(errors,p0,loss="soft_l1",f_scale=1.8)
    if not out.success:raise ValueError(out.message)
    return out.x


def results(p):
    a=p[4:10]
    b=p[10:]
    residuals=[*line_errors(p[:4],a),far_b(b,p[:4])]
    return dict(north_y_width_slope_rise_m=p[:4].round(4).tolist(),
                A=a.round(4).tolist(),B=b.round(4).tolist(),
                rms_pixels_by_face=[round(float(np.sqrt(np.mean(q*q))),3) for q in residuals],
                pole_distances_m=offsets(stereo(a,b)).round(3).tolist())


def report():
    model=entrance.estimate()
    rows=stereo()
    data=offsets(rows)
    return dict(tower_spacing_assumed_m=24.,
                local_xyz_and_ray_gap_m={k:q.round(3).tolist() for k,q in rows.items()},
                pole_distances_from_stripe_m=data.round(3).tolist(),
                median_m=round(float(np.median(data)),3),
                level_A=results(adjust(model)),
                rise_A={width:results(adjust(model,width)) for width in (20,22,24)},
                rise_AB=results(adjust(model,22,True)))


if __name__=="__main__":
    print(json.dumps(report(),ensure_ascii=False,indent=2))
