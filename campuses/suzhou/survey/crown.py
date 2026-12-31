"""Optional return of the south stair, local metres (+Y along the gallery).

Build from the same N8 beams as the field trial. Each replacement carries
the original placement and material IDs. Keep all other bays intact.
"""
from pathlib import Path
import random
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'campus')]
from geometry import NAMES,Scene,FACES
from ridge_ends import terminal
from cheek import plate,SEED,payload
from stair_frame import require

# Fixed eight-decimal transcription of crown_fit.solve in A13, V127 & A15.
P=(13.23530056,4.07027096,149.39356611,25.80490299,13.4447641,
   1.2806297,.73879219,1.58407825,1.47237234,1.54461441)
LEFT,WIDTH,DEPTH,TOP,TOE,LEAN,T,RETURN,RECESS,PITCH=P
FRONT=-DEPTH
FITTED=FRONT+RECESS
GLASS=-148.066
BACK=-148.225
SEAM=-139.7
R=LEFT+WIDTH
FOOT=R+LEAN
LIMIT=FOOT+RETURN
JOINT=.011
CLEAR=LEFT+.251
FLOORS=(.492,5.19,9.52,13.79,18.06,22.33)
KEYS={'ridge_high','ridge_pair','south_cheek'}


def fresh(key,label,level=0):
    return Scene().east(key,'南雍楼 | '+label,level=level)


def check(manifest,v,f,mat,poses):
    key=manifest['key']
    require(key in ('ridge_high','ridge_pair'),'unexpected prototype')
    count=497 if key=='ridge_high' else 386
    require(len(f)==len(mat)==6*count and len(v)==8*count and len(poses)==1,'elements')
    require(np.array_equal(f.reshape(-1,6,4),np.asarray(FACES)[None]+8*np.arange(count)[:,None,None]),
            'solid topology')
    require(np.all(np.ptp(mat.reshape(-1,6),axis=1)==0),'material runs')
    if key=='ridge_high':
        old=fresh('probe','南端')
        terminal(old,False)
        require(len(old.mat)==270 and np.array_equal(mat[:270],old.mat)
                and np.array_equal(v[:360],np.asarray(old.xyz).reshape(-1,3)),'southern tip')
    return v.reshape(-1,8,3).astype(float),mat[::6]


def section(m,p,q,h,H,a,A,b,B,mat):
    """CCW trapezoid in the XZ plane of the elevation. Y is its depth."""
    require(q>p and H>h and A>a and B>b,'elevation range')
    edges=[(a,h),(A,h),(B,H),(b,H)]
    m.solid(mat,[(x,y,z) for y in (q,p) for x,z in edges])


def solids(m,p,q,profile,mat):
    require(len(profile)==4 and p<q,'prism')
    m.solid(mat,[(x,y,z) for y in (q,p) for x,z in profile])


