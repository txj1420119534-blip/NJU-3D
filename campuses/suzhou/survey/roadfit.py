"""Mountain drive beside Nanyong. Three receding gables and three road lines.

The printed elevations are measurements of the A31 raster relative to a
storey, not survey heights. Solve normal distances to observed line segments,
not the distances between arbitrary endpoints on receding lines. Local d=-y.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from photogates import assess,command
from geometry import AXIS,read_model
from check import apply

# Right of frame: ends of the silver kerb, the asymmetric lane separator
# and the white edge alongside the trees. Pixel readings, A12 at 1080 x 742.
LINES=(
    [(94,569),(56,602),(1,647)],
    [(124,569),(240,614),(395,675),(564,740)],
    [(145,569),(369,614),(503,644),(942,738)])
EXTRA=([(77,585),(24,627)],[(337,652),(468,704)],[(213,582),(635,670)])
GABLES=[('coping_'+str(i+1),'mountain_balconies',(-52.96,-d,23.94),list(uv),[1.7,2.45])
        for i,(d,uv) in enumerate([(22.37,(292,419)),(58.37,(419,363)),(94.37,(711,232))])]
GABLES.append(('sill','mountain_balconies',(-52.96,-94.37,9.45),[711,444],[3.8,7.4]))
# A28, M1, M2 and the OSM centre at d=108. There is also a separate path.
# These low-resolution traces share alignment error. Use one weak prior.
MAP_X={'A28':-87.52,'M1':-88.71,'M2':-84.96,'OSM':-87.10}
START=np.array([-85.,-109.,1.54,43.,0.,500.,540.,558.,
                np.median(list(MAP_X.values())),.131,3.17,2.117])
WEIGHTS=np.array([3.,7.,.18,10.,.096,100.,17.,21.,1.81,.04,.178,.23])
DRIVE_Z=-.043


def error_lines(p,samples):
    x,t,w,b=p[8:]
    out=[]
    for offset,z,marks in zip((-w,w-b,w),(DRIVE_Z,DRIVE_Z+.006,DRIVE_Z),samples):
        distance=offset*np.hypot(1.,t)
        a,c=project(p[:8],[(x-(d-108)*t+distance,-d,z) for d in (89.,46.)])
        u,v=(c-a)/np.linalg.norm(c-a)
        out.extend((np.array(marks)-a)@np.array([-v,u]))
    return np.array(out)


def solve(start=START):
    def err(p):
        rows=[(p-start)/WEIGHTS,error_lines(p,LINES)/1.7]
        for name,part,q,mark,scale in GABLES:
            rows.append((project(p[:8],[q])[0]-mark)/scale)
        return np.concatenate(rows)
    res=least_squares(err,start)
    assert res.success
    return res.x.round(5)



def strip_error(model,*,pose=None,key='RoadA12',samples=None,roll=0.,limit=(15.9,124.1),bend=False):
    """Measure finite strips after road smoothing, grade and serialisation.

    Use actual kerb/asphalt junctions and the centre of the white lane. The
    control and held rows on the same three lines are not independent views.
    """
    from road_frame import A12,HALF,SIDE,T,X108
    if pose is None:pose=A12
    controls,extra=(LINES,EXTRA) if samples is None else samples
    from geometry import wing
    from visibility import hits
    data,read=read_model(model)
    p=next(p for p in data['parts'] if p['key']=='link_east_inner')
    v,f,ma,tr=read(p)
    V=apply(apply(v,tr[0]),(0.,0.,0.,-AXIS,1.))
    mat={m[0]:i for i,m in enumerate(data['materials'])}
    asphalt=V[f[ma==mat['asphalt']]]
    paint=V[f[ma==mat['line']]]
    def narrow(v,x):
        # Restrict to the uncurved section, not to a projected image crop.
        a,b=v[:,:2].T
        return (b>=-limit[1])&(b<=-limit[0])&(np.abs(a-X108-T*(b+108)-x*np.hypot(1.,T))<.003)
    left=asphalt[:,2]
    right=asphalt[:,0]
    centre=(paint[:,0]+paint[:,3])/2
    rows=[]
    targets=[]
    if bend:
        # Each station in transport.Network.add contains two asphalt
        # half-width faces, followed by the centre and two edge stripes.
        # The west and east edges go around the northern bend. A12 is
        # still tested against just the original long straight segment.
        assert len(asphalt)%2==0 and len(paint)==3*len(asphalt)//2
        # Both ends of the west half. The start of the section at the
        # new Huqiu cut is no longer the end of a preceding strip.
        west=asphalt[1::2]
        left=np.unique(west[:,[2,3]].reshape(-1,3),axis=0)
        left=left[left[:,1].argsort()]
        right,centre=right[::2],centre[::3]
    for i,(xyz,x) in enumerate([(left,-HALF),(centre,HALF-SIDE),(right,HALF)]):
        if bend:
            A=xyz[(xyz[:,1]>=-limit[1])&(xyz[:,1]<=-limit[0])&(xyz[:,0]<-61.)]
            assert np.max(np.linalg.norm(np.diff(A,axis=0),axis=1))<4.18
        else:
            A=xyz[narrow(xyz,x)]
        assert len(A)>=18,(i,len(A))
        A=A[A[:,1].argsort()]
        h=np.deg2rad(pose[3])
        look=np.array([np.cos(h),np.sin(h),np.tan(np.deg2rad(pose[4]))])
        # The three edges meet the camera plane at different world y's.
        A=A[((A-pose[:3])@look)>.01]
        B=project(pose,A,roll=roll)
        for fit,marks in [(True,controls[i]),(False,extra[i])]:
            for mark in marks:
                D=B[1:]-B[:-1]
                t=((mark-B[:-1])*D).sum(1)/np.maximum((D*D).sum(1),1.e-9)
                t=np.clip(t,0.,1.)
                points=B[:-1]+t[:,None]*D
                j=int(np.linalg.norm(points-mark,axis=1).argmin())
                a,b=A[j],A[j+1]
                # Undo perspective interpolation for occluder tests.
                da,db=([a,b]-np.array(pose[:3]))@look
                target=a+(b-a)*t[j]*da/((1-t[j])*db+t[j]*da)
                targets.append((*wing(*target[:2]),target[2]))
                assert np.linalg.norm(project(pose,[target],roll=roll)[0]-points[j])<.001
                rows.append(dict(feature=['west','stripe','east'][i],fit=fit,mark=mark,
                                 nearest=points[j].round(3).tolist(),
                                 error_px=round(float(np.linalg.norm(points[j]-mark)),3)))
    for row,sight in zip(rows,hits(data,read,data['cameras'][key]['eye'],targets,pad=.035),strict=True):
        row['sight']=sight
    from photogates import summarise
    return dict(fit=summarise([r for r in rows if r['fit']]),
                extra=summarise([r for r in rows if not r['fit']]),rows=rows)


def run(model,out=None,tool=None,spp=4):
    from road_frame import A12,GATES,X108,T,HALF,SIDE,RETURN,line
    from southwest import SCREEN
    p=solve()
    assert np.allclose(p,[*A12,X108,T,HALF,SIDE],atol=.00001,rtol=0.)
    # Features shaped using the same image are recorded as adjustments.
    controls=[*GABLES,
        ('fold','mountain_screen',(*RETURN,SCREEN[-1]-.203),[1040,289]),
        ('outer_lamp','mountain_lamp',(*line(97.34,3.978),4.71),[364,445]),
        ('inner_lamp','mountain_lamp',(*line(71.06,3.978),4.71),[217,509]),
        ('bulb','mountain_lamp',(*line(97.26,3.362),4.80),[342,437]),
        ('eave','mountain_low',(-69.038,-97.4,3.044),[601,522]),
        ('red_end','mountain_cheeks',(-63.573,-100.611,6.838),[722,443])]
    held=[('glass_top','nanyong_glass',(-34.68,-94.2,23.847),[793,314]),
          ('lower_gap','nanyong_glass',(-34.68,-94.2,9.737),[796,470]),
          ('glazing','mountain_low',(-71.498,-85.22,3.044),[395,532])]
    meta,_=read_model(model)
    opal=next(i for i,row in enumerate(meta['materials']) if row[0]=='opal')
    def lamp(v,f,ma):
        # Mark is the centroid of the glowing panel.
        return np.vstack([v,v[np.unique(f[ma==opal])].mean(0)])
    scene=assess(model,GATES,p,[controls],[held],None,pad=.235,out=out,tool=tool,
                 spp=spp,features={'mountain_lamp':lamp})
    for row in scene['A12']['rows']:
        if row['snap_m']>.18:
            raise ValueError(('check part and feature assignment',row['feature'],row['snap_m']))
    lines=strip_error(model)
    print('mesh lines',lines['fit'],lines['extra'])
    return dict(geometry=p.tolist(),guide_m=MAP_X,
                delta_x_m={k:round(X108-x,3) for k,x in MAP_X.items()},
                nominal_width_m=round(2*HALF,4),view=scene,lines=lines)


if __name__=='__main__':command(run)
