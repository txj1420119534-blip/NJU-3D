"""Joint schematic/photo estimate for Yuanhe, then test on actual meshes.

All image coordinates are manual architectural observations. Neither maps nor
photographs are required for an offline rebuild. Screen content is ignored.
No survey precision or rectilinear calibration is presumed for the FPV video.
"""
import argparse
import json
from math import cos, radians, sin, tan
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus'),str(HERE.parent/'film')]
from geometry import wing, read_model, AXIS
from visibility import hits

# The M2 raster is rendered at 200 dpi. Wenzheng endpoints (1197,1190)
# and (1481,1012) relative to a crop at (6280,410). The A29 drawing gives
# u=150..285 at v=38, with a scale of 0.385 m/pixel.
def plan():
    east=np.array([284.,-178.])/51.975
    B=np.array([east,[east[1],-east[0]]]).T
    origin=np.array([1481,1012])-B@[28.875,134.365]
    def grid(*p):
        return np.linalg.solve(B,np.array(p)-origin)
    def fit(pixels):
        xy=(np.array(pixels)-[595.,1540.])/[7.,-7.]
        x,y,c=np.linalg.lstsq(np.c_[2*xy,np.ones(len(xy))],(xy**2).sum(1),rcond=None)[0]
        r=float(np.sqrt(x*x+y*y+c))
        d=np.linalg.norm(xy-[x,y],axis=1)-r
        return dict(centre=[round(x,3),round(y,3)],radius=round(r,3),
                    radial_rms_m=round(float(np.sqrt(np.mean(d*d))),3),n=len(xy))
    # 7 px/m orthogonal study, top left (-85,220). Do not fit to label centres.
    west=list(zip([176,169,164,159,155,152,150,149,148,149,149,151,154,157,161,
                   166,172,179,187,195,205,216],range(340,761,20)))+[(226,779),(267,163)]
    return dict(m2_crop_origin_px=origin.round(3).tolist(),basis_px_m=B.round(4).tolist(),
        court_reference=grid(1085,1081).round(3).tolist(),
        wenzheng_arcade=[grid(*p).round(3).tolist() for p in [(1282,1328),(1567,1150)]],
        outer=fit([(390,319),(443,331),(484,361),(507,402),(507,465),(471,519),
                   (414,548),(369,548),(313,516),(278,468),(275,405),(322,343)]),
        inner=fit([(391,344),(485,436),(391,526),(297,440)]),west=fit(west),
        east=fit([(587,210),(641,260),(672,310),(694,367),(701,440),(699,502)]))


def radial(a,d,z):
    a=radians(a)
    return [d*cos(a),d*sin(a),z]


def project(camera,points,*,trial=False,roll=0.):
    x,y,z,az,el,f,u,v=camera
    look=np.array(radial(az,1,tan(radians(el))))*cos(radians(el))
    right=np.array(radial(az-90,1,0))
    up=np.cross(right,look)
    if roll:
        right,up=right*cos(roll)+up*sin(roll),up*cos(roll)-right*sin(roll)
    rel=np.array(points)-[x,y,z]
    if not trial:assert (rel@look>0).all()
    return [u,v]+(rel@np.array([right,-up]).T)*f/(rel@look[:,None])


# The priors stabilise height, gate and heading when a background edge can
# move behind a near edge. These are weights, not reported uncertainties.
INITIAL=np.array([-3,9,1.55,-94,18.,380,399.5,266.5,2,-21,18,95,-16,435.,473.5,266.5,
                  128.,235.,207.,164.,13.,13.85,3.26,15.5,5.23,11.71,2.68,-83,52.,
                  6.8,4.27,57.,7.56,14.9,1.1])
WEIGHT=np.array([4,2.6,.32,15,15,72,6,7,3,7,4,10,9,88,6,6,
                 5,4,8,8,.47,1.6,.48,1.71,.58,1.38,.22,2.,1.6,.41,.45,5,1.6,.39,.14])
ORDER=['north_lip','south_lip','south_LED','north_LED','radius','upper','lower',
       'cap','LED_base','LED_top','seat_height','seat_south','seat_north','first_row',
       'canopy','east_tip_angle','east_tip_height','backing','trim_width']
VIEWS=[('G16','ForumPhoto',799,533),('F49','ForumFlight',947,533)]


