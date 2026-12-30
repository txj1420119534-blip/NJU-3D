"""15, two courts flanking Huiwen Road. Public exterior and open walks."""
from math import dist
from facade import local,glazed
from three import face,cover,PALE
from four_frame import (part,point,BASE,AX,W,H,E,L,A,AR,ST,END,BX,B,B2,K,G,
                        CX,CR,C,C2,S,S2,Z,DW,DR,D,D2,FX,F,F1,F2,FR,R)

FLOORS=(.056,4.868,9.399,13.924,18.391,22.889)
LEVELS=tuple(zip(FLOORS,FLOORS[1:]))
BAYS=[(15.44,27.887)]+[(52.397+i*9.771,60.911+i*9.771) for i in range(5)]
LAND=FLOORS[1]
MID=FLOORS[2]
CORNERS=((4.716,9.277),(105.911,110.629))
TONE='rosebrick'


def lattice(p,x,y,u,v,h=H,z=E):
    """Thin perimeter screens, open rectangular trusses and staggered dark bays."""
    p.slab('roof',x,y,u,v,z-.192,z+.074)
    for i in (x,u-.167):
        p.slab('lab_lip',i,y,i+.167,v,z-.134,h)
    for j in (y,v-.187):
        p.slab('lab_lip',x,j,u,j+.187,z-.134,h)
    for a,b in [((x,y),(u,y)),((u,y),(u,v)),((u,v),(x,v)),((x,v),(x,y))]:
        d=dist(a,b)
        for i in (1,2,3,4):
            t=z+(h-z)*i/5
            p.wall('white',local(a,b,0.,.013),local(a,b,d,.013),t,t+.028,.048)
        p.wall('lab_lip',a,b,h-.171,h,.243)
    nx=max(1,round((u-x)/7.712))
    ny=max(1,round((v-y)/6.824))
    dx=(u-x)/nx
    dy=(v-y)/ny
    for i in range(nx+1):
        t=x+i*dx
        p.box('gunmetal',t,(y+v)/2,h-.131,.354,v-y-.765,.284)
        p.box('lab_rib',t,(y+v)/2,h-1.057,.249,v-y-.765,.259)
        if i<nx:
            for j in range(1,4):
                p.box('lab_cap',t+dx*j/4,(y+v)/2,h-.154,.119,v-y-.583,.13)
        for j in range(ny+1):
            r=y+dy*j
            if j and j<ny and 0<i<nx:p.box('lab_rib',t,r,(h+z)/2,.247,.251,h-z)
            if j==ny:continue
            p.beam('steel',(t,r,h-.227),(t,r+dy/2,h-1.027),.124)
            p.beam('steel',(t,r+dy/2,h-1.027),(t,r+dy,h-.227),.124)
            if i<nx and (2*i+j)%9==0:
                p.box('lab_bay',t+dx/2,r+dy/2,h-.394,dx-.294,dy-.279,.116)
                for n in range(5):
                    p.box('lab_mull',t+dx/2,r+(n+.5)*dy/5,h-.322,dx-.281,.046,.051)
    for j in range(ny+1):
        p.box('gunmetal',(x+u)/2,y+j*dy,h-.166,u-x,.335,.349)


def hood(p,a,b,z,t,side=False):
    d=dist(a,b)
    def at(v,h=0.):return local(a,b,v,h)
    low=z+(.377 if z==FLOORS[0] else 1.716)
    top=t-.394
    p.wall(TONE,at(0.),at(d),z,low,.379)
    p.wall(TONE,at(0.),at(d),t-.956,t,.446)
    p.wall('lab_ash',at(0.,-.013),at(d,-.013),low-.164,low+.013,.882)
    glazed(p,at(0.,-.378),at(d,-.378),low-.028,t-.856,1.182,PALE,'charcoal',cross=0)
    p.wall('mulberry',at(-.037,.526),at(d+.037,.526),top-.347,top-.123,1.263)
    p.wall('rush',at(-.044,1.112),at(d+.044,1.112),top-.333,top,.131)
    n=3 if d>11. else 2
    for i in range(n+1):
        x=d*i/n
        if side or i==0 and d>11. or i==n and d<11.:
            h=.832 if side else .502
            p.wall('raspberry' if side else 'mulberry',at(x,-.306),at(x,h+(.22 if side else .37)),
                   low-.19,top,.217 if not side else .424)
        if 0<i<n:
            p.wall('parchment',at(x-.216),at(x+.212),low-.082,top-.279,1.104)
        if i<n:
            for j in (x+.519,x+d/n-.519):
                p.beam('lab_base',(*at(j,-.077),top-1.071),(*at(j,.819),top-.228),.067)