def outer(m):
    # Miter three prisms. There is no extra band across the window.
    cap=[(LEFT,TOP-T),(R-T,TOP-T),(R,TOP),(LEFT,TOP)]
    slant=[(FOOT-T,TOE),(FOOT,TOE+T),(R,TOP),(R-T,TOP-T)]
    sill=[(FOOT-T,TOE),(LIMIT,TOE),(LIMIT,TOE+T),(FOOT,TOE+T)]
    for shape in (cap,slant,sill):
        solids(m,FRONT,BACK,shape,'steel')
    # The lower end of the return fronts the existing vermilion panels.
    # Carry the inner shade through the remaining 159 mm to the pane.
    solids(m,BACK,GLASS-.049,cap,'steel')
    shade=[(FOOT-T,TOE),(18.084,TOE),(R-.175,TOP-.175),(R-T,TOP-T)]
    solids(m,BACK,GLASS-.049,shade,'slate')
    # Thin folded metal edging and joints on the tilted return.
    m.slab('iron',LEFT-.012,FRONT-.016,R+.017,GLASS,TOP,TOP+.037)
    m.slab('alum',LEFT-.019,FRONT-.027,R+.019,GLASS-.017,TOP+.037,TOP+.061)
    m.slab('anodized',LEFT,FRONT-.006,R,FRONT,TOP-.071,TOP-.058)
    for x in (LEFT+.79,LEFT+2.04,R-.745):
        m.slab('charcoal',x-.007,FRONT-.005,x+.007,FRONT,TOP-T,TOP-.071)
        m.slab('slate',x-.006,FRONT,x+.006,GLASS-.069,TOP-T-.004,TOP-T)
    for x in [FOOT+.32,LIMIT-.46]:
        m.slab('charcoal',x-.006,FRONT-.005,x+.006,FRONT,TOE,TOE+T-.056)
        m.slab('slate',x-.005,FRONT,x+.005,BACK,TOE-.004,TOE)
    def edge(z,inside):
        return R- (T if inside else 0.)+LEAN*(TOP-(T if inside else 0.)-z)/(TOP-TOE-T)
    for i in range(1,13):
        z=TOE+.197+(TOP-TOE-T-.31)*i/13.
        a=edge(z,True)
        m.slab('charcoal',a,FRONT-.004,edge(z,False),FRONT,z-.007,z+.007)
        m.slab('iron',a-.008,FRONT,a-.001,BACK,z-.008,z+.008)
    # A shaded inner edge above the glazing reveals the return depth.
    m.slab('iron',LEFT,GLASS-.068,R-T-.001,GLASS,TOP-T-.024,TOP-T)
    m.slab('alum',FOOT+.023,FRONT-.008,LIMIT,FRONT,TOE+T-.055,TOE+T)


def glazing(m,tint):
    # Model individual lights. Mullions divide the surface, allowing an
    # evening study to reuse the same panes with transmissive material.
    xs=[LEFT,LEFT+PITCH,LEFT+2*PITCH,LEFT+3*PITCH,18.027]
    heights=FLOORS+(TOP-T-.047,)
    for i,x in enumerate(xs):
        m.slab('anodized',x-.034,GLASS-.032,x+.034,GLASS+.054,.453,heights[-1])
        m.slab('steel',x-.017,GLASS-.044,x+.017,GLASS-.032,.453,heights[-1])
    for j,z in enumerate(heights):
        for x,X in zip(xs,xs[1:]):
            m.slab('iron',x+.034,GLASS-.016,X-.034,GLASS+.053,z-.019,z+.019)
            if j==len(heights)-1:
                continue
            mat='clear' if j==0 else tint
            m.slab(mat,x+.034,GLASS,X-.034,GLASS+.019,z+.019,heights[j+1]-.019)
    m.slab('bluebrick',LEFT-.036,GLASS-.116,18.061,GLASS+.029,.012,.433)
    m.slab('steel',LEFT-.069,GLASS-.161,18.061,GLASS+.029,.433,.453)

def cheek():
    """Fit the actual depth left between the glass and the upper curtain."""
    m=fresh('south_cheek','宽梯东墙 · 折角和补板',1)
    rng=random.Random(SEED)
    x=LEFT-.163
    south=GLASS-.006
    north=SEAM-.024
    low=4.404
    end=TOP-.477
    ys=np.linspace(south,north,10)
    zs=np.linspace(low,end,76)
    m.slab('charcoal',x+.032,south,LEFT-.038,north,low,end)
    for i,(z,Z) in enumerate(zip(zs,zs[1:])):
        last=''
        for y,Y in zip(ys,ys[1:]):
            a=rng.random()
            tint=('stone' if a<.096 else 'renash' if a<.215 else 'base' if a<.295 else
                  'two_slate' if a<.338 else 'felt17' if a<.515 else 'tar')
            if last and rng.random()<.121:
                tint=last
            plate(m,tint,x+rng.uniform(-.001,.001),y+JOINT/2,Y-JOINT/2,z+JOINT/2,Z-JOINT/2)
            last=tint
    m.slab('alum',x-.02,south-.061,LEFT-.035,south,low-.047,end)
    m.slab('alum',x-.02,north,LEFT-.036,SEAM,low,end)
    # Transition to the diagonal glazing. The extant passage and its
    # inclined handrail end below the rear return, so keep them unchanged.
    m.slab('bluebrick',11.869,SEAM,CLEAR,SEAM+.064,4.439,24.231)
    m.slab('steel',11.829,SEAM-.015,x-.024,SEAM,5.697,24.398)
    # Keep the under-stand room clear. Only bridge above its ceiling.
    m.slab('steel',11.836,south,LEFT-.037,SEAM,4.322,4.398)
    m.slab('charcoal',x+.018,south,LEFT-.036,SEAM,end,TOP-.038)
    m.slab('alum',x-.023,south-.003,LEFT-.02,SEAM,TOP-.037,TOP+.061)
    return m,dict(x=x,y=[south,north],z=[low,end],rows=len(zs)-1,bays=len(ys)-1,
                  dimensions=[ys[1]-ys[0],zs[1]-zs[0]],gap=JOINT)


