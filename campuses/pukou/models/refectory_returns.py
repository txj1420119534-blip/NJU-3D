"""The north and south elevations retain distinct doors and landings."""
from math import pi
from contextlib import contextmanager
import dining as d
import refectory_east as g
from dining_apron import Q,barrier,part
from refectory_windows import panels,windows,pane,door,cladding


A,B=7.638,44.212
SIDE=d.HALF+2.209
RUN=d.HALF+1.481
END=d.DEPTH-.367
SECTIONS=(8.261,11.848,15.332,18.972,22.473,25.991,29.531,33.078,36.605,40.111,43.54)


@contextmanager
def face(p,q,k,y=d.HALF):
    angle=pi if k>0 else 0.
    with p.at(0.,k*y,0.,angle),q.at(0.,k*y,0.,angle):
        yield lambda a,b: (-b,-a) if k==1 else (a,b)


def edge(p,q,walls,k):
    with face(p,q,k) as span:
        # From 2-12_r the end panel is substantially blank. The back door
        # is at the junction of the ochre frame and the end panel.
        l,r=span(B,END)
        bays=[(*span(B+.083,B+1.694),3)]
        panels(p,q,walls,l,r,bays,1,3,5.561,d.WALL,seed=1)
        if k>0:
            cladding(p,q,*span(45.729,END),-.296,5.561)
            cladding(p,q,*span(B,45.729),-.243,g.LAND,finish="load_strip")
            door(p,q,*span(B,45.729),g.LAND,5.561)
            p.block(*span(B-.009,46.425),-1.991,.067,5.942,6.353,"load_cool")
            q.block(*span(B+.014,45.822),-.131,.03,5.573,5.954,"marble_buff")
            q.block(*span(44.28,46.389),-2.016,-1.976,5.964,6.024,"seam")
        else:
            windows(p,q,walls,l,r,[(*span(B+.123,B+1.719),3)],2.337,5.561,
                    1.214,5.561,seed=2)
            windows(p,q,walls,l,r,[(*span(46.177,50.183),7)],.445,1.175,-.267,1.214,
                    seed=1,finish="load_strip")
        # Northern end glimpsed from 3-04_b. The two lower courses and
        # southern opening proportions are carried around provisionally.
        cladding(p,q,*span(1.09,A),-.371,2.418)
        panels(p,q,walls,*span(1.09,A),[(*span(1.657,6.162),6)],0,3,
               2.418,d.WALL,seed=3)
        for u in (A-.39,END-.228):
            x=-k*u
            q.cyl(x,-.132,.151,.067,d.WALL-.183,"metal",8)
            for j in range(8):
                q.cyl(x,-.132,.471+1.997*j,.084,.051,"chrome_edge",8)