def flanks(p,x,y,u,v):
    for i,(z,t) in enumerate(LEVELS):
        face(p,(x,v),(x,y),z,t,i==0)
        if i:
            face(p,(u,v),(x,v),z,t)
        else:face(p,(u,v),(x,v),z,t,True)
    p.slab(TONE,x,y,u,v,FLOORS[-1]-.036,E)
    p.slab('lab_ash',x+.056,y+.064,u-.04,v-.061,E-.16,E+.071)


def core(p,a,b):
    p.slab('inside',a,.842,b,4.841,.11,E-.174)
    for i,(z,t) in enumerate(LEVELS):
        glazed(p,(a,.338),(b,.338),z,t,1.191,PALE,'steel')
        if i:
            p.slab('mulberry',a,-1.031,b,.652,z-.232,z+.011)
            p.slab('lab_pink',a,-1.121,b,-.952,z-.157,z+1.153)
            p.slab('parchment',a,-1.149,b,-.931,z+1.101,z+1.164)
            for j in range(7):
                p.box('lab_rose',a+(b-a)*(j+.5)/7,-1.122,z+.531,.037,.048,1.134)
        else:
            p.slab('step',a,-2.113,b,.669,-.17,.057)
        for x in (a,b):
            p.slab('marl',x-.083,-.06,x+.087,.834,z,t)


def a_south(p):
    spans=sorted([*CORNERS,*BAYS,(ST,END)])
    for (a,x),(u,b) in zip([(0.,0.)]+spans,spans+[(W,W)]):
        slots=x in (CORNERS[0][1],BAYS[-1][1])
        if not slots:
            p.slab(TONE,x,0.,u,.93,0.,E)
            if u-x>1.:p.slab('marl',x,-.018,u,.461,0.,.455)
            continue
        for z,t in LEVELS:
            p.slab(TONE,x,0.,u,.92,z,z+1.617)
            p.slab(TONE,x,0.,x+1.639,.92,z+1.617,z+2.063)
            p.slab('ink',x+1.611,.248,u-1.038,.415,z+1.576,z+2.084)
            p.slab(TONE,u-1.057,0.,u,.92,z+1.617,z+2.063)
            p.slab(TONE,x,0.,u,.92,z+2.063,t)
    for a,b in CORNERS:core(p,a,b)
    for i,(z,t) in enumerate(LEVELS):
        for a,b in BAYS:hood(p,(a,0.),(b,0.),z,t)
    from four_walk import HALL
    for a,b in [(0.,ST),(END,W)]:
        if a==END:
            p.slab('inside',a+.716,.781,b-.662,HALL,.039,E-.13)
            p.slab('inside',a+.716,HALL+4.151,b-.662,A-1.,.039,E-.13)
        else:p.slab('inside',a+.716,.781,b-.662,A-1.,.039,E-.13)
        p.slab(TONE,a,0.,b,.517,FLOORS[-1]-.086,E)
        p.slab('lab_lip',a,-.067,b,.952,E-.23,E)


def red_end(p,y,v,door=None):
    n=4
    dx=(v-y-5.862)/n
    for j in range(n):
        s=y+2.931+j*dx
        if j==0:p.slab(TONE,W-1.12,y,W,s,0.,E)
        for i,(z,t) in enumerate(LEVELS):
            if i==1 and door and s<door<s+dx:
                p.slab(TONE,W-1.108,s,W,s+.801,z,t)
                p.slab(TONE,W-1.108,s+.782,W,s+dx,t-.997,t)
            else:
                p.slab(TONE,W-1.164,s,W,s+.861,z,t)
                hood(p,(W,s+.814),(W,s+dx),z,t,True)
        p.slab(TONE,W-1.04,s,W,s+dx,FLOORS[-1],E)
    p.slab(TONE,W-1.16,v-2.931,W,v,0.,E)


def first(s):
    from four_walk import DOOR
    p=part(s,'research_4','A 座 · 南立面与两翼')
    cover(s,p,0.,0.,W,A)
    cover(s,p,BX,A-.15,W,AR)
    a_south(p)
    for i,(z,t) in enumerate(LEVELS):
        face(p,(0.,A),(0.,0.),z,t,i==0)
        face(p,(BX,A),(END,A),z,t,i==0)
        face(p,(ST,A),(0.,A),z,t,i==0)
        face(p,(W,AR),(BX,AR),z,t,i==0)
        face(p,(BX,AR),(BX,A),z,t,i==0)
    p.slab('inside',BX+.644,A-.988,W-.639,AR-.772,.017,E-.08)
    red_end(p,0.,AR,DOOR)
    for a,b in [(0.,ST),(ST+.082,END),(END,BX),(BX,W)]:
        p.slab(TONE,a,.326,b,AR if a==BX else A,FLOORS[-1],E)
    lattice(p,R,L,ST,A-L)
    lattice(p,ST+8.37,L,W-R,A-L)
    lattice(p,W-30.17,A-L,W-R,AR-L)
    p.slab('marl',ST,L+3.151,ST+8.37,A-L,E-.113,H-.503)


