"""Two tilted perspectives of the science complex beyond the playing fields.

See notes/tech-01.md. The unrestrained facade fit puts the camera inside
the track-side seating. Infer the camera, the four elevations and the
courts together. All photo marks are measured before lens correction.
"""
from pathlib import Path
import sys
import json
import argparse

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from tech_frame import VIEWS,ROLLS,PLAN,HOOPS,CENTER
from photogates import assess
from lane_frame import to_field
from civic import xyz as pos
from geometry import read_model,rotate,AXIS,GRID,mapxy
from check import apply
from forumfit import project
from scipy.optimize import least_squares
import numpy as np

# C and D are the northern pair. x east, y north in the map axes.
# width, depth, central gap, shoulder of the site, base, pitch, head depth,
# horizontal onset, shift, red reveal width, vertical reveal.
INITIAL=[56.58,56.972,32.73,15.77,5.5,4.623,.912,.8,.5,.649,.66]
PRIOR=[1.34,1.68,1.424,.731,.63,.291,.19,.127,.069,.041,.058]
G=[-213.,183.,1.65,-36.,0.32,1448.,399.,463.,-.0051]
GP=[82.,81.,.41,16.,4.91,700.,67.,75.,.0145]
F=[-81.615,8.173,39.2,60.,-12.71,971.,960.,540.,.152]
FP=[6.,5.,6.9,18.,21.,229.,22.,20.,.176]


def corner(s,face,u,z,k=0.):
    w,d,g,y=s[:4]
    W=w+g*.5
    if face=='N':return (-g*.5-u,y+d+k,z)
    if face=='W':return (-W-k,y+d-u,z)
    if face=='S':return (-W+u,y-k,z)
    if face=='D':return (W-u,y+d+k,z)
    if face=='E':return (g*.5-k,y+d-u,z)
    raise KeyError(face)


def edges(s):
    w,d,g,y,b,h,t,a,k,l,o=s
    H=b+8*h
    return np.array([corner(s,'W',0,H),corner(s,'W',d,H),corner(s,'N',0,H),
           corner(s,'E',0,H),corner(s,'D',0,H),
           corner(s,'W',0,b),corner(s,'N',0,b),corner(s,'E',0,b),
           corner(s,'W',d,b),corner(s,'W',0,.063),corner(s,'E',0,.063)])
marks=[(466.8,141.7),(751,186),(254.3,208),(160.3,237.4),(39.6,274.4),
       (467,449),(254.4,455),(161,461),(753,455),(468,494),(161.,494)]


def dot(s,face,j,r,q='jamb'):
    w,d,g,y,b,h,t,a,k,l,o=s
    m=(d if face in ('W','E') else w)/19
    R=b+(8-r)*h
    return corner(s,face,m*(j+a+k*(r%2)+(l if q=='end' else 0.)),
              R if q in ('lintel','end') else R-t-(h*o if q=='knee' else 0.))

GC=[
    ('N',0,0,261.4,212),('N',4,0,300.4,201),('N',9,0,353.,184),('N',13,0,399.7,170),('N',17,0,451.1,154),
    ('W',0,0,480.6,151.5),('W',4,0,546.7,161.8),('W',8,0,609.,171.2),('W',12,0,667.4,180.),('W',17,0,736.1,191.5),
    ('W',0,1,489.6,190.),('W',6,1,587.,203.),('W',15,1,716.,219.9),
    ('W',0,3,491.,263.8),('W',6,3,588.1,273.2),('W',15,3,718.,283.7),
    ('W',0,6,484.8,375.7),('W',4,6,552.1,379.5),('W',7,6,599.3,380.3),
    ('W',0,7,493.4,413.5),('W',4,7,560.1,416.),('W',8,7,622.,416.7),
    ('D',0,0,44.8,277.),('D',8,0,92.4,258.6),('D',17,0,154.2,240.4)]
FC=[('W',17,0,1279.,379.),('W',16,0,1139.,419.),('W',15,0,1042.,449.),
    ('W',14,0,970.,469.),('W',13,0,921.,482.),('W',12,0,881.,494.),
    ('W',16,1,1169.,668.),('W',15,1,1048.,654.),('W',14,1,972.,644.),
    ('W',17,0,1283.,325.,'lintel'),('W',17,0,1426.,272.,'end'),
    ('W',16,0,1145.,375.,'lintel'),('W',15,0,1049.,409.,'lintel'),
    ('W',16,1,1174.,607.,'lintel'),('W',15,1,1059.,605.,'lintel'),
    ('W',16,1,1143.,853.,'knee'),
    ('S',0,0,1606.,396.),('S',1,0,1652.,470.),('S',2,0,1685.,523.),
    ('S',0,1,1646.,757.),('S',1,1,1685.,780.)]


