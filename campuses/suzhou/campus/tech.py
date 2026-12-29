"""Science building 21. Register the two northern courts to G18 and F32.

X east, Y north in the campus map grid. The local façade coordinate u
increases to the viewer's right. Projections v are positive outwards.
The bright inner fold is a real reveal, including the sloping sill.
"""
from geometry import rect
from facade import glazed
from signs import relief
from tech_frame import CENTER,PLAN

WIDTH,DEPTH,GAP,Y0,BASE,PITCH,HEAD,ONSET,SHIFT,OPEN,LOW=PLAN
Y1=Y0+DEPTH
HEIGHT=BASE+8*PITCH
GROUP='11_innovation'


def part(s,key,name,deg=0,level=0):
    return s.site(GROUP,'tech_'+key,'科创大厦 | '+name,*CENTER,deg=deg,level=level,tags=(21,))


class Wall:
    def __init__(self,m,x0,y0,x1,y1,face):
        self.m=m
        self.xy0,self.u,self.length={
            'N':((x1,y1),(-1,0),x1-x0),'W':((x0,y1),(0,-1),y1-y0),
            'S':((x0,y0),(1,0),x1-x0),'E':((x1,y0),(0,1),y1-y0)}[face]

    def point(self,u,v=0):
        x,y=self.xy0
        dx,dy=self.u
        return x+u*dx+v*dy,y+u*dy-v*dx

    def band(self,mat,a,b,z0,z1,v0,v1):
        self.m.slab(mat,*self.point(a,v0),*self.point(b,v1),z0,z1)

    def fold(self,mat,a,b,z0,z1,v0,v1,low,high):
        # bottom at each end, top at each end, all in elevation
        self.m.solid(mat,[(*self.point(u,v),z)
              for h,k in ((z0,z1),(low,high))
              for u,v,z in ((a,v1,h),(b,v1,k),(b,v0,k),(a,v0,h))])

    def screen(self,a,b,z0,z1,v,glass='vision',step=1.49,cross=1):
        glazed(self.m,self.point(a,v),self.point(b,v),z0,z1,step,glass,'charcoal',cross=cross)


