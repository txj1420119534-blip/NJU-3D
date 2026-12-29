"""Project the same south portico into a shifted front view and a video still.

Only measured image coordinates, no source media. Model-local d increases
towards the field. The positions of the main teaching bars are held fixed.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from forumfit import project
from photogates import assess,command
from geometry import read_model,wing
from visibility import hits

# A13 camera, shared geometry and V127 camera.
INITIAL=np.array([0.,-194.,1.66,90.,0.,374.,540.,537.,
                  164.42,32.47,163.77,8.6,0.,9.29,7.81,9.29,13.6,158.,3.22,
                  34.,-229.,1.62,116.,4.,1093.,960.,540.])
SIGMA=np.array([1.53,9.,.41,1.24,.04,46.,16.,32.,
                .74,1.02,.48,.35,.51,1.26,1.09,.47,.49,.71,.51,
                16.,21.,.64,15.,6.,260.,35.,30.])


def observations(x,which):
    # fascia d, half-width, column d, bay, centre, roof, soffit, red
    # inner/outer surfaces, end d and top of wall.
    v,w,f,s,r,h,z,i,j,d,a=x[8:19]
    rows=[]
    def put(key,X,D,Z,u,U,sigma=2.52,used=True):
        part={'column':'field_posts','edge':'field_canopy','wall':'field_flanks',
              'coping':'nanyong_windows','link':'ridge_links','return':'nanyong_windows',
              'cheek':'ridge_high'}[key]
        if which:
            # V127 3840 x 2160, observations on 1390-wide enlargement of
            # (430,370) to (3620,1480). Evaluate at 1920 x 1080.
            u=215+u*3190/2780
            U=185+U*1110/968
        rows.append((key+str(len(rows)+1),part,(X,-D,Z),[round(u,3),round(U,3)],sigma,used))
    if which==0:
        for k,u in enumerate([197,295,391,488,583,678,774,868]):
            for ht,V in [(0,556),(z,466)]:
                put('column',r+(k-3.5)*s,f,ht,u,V-k*.43,2.5,k%2==0 or k==7)
        put('edge',r-w,v,h,133,445,2.5)
        put('edge',r+w,v,h,935,442,3.5,False)
        for side,p,q in [(-1,403,447),(1,666,623)]:
            put('wall',r+side*j,d,a,p,513)
            put('wall',r+side*i,d,.302,q,545)
            put('wall',r+side*i,d,a,q,513,2.5,False)
        for X,Y,u,V in [(-49.25,130.2,272,406),(-13.25,130.2,462,406),
                        (20.83,148,697,357),(59.7,148,993,357)]:
            put('coping',X,Y,23.94,u,V,4.01)
        put('return',-13.25,130.2,9.16,462,501,4.5,False)
        put('link',-13.24,113.97,13.486,473,490,5.7,False)
        put('cheek',11.887,149.193,25.509,638,342,5.7,False)
    else:
        for k,(u,top,foot) in enumerate([(102,345,444),(176,340,444),(260,336,445),
                                         (353,330,446),(457,325,446),(574,320,449)]):
            for ht,V in [(0,foot),(z,top)]:
                put('column',r+(k-3.5)*s,f,ht,u,V,3.21,k in (0,2,4))
        put('edge',r-w,v,h,49,327,3.87)
        for side,p,q in [(-1,302,356),(1,619,557)]:
            put('wall',r+side*j,d,a,p,389 if side<0 else 382,4.12,side<0)
            put('wall',r+side*i,d,a,q,389 if side<0 else 383,3.61)
            put('wall',r+side*i,d,.302,q,432,4.1,False)
        for X,Y,u,V in [(-49.25,130.2,260,231),(-13.25,130.2,489,203),
                        (20.83,148,750,113),(59.7,148,1355,36)]:
            put('coping',X,Y,23.94,u,V,5.6)
        put('cheek',11.887,149.193,25.509,650,100,5.8,False)
    return rows


def as_built(rows):
    # Preserve the original canopy/camera solution for comparison. Target
    # the top of the projecting stone coping when reading the final mesh.
    from south_front import RIMS
    for key,part,pt,*other in rows:
        if key.startswith('coping'):
            x,y,z=pt
            pt=(x,y-.446,RIMS[int(x<0)])
        yield (key,part,pt,*other)


def residual(x,which,fit=True):
    rows=[m for m in observations(x,which) if m[-1]==fit]
    pose=x[19:] if which else x[:8]
    q=project(pose,[m[2] for m in rows],trial=True)-[m[3] for m in rows]
    return q/np.array([m[4] for m in rows])[:,None]


def solve():
    def err(x):
        return np.r_[(x-INITIAL)/SIGMA,(x[13]-x[14]-1.31)/.189,
                     residual(x,0).ravel(),residual(x,1).ravel()]
    sol=least_squares(err,INITIAL)
    assert sol.success
    return sol.x.round(5)


def caps(v,*_):
    # Measure a column axis at the centre of the rebuilt 24-sided end ring.
    return v.reshape(8,2,24,3).mean(axis=2).reshape(-1,3)


def shafts(model,camera,view,y,marks):
    """An additional line check halfway down each exposed metal shaft.

    Some top centres used in the adjustment are behind the soffit panels.
    Solve the depth on a column at the marked image row before testing
    visibility. Use horizontal error only for this check.
    """
    meta,read=read_model(model)
    p=next(p for p in meta['parts'] if p['key']=='field_posts')
    rings=caps(read(p)[0]).reshape(8,2,3)
    walls=[]
    data=[]
    for k,xmark in marks:
        a,b=rings[k].astype(float)
        u,v=project(camera,[a,b])
        t=(y-u[1])/(v[1]-u[1])
        assert 0.<t<1.
        # Interpolate in reciprocal projective depth, not screen space.
        x,Y=a[:2]
        from scipy.optimize import brentq
        z=brentq(lambda h:project(camera,[[x,Y,h]])[0,1]-y,a[2],b[2])
        u=project(camera,[[x,Y,z]])[0,0]
        walls.append((*wing(x,Y),z))
        data.append(dict(post=k+1,image_xy=[xmark,y],height_m=round(z,4),
                         dx_px=round(float(u-xmark),3)))
    for q,hit in zip(data,hits(meta,read,meta['cameras'][view]['eye'],walls,pad=.24)):
        q['sight']=hit
    tests=[q['dx_px'] for q in data if not q['sight']['blocked']]
    return dict(points=data,visible=len(tests),
                horizontal_rms_px=round(float(np.sqrt(np.mean(np.square(tests)))),3) if tests else None)


def run(model,out=None,tool=None,spp=6):
    from field_frame import VIEWS,PORTICO
    x=solve()
    assert np.allclose(PORTICO,x[8:19],atol=.00001)
    cams=np.r_[x[:8],x[19:]]
    assert np.allclose(np.ravel([a[-1] for a in VIEWS]),cams,atol=.00001)
    def pick(used):
        return [[row for row in as_built(observations(x,i)) if row[-1]==used] for i in (0,1)]
    data=assess(model,VIEWS,cams,pick(True),pick(False),None,pad=.24,
                out=out,tool=tool,spp=spp,features={'field_posts':caps})
    # The unused posts are 2, 4 and 6 in each image. V127 in the same
    # crop as above. The large near tree hides the seventh and eighth.
    data['A13']['posts']=shafts(model,cams[:8],VIEWS[0][1],506.,
                                 [(1,295.),(3,488.),(5,678.)])
    data['V127']['posts']=shafts(model,cams[8:],VIEWS[1][1],185+396*1110/968,
                                  [(i,215+u*3190/2780) for i,u in [(1,176.),(3,353.),(5,574.)]])
    return dict(views=data,shared=x[8:19].tolist())


if __name__=='__main__':command(run)