def points(s,pairs):
    return np.array([dot(s,f,j,r,*opts) for f,j,r,x,y,*opts in pairs])


def drone(s):
    w,d,g,y,b,h,*_=s
    R=b+8*h
    return [corner(s,'W',d,R),corner(s,'W',0,R),corner(s,'W',d,R-h)]
DRONE=[(1556.,225.),(687.,537.),(1563.,616.)]


def pixel(c,xyz):
    return project(c[:8],xyz,trial=True,roll=c[-1])


def field(cam):
    u,v,z=pos(CENTER,*cam[:3]);x,y=rotate(u,v,-AXIS)
    return np.array(to_field(x,-y))


def track_constraint(cam):
    # Blue running surface in the foreground, toward the west of the oval.
    x,y=field(cam)
    return (x+42.86)/1.246

# Origin is the average of the six painted basketball circles.
MEASURED=np.array([(439.6,471.7),(530.7,423.1),(621.25,375.8),
                   (530.4,643.),(621.3,593.),(712.,545.5)])
CENTER2=np.array([1255.,1166.])


def fit_basket():
    p=np.r_[MEASURED[1:3]-MEASURED[:2],MEASURED[4:]-MEASURED[3:5]]
    angle=np.arctan2(-p[:,1].mean(),p[:,0].mean())
    ratio=56.416/338
    u=np.linalg.norm(p.mean(0))*ratio
    v=np.linalg.norm((MEASURED[3:]-MEASURED[:3]).mean(0))*ratio
    x,y=(MEASURED.mean(0)-CENTER2)*[ratio,-ratio]
    return np.array([x,y,angle,u,v])


def ball(s,x,y,z):
    a,b,q,u,v=s
    return (a+x*np.cos(q)-y*np.sin(q),b+x*np.sin(q)+y*np.cos(q),z)


def stations(p):
    a,b,q,u,v=p
    loc=[]
    for j in (1,-1):
        for i in (-1,0,1):
            for k in (-1,1):
                loc.append(ball(p,i*u,j*v*.5+k*13.036,3.494))
    for x,y in ((u*1.5+.85,v+15.43),(u*1.5+.85,-v-.431),(u*1.5+.85,v+.23)):
        loc.append(ball(p,x,y,-.022))
    for i in (0,1):loc.append(ball(p,u*i,v*.5,-.018))
    loc.append(ball(p,u,-v*.5,-.018))
    return np.array(loc)


FPADS=[(5,202.,807.),(4,267.,873.),(11,279.,885.),(10,378.,993.),
       (12,245.,795.),(13,496.,1015.),(16,220.,862.)]
GPADS=[(5,110.,466.),(4,267.,466.),(11,296.,466.),(10,405.,467.)]


def solve(*,free=False):
    orig=np.r_[G,F,INITIAL,fit_basket()];noise=np.r_[GP,FP,PRIOR,3.1,3.1,.043,.57,.93]
    def err(x):
        g,f,s=x[:9],x[9:18],x[18:29]
        balls=stations(x[29:])
        def bnodes(c,val):
            xy=pixel(c,balls[[row[0] for row in val]])
            return (xy-np.asarray(val)[:,1:]).ravel()
        eg=pixel(g,edges(s))-marks
        ef=pixel(f,drone(s))-DRONE
        common=np.r_[(eg/np.repeat([1.233,3.9,7.],[5,4,2])[:,None]).ravel(),
                ((pixel(g,points(s,GC))-[r[3:5] for r in GC])/1.83).ravel(),
                (ef/np.array([[3.,3.],[4.,4.],[5.,5.]])).ravel(),
                ((pixel(f,points(s,FC))-[r[3:5] for r in FC])/7.).ravel(),
                (x-orig)/noise]
        return common if free else np.r_[common,track_constraint(g),bnodes(g,GPADS)/5.4,bnodes(f,FPADS)/9.4]
    return least_squares(err,orig,max_nfev=400).x


