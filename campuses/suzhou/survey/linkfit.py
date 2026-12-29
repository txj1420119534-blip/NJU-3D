"""Two transverse bridges, tested in plan and in opposite views of the ridge.

No image reads. All coordinates are small sets of manual observations on
the public sources listed in notes/crossings-01.md. Trial floor labels are
one-based. Testing occlusion on the triangles is separate from the fit.
"""
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from photogates import assess,command,summarise
from link_frame import VIEWS,NORTH,SOUTH,LEFT,RIGHT,HALF,SOFFIT,PARAPET,REVEAL,PITCH
from ren_frame import east,ANGLE
from ren import REN
from geometry import rotate


def align(world,img,marks):
    """Similarity in x,d, with d=-y. The bridge endpoints are withheld."""
    A=np.vstack([[[x,d,1,0],[d,-x,0,1]] for x,d in world])
    a,b,u,v=np.linalg.lstsq(A,np.array(img).ravel(),rcond=None)[0]
    M=np.array([[a,b],[-b,a]])
    def local(uv):
        return np.linalg.solve(M,(np.asarray(uv)-[u,v]).T).T
    delta=local(img)-world
    ends=local(marks)
    stations=ends[:,1].reshape(-1,2).mean(1)
    return dict(origin=[round(u,3),round(v,3)],px_m=round(np.hypot(a,b),4),
                angle=round(np.degrees(np.arctan2(b,a)),3),
                corners=len(world),fit_m=round(np.sqrt((delta**2).sum(1).mean()),3),
                ends_m=ends.round(3).tolist(),station_m=stations.round(3).tolist(),
                model_minus_guide=([NORTH,SOUTH]-stations).round(3).tolist())


def surveys():
    # A28 at native 515 by 631. M2 is measured on the 929 px resampling
    # of x=0..1120,y=0..947 in the crop starting at (7750,2320).
    a_world=[(-13.25,4.2),(-13.25,130.2),(-49.25,22.2),(-49.25,58.2),(-49.25,76.2),
             (-31.25,22.2),(-31.25,76.2),(59.7,22.),(59.7,76.),(59.7,94.),
             (59.7,148.),(18.2,148.),(18.2,130.),(42.,58.),(42.,112.)]
    a_img=[(229.1,295.1),(348.5,488.6),(186.7,366.4),(221.,420.4),(235.,443.7),
           (216.6,347.8),(265.5,424.7),(356.7,253.6),(410.7,335.6),(428.,360.4),
           (480.4,447.5),(416.4,486.),(397.4,458.5),(357.7,329.),(412.,412.1)]
    g_world=[(-49.25,58),(-31.25,58),(-31.25,76),(-49.25,76),(-49.25,94),
             (-31.25,94),(-31.25,112),(-49.25,112),(-49.25,130),(-13.25,130),
             (59.7,76),(18.2,76),(18.2,94),(59.7,94),(18.2,148),(59.7,148)]
    g_img=[(107,365),(195,308),(246,391),(150,440),(216,531),(297,481),
           (346,551),(257,609),(312,689),(494,578),(672,130),(471,253),
           (516,317),(714,198),(661,591),(882,455)]
    return dict(A28=align(a_world,a_img,[(265.8,354.4),(302.7,331.2),(332.2,462.8),(369.8,440.)]),
                M2=align(g_world,g_img,[(243,169),(352,105),(446,495),(554,427)]))