def course(w,r,roof=HEIGHT,*,start=0,end=0,count=19,sign=0,accent=0,gray='titanium'):
    pitch=w.length/count
    top=roof-PITCH*r
    low=top-PITCH
    foot=top-HEAD-LOW*PITCH
    z=low+.418
    n=count-1-(r%2)
    left=pitch*(ONSET+r%2*SHIFT)
    a=0. if start==0 else left+(start-.169)*pitch
    b=w.length if end==0 else left+(n-end-.169)*pitch
    if b<a:return
    # backpan, below the outer plates and the folded returns
    w.band('inside',a,b,low,top,-.722,-.587)
    w.band('iron',a,b,low,top,-.561,-.536)
    prev=a
    for j in range(start,n-end):
        L=left+j*pitch
        B=L+pitch*OPEN
        A=L+pitch*.492
        # Each sill turns through half a module to the jamb of the next course.
        # Key points on the nominal façade are also vertices of these solids.
        w.band(gray,prev,L,low+.018,top-.015,-.553,-.019)
        w.band('cherry',L-.059,L,foot,top,-.497,0.)
        red=accent==1 and j>=n-6 or accent==-1 and j<6
        w.band('cherry' if red else gray,L,B,top-HEAD,top,-.552,0.)
        w.band('vermilion' if red else 'iron',L,B,top-HEAD,top-HEAD+.056,0.,.033)
        w.band('scarlet',L-.059,L,foot,top-HEAD,0.,.031)
        w.band('carbon',B-.033,B,z,top-HEAD,-.509,-.003)
        w.fold(gray,L,A,low+.016,low+.016,-.553,-.018,foot-.044,z-.044)
        w.fold('cherry',L,A,foot-.054,z-.054,-.486,0.,foot,z)
        w.fold('scarlet',L-.016,A+.013,foot-.052,z-.052,0.,.05,foot+.03,z+.03)
        w.band(gray,A,B,low+.016,z-.044,-.553,-.018)
        w.band('cherry',A,B,z-.055,z,-.486,.007)
        w.band('cherry',A-.034,A+.036,low,z,-.491,.039)
        glass='carbon' if sign==1 and j>=n-4 or sign==-1 and j<4 else (
                    'vision','vision','graphite','vision','jade','vision','sky','vision')[(j+r*5+j//4)%8]
        w.band(glass,L-.008,B-.023,z-.01,top-HEAD+.012,-.52,-.454)
        w.band('charcoal',L,B,z+.209,z+.261,-.457,-.424)
        prev=B+.019
    w.band(gray,prev,b,low+.015,top-.015,-.553,-.018)
    w.band('rouge',a,b,top-.017,top,-.394,.009)


def room(w,a,b,top,depth,height,*,raised=False,corner=False):
    # Recessed double-height lobby, with a projecting glazed upper box.
    low=top-height
    z=top-height*(.51 if raised else .44)
    w.screen(a,b,low,z,-1.751,'graphite',cross=0)
    w.screen(a,b,z,top-.19,-.621,'vision',cross=0)
    w.band('iron',a,b,z-.213,z,-1.834,-.583)
    w.band('scarlet',a,b,z-.138,z,-1.832,depth)
    w.band('carbon',a,b,top-.318,top,-1.87,.008)
    if raised:
        w.screen(a,b,z+.122,top-.237,depth-.071,'sky',step=1.174,cross=0)
        w.band('cherry',a,b,top-.175,top,-.721,depth+.023)
    else:
        w.screen(a,b,low+.19,z-.132,depth-.152,'vision',step=1.205,cross=0)
        w.band('rouge',a,b,low,low+.24,-1.818,depth)
    if not corner:
        w.band('vermilion',a,a+.319,low,top,-1.828,depth+.05)
    if not raised or corner:
        w.band('vermilion',b-.402,b,low,top,-1.828,depth+.05)


def outer(w,face,block):
    sign={('c','W'):1,('d','N'):-1}.get((block,face),0)
    accent=sign or {('d','W'):-1,('c','N'):-1}.get((block,face),0)
    for r in range(8):
        start=end=0
        if block=='c' and face=='N' and r in (3,4):start=5
        if block=='c' and face=='W' and r in (4,5):end=4
        if block=='d' and face=='N' and r in (2,3):start=5
        if block=='d' and face=='N' and r in (5,6,7):end=5
        if block=='d' and face=='W' and r in (5,6,7):start=6
        if block=='d' and r in (4,5):
            if face=='E':start=5
            if face=='S':end=4
        color=accent if r>=2 or face=='W' else 0
        if block=='d' and face=='E':color=-1
        course(w,r,start=start,end=end,sign=sign if r==0 else 0,accent=color)
    if block=='c' and face=='N':
        room(w,0.,16.321,HEIGHT-3*PITCH,1.756,2*PITCH)
    if block=='c' and face=='W':
        room(w,w.length-14.281,w.length,HEIGHT-4*PITCH,1.783,2*PITCH)
    if block=='d' and face=='N':
        room(w,0.,16.447,HEIGHT-2*PITCH,1.517,2*PITCH)
        room(w,w.length-17.672,w.length,BASE+3*PITCH,.424,2*PITCH,raised=True)
        w.screen(w.length-17.91,w.length,BASE,BASE+PITCH,-.619,'graphite')
        w.band('carbon',w.length-17.91,w.length,BASE+PITCH-.401,BASE+PITCH,-1.119,.63)
    if block=='d' and face=='W':
        room(w,0.,21.799,BASE+3*PITCH,.412,2*PITCH,raised=True,corner=True)
        w.screen(0.,21.799,BASE,BASE+PITCH,-.559,'graphite')
    # The projecting corner is around the back from G18. The telephoto V195
    # sees the slim lip of its canopy and a two-storey cut in both façades.
    if block=='d' and face=='S':
        room(w,w.length-12.531,w.length+.938,HEIGHT-4*PITCH,1.043,2*PITCH)
    if block=='d' and face=='E':
        room(w,-.968,15.589,HEIGHT-4*PITCH,1.056,2*PITCH,corner=True)
    # Utility coping and a row of short brackets discernible against the sky.
    w.band('carbon',0.,w.length,HEIGHT-.113,HEIGHT+.034,-.76,-.061)
    for i in range(19):
        u=(i+.5)*w.length/19
        w.band('iron',u-.018,u+.018,HEIGHT,HEIGHT+.425,-.28,-.239)
        w.band('steel',u-.039,u+.039,HEIGHT+.364,HEIGHT+.41,-.313,.227)


def sign(s,block,x0,x1):
    # Noto typesetting of the public name. Text and backing are replaceable.
    if block=='c':
        x,y,angle=-x0,-Y0-6.005,180.
    else:
        x,y,angle=Y1,-x1+6.479,90.
    p=part(s,block+'_name',block.upper()+' 座 | 中英文楼名',angle)
    for u in (-4.152,-2.87,-1.48,0.,1.48,2.87,4.152):
        p.box('iron',x-.118,y+u,HEIGHT-2.973,.739,.046,2.145)
    for z in (2.107,2.841,3.874):
        p.box('iron',x+.214,y,HEIGHT-z,.051,8.492,.042)
    relief(p,'opal','science',x+.387,y,HEIGHT-2.376,.159,.896,1.033,source='tech-signs.json')
    relief(p,'opal','english',x+.352,y,HEIGHT-3.878,.125,.956,1.19,source='tech-signs.json')


def ribbons(x0,x1,y0,y1,u,v,d,e):
    return [(x0,y0,x1,v),(x0,e,x1,y1),(x0,v,u,e),(d,v,x1,e)]


def ground(w,pedestrian,base=BASE):
    # The hypothesis for the unphotographed rear is a through vestibule
    # on the axis of each court, flanked by commercial/lab glazing.
    mid=w.length*.5
    panes=[(1.696,w.length-1.696)]
    if pedestrian:
        panes=[(1.696,mid-2.886),(mid+2.886,w.length-1.696)]
        w.band('carbon',mid-3.151,mid+3.151,4.37,base-.39,-1.734,-1.511)
        w.band('iron',mid-4.133,mid+4.133,4.214,4.42,-1.688,1.88)
        w.band('cherry',mid-4.135,mid+4.135,4.215,4.349,1.87,1.931)
    for a,b in panes:
        w.screen(a,b,.058,base-.763,-1.696,'vision',step=1.864)
        w.band('slate',a,b,.061,.282,-1.829,-1.652)
    for j in range(7):
        u=(w.length-2.993)*j/6+1.4965
        if j==3 and pedestrian:continue
        w.band('titanium',u-.351,u+.351,.045,base-.332,-1.381,-.623)
    w.band('carbon',0.,w.length,base-.743,base,-1.747,0.)
    w.band('cherry',.824,w.length-.824,base-.063,base-.026,0.,.021)


def well(s,park,key,x0,x1,y0,y1):
    title=key.upper()
    w=part(s,key+'_well',title+' 座 | 采光庭、通廊与屋面')
    x=(x0+x1)*.5
    y=(y0+y1)*.5
    a,b=x-8.561,x+8.561
    c,d=y-8.734,y+8.734
    for X,Y,U,V in ribbons(x0+.569,x1-.569,y0+.569,y1-.569,a,c,b,d):
        w.slab('shell',X,Y,U,V,BASE-.573,BASE)
        w.slab('roof',X,Y,U,V,HEIGHT-.882,HEIGHT-.244)
    for z in (BASE,BASE+PITCH,BASE+PITCH*2,BASE+PITCH*3,
              BASE+PITCH*4,BASE+PITCH*5,BASE+PITCH*6,BASE+PITCH*7):
        for X,Y,U,V in ribbons(a-.795,b+.795,c-.789,d+.789,a,c,b,d):
            w.slab('carbon',X,Y,U,V,z,z+.826)
            w.slab('cherry',X,Y,U,V,z+.746,z+.814)
        for p,q in (((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))):
            glazed(w,p,q,z+.826,z+PITCH,1.779,'graphite','carbon')
    w.path('alloy',rect(x,y,b-a+.301,d-c+.301),.316,.76,HEIGHT+.12,True)
    for j in (-1,1):
        for p in (-1,1):
            w.box('slate',x+j*8.803,y+p*8.903,BASE*.5,.73,.69,BASE)
        for X in (x-2.886,x+2.886):
            glazed(w,(X,y+j*8.738),(X,y+j*(DEPTH*.5-1.659)),.063,BASE-.473,
                   2.043,'jade','iron')
        for X in (a,b):
            glazed(w,(X,y+j*8.734),(x+(2.886 if X==b else -2.886),y+j*8.734),
                   .063,BASE-.36,1.811,'vision','iron')
        glazed(w,(x+j*8.561,c),(x+j*8.561,d),.063,BASE-.35,1.723,'vision','iron')
        w.slab('step',x+2.57*j,y-6.022,x+7.245*j,y+5.776,.057,.429)
        w.slab('lawn',x+2.813*j,y-5.815,x+7.109*j,y+5.562,.422,.484)
        park.local(w,'tree',x+4.986*j,y+2.01*j,.487,j*.31,k=.789,conf=1 if j<0 else 0)
        for i in (-1,0,1):
            w.box('cedar',x+2.625*j,y-1.298*i,.476,.417,1.267,.089)
        for k in range(6):
            w.box('opal',x+j*1.856,y+(k-2.5)*8.162,BASE-.586,.163,3.07,.044)
    # Small roofs either side of the open well are derived from the map.
    for sign in (-1,1):
        X=x+sign*16.148
        w.box('slate',X,y,HEIGHT+.412,9.344,12.893,1.461)
        w.box('alloy',X,y,HEIGHT+1.165,9.527,13.071,.141)
        for i in range(5):
            w.box('roof',X+sign*4.686,y,HEIGHT+.11+i*.167,.05,8.997,.089)
        for i in (-1,1):
            w.box('alum',X,y+i*3.204,HEIGHT+1.43,3.469,2.012,.426)
    # Lift/service projection into the well, on the side nearer the other tower.
    side=1 if key=='c' else -1
    w.box('titanium',x+side*7.692,y,(HEIGHT+BASE)*.5,2.017,8.819,HEIGHT-BASE)
    w.box('alloy',x+side*7.692,y,HEIGHT+.246,2.103,8.919,.527)
    for j in range(7):
        w.box('charcoal',x+side*6.681,y,BASE+(j+1)*PITCH,.041,8.83,.12)
    return a,c,b,d


def tower(s,park,i):
    side=-1 if i==0 else 1
    key='cd'[i]
    m=part(s,key,key.upper()+' 座 | 错列折窗与底层外廊')
    x=side*(GAP+WIDTH)*.5
    x0,x1=x-WIDTH*.5,x+WIDTH*.5
    s.avoid(m,rect(x,(Y0+Y1)*.5,WIDTH+1.61,DEPTH+1.61))
    m.slab('terrazzo',x0,Y0,x1,Y1,-.142,.063)
    for face in 'NWSE':
        w=Wall(m,x0,Y0,x1,Y1,face)
        outer(w,face,key)
        ground(w,face in 'NS')
    void=well(s,park,key,x0,x1,Y0,Y1)
    sign(s,key,x0,x1)
    s.meta['tech_'+key]=dict(xy=(x0,Y0,x1,Y1),well=void,base_m=BASE,roof_m=HEIGHT,
                             pitch_m=PITCH,courses=8,modules=19)