def second(s):
    p=part(s,'research_4_b','B 座 · 东侧挑窗与内庭')
    cover(s,p,BX,B,W,B2)
    cover(s,p,K,G,BX,B2)
    flanks(p,BX,B,W,B2)
    flanks(p,K,G,BX,B2)
    red_end(p,B,B2)
    p.slab('inside',BX+.631,B+.879,W-.903,B2-.918,.023,E-.042)
    p.slab('inside',K+.453,G+.938,BX+1.653,B2-1.079,.016,E-.041)
    for i,(z,t) in enumerate(LEVELS):
        face(p,(K,G),(BX,G),z,t,i==0)
        face(p,(BX+11.271,B),(W,B),z,t,i==0)
        glazed(p,(BX+7.994,B+.248),(BX+11.286,B+.248),z,t,2.1,PALE,'lab_mull')
        p.slab('lab_mull',BX+8.131,B+.051,BX+11.301,B+.389,z-.074,z+.29)
    p.slab(TONE,BX,B,BX+8.136,B+.993,0.,E)
    p.slab('graphite',BX-1.345,B+2.178,BX+4.073,G,E-.13,H-.197)
    lattice(p,BX+L,B+L,W-R,B2-L)
    lattice(p,K+L,G+L,BX+L,B2-L)
    # Low covered walk around an open-air central garden.
    lo,hi=AR-.06,B+.069
    cover(s,p,K,lo,W,hi)
    p.slab('walk',K,lo,W,hi,-.184,.047)
    for x,u in [(K,K+7.22),(W-11.102,W-.28)]:
        p.slab('step',x,lo,u,hi,LAND-.336,LAND)
        p.slab('marl',x,lo,u,hi,MID-.566,MID)
        for i in range(6):
            y=lo+(hi-lo)*(i+.5)/6
            for v in (x+.42,u-.363):
                p.box('lab_ash',v,y,MID*.5,.511,.678,MID)
        for v in (x+.189,u-.189):
            p.wall('lab_lip',(v,lo),(v,hi),LAND-.327,LAND+.943,.23)
            p.wall('lab_lip',(v,lo),(v,hi),MID-.327,MID+.649,.24)
    for y in (lo,hi-4.42):
        p.slab('lab_ash',K+7.21,y,W-11.05,y+4.42,MID-.307,MID-.076)
        for i in range(4):
            p.box('base',K+8.917+7.093*i,y+2.64,MID/2,.444,.484,MID)
    p.slab('fern',K+10.011,lo+8.842,W-15.039,hi-9.31,.022,.19)
    for j in range(3):
        p.wall('step',(K+7.,lo+8.319+j*6.734),(W-10.7,lo+15.535+j*6.731),.052,.224,1.871)
        p.wall('step',(K+7.,lo+15.535+j*6.731),(W-10.7,lo+8.319+j*6.734),.051,.232,1.917)


def upper(p,x,y,u,v,broad=False):
    p.slab('inside',x+.744,y+.788,u-.737,v-.778,-.054,FLOORS[-1]+.281)
    for i,(z,t) in enumerate(LEVELS):
        face(p,(x,y),(u,y),z,t,i==0)
        face(p,(u,y),(u,v),z,t,i==0)
        face(p,(u,v),(x,v),z,t,i==0)
        face(p,(x,v),(x,y),z,t,i==0)
        if not broad:
            p.slab('lab_ash',x-.297,y-.631,u+.264,y+.21,z-.131,z+.26)
            for j in range(round((u-x)/5.072)):
                p.box('lab_lip',x+2.53+j*5.072,y-.264,z+2.139,.514,.623,t-z-.513)
    p.slab(TONE,x,y,u,v,FLOORS[-1],E)
    p.slab('pearl',x-.301,y-.271,u+.235,v+.275,E-.43,E-.116)


