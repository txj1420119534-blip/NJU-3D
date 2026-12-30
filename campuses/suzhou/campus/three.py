"""The two parallel bars of 14. External form from M1, M2, V125.
Open circulation is inferred. Fit-out of the closed rooms is omitted.
"""
from math import dist
from geometry import rect
from facade import glazed,local
from three_frame import (part,point,L,R,D,H,N,B,TOP,EAVE,CAP,W,U,V,A,K,S,BACK,BASE)

FLOOR=.056
FLOORS=(FLOOR,4.85375,9.28183,13.76316,18.29644,22.85283)
PALE=('lab_blue','vision','graphite','lab_blue','ink','jade')
FIRST=S+B+.916
LAST=N-BACK-B-.847
PASS=81.193


def cover(s,p,x,y,u,v,overhead=False):
    s.avoid(p,[(x,y),(u,y),(u,v),(x,v)],overhead=overhead)


def face(p,a,b,lo,hi,ground=False,palette=PALE,lip='lab_lip',inset=.427):
    d=dist(a,b)
    n=max(1,round(d/1.257))
    def at(x,h=0.):return local(a,b,x,h)
    p.wall(lip,a,b,hi-1.824 if ground else hi-1.325,hi+.017,.313)
    p.wall('lab_ash',a,b,hi-.168,hi,.342)
    p.wall('lab_ash',a,b,lo-.089,lo+.228 if ground else lo+.777,.316)
    top=hi-1.771 if ground else hi-1.288
    p.wall('alloy',at(0.,-.214),at(d,-.214),top-.071,top+.123,.827)
    low=lo+.139 if ground else lo+.713
    p.wall('slate',at(0.,-.211),at(d,-.211),low-.041,low+.043,.801)
    glazed(p,at(0.,-inset),at(d,-inset),low,top,1.267,palette,'charcoal',
           mull=.063,cross=0,splits=n)
    for i in range(n+1):
        v=i*d/n
        if i%4==0 or i==n:
            p.wall('ivory' if ground else 'lab_screen',at(v-.061,-.204),at(v+.059,-.204),
                   low-.07,top+.18,.691)
        if i and not i%3 and i!=n:
            p.wall('base',at(v-.013),at(v+.013),hi-1.312,hi,.334)


def strip(p,x,y,u,v,lo,hi,ground=False):
    p.slab('inside',x+.637,y+.757,u-.62,v-.712,lo-.026,hi-.24)
    face(p,(x,y),(u,y),lo,hi,ground)
    face(p,(u,v),(x,v),lo,hi,ground)
    if not ground:p.slab('lab_ash',x,y,u,v,lo-.213,lo+.024)


def roof(p,x,y,u,v,z,h,count,east=False):
    """A free-standing double rank of lattice screens in the aerial silhouette."""
    depth=h-z
    p.slab('tar',x,y,u,v,z-.162,z)
    for a,b in [((x,y),(u,y)),((u,y),(u,v)),((u,v),(x,v)),((x,v),(x,y))]:
        d=dist(a,b)
        p.wall('lab_screen',a,b,z,h-.216,.209)
        p.wall('lab_lip',a,b,h-.231,h,.263)
        for j in range(1,9):
            t=z+depth*j/9
            p.wall('alloy',local(a,b,0.,.132),local(a,b,d,.132),t,t+.059,.078)
        steps=max(3,round(d/4.883))
        for j in range(steps+1):
            q=local(a,b,d*j/steps)
            p.box('lab_lip',*q,z+.5*depth,.247,.239,depth+.021)
    # C has fine transverse stripes, A and B have thicker slatted bays.
    def at(l,m):return (x+m,y+l) if east else (x+l,y+m)
    w,k=(v-y,u-x) if east else (u-x,v-y)
    for j in range(count+1):
        a=w*j/count
        p.wall('lab_lip',at(a,0),at(a,k),h-.439,h,.259 if not east else .474)
        if j%3==0:
            p.box('steel',*at(a,k*.5),(h+z)/2,.276,.329,depth)
    for j in range(5):
        m=k*j/4
        p.wall('lab_lip',at(0,m),at(w,m),h-.461,h,.219)
    for j in range(count):
        a=w*j/count
        if j%6==5 or east and 17<=j<21:continue
        for f in (.24,.73):
            l,m=at(a+w/count*.46,k*f)
            width,height=(7.18,2.134) if east else (2.174,6.682)
            p.box('alum',l,m,z+.82,width,height,1.681)
            p.box('lab_screen',l,m,z+1.726,width+.12,height+.11,.159)
            p.box('slate',l,m,z+1.857,width*.83,height*.81,.112)
            if not east:
                p.beam('ivory',(*at(a,k*f-2.989),z+1.392),
                       (*at(a+w/count,k*f+2.171),h-.239),.117)
    p.slab('slate',x+.31,y+.38,x+.94,v-.36,z+.05,z+.849)
    # Preserve exact survey corners, independent of projecting caps.
    for i in (x,u-.211):
        for j in (y,v-.212):p.slab('lab_lip',i,j,i+.211,j+.212,h-.51,h)


def core(s,p,x,y,u,v):
    cover(s,p,x,y,u,v)
    p.slab('base',x,y,u,v,-.197,0.)
    p.slab('lab_ash',x,y,u,v,0.,CAP-.318)
    p.slab('alloy',x,y,u,v,CAP-.338,CAP)
    p.slab('base',x+.349,y+.387,u-.351,v-.393,CAP,CAP+.032)
    for j in range(12):
        h=CAP*(j+1)/13
        for Y in [y,v]:
            p.box('base',(x+u)/2,Y,h,u-x+.043,.035,.031)
    for j in range(1,5):
        for Y in [y,v]:
            p.box('stone',x+j*(u-x)/5,Y,CAP*.5,.022,.045,CAP-.32)
    for k in (x,u):
        for i in range(5):
            p.box('steel',k,(y+v)/2,2.66+4.696*i,.058,1.833,2.32)
            p.box('jade',k,(y+v)/2,2.66+4.696*i,.071,1.681,2.148)