def observations(which,levels):
    low=[5.25+4.27*(floor-2)-SOFFIT for floor in levels]
    high=[q+PARAPET+SOFFIT for q in low]
    rows=[]
    def put(key,xyz,mark,sigma=2.5,used=True):
        part='nanyong_windows' if key in ('coping','return') else 'ridge_links'
        rows.append((key+str(len(rows)+1),part,xyz,mark,sigma,used))
    if which==0:
        for i,(d,u,v,U,V) in enumerate([(NORTH,420,625,565,654),(SOUTH,212,396,762,516)]):
            for x,o in [(LEFT,u),(RIGHT,U)]:
                for z,y in ((low[i],V),(high[i],v)):
                    put('end',(x,-d-HALF,z),(o,y),2.55 if i else 3,i==1 or x<0)
        put('inside',(LEFT,-SOUTH+HALF,low[1]),(251,544),3.1,False)
        # Secondary check on the front rhythm after choosing the 16 divisions.
        for k,target in [(1,257),(2,291),(5,393),(8,494),(11,595),(14,697),(15,731)]:
            put('mullion',(LEFT+REVEAL+PITCH*k,-SOUTH-HALF,high[1]-.015),(target,396),2.8,False)
    else:
        for x,y,u in [(59.7,-22.,146),(20.83,-22.,412),(-13.25,-4.2,654)]:
            put('coping',(x,y,23.94),(u,393),3.55)
            put('return',(x,y,9.16),(u,505 if x>0 else 513),4.32,x!=20.83)
        for i,(d,w,v) in enumerate([(NORTH,624,429),(SOUTH,587.2,416.4)]):
            put('end',(LEFT,-d+HALF,high[i]),(w,v),2.51)
        put('end',(LEFT,-NORTH+HALF,low[0]),(624,463),3.1)
        # G08 in native pixels. The crop (1950,1900,3550,2850) at 1000 px
        # has the 16 mullions below, in reverse order. Use two uppers
        # and two lowers as camera controls. Keep the rest for checking.
        for k,u in enumerate([768,738,708,679,649,619,590.5,560.5,531,501,471,441,411,381,351,321]):
            x=LEFT+REVEAL+PITCH*k
            v=183.+3.5*k/15.
            def mark(Y):
                return [round((1950+u*1.6)*1070/5472,2),round((1900+Y*1.6)*713/3648,2)]
            put('seam',(x,-NORTH+HALF,high[0]-.015),mark(v),1.92,k in (1,14))
            if k in (1,14):
                put('foot',(x,-NORTH+HALF,low[0]+.093),mark(290.5+3.5*k/15.),2.23)
    return rows


def from_residence(pose):
    """Signed distance along the outer normal of Ren B, in the east frame."""
    _,x,y,_,depth,angle,*_=REN[1]
    X,Y=east(x,y)
    _,v=rotate(pose[0]-X,pose[1]-Y,-ANGLE-np.radians(angle))
    return -v-depth/2


def fit(levels,which,constrain=True):
    initials=([-2.52,-137.11,6.47,90,0,660.,507.,691.],
              [4.,172.,23.7,-90.,-1.2,1486.,534.8,356.5])
    weights=([1.4,4.2,.53,1.,.08,80,18.,37.],[6.2,25.,4.6,2.45,1.15,66,6.,15.])
    initial=initials[which]
    rows=[row for row in observations(which,levels) if row[-1]]
    def err(a):
        q=project(a,[z[2] for z in rows],trial=True)-[z[3] for z in rows]
        # The unconstrained long lens can fit from inside the accommodation.
        # Leave room for the balcony screen at Ren B. Do not infer a room.
        gap=[min(0.,from_residence(a)-1.55)/.064] if which and constrain else []
        return np.r_[(a-initial)/weights[which],(q/np.array([z[4] for z in rows])[:,None]).ravel(),gap]
    sol=least_squares(err,initial)
    assert sol.success
    return dict(cost=round(sol.cost,3),pose=sol.x.round(5).tolist())


def run(model,out=None,tool=None,spp=6):
    pairs=[(n,s) for n in (3,4,5) for s in (3,4,5)]
    trials={str(n)+str(s):[fit((n,s),i) for i in (0,1)] for n,s in pairs}
    cams=[q['pose'] for q in trials['44']]
    assert np.allclose([v[-1] for v in VIEWS],cams,atol=.0001)
    def pick(used):
        return [[r for r in observations(i,(4,4)) if r[-1]==used] for i in (0,1)]
    data=assess(model,VIEWS,np.ravel(cams),pick(True),pick(False),None,pad=.27,
                out=out,tool=tool,spp=spp)
    for name,g in data.items():
        # Interior axes are useful controls for a symmetry but may lie
        # behind the masonry or eaves in the real mesh. Keep both counts.
        g['seams']=summarise([r for r in g['rows'] if not r['fit'] and
                              r['feature'].startswith(('mullion','seam'))])
        print(name,'seams',g['seams'])
    before=fit((4,4),1,False)
    return dict(views=data,plans=surveys(),alternatives=trials,
                ren_b=dict(unrestricted=before,prior_distance_m=round(from_residence(before['pose']),4),
                           distance_m=round(from_residence(cams[1]),4)))


if __name__=='__main__':command(run)