def renew(source,*,tint='sky',extend=True):
    """Split affected long slabs at the return. Do not stretch the north."""
    require(tint in ('clear','veilglass','sky','silver_frit'),'glass')
    assembled={}
    records={}
    body,doc=cheek()
    assembled[body.key]=payload(body,0)
    records[body.key]=doc
    for key in ('ridge_high','ridge_pair'):
        p,row=source[key]
        pts,mat=check(p,*row)
        g=fresh(key,'南端折面与通廊' if key=='ridge_high' else '端部格栅与灯槽',p['lod'])
        changes=[]
        for i,(corners,slot) in enumerate(zip(pts,mat)):
            name=NAMES[slot]
            a,b,c=corners.min(0)
            X,Y,Z=corners.max(0)
            if key=='ridge_pair':
                # Three 27 mm wide laths beneath the roof.
                if i in {326,330,334}:
                    require(name=='slate' and a<12.1 and X>17.8 and Z>21.9,'lath')
                    g.slab(name,CLEAR,b,X,Y,c,Z)
                    changes.append([i,'shorten'])
                    continue
            elif i<36:
                changes.append([i,'terminal'])
                continue
            elif i in (244,245,246,335,414,415,416,417,418,490,491,492,493):
                require(all(len(np.unique(a))==2 for a in corners.T) and Y>-23. and b<-147.,'split')
                g.slab(name,a,SEAM+.068,X,Y,c,Z)
                if i in (244,245,416,417,490,491,492,493):
                    g.slab(name,CLEAR,max(b,-148.),X,SEAM+.068,c,Z)
                changes.append([i,'split'])
                continue
            elif 336<=i<=341:
                require(name=='steel' and X<12.15 and Y<-139.59,'balusters')
                changes.append([i,'omit behind return'])
                continue
            g.solid(name,corners)
        if key=='ridge_high':
            require(len(changes)==55,'southern bay')
            # Infills stop at the mullion, avoiding the rail and fitting
            # behind the upper reveal. The local roof rises at the entrance.
            g.slab('slate',LEFT-.031,GLASS+.057,CLEAR,SEAM,4.403,TOP-.07)
            g.slab('bluebrick',CLEAR,GLASS+.046,R,SEAM,25.50,TOP-.071)
            g.slab('alum',LEFT-.019,GLASS,R,SEAM,TOP-.069,TOP+.061)
            outer(g)
            glazing(g,tint)
            if extend:
                from return_glass import continuation
                continuation(g)
        else:
            require(len(changes)==3,'three fittings')
        new,pack=payload(g,0)
        require(np.array_equal(pack[-1],row[-1]),'placement')
        assembled[key]=(new,pack)
        records[key]=dict(edits=changes,old_count=len(pts),new_count=len(pack[1])//6)
    return assembled,dict(parts=records,measures=list(P),face_y=GLASS,glass=tint,
                          fit_y=FITTED,cover_y=BACK,split_y=SEAM+.068,extra_glass=extend)