def middle(c,p,q,walls,k):
    north=k==1
    special=g.CAFE if north else g.TRUCK
    _,at,width,*_=special
    a,b=at-.417*width,at+.417*width
    # The cantilevered glazing projects beyond the masonry at first floor.
    # Its true supports are uncertain. The front edge and recess below are
    # visible in the rear lane. Close both short returns, leave no slit.
    with face(p,q,k) as span:
        l,r=span(A,B)
        cladding(p,q,l,r,-.314,1.311,finish="load_strip")
        cladding(p,q,*span(a,b),1.311,special[-1])
        for m,n in ((A,a),(b,B)):
            cuts=[x for x in SECTIONS if m+1.277<x<n-1.355]
            pts=[m,*cuts,n]
            openings=[(*span(x+.201,y-.201),max(2,round((y-x-.402)/.737)))
                      for x,y in zip(pts,pts[1:])]
            windows(p,q,walls,*span(m,n),sorted(openings),2.39,5.518,
                    1.311,5.518,guard=north,seed=1)
        for j in range(3):
            m=a+(b-a)*j/3
            n=a+(b-a)*(j+1)/3
            door(p,q,*span(m+.04,n-.04),special[-1],5.518)
            for u in (m+.02,n-.02):
                p.box(-k*u,.125,(special[-1]+5.518)/2,.045,.321,5.518-special[-1],"metal")
        for x in (10.46,23.972,34.633):
            q.cyl(-k*x,-.141,.331,.063,5.225,"stone",9)
    with face(p,q,k,RUN) as span:
        # The projecting window wall ends INSIDE each end pier. A
        # coplanar end cap shows up as pale patches on the red return.
        l,r=span(A+.475,B-.475)
        bays=[(*span(m+.079,n-.079),5) for m,n in zip(SECTIONS,SECTIONS[1:])]
        panels(p,q,walls,l,r,sorted(bays),1,3,5.661,d.WALL,seed=1+k)
        for x in SECTIONS:
            p.box(-k*x,-.013,10.654,.164,.281,8.129,"load_sash")
            q.box(-k*x,-.152,10.681,.072,.061,8.213,"chrome")
        for z in (d.SECOND,d.THIRD):
            p.block(l+.014,r-.014,-.218,RUN-d.HALF+.159,z-.781,z-.012,"load_strip")
            q.box((l+r)/2,-.253,z-.071,r-l-.048,.246,.125,"load_cool")
            q.box((l+r)/2,-.251,z-.717,r-l-.048,.242,.115,"stone")
        for sign in (1,-1):
            x=(A+.107) if sign<0 else (B-.136)
            p.box(-k*x,.698,10.861,.23,1.578,10.588,"load_cool")
        p.block(l+.012,r-.012,-.032,RUN-d.HALF+.111,d.WALL-.736,d.WALL-.049,"clad")

    a,b=sorted((k*d.HALF,k*SIDE))
    for left,right in ((A,A+.631),(B-.623,B)):
        p.block(left,right,a,b,-.182,14.361,"load_coral")
        q.box((left+right)/2,k*(SIDE+.007),7.153,right-left,.021,14.449,"load_coral")
        for j in range(1,9):
            z=j*1.606
            q.box((left+right)/2,k*(SIDE+.015),z,right-left,.023,.017,"load_red")
            q.box(left,(a+b)/2,z,.019,b-a,.013,"load_red")
            q.box(right,(a+b)/2,z,.019,b-a,.013,"load_red")
        barrier(c,left,right,a,b,-.147,14.32)
    p.block(A,B,a,b,14.361,15.016,"load_coral")
    p.block(A+.633,B-.624,a+.037,b-.037,5.522,5.891,"clad")
    q.box((A+B)*.5,k*(SIDE+.004),14.892,B-A,.043,.041,"load_red")


def hood(p,q,k):
    """The north cover is stayed back to the glazed band. Estimate
    thickness and the concealed southern entrance from the aerial."""
    north=k>0
    a=g.CAFE if north else g.TRUCK
    w=a[2]+(2.126 if north else .65)
    x=a[1]
    front=33.879 if north else 31.968
    rear=(SIDE-.355) if north else d.HALF+.012
    z=6.106 if north else 5.477
    p.box(x,k*(front+rear)*.5,z,w,front-rear,.139,"metal")
    q.box(x,k*front,z-.009,w+.107,.115,.184,"chrome_edge")
    for j in range(9):
        u=x+(j-4)*(w-.103)/8.
        q.box(u,k*(front+rear)/2,z-.108,.081,front-rear,.097,"rail")
        if not north or j not in (1,3,5,7):continue
        q.tube((u,k*(front-.114),z+.039),(u,k*(RUN+.213),z+2.087),.028,"rail",8)
        q.box(u,k*(RUN+.156),z+2.112,.177,.281,.187,"metal")
    for j in (-1,1):
        q.box(x+j*w*.318,k*(front+rear)*.5,z-.093,.764,.391,.069,"tube_light")


def build(c,walls):
    with part(c,"side_returns") as p,part(c,"side_details",1) as q:
        for k in (-1,1):
            edge(p,q,walls,k)
            middle(c,p,q,walls,k)
            hood(p,q,k)
            a,b=sorted((k*d.HALF,k*(d.HALF-.379)))
            barrier(c,.39,d.DEPTH-.058,a,b,-.341,d.WALL)