def pairs(shape):
    a,b,d,e,r,h,z,c,lo,hi,t,i,k,R,C,m,H,w,L=shape
    wall='yuanhe_wall'
    led='yuanhe_panel'
    steps='yuanhe_seats'
    gallery='yuanhe_gallery'
    p=radial
    # The two distant Tianshu corners start on the eave envelope and are
    # queried on actual glass vertices in the verification stage.
    return [
      [('lip_top',wall,p(b,r,h),(431,208),4),
       ('lip_bottom',wall,p(b,r,z),(430,375),5),
       ('recess','yuanhe_windows',p(b-5.5,w,c),(459,204),7),
       ('base',wall,p(b-6.,w,.06),(468,430),6),
       ('south_LED_low',led,p(d,r-.05,lo),(537,318),5),
       ('south_LED_high',led,p(d,r-.05,hi),(537,218),5),
       ('north_LED_low',led,p(e,r-.05,lo),(752,249),5),
       ('north_LED_high',led,p(e,r-.05,hi),(697,57),5),
       ('inner_row',steps,p(i,R,.06),(297,430),6),
       ('upper_row',steps,p(i,12.3,t),(326,378),5),
       ('end_wall',steps,p(i,12.3,.06),(327,423),6),
       ('eave_east',gallery,p(i,13.3,C),(321,350),6),
       ('eave_west',gallery,p(b,13.3,C),(426,353),6),
       ('distant_east','tianshu_pleats',[8.7,-61.15,23.17],(322,300),12),
       ('distant_middle','tianshu_pleats',[-4.4,-61.15,23.17],(395,304),12),
       ('wenzheng_nw','wenzheng_bays',[5.9,-23.63,12.78],(271,284),12)],
      [('near_tip',wall,p(b,r,h),(199,456),5),
       ('near_trim',wall,p(b,r+L,h),(164,475),5),
       ('far_tip',wall,p(a,r,h),(403,277),4),
       ('far_trim',wall,p(a,r,z),(415,423),4),
       ('far_base',wall,p(a+4.5,w,.06),(398,457),5),
       ('south_LED',led,p(d,r-.05,hi),(172,441),10),
       ('north_LED_high',led,p(e,r-.05,hi),(306,337),5),
       ('north_LED_low',led,p(e,r-.05,lo),(315,416),5),
       ('rim_inner',gallery,p(90,13.25,C),(475,395),(39,7)),
       ('rim_outer',gallery,p(90,16.19,C),(475,377),(39,7)),
       ('rim_floor','yuanhe',p(90,14.8,.1),(475,449),(39,7)),
       ('lowest_step',steps,p(k,R,.06),(523,517),12),
       ('parapet',steps,p(k,12.3,t+.53),(562,425),12),
       ('east_roof','yuanhe_fan',p(m,16.2,H),(625,376),7)]]


def loss(p):
    errors=list((p-INITIAL)/WEIGHT)
    for cam,points in zip([p[:8],p[8:16]],pairs(p[16:])):
        _,_,xyz,uv,sigma=zip(*points)
        weights=np.array([t if isinstance(t,tuple) else [t,t] for t in sigma])
        errors.extend(((project(cam,xyz,trial=True)-uv)/weights).ravel())
    return errors


def render(tool,model,data,out,name,camera,w,h,spp):
    from frame import prepare
    from PIL import Image
    layout=out/(name+'.layout')
    dest=out/(name+'.camera')
    prepare(model,layout,data)
    with dest.open('x') as f:
        print(*camera['eye'],*camera['target'],camera['lens'],0,*camera['offset'],
              camera.get('roll',0.),file=f)
    with (out/(name+'.log')).open('x') as f:
        q=subprocess.run([tool,model/'mesh.bin',layout,dest,str(w),str(h),str(spp),
                          '2','1','1','1'],stdout=subprocess.PIPE,stderr=f,check=True)
    assert len(q.stdout)==w*h*3
    Image.frombytes('RGB',(w,h),q.stdout).save(out/(name+'.png'))