def green(p,x,y,u,v):
    """A continuous planted lid above the two arms and their central notch."""
    lo,hi=y+15.032,v-15.112
    a=x+16.187
    for x1,y1,x2,y2 in [(x,y,u,lo),(x,hi,u,v),(a,lo,u,hi)]:
        p.slab('inside',x1+.711,y1+.717,x2-.673,y2-.718,.011,Z-.253)
        for i,(z,t) in enumerate(LEVELS):
            face(p,(x1,y2),(x1,y1),z,t,i==0)
            if y1==y or y1==hi:face(p,(x2,y2),(x1,y2),z,t,i==0)
            if y1==hi:face(p,(x1,y1),(x2,y1),z,t,i==0)
    p.slab('pearl',x,y,u,v,FLOORS[-1]-.086,Z)
    p.slab('fern',x+.541,y+.536,u-.587,v-.513,Z-.018,Z+.077)
    for m,n in [((x,y),(u,y)),((u,y),(u,v))]:
        d=dist(m,n)
        count=round(d/3.119)
        for i,(z,t) in enumerate(LEVELS):
            p.wall('marl',m,n,z,z+.944,.629)
            p.wall('rosebrick',m,n,t-.697,t+.081,.556)
            glazed(p,local(m,n,0.,-.339),local(m,n,d,-.339),z+.923,t-.63,
                   1.556,PALE,'alloy',splits=count*2)
            for j in range(count+1):
                b=d*j/count
                p.wall(TONE,local(m,n,b,-.577),local(m,n,b,.364),z+.817,t-.551,.796)
    for j in range(2):
        t=y+4.317+j*11.532
        p.slab('lab_ash',x+14.15,t,x+21.636,t+5.851,Z,Z+3.578)
        p.slab('lab_lip',x+13.91,t-.112,x+21.81,t+6.077,Z+3.476,Z+3.816)
        p.slab('slate',x+15.21,t-.075,x+17.449,t+.056,Z+1.638,Z+2.186)
    p.slab('alum',x+16.31,y+9.642,x+17.674,y+15.971,Z+.017,Z+1.241)
    for i in range(4):
        for j in range(5):
            if j==3:continue
            p.box('lab_bay',x+2.518+i*1.685,y+4.53+j*7.036,Z+.328,1.537,6.146,.169)


def bar(p,x,y,u,v,z,t):
    """Glazed elevated link. The closed portion is outside the public route."""
    north=v-y>u-x
    p.slab('lab_ash',x,y,u,v,z-.445,z)
    p.slab('lab_band',x-.053,y-.06,u+.077,v+.031,t-.956,t)
    p.slab('ink',x+.24,y+.261,u-.234,v-.231,z-.137,t-.116)
    for j in (0,1):
        a,b=(((x,u)[j],y),((x,u)[j],v)) if north else ((x,(y,v)[j]),(u,(y,v)[j]))
        glazed(p,a,b,z-.113,t-.65,1.686,('lab_bay','lab_blue','graphite'),'lab_rib',cross=0)
        for l in range(round((t-z)/4.468)):
            p.wall('lab_ash',a,b,z+l*4.441-.237,z+l*4.441+.308,.428)


def rear(s):
    p=part(s,'research_4_ce','C、E 两翼 · 凹院与覆绿屋面')
    for y,v in [(C,C2),(S,S2)]:
        green(p,CX,y,CR,v)
        cover(s,p,CX,y,CR,v)
    p=part(s,'research_4_d','D 座 · 汇文路南')
    upper(p,DW,D,DR,D2)
    cover(s,p,DW,D,DR,D2)
    lattice(p,DW+L,D+L,DR-L,D2-L)
    p=part(s,'research_4_f','F 座 · 北院折角')
    upper(p,DW,F,FX,F2,True)
    upper(p,FX,F1,FR,F2)
    cover(s,p,DW,F,FX,F2)
    cover(s,p,FX,F1,FR,F2)
    lattice(p,DW+L,F+L,FX-L,F2-L)
    lattice(p,FX-L,F1+L,FR-L,F2-L)
    p.slab('lab_mull',FX-10.334,F+.711,FX-1.143,F+8.378,E-.32,H+.037)
    p.slab('ink',FX-8.17,F+.62,FX-5.457,F+.794,E+.835,H-1.391)
    p=part(s,'research_4_span','院间过街与走廊')
    bar(p,DR-.139,G+.673,K+.182,D2-5.486,LAND,E-.904)
    cover(s,p,DR,G+.673,K,D2-5.486)
    for x in (DR+8.124,DR+37.292):
        for y in (D+.921,D2-6.211):
            p.box('lab_rib',x,y,LAND*.5,.864,.783,LAND)
    for x,y,v in [(CX+.47,A,C),(CX+.47,C2,D),(CX+.47,D2,S),
                  (CX+.47,S2,F1),(DW+6.81,D2,F),(DW+.81,66.724,D)]:
        bar(p,x,y-.213,x+3.661,v+.081,MID,FLOORS[3])
        cover(s,p,x,y,x+3.661,v)
    bar(p,FR-.154,195.148,72.599,201.671,MID,FLOORS[3])
    cover(s,p,FR,195.148,72.599,201.671)