def passage(p,x,u,y,v):
    # A completely open bay, with separate piers and a soffit.
    p.slab('step',x-.28,y-.367,u+.09,v+.281,-.161,FLOOR)
    for k in (x,u):
        p.box('lab_ash',k,(y+v)/2,2.436,.274,v-y,4.764)
        p.box('stone',k,(y+v)/2,.368,.341,v-y,.581)
        for j in range(5):
            a=y+1.33+(v-y-2.66)*j/4
            p.box('pearl',k,a,2.422,.759,.738,4.767)
            p.box('steel',k,a,2.617,.814,.174,1.451)
    p.slab('cloud',x,y,u,v,4.618,4.922)
    for i in (-1,1):
        p.box('opal',(x+u)*.5+i*1.833,(y+v)/2,4.583,.111,v-y-.311,.083)
    for j in range(6):
        p.box('oak',(x+u)*.5,y+1.931+4.481*j,4.57,u-x,.121,.121)


def ab(s):
    p=part(s,'research_3','A、B 座 · 实墙竖筒与长窗')
    for y in [0.,N-H]:
        for x,u in [(0.,L),(R,D)]:core(s,p,x,y,u,y+H)
        # Lower end blocks facing the west lawn.
        cover(s,p,W,y,U,y+H)
        p.slab('base',W,y,U,y+H,-.174,0.)
        for i,(lo,hi) in enumerate(zip(FLOORS,FLOORS[1:])):
            strip(p,W,y,U,y+H,lo,hi,i==0)
            face(p,(W,y+H),(W,y),lo,hi,i==0)
        p.slab('lab_ash',W,y,U,y+H,FLOORS[-1]-.019,V)
        p.slab('slate',W+.351,y+.313,U-.379,y+H-.374,V,V+.028)
        for i in range(5):
            y0=y+H*i/5.
            p.box('pearl',W,y0+H/10,V*.5,.914,.49,V)
        p.slab('steel',U,y+.178,.055,y+H-.336,.021,23.94)
        p.slab('lab_lip',U,y+.122,0.,y+H-.193,23.91,24.025)
    # The façade ends X=K on grade. Its ribbon spans the open bay above.
    for j,(y,v) in enumerate(((0.,FIRST),(LAST,N))):
        g=K if not j else K-.024
        cover(s,p,L,y,g,v)
        p.slab('base',L,y,g,v,-.188,0.)
        if not j:
            for x,u in ((L,A),(A,27.081),(55.997,g)):
                strip(p,x,y,u,v,FLOOR,FLOORS[1],True)
                p.slab('base',x,y,u,v,0.,FLOOR)
            p.slab('inside',26.804,6.96,56.111,FIRST-.472,FLOOR,4.96)
            face(p,(56.021,v),(26.904,v),FLOOR,FLOORS[1],True)
        else:
            strip(p,L,y,g,v,FLOOR,FLOORS[1],True)
        passage(p,g,R,y,v)
        for i in range(1,5):
            lo,hi=FLOORS[i:i+2]
            strip(p,L,y,R,v,lo,hi)
        p.slab('lab_lip',L,y,R,v,FLOORS[-1]-.07,EAVE-.229)
        p.slab('alloy',L,y,R,v,EAVE-.27,EAVE-.08)
    r=part(s,'research_3_roof','A、B 座 · 双列构架')
    for yy in (S,N-BACK-B):
        roof(r,L,yy,R,yy+B,EAVE,TOP,24)
    # Two high links over a planted ground floor. M2 shows an open centre.
    for i,(x,u) in enumerate([(L-.053,L+4.896),(R-6.283,R+.056)]):
        for j,ht in enumerate(FLOORS[1:4]):
            r.slab('lab_lip',x,FIRST-.066,u,LAST+.079,ht-.367,ht)
            for k in (x,u):
                glazed(r,(k,FIRST),(k,LAST),ht,ht+3.906,1.649,PALE,'steel',cross=0)
                r.box('alloy',k,(FIRST+LAST)/2,ht+3.937,.248,LAST-FIRST,.938)
        r.slab('roof',x,FIRST,u,LAST,FLOORS[-2]-.492,FLOORS[-2])
        for j in range(1,7):
            t=FIRST+j*(LAST-FIRST)/7
            for k in (x+.285,u-.285):
                r.box('lab_ash',k,t,2.504,.61,.569,5.12)
    # The recessed west screen is visible between both stair cores.
    for i in range(4):
        a,b=FLOORS[i:i+2]
        strip(p,-12.317,H-.057,7.762,N-H+.067,a,b,i==0)
        face(p,(-12.317,N-H),(-12.317,H),a,b,i==0)
    p.slab('alloy',-12.317,H,7.762,N-H,FLOORS[4]-.21,FLOORS[4]+.431)
    cover(s,p,-12.317,H,7.762,N-H)
    cover(s,p,K,0.,R,FIRST)


def build(s,park):
    import three_steps,three_lake,three_garden
    from three_frame import AX
    s.meta['quad_three']={'origin':BASE,'anchor':(*point(PASS,0.,FLOOR),AX),
                          'floor':FLOORS,'front':(0.,K,R)}
    ab(s)
    three_steps.build(s)
    three_lake.build(s)
    three_garden.build(s)
