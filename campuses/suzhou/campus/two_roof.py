"""#13. Four long banks with a more open north face on D."""
from two_frame import W,E,N,D,B,S,TOP,ROOF,FLOORS,COURT_N,COURT_S,part

BAYS=15
PITCH=(E-W)/BAYS


def bank(p,y,Y,north):
    # Stay on the opaque ring. A visible slot remains above each planted court.
    z=FLOORS[-1]
    p.slab('slate',W+.144,y+.157,E-.144,Y-.157,z-.04,ROOF+.08)
    for a in [y+.081,Y-.081]:
        open_side=north and a>Y-.143
        if not open_side:
            p.box('perforated',(W+E)/2,a,(ROOF+TOP)/2,E-W,.076,TOP-ROOF)
        for i in range(BAYS+1):
            x=W+(E-W-.147)*i/BAYS+.0735
            p.box('lab_mesh',x,a,(TOP+z)/2,.147,.162,TOP-z)
            p.box('lab_cap',x,a,(TOP+z)/2,.373,.115,TOP-z)
        for i in range(1,6):
            u=ROOF+(TOP-ROOF)*i/6
            p.box('lab_rib',(W+E)/2,a,u,E-W,.165,.114 if open_side else .298)
        for h in (ROOF+.101,TOP-1.082,TOP-.139):
            p.box('lab_mesh',(W+E)/2,a,h,E-W,.263,.278)
    for a in (W+.121,E-.121):
        p.box('lab_mesh',a,(y+Y)*.5,(z+TOP)/2,.242,Y-y,TOP-z)
        for i in range(1,5):
            p.box('lab_rib',a,y+i*(Y-y)/5,(z+TOP)/2,.265,.112,TOP-z)
    for i in range(BAYS+1):
        x=W+(E-W-.198)*i/BAYS+.099
        p.box('lab_cap',x,(Y+y)*.5,TOP-.206,.198,Y-y,.412)
        p.box('lab_mesh',x,(Y+y)*.5,TOP-1.131,.187,Y-y,.214)
    for j in range(1,4):
        u=y+(Y-y)*j/4
        p.box('lab_rib',(W+E)/2,u,TOP-.28,E-W,.193,.367)
        for i in range(0,BAYS+1,3):
            p.box('lab_rib',W+i*PITCH,u,(ROOF+TOP)/2,.207,.354,TOP-ROOF)
    for i in range(BAYS):
        x=W+(i+.5)*PITCH
        for j in range(2):
            u=y+(Y-y)*(.249+.496*j)
            height=1.47 if north else 2.637
            p.box('steel',x,u,ROOF+height*.5,PITCH-.641,4.394,height)
            for a in (-1,1):
                p.cylinder('iron',x,u+a*1.14,ROOF+height-.014,ROOF+height+.161,.827,12)
                p.cylinder('carbon',x,u+a*1.14,ROOF+height+.151,ROOF+height+.179,.621,12)


def build(s):
    p=part(s,'two_cage','B、D 屋顶构架与机组')
    for y,Y in [(COURT_N[0]+.182,N),(D,COURT_N[1]-.172),
               (COURT_S[0]+.179,B),(S,COURT_S[1]-.163)]:
        bank(p,y,Y,Y==N)