def weave(s):
    """16, visible envelope only. The lozenge motif uses solid and open tiles."""
    from math import degrees
    from four_frame import T,VR,V,V2,VH
    p=s.site('04_science','vivarium','动物房 · 菱纹外墙',*BASE,deg=degrees(T),tags=(16,))
    x,u,y,v=DW,VR,V,V2
    cover(s,p,x,y,u+1.337,v)
    p.slab('base',x,y,u,v,-.094,0.)
    p.slab('inside',x+.517,y+.914,u-.73,v-.545,.031,E+.16)
    for a,b in [((x,y),(u,y)),((u,y),(u,v)),((u,v),(x,v)),((x,v),(x,y))]:
        glazed(p,a,b,.218,LAND,1.531,PALE,'lab_rib')
        p.wall('lab_ash',a,b,.017,.318,.281)
        p.wall('rush',a,b,LAND-.272,LAND+.301,.592)
        d=dist(a,b)
        for i in range(round(d/4.006)+1):
            q=local(a,b,d*i/round(d/4.006))
            p.box('pearl',*q,LAND*.5,.32,.318,LAND)
    for a,b in [((u,v),(x,v)),((x,v),(x,y))]:
        for z,t in LEVELS[1:]:face(p,a,b,z,t)
    p.slab('marl',u-.613,y,u-.058,y+9.453,LAND,VH)
    for i,(z,t) in enumerate(LEVELS[1:]):
        p.slab('marl',u-.545,y+8.992,u,v,z,z+1.068)
        p.slab('lab_ash',u-.516,y+8.932,u,v,t-1.451,t)
        p.slab('lab_red',u-.464,y+9.031,u-.153,v,z+1.028,t-1.347)
        glazed(p,(u-.13,y+9.747),(u-.13,v),z+1.147,t-1.571,1.813,
               ('lab_rose','lab_base','lab_red','rush'),'mulberry',cross=0)
        for j in range(4):
            p.slab('pearl',u-.21,y+9.08,u+.246,v,z+.197+j*.76,z+.331+j*.76)
    p.slab('lab_ash',u-.579,y+8.91,u,v,FLOORS[-1],VH)
    p.slab('graphite',x,y+.104,u,y+.485,LAND,VH)
    # Two larger dark sets near the corners, a finer offset weave elsewhere.
    nx=20
    nz=24
    w=(u-x)/(nx+.5)
    h=(VH-LAND)/nz
    for j in range(nz):
        b=LAND+h*(j+.5)
        p.box('marl',(x+u)/2,y-.044,b,u-x,.068,.184)
        p.slab('pearl',u-.118,y+.042,u+.265,y+9.433,b-.113,b+.134)
        for i in range(nx):
            if (i,j) in {(3,14),(4,15),(5,14),(5,13),(6,13),(7,14),(8,13),(15,14),
                         (16,15),(17,14),(18,13),(19,14),(4,6),(6,8),(11,11),(14,7)}:continue
            a=x+w*(i+.5+(j%2)*.5)
            k='lab_ash' if (5*i+7*j)%11 in (1,2,6) else 'lab_lip'
            depth=.238+.062*((i*11+j*3)%4)
            p.beam(k,(a-w*.413,y-.087,b),(a+w*.414,y-.087,b),depth,h*.862)
            p.beam('pearl',(a-w*.347,y-.251,b-.471*h),(a+w*.343,y-.251,b+.471*h),.153,.141)
    p.slab('lab_lip',x,y,u,y+.322,VH-.239,VH)
    p.slab('lab_lip',x,y,x+.339,v,VH-.242,VH)
    # Roof grille read in silhouette. No interpretation of contents.
    lattice(p,x,y,u,v,VH,E+.497)
    s.meta['quad_four']['16']=(*point((x+u)/2,y,.035),AX)


def build(s):
    import four_walk,four_garden
    s.meta['quad_four']={'origin':BASE,'15':(*point(43.871,0.,FLOORS[0]),AX)}
    first(s)
    second(s)
    rear(s)
    weave(s)
    four_walk.build(s)
    four_garden.build(s)