# Lower window courses, folded sills, centre mark, boards and the return
# at the south corner are checked AFTER fitting. Index rows from the roof.
GN=[
 ('N',0,2,262.,273.),('N',2,2,280.7,269.),('N',4,2,301.1,264.2),
 ('N',6,2,321.2,259.),('N',8,2,342.9,254.),('N',10,2,365.2,249.),
 ('N',12,2,388.6,243.),('N',14,2,413.5,237.),('N',16,2,439.1,231.),
 ('N',6,5,327.6,358.),('N',8,5,349.6,355.),('N',10,5,372.3,352.7),
 ('N',12,5,396.3,349.8),('N',14,5,421.3,346.7),('N',16,5,447.7,343.6),
 ('W',0,2,482.,226.),('W',2,2,515.8,230.),('W',4,2,548.4,234.),
 ('W',6,2,580.,237.5),('W',8,2,610.6,241.),('W',10,2,640.4,245.),
 ('W',12,2,669.3,248.),('W',14,2,697.6,251.8),('W',16,2,725.,255.),
 ('W',0,4,483.3,302.),('W',2,4,517.1,304.),('W',4,4,549.9,307.),
 ('W',6,4,581.8,309.8),('W',8,4,612.4,312.5),
 ('D',0,1,47.2,300.),('D',2,1,58.5,297.),('D',4,1,70.4,294.1),
 ('D',6,1,83.,290.7),('D',8,1,95.4,287.4),('D',10,1,108.5,284.),
 ('D',12,1,122.2,280.),('D',14,1,136.2,276.),('D',16,1,150.3,272.)]
FN=[
 ('W',15,1,1021.,800.,'knee'),('W',14,1,943.,767.,'knee'),
 ('W',13,1,884.,741.,'knee'),('W',12,1,844.,722.,'knee'),
 ('W',11,1,808.,707.,'knee'),('W',10,1,784.,694.,'knee'),
 ('W',16,1,1294.,611.,'end'),('W',15,1,1130.,605.,'end'),
 ('W',13,1,916.,638.),('W',12,1,865.,632.),
 ('W',16,2,1057.,947.),('W',15,2,963.,882.),('W',14,2,894.,838.),
 ('W',13,2,848.,804.),('S',3,0,1712.,564.),('S',4,0,1734.,592.)]
GEXTRA=[(2,423.,465.),(3,287.,458.),(9,447.,465.)]
FEXTRA=[(9,4.,923.),(14,281.,827.),(17,311.,976.)]


def forecourt(model):
    """Check the real tread solids and a second, independent height estimate.

    The ground-storey break and the higher terrace are different levels.
    Pick the lower edge of the glazed corner in G18. The last two points
    are poorly constrained along the flank and partly hidden by planting.
    """
    meta,read=read_model(model)
    lookup={p['key']:p for p in meta['parts']}
    labels=[m[0] for m in meta['materials']]
    v,f,ma,poses=read(lookup['tech_platform'])
    t=v[f[ma==labels.index('step')]]
    lo=t.min(1)
    hi=t.max(1)
    normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    tread=(normal[:,2]>0)&(lo[:,0]<-5.)&(hi[:,0]>5.)
    tread&=(hi[:,1]-lo[:,1]<.6)&(hi[:,1]-lo[:,1]>.21)
    steps=t[tread]
    steps=steps[np.argsort(-steps[:,:,1].mean(1))]
    start,end=steps[:,:,1].max(1),steps[:,:,1].min(1)
    pads=v[f[ma==labels.index('walk')]]
    pad=pads[pads[:,:,1].min(1)>104.]
    rise=np.diff(np.r_[pad[:,:,2].max(),steps[:,0,2]])
    cuts=np.where(end[:-1]-start[1:]>.61)[0]+1
    def span(a):return [round(float(x),5) for x in (a.min(),a.max())]
    # Separate from training and validation. This is a residual check on
    # the elevation decision, not out-of-sample accuracy.
    g=[*VIEWS[0][-1],ROLLS[0]]
    _,d,gap,y0,b,*_=PLAN
    y=y0+d
    edge=[(33.292,y+.474,434.7),(gap*.5,y,432.8),
          (gap*.5+.415,y-7.953,430.2),(gap*.5+.415,y-15.523,426.69)]
    def dh(h):
        return pixel(g,[(x,y,h[0]) for x,y,z in edge])[:,1]-[z for x,y,z in edge]
    est=float(least_squares(dh,[10.]).x[0])
    top=float(steps[-1,0,2])
    def rms(h):return round(float(np.sqrt(np.mean(dh([h])**2))),3)
    # The flags are between the track and the ball courts. Recover the three
    # upper rings and the lower base from the corresponding uninstanced part.
    v,f,ma,p=read(lookup['lane_flags'])
    head=v[np.unique(f[ma==labels.index('pearl')])]
    tips=[]
    for q in np.split(head[np.argsort(head[:,0])],3):
        q=q[q[:,2]>.5]
        tips.append((float(q[:,0].mean()),float(q[:,1].mean()),float(q[:,2].max())))
    u,v0=mapxy(*CENTER)
    poles=apply(np.array(tips),p[0])
    screen=pixel(g,[(*rotate(xx-u,yy-v0,-GRID),zz) for xx,yy,zz in poles])
    errors=screen-[(293.,321.4),(273.7,315.2),(253.3,321.8)]
    foot=v[np.unique(f[ma==labels.index('slate')])]
    from athletics import RIM,SEMI
    rim=-foot[:,1].max()-RIM-SEMI
    v,f,ma,q=read(lookup['east_basketball'])
    corners=apply(foot,p[0])
    back=q[0]
    pos=[rotate(x-back[0],y-back[1],-back[3])[1] for x,y,z in corners]
    return dict(flights=list(map(len,np.split(steps,cuts))),riser_m=span(rise),
                tread_m=span(start-end),landings_m=span(end[cuts-1]-start[cuts]),
                deck_m=round(top,4),estimate_m=round(est,4),old_y_rms_px=rms(b),
                deck_y_rms_px=rms(top),poles_px=np.round(screen,2).tolist(),
                pole_rms_px=round(float(np.sqrt((errors**2).sum()/3)),3),
                rim_margin_m=round(float(rim),4),fence_margin_m=round(float(min(pos)-v[:,1].max()),4))


