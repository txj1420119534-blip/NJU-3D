"""Student residences, food and service buildings. Podium roofs follow the guide."""
from math import pi,sin,cos,exp
from geometry import rect,arc,mapxy,rotate,GRID
from facade import block,glazed,hip,ribbon
from research import lab,link


def tower(s,park,id,code,u,v,w,d,floors=9,angle=0,front='ivory'):
    # Loop-corridor slabs have few openings on the end elevations.
    title={22:'知园',23:'仁园',24:'勇园',25:'诚园',26:'朴园',27:'勤园',28:'真园'}[id]
    p=s.site('05_housing',f'dorm_{id}_{code}',title+' | '+code,u,v,deg=angle,tags=(id,))
    h=3.36; start=4.08; top=start+(floors-1)*h
    s.avoid(p,rect(0,0,w+1.1,d+.8))
    # A double-skin slab. The recess between stone panels and shadow is real.
    p.box('inside',0,0,(top+.1)/2,w-.79,d-.68,top-.19)
    p.box('base',0,0,.11,w+.56,d+.58,.31)
    p.box('roof',0,0,top,w+.32,d+.31,.176)
    p.box(front,0,0,top+.275,w,d,.4)
    p.box('tar',0,0,top+.49,w-.51,d-.55,.088)
    p.box(front,w*.24,0,top+1.46,6.6,6.44,1.94)
    p.box('roof',w*.24,0,top+2.46,6.85,6.73,.19)
    # Entry and service fin, the stair screen is off-centre on one face.
    for side in (-1,1):
        y=d*.5*side
        glazed(p,(-w/2,y),(w/2,y),.07,start,1.85,'jade','charcoal',cross=1)
        p.box(front,0,y,(start+top)/2,w,.52,top-start)
        n=max(3,round((w-3.11)/3.87)); bay=(w-3.11)/n
        for i in range(n):
            x=(i+.5)*bay-w/2+1.555
            p.box('steel',x,y+.328*side,(start+top)/2,2.46,.151,top-start)
            p.box('cloud' if i%3 else 'limestone',x-bay*.46,y+.19*side,
                  (start+top)/2,.34,.373,top-start)
            for j in range(floors-1):
                z=start+h*j+h*.56
                panel='vision' if (i+3*j)%7 else 'bronze'
                p.box(panel,x,y+.453*side,z,2.31,.11,2.01)
                p.box('charcoal',x-.33,y+.484*side,z,.073,.132,2.07)
                if i%4==1:p.box('pearl',x,y+.437*side,z-1.06,2.46,.383,.108)
            if not i%2:p.box('cloud',x,y,.54*start,.319,.864,start*1.06)
        x=w*.143*side
        for j in range(4):
            p.box('alum',x+j*.387,y+.548*side,(start+top)/2,.238,.309,top-start)
        x=side*w/2
        p.box(front,x,0,top/2,.49,d,top)
        for j in range(6):
            p.box('limestone' if j%3==1 else front,x+side*.26,-d*.43+j*d*.16,
                  top/2,.141,d*.155,top-.3)
        p.box('vision',x+side*.39,d*.096,top*.56,.152,1.32,top*.719)
        p.box('iron',x+side*.44,d*.096,top*.56,.165,.116,top*.719)
    p.box('limestone',-.13*w,-d/2-1.94,3.78,9.76,4.33,.31)
    for i in (-1,1):
        p.box('iron',-.13*w+4.16*i,-d/2-3.52,1.85,.143,.192,3.71)
    p.box('step',-.14*w,-d/2-2.45,-.062,10.25,4.9,.14)
    for j in range(3):
        park.local(p,'bike',-1.8+j*.99,-d/2-2.64,.01,pi*.51)
    return p


def student_village(s,park):
    p=s.site('05_housing','community','一站式学生社区 | 三座木色山墙',542,474,tags=(34,))
    for x,y in ((-15.2,3.),(15.2,1.56)):
        w=12.91; d=19.71
        block(p,x,y,w,d,.03,2,3.74,'glass','charcoal','bronze',1.4)
        for g in (-1,1):
            # A full-depth ridge, extended eave and triangular clerestory.
            top=12.52
            p.inclined('roof',[(x,y-d*.61),(x+g*(w/2+1.05),y-d*.61),
                       (x+g*(w/2+1.05),y+d*.61),(x,y+d*.61)],[top,7.94,7.94,top],.38)
            for a in (-1,1):
                Y=y+d*.5*a
                p.poly('graphite',[(x,Y,7.56),(x+g*w/2,Y,7.56),(x,Y,12.31)])
                p.beam('teak',(x,y+d*.61*a,12.21),(x+g*(w/2+1.05),y+d*.61*a,7.71),.39)
        p.box('steel',x,y,12.57,.387,d*1.23,.174)
        s.avoid(p,rect(x,y,w+1.6,d+2.6))
    block(p,0,7.41,14.62,14.51,0,2,4.02,'glass','slate','vision',1.64)
    p.box('iron',0,-1.2,4.02,14.62,3.12,.24)
    s.avoid(p,rect(0,7.41,14.74,14.67))
    p.box('walk',0,-6.,-.082,49.,20.61,.183)
    for i in range(4):
        park.local(p,'human',sin(i*2.36)*8.,-13.6,.015,i+.4)
    for i in (-1,1):
        park.local(p,'tree',10.72*i,-14.31,.01,i*.43,k=.81,mode=0)


