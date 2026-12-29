"""Parametric open bays. No image textures, logos or glyph outlines."""
from math import ceil, floor, pi, atan2, hypot, cos, sin
from geometry import rect, lerp, rotate


def local(p,q,s,d=0):
    x,y=p; X,Y=q
    r=hypot(X-x,Y-y)
    return x+((X-x)*s+(Y-y)*d)/r, y+((Y-y)*s-(X-x)*d)/r


def glazed(m,p,q,bot,top,bay=1.65,mat='vision',metal='iron',
           sill=True,mull=.072,cross=1,clearance=0,splits=None):
    """Freestanding windowwall. p->q leaves outward direction on the right."""
    x,y=p;X,Y=q
    L=hypot(X-x,Y-y); n=splits or max(1,round(L/bay));w=L/n
    a=atan2(Y-y,X-x)
    glass=mat if isinstance(mat,(tuple,list)) else [mat]
    if len(glass)==1:
        m.box(glass[0],(x+X)/2,(y+Y)/2,(bot+top)/2,L,.045,top-bot,a)
    else:
        for i in range(n):
            m.box(glass[(i*13+i//4)%len(glass)],*local(p,q,(i+.5)*w),
                  (bot+top)/2,w-.005,.05,top-bot,a)
    for i in range(n+1):
        m.box(metal,*local(p,q,i*w,clearance),(bot+top)/2,mull,mull*1.5,top-bot,a)
    levels=([bot+.04,top-.04] if sill else [])+[bot+(top-bot)*k/(cross+1) for k in range(1,cross+1)]
    for h in levels:
        m.box(metal,*local(p,q,L/2,clearance),h,L,mull*1.28,mull,a)


def red_bays(m,p,q,bot,nfloors,bay=2.9,floor=4.05,width=.73,stone='bluebrick',
             openings=None,style='nanyong',seed=0,cap=True,storey=0,top_storey=None):
    """Deep masonry openings, painted reveals, real transoms and stepped hoods."""
    x,y=p; X,Y=q; a=atan2(Y-y,X-x)
    L=hypot(X-x,Y-y);n=openings or max(1,round(L/bay));w=L/n
    win=w*width; pier=w-win
    def box(mat,s,z,length,depth,height,d=0):
        m.box(mat,*local(p,q,s,d),z,length,depth,height,a)
    def panel(i,z,ww,h,glass):
        xc=(i+.5)*w
        box(glass,xc,z,ww,.062,h,-.225)
        box('iron',xc,z+.17*h,ww,.095,.065,-.16)
        if ww>1.15:box('iron',xc,z,.068,.09,h,-.16)
        if ww>2.2:box('iron',xc,z-.25*h,ww,.09,.06,-.16)
        box('alum',xc,z-.5*h,ww+.025,.41,.06,-.045)
    for j in range(nfloors):
        b=bot+j*floor
        sill=(.45 if style=='nanyong' else .75)
        shade=.47 if style=='nanyong' else .29
        h=floor-sill-shade
        box(stone,L/2,b+sill*.5,L,.45,sill,-.045)
        box(stone,L/2,b+floor-shade*.5,L,.45,shade,-.045)
        for i in range(n+1):
            e=i in (0,n);d=pier*.5 if e else pier
            off=pier*.25*(1 if i==0 else -1) if e else 0
            st=stone if (i*3+j*5+seed)%9 else 'lightbrick'
            box(st,i*w+off,b+sill+h*.5,d,.45,h,-.045)
        for i in range(n):
            xc=(i+.5)*w
            gl=('vision','graphite','vision','sky','graphite','vision','bronze')[(i*11+j*19+seed)%7]
            panel(i,b+sill+h/2,win,h,gl)
            if style=='nanyong':
                at_top = storey+j == (nfloors-1 if top_storey is None else top_storey)
                red='scarlet' if at_top else ('vermilion' if (j+storey)%2 else 'rouge')
                edge=1 if (i//3+j+storey)%2 else -1
                box(red,xc,b+floor-shade-.13,win,.64,.26,.064)
                box(red,xc+edge*(win*.5-.074),b+sill+h*.5,.148,.50,h,.014)
                box('iron',xc-edge*(win*.5-.031),b+sill+h*.5,.062,.28,h,-.098)
            elif style=='tower':
                box('redwood',xc,b+floor-shade-.086,win+.17,.56,.17,.09)
                for side in (-1,1):
                    box('redwood',xc+side*(win/2-.095),b+sill+h*.5,.18,.48,h,.04)
            elif style=='tile':
                box('pearl',xc,b+sill-.027,win+.08,.52,.105,.015)
    if not cap:return
    top=bot+floor*nfloors
    box(stone,L/2,top+.41,L,.49,.82,-.04)
    box('alum',L/2,top+.86,L+.12,.60,.09,-.042)


def ribbon(m,p,q,bot,nfloors,fh,skin='base',pane='vision',bay=2.6,shade=False):
    a=atan2(q[1]-p[1],q[0]-p[0]); L=hypot(q[0]-p[0],q[1]-p[1])
    def box(mat,s,z,length,depth,height,d=0):
        m.box(mat,*local(p,q,s,d),z,length,depth,height,a)
    n=max(1,round(L/bay));w=L/n
    for j in range(nfloors):
        z=bot+fh*j
        box(skin,L/2,z+fh*.18,L,.50,fh*.36,-.04)
        box(pane,L/2,z+fh*.665,L,.09,fh*.61,-.20)
        box(skin,L/2,z+fh*.985,L,.49,fh*.03,-.04)
        for i in range(n+1):
            t=.075 if i%4 else .24
            box(skin if i%4==0 else 'iron',i*w,z+fh*.665,t,.19,fh*.61,-.12)
        box('steel',L/2,z+fh*.80,L,.14,.075,-.13)
        box('cloud' if shade else skin,L/2,z+fh*.37,L+.06,.74,.145,.13)
        if shade:
            box('pearl',L/2,z+fh*.9,L,.78,.09,.23)
    box(skin,L/2,bot+fh*nfloors+.35,L,.4,.70)


def block(m,x,y,w,d,z,n,fh=4.1,style='ribbon',skin='ivory',pane='vision',
          bay=2.65,roof='tar',sides=(0,1,2,3),canopy=False):
    """Simple service and teaching modules with real corner return, roof and base."""
    pol=rect(x,y,w,d); t=z+n*fh
    m.box('inside',x,y,z+n*fh*.5,w-.74,d-.74,n*fh)
    m.box('base',x,y,z+.13,w+.18,d+.18,.34)
    for j,(p,q) in enumerate(zip(pol,pol[1:]+pol[:1])):
        if j not in sides:
            m.wall(skin,p,q,z,t+.7,.35); continue
        if style in ('nanyong','tower','tile'):
            red_bays(m,p,q,z,n,bay,fh,.69,skin,style=style,seed=j*7)
        elif style=='glass':
            glazed(m,p,q,z,t,bay,pane,'iron',mull=.115,cross=2*n-1)
            m.wall(skin,p,q,t,t+.63,.32)
        else:
            ribbon(m,p,q,z,n,fh,skin,pane,bay,style=='fins')
    m.box(roof,x,y,t+.065,w,d,.13)
    m.box(skin,x,y,t+.66,min(9,w*.44),min(6,d*.4),1.15)
    m.box('steel',x,y,t+1.34,min(9,w*.44)+.5,min(6,d*.4)+.5,.21)
    if canopy:
        a=y-d/2
        m.box('graphite',x,a-.4,z+1.75,min(w*.4,9),.21,3.5)
        m.box(skin,x,a-1.5,z+3.6,min(w*.48,12),3.5,.22)
        for i in (-1,1):
            m.box('iron',x+i*min(w*.13,3.8),a-2.85,z+1.75,.21,.21,3.5)
        m.box('walk',x,a-2.25,z+.016,min(w*.49,13),4.58,.12)


def hip(m,x,y,w,d,h,rise,over=1.5,mat='roof',detail=True):
    """Four-plane hip roof and ridges cut back in proportion to the short side."""
    w+=over*2;d+=over*2
    corners=[(u,v,h) for u,v in rect(x,y,w,d)]
    spine=max(.03,abs(w-d)*.5)
    if w>=d:
        left=(x-spine,y,h+rise);right=(x+spine,y,h+rise)
    else:
        left=(x,y-spine,h+rise);right=(x,y+spine,h+rise)
        corners=corners[1:]+corners[:1]
    a,b,c,e=corners
    m.poly(mat,[a,b,right,left]);m.poly(mat,[b,c,right])
    m.poly(mat,[c,e,left,right]);m.poly(mat,[e,a,left])
    m.beam(mat,left,right,.25,.30)
    for p,q in [(a,left),(b,right),(c,right),(e,left)]:
        m.beam(mat,p,q,.195,.205)
    m.box('charcoal',x,y,h-.14,w,d,.27)
    m.box('teak',x,y,h-.32,w-.4,d-.4,.13)
    if detail:
        for p,q,r,s in [(a,b,left,right),(c,e,right,left)]:
            N=int(hypot(p[0]-q[0],p[1]-q[1])/.48)
            for i in range(1,N):
                m.beam(mat,lerp(p,q,i/N),lerp(r,s,i/N),.045,.067)