def run(model,*,tool=None,out=None,spp=4):
    sol=solve()
    free=solve(free=True)
    cameras=[];base=[];other=[]
    for i,item in enumerate(VIEWS):
        p=np.r_[item[-1],ROLLS[i]]
        assert np.allclose(p,sol[9*i:9*i+9],atol=.00002,rtol=.0)
        cameras.extend(item[-1])
    assert np.allclose(np.r_[PLAN,HOOPS],sol[18:],atol=.00002,rtol=.0)
    def aperture(r):
        face,j,k,x,y,*a=r
        name=f'{face}.{k}.{j}.'+(a[0] if a else 'jamb')
        return name,'tech_d' if face=='D' else 'tech_c',dot(PLAN,face,j,k,*a),(x,y)
    def yard(rows):
        loc=stations(HOOPS)
        return [(f'court.{k}','east_basketball',tuple(loc[k]),(u,v)) for k,u,v in rows]
    for i,(p,obs,windows,check,pads,extra) in enumerate((
            (edges(PLAN),marks,GC,GN,GPADS,GEXTRA),
            (drone(PLAN),DRONE,FC,FN,FPADS,FEXTRA))):
        controls=[]
        for j,(point,pixel_xy) in enumerate(zip(p,obs,strict=True)):
            code='tech_d' if not i and j in (3,4,7,10) else 'tech_c'
            controls.append((f'corner.{j}',code,tuple(point),pixel_xy))
        base.append(controls+list(map(aperture,windows))+yard(pads))
        other.append(list(map(aperture,check))+yard(extra))
    if tool:
        if out is None:raise ValueError('missing image directory')
        out.mkdir(parents=True,exist_ok=False)
    report=assess(model,VIEWS,np.asarray(cameras),base,other,CENTER,pad=.146,
                  out=out,tool=tool,spp=spp,rolls=ROLLS)
    return dict(facade_only=dict(parameters=free.tolist(),field_xy=field(free[:9]).tolist()),
                court_prior=fit_basket().tolist(),field_xy=field(sol[:9]).tolist(),
                shape=sol[18:].tolist(),height_m=round(PLAN[4]+8*PLAN[5],4),
                forecourt=forecourt(model),photo=report)


def validate(r):
    assert -46.26<r['field_xy'][0]<-36.5
    assert r['facade_only']['field_xy'][0]<-50.
    q=r['forecourt']
    assert q['flights']==[14,14,14,15,15]
    assert .15<q['riser_m'][0]<=q['riser_m'][1]<.17 and q['tread_m'][0]>.29
    assert q['landings_m'][0]>1.4 and abs(q['deck_m']-q['estimate_m'])<.12
    assert q['deck_y_rms_px']<3.6 and q['old_y_rms_px']>22.
    assert q['rim_margin_m']>.33 and q['fence_margin_m']>1.61
    assert q['pole_rms_px']<4.
    for j,row in enumerate(r['photo'].values()):
        assert row['fit']['count']==[40,31][j]
        assert row['other']['count']==[41,19][j]
        assert max(p['snap_m'] for p in row['rows'])<.021
        assert row['fit']['rms_px']<[4.,7.][j]
        assert row['other']['rms_px']<[3.,8.][j]


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--tool',type=Path)
    ap.add_argument('--images',type=Path)
    ap.add_argument('--spp',type=int,default=4)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    report=run(args.model,tool=args.tool,out=args.images,spp=args.spp)
    if args.output:
        with args.output.open('x') as f:json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(report['height_m'],report['field_xy'])
    if args.strict:validate(report)
