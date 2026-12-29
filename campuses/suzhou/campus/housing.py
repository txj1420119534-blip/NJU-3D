"""Student residences, food and service buildings. Podium roofs follow the guide."""
from math import pi
from geometry import rect
from facade import block,glazed,hip
from research import lab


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


def build_west(s,park):
    # The rows of the planned third phase across the canal west of zhen
    # are absent in Nov and Dec 2026 satellite scenes, kept unbuilt.
    import residence
    residence.build(s,park)
    import dining
    dining.build(s,park)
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
    for i,(u,v,w,d,h,angle) in enumerate([(1109,604,22.,26.,8,0.),(1153,649,29.,19.,8,-31.)]):
        tower(s,park,22,chr(97+i),u,v,w,d,h,angle,'cloud' if i%2 else 'lightbrick')
    northern(s,park)


def northern(s,park):
    import ren
    ren.build(s,park)