def far_rim(v,centre,azimuth,radius,height):
    # In a roll-free image the far extremum in v of a level circle is in
    # the camera's vertical plane. Interpolate its real chord there. A
    # nearest-XYZ query near the middle of the canopy can jump to a paving
    # seam when details are added. The three curves are identified separately.
    delta=v-centre
    points=delta[(abs(np.linalg.norm(delta[:,:2],axis=1)-radius)<.003)
                 & (abs(v[:,2]-height)<.0005)]
    f=np.array(radial(azimuth,1.,0.))
    right=np.array(radial(azimuth-90.,1.,0.))
    points=points[points@f>.96*radius]
    d=points@right
    left=points[d<0][np.argmax(d[d<0])]
    rightmost=points[d>=0][np.argmin(d[d>=0])]
    t=(-left@right)/((rightmost-left)@right)
    assert 0<=t<=1 and np.linalg.norm(rightmost-left)<1.27
    return centre+left+t*(rightmost-left)


def verify(model,out,tool=None,spp=6):
    meta,read=read_model(model)
    solution=least_squares(loss,INITIAL,loss='soft_l1')
    assert solution.success
    fit=solution.x
    parts={p['key']:p for p in meta['parts']}
    report=dict(plan=plan(),inferred=dict(zip(ORDER,fit[16:].round(3).tolist())),views={})
    center=np.array([-29.,158.,0.])
    for idx,(name,key,w,h) in enumerate(VIEWS):
        cam=meta['cameras'][key]
        pos=fit[idx*8:idx*8+8].round(3)
        x,y,z,az,el,fx,cx,cy=pos
        eye=(*wing(x+center[0],y+center[1]),z)
        assert np.allclose(eye,cam['eye'],atol=.002)
        assert abs(cam['lens']*w/36-fx)<.002
        assert np.allclose([w*.5+cam['offset'][0]*w,h*.5+cam['offset'][1]*w],[cx,cy],atol=.002)
        direction=np.subtract(cam['target'],cam['eye'])
        assert np.allclose(direction/np.linalg.norm(direction[:2]),
                           [*wing(cos(radians(az)),sin(radians(az))),tan(radians(el))],atol=.0001)
        rows=[]
        points=[]
        for feature,k,q,uv,_ in pairs(fit[16:])[idx]:
            v,_,_,tr=read(parts[k])
            assert np.allclose(tr,[[0.,0.,0.,AXIS,1.]])
            # Use the actual north glass return, behind the eave in plan.
            if k=='tianshu_pleats':
                q[1]=86.68-center[1]
            if k=='wenzheng_bays':
                # Visible outer corner of the north flashing rather than the
                # centreline through the masonry used in the initial fit.
                q[1]=134.865-center[1]
                q[2]=13.14
            first=v[np.argmin(np.linalg.norm(v-center-q,axis=1))].astype(float)
            rims={'rim_inner':(13.25,4.58),'rim_outer':(16.407,4.58),
                  'rim_floor':(13.183,.058)}
            v0=far_rim(v,center,az,*rims[feature]) if feature in rims else first
            px=project(pos,[v0-center])[0]
            points.append((*wing(*v0[:2]),v0[2]))
            rows.append(dict(feature=feature,part=k,xyz=v0.round(3).tolist(),mark=uv,
                             px=px.round(2).tolist(),error_px=round(float(np.linalg.norm(px-uv)),3)))
            if feature in rims:
                uv0=project(pos,[first-center])[0]
                rows[-1]['old_vertex_rule']=dict(xyz=first.round(3).tolist(),px=uv0.round(2).tolist(),
                    error_px=round(float(np.linalg.norm(uv0-uv)),3))
        for row,hit in zip(rows,hits(meta,read,eye,points,pad=.43)):
            row['sight']=hit
        errors=np.array([r['error_px'] for r in rows])
        result=dict(width=w,height=h,camera=key,eye=cam['eye'],fit=pos.tolist(),
                    rms_px=round(float(np.sqrt(np.mean(errors**2))),3),max_px=float(errors.max()),
                    count=len(rows),blocked=sum(r['sight']['blocked'] for r in rows),rows=rows)
        report['views'][name]=result
        print(name,result['rms_px'],result['max_px'],
              [(r['feature'],r['sight']['part']) for r in rows if r['sight']['blocked']])
        if tool:render(tool,model,meta,out,name,cam,w,h,spp)
    with (out/'forum.json').open('x') as f:
        json.dump(report,f,indent=2)
        f.write('\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--tool',type=Path)
    ap.add_argument('--samples',type=int,default=6)
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    verify(args.model,args.out,args.tool,args.samples)