def food18(s,park):
    p=s.site('05_housing','canteen_18','十八食堂 | 玻璃悬檐与波形红线',466,530,tags=(38,))
    s.avoid(p,rect(0,0,63.42,55.72))
    p.box('walk',0,-1.,-.053,66.,63.,.143)
    # Twin glazed dining sides with a through-axis. Elevators at the rear.
    for i in (-1,1):
        block(p,i*20.78,0,17.56,44.86,.02,3,4.68,'glass','steel','jade',1.42)
        for j in range(6):
            p.box('brass',i*29.79,-22.33+8.81*j,7.24,.57,.32,14.49)
        p.box('rouge',i*11.2,-1.83,2.76,2.04,36.52,5.57)
        p.beam('scarlet',(i*9.8,9.8,.02),(-i*9.8,9.8,5.53),1.98,1.03)
    for z in (5.51,10.01,14.48):
        p.box('iron',0,0,z,57.21,43.38,.31)
    for y in (-22.81,22.81):
        glazed(p,(-12.,y),(12.,y),5.53,14.67,1.54,'clear','charcoal',cross=3)
        p.box('steel',0,y,5.51,32.7,.81,.81)
    for i in (-1,1):
        y=i*24.18
        for j in range(46):
            x=-31.5+j*63/46;X=x+63/46
            z=14.5+2.36*exp(-x*x/39.)
            Z=14.5+2.36*exp(-X*X/39.)
            p.poly('sky',[(x,y,z),(X,y,Z),(X,y,22.71),(x,y,22.71)])
            p.box('charcoal',x,y,(z+22.71)/2,.121,.44,22.71-z)
            p.beam('scarlet',(x,y,z),(X,y,Z),1.44,.63)
        p.box('iron',0,y,22.76,63.25,.52,.32)
        p.box('steel',31.5*i,0,18.68,.17,1.04,8.19)
        glazed(p,(31.39*i,-24.1),(31.39*i,24.1),14.51,22.63,1.41,'jade','iron',cross=0)
    p.box('roof',0,0,22.94,63.47,48.9,.21)
    p.box('tar',0,0,23.32,39.47,24.91,.72)
    for i in range(6):
        park.local(p,'human',sin(i*2.37)*14,-26.+i*.56,.025,i*.62)


def build_west(s,park):
    # The rows of the planned third phase across the canal west of zhen
    # are absent in Nov and Dec 2026 satellite scenes, kept unbuilt.
    for id,rows in [
            (28,[(468,228,61,19,10)]),
            (27,[(466,305,62,19,10),(530,310,49,19,10),(466,347,63,17,10),
                 (538,374,52,19,10)]),
            (26,[(469,403,63,19,10),(469,466,63,19,10),(566,441,52,19,10)]),
            (25,[(591,487,47,19,10),(535,530,56,18,10)])]:
        for i,(u,v,w,d,h) in enumerate(rows):
            tower(s,park,id,chr(97+i),u,v,w,d,h,front='cloud' if i%2 else 'ivory')
    # The gable court occupies the gap between the staggered high blocks.
    student_village(s,park)
    food18(s,park)
    p=s.site('05_housing','retail_water','商业水街 | 沿街一层小铺',435,435,tags=(41,))
    # Ground-level shopping and a narrow pool parallel to the central path.
    p.slab('stone',-5.5,-27,7.3,26.4,-.15,.062)
    p.slab('pond',-4.9,-26.65,-1.5,26.12,.062,.093)
    for y in (-21.1,-9.61,4.,16.1):
        block(p,3.7,y,7.97,8.5,0,1,4.21,'glass','base','bronze',1.29)
        hip(p,3.7,y,8.09,8.8,4.96,1.74,.8,detail=False)
        p.box('walk',-3.1,y,.18,5.4,2.05,.23)
    s.avoid(p,rect(1.3,-.4,15,56))
    for id,key,title,u,v,w,d in [
            (5,'services','运营服务与校园报警中心',388,327,30,64),
            (6,'clinic','校医院苏州校区分院',526,182,29,23)]:
        q=s.site('05_housing',key,title,u,v,tags=(id,))
        lab(s,q,0,0,w,d,5,4.13,'cloud','graphite','plain',end=False)


def build_east(s,park):
    for id,rows in [
            (22,[(1109,604,22.,26.,8,0.),(1153,649,29.,19.,8,-31.)]),
            (23,[(726,154,49.,16.7,7,0),(746,189,41.5,17.1,7,0),
                 (770,229,47.5,17.,7,0),(812,216,38.4,16.,7,90),
                 (775,177,34.4,16.,7,90),(771,139,33.,16.,7,90)]),
            (24,[(669,135,49.,16.4,7,34),(714,117,47.4,16.1,7,15)])]:
        for i,(u,v,w,d,h,angle) in enumerate(rows):
            tower(s,park,id,chr(97+i),u,v,w,d,h,angle,'cloud' if i%2 else 'lightbrick')
    p=s.site('05_housing','east_service','勇园 | 门诊、快递与宿舍商业街',731,120,deg=12,tags=(7,42,43))
    for id,x,y,w,d in ((7,13,0,15.8,14.2),(42,18,-57.,13.6,9.),(43,-60.,-22.,20,14)):
        block(p,x,y,w,d,-.012,2,3.97,'glass','lightbrick','jade',2.1)
        s.avoid(p,rect(x,y,w,d))
    p=s.site('05_housing','canteen_17','十七食堂',805,170,deg=-13,tags=(37,))
    lab(s,p,0,0,28.4,36.2,3,4.47,'lightbrick','vision','plain',end=False)
