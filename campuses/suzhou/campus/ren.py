"""Northern living district: Ren, Yong, the street and canteen 17.
Estimates from M2 roof contours and F 49–53 and 110–115 s. Only the public areas are
laid out. No individual dwelling layout is inferred behind the façades.
"""
from math import pi, radians

from geometry import AXIS, rect, rotate
from ren_frame import ANGLE, site
from facade import glazed
from signs import relief
import ren_east

STEP = 3.78
PITCH = 3.72
FIRST = 4.58
THETA = AXIS+ANGLE
# Block code, x, y, width, depth, angle, balcony rows, bay count, parapet.
# Roof terraces surround the service floor. A shaded top row is not a balcony.
REN = [('甲',0.,2.03,50.40,15.14,0,5,13,27.24),
       ('乙',53.56,14.49,40.06,14.02,90,7,10,34.62),
       ('丙',-25.61,43.86,50.42,15.14,0,5,13,27.24),
       ('丁',28.03,56.84,40.61,14.14,90,7,10,33.98),
       ('戊',-51.43,85.03,50.36,14.92,0,5,13,27.24),
       ('己',2.08,98.2,41.23,13.95,90,7,10,33.98)]
YONG = [('甲',-126.19,91.28,40.68,14.34,42.15,10,10,45.34),
        ('乙',-82.21,122.26,41.14,14.51,24.48,10,10,45.34),
        ('丙',-29.62,135.49,41.35,14.22,0,10,10,45.34)]


def part(s,key,label,x=0.,y=0.,angle=0.,tags=(23,),level=0):
    return s.part('05_housing',key,label,(*site(x,y),0.),THETA+angle,level=level,tags=tags)


def prototype(s,key,label,n,builder,*args):
    p=s.part('05_housing',f'room_{n}_'+key,label,proto=True,tags=(n,))
    builder(p,*args)
    return p


def balcony(p,k):
    # Projecting screen over each loggia, an open corner behind the tray,
    # split lower balustrade, true side walls and a recessed secondary skin.
    w=PITCH/2
    p.box('ivory',0,.832,.108,PITCH,1.867,.216)
    p.box('base',0,.87,STEP-.178,PITCH,1.78,.247)
    p.box('cloud',-w+.431,.178,STEP*.5,.862,.36,STEP)
    p.box('cloud',w-.139,.114,STEP*.5,.278,.236,STEP)
    p.box('mist',w-.089,.867,STEP*.5,.178,1.7,STEP)
    p.box('alabaster',0.,1.693,STEP*.5,PITCH,.147,STEP)
    p.box('jade' if k!=1 else 'graphite',.29,1.57,1.548,2.343,.079,2.628)
    for j in (-.891,-.224,.662,1.439):
        p.box('anodized',j,1.521,1.551,.048,.063,2.638)
    for z in (.245,2.26,2.869):
        p.box('anodized',.29,1.527,z,2.38,.076,.053)
    # Recessed side-colour fields, independent of the published photography.
    p.box(('cloud','claret','alabaster','alloy')[k],-1.35,1.422,1.85,.922,.357,3.379)
    p.box('ivory',-.017,-.01,.501,3.52,.217,.942)
    p.box('ivory',1.017,-.033,1.06,1.29,.162,.52)
    p.box('clear',-.292,.088,1.116,1.385,.033,.432)
    p.box('alum',-.275,.075,1.327,1.449,.069,.061)
    p.box('alum',-.291,.079,1.131,.041,.064,.392)
    p.box('ivory',-.016,.046,3.237,PITCH,.223,1.086)
    p.box('alloy',-.704,-.126,2.849,1.946,.114,.381)
    for i in range(6):
        p.box('base',-.704,-.194,2.706+.056*i,1.93,.053,.022)
    p.box('steel',-.734,-.047,3.489,.012,.062,.555)


def back_window(p,step=STEP):
    p.box('alabaster',0.,.124,step*.5,PITCH-.005,.165,step)
    p.box('jade',.073,.015,1.983,2.379,.056,1.786)
    for x in (-1.117,-.412,.259,1.269):
        p.box('iron',x,-.046,1.983,.047,.134,1.84)
    for z in (1.101,2.333,2.881):
        p.box('iron',.074,-.041,z,2.413,.131,.059)
    p.box('limestone',.072,-.082,1.056,2.486,.382,.114)
    p.box('stone',-1.624,-.051,step*.5+.009,.289,.216,step-.049)


def upper_vent(p):
    p.box('ivory',0.,.326,1.411,PITCH,.602,2.831)
    p.box('slate',.194,-.013,1.501,2.489,.108,2.919)
    for j in range(18):
        p.box('mist',.203,-.116,.161+.155*j,2.489,.158,.109)
    p.box('ivory',-.53,-.164,.556,1.891,.206,1.161)
    p.box('steel',-.19,-.215,1.351,.025,.081,2.735)


def kit(s,n):
    title='仁园' if n==23 else '勇园'
    items=[prototype(s,'bay_'+str(k),title+' | 凹阳台与玻璃栏板',n,balcony,k) for k in range(4)]
    return items+[prototype(s,'return',title+' | 背面窗台与横梃',n,back_window),
                  prototype(s,'fan',title+' | 顶层进风百叶',n,upper_vent)]


def side_panel(p,side,x,y,w,z,top,style):
    # Staggered two-tone ceramic panels on each blind end.
    rows=max(1,round((top-z)/3.663))
    columns=5
    h=(top-z)/rows
    for j in range(columns):
        t=y+(j+.5)*w/columns
        for i in range(rows):
            mat='shell'
            if (i+2*j+style)%8 in (2,4):
                mat='mist' if j%2 else 'stone'
            if (i-j+style)%11==3:
                mat='alloy'
            p.box(mat,x+side*.053,t,z+(i+.5)*h,.123,w/columns-.018,h-.014)
    p.box('ivory',x+.135*side,y+w-.051,(z+top)*.5,.101,.11,top-z+.13)


def endwall(p,x,side,d,z,h,wing,idx):
    # Narrow stair glazing flanked by a recessed loggia stack at the west
    # edge of the B, D and F end walls. The other ends have a broad screen.
    a=-d*.5
    p.box('base',x-side*.193,0,(z+h)*.5,.398,d,h-z)
    if wing:
        # In a +90 degree wing the local positive y end is west.
        strip=d*.5-3.64
        p.box('alabaster',x+side*.114,strip+1.76,(z+h)/2,.265,3.54,h-z)
        for i in range(round((h-z-3.)/STEP)):
            floor=z+STEP*i
            p.box('graphite',x+side*.232,strip+1.65,floor+1.98,.085,2.52,2.391)
            p.box('ivory',x+side*.302,strip+2.44,floor+1.207,.212,1.001,.782)
            p.box('clear',x+side*.34,strip+.994,floor+1.215,.038,1.082,.755)
            p.box('pearl',x+side*.335,strip+1.29,floor+1.596,.08,1.68,.051)
            for j in range(5):
                p.box('base',x+side*.307,strip+1.43,floor+.144+.086*j,.172,2.51,.044)
        p.box('steel',x+side*.271,strip+1.617,h-1.681,.114,2.819,2.558)
        for j in range(18):
            p.box('mist',x+side*.363,strip+1.617,h-2.897+.139*j,.164,2.803,.095)
        width=2.61
    else:
        strip=d*.5-1.23
        width=1.875
        p.box('alabaster',x+side*.063,strip+.6,(z+h)/2,.18,1.21,h-z)
    y=strip-width/2
    p.box('jade',x+side*.185,y,(z+h)*.5,.205,width,h-z)
    for t in (-.51,0.,.51):
        p.box('alum',x+side*.308,y+t*width,(z+h)*.5,.166,.091,h-z)
    for i in range(round((h-z)/2.16)+1):
        p.box('steel',x+side*.26,y,z+i*(h-z)/round((h-z)/2.16),.131,width,.077)
    side_panel(p,side,x,a,strip-width-a,z,h,idx)


def terrace(m,w,d,h,n):
    # Low service rooms, parapet, regular back rail and inclined rooftop kit.
    m.box('tar',0,0,h-1.675,w,d,.311)
    m.path('ivory',rect(0,0,w-.133,d-.133),.259,1.73,h,True)
    m.path('alum',rect(0,0,w-.133,d-.133),.264,.064,h+.02,True)
    # Two roof access cores. Omit the plant that would land inside a core.
    rooms=[(-w*.163,8.3),(w*.361,4.43)]
    for cx,width in rooms:
        m.box('cloud',cx,2.69,h-.539,width,4.86,2.43)
        m.box('alum',cx,2.69,h+.67,width+.23,5.05,.123)
        m.box('step',cx,2.69,h+.748,width-.48,4.25,.051)
        m.box('slate',cx+width/2-1.14,.204,h-.456,1.13,.177,2.108)
        m.box('steel',cx+width/2-1.14,-.098,h+.567,1.57,.762,.107)
        for off in (.27,.52):
            m.cylinder('iron',cx-width*.5+off,.163,h-1.52,h+.559,.084,7)
    for sign in (-1,1):
        u=sign*(w*.5-1.66)
        m.wall('pearl',(u,-d*.5+.1),(u,d*.5-.2),h-1.638,h+.045,.185)
        m.box('steel',u,2.141,h+.156,.11,.135,.66)
    m.box('alum',0,4.826,h-1.327,w-3.39,.178,.17)
    for j in range(n):
        x=(j-(n-1)/2)*PITCH
        if all(abs(x-cx)>width*.5+1.2 for cx,width in rooms):
            for offset in (-.641,.641):
                t=x+offset
                m.box('pearl',t,2.01,h-.867,1.07,1.087,1.324)
                m.cylinder('coalbrick',t,2.01,h-.204,h-.127,.412,9)
                for v in (-.327,-.15,.022,.202,.358):
                    m.box('steel',t,2.01+v,h-.117,.857,.026,.04)
                for j0 in range(9):
                    m.box('steel',t,1.46,h-1.37+.125*j0,.951,.064,.049)
        m.inclined('sky',rect(x,-2.69,3.35,2.42),(h-1.224,h-1.224,h-.118,h-.118),.087)
        for a in (-1.652,-.84,0.,.84,1.652):
            m.beam('alum',(x+a,-3.9,h-1.208),(x+a,-1.48,h-.106),.043,.061)
        for a in (-1.18,1.18):
            m.box('steel',x+a,-1.49,h-.847,.07,.067,1.39)


def tower(s,park,n,row,sk,idx,riverside=None):
    mark,x,y,w,d,deg,stories,bays,top=row
    angle=radians(deg)
    title=('仁园' if n==23 else '勇园')+mark
    key=f'dorm_{n}_{chr(idx+97)}'
    p=part(s,key,title+' | 架空底层与端墙',x,y,angle,(n,))
    m=part(s,key+'_roof',title+' | 屋面内院与设备',x,y,angle,(n,),level=1)
    s.avoid(p,rect(0.,0.,w+.74,d+.74))
    # At grade a recessed wall leaves a continuous covered edge. The north
    # service rooms remain separate objects, detached from the towers.
    p.box('base',0.,0.,-.088,w,d,.299)
    p.box('inside',0.,.316,(FIRST+top-1.61)*.5,w-.616,d-3.17,top-FIRST-1.64)
    p.box('base',0,0,FIRST-.211,w,d,.407)
    import ren_service
    public=n==24 and idx in ren_service.COUNTERS
    if public:
        ren_service.setback(p,w,d,idx)
    else:
        p.box('jade',0,.23,2.127,w-4.,d-4.48,4.162)
        # The glass finish alone used to transmit sightlines all the
        # way through the solid inner core, including the back towers.
        p.box('inside',0.,.23,2.127,w-5.32,d-6.23,4.01)
    river=deg==90
    outer=n==24 and idx==2
    for side in (-1,1):
        wall=side*(d*.5-2.04)+.23
        if not public or side>0:
            glazed(p,(-w/2+1.64,wall),(w/2-1.64,wall),.038,FIRST-.286,1.54,'jade','anodized')
        for j in range(bays+1):
            t=(j-bays/2)*PITCH
            p.box('stone',t,side*(d*.5-.86),2.13,.39,.45,4.263)
        if side==1 and river:ren_east.north(p,w*.5,d,top,idx)
        elif side==1 and outer:ren_east.yong_c(p,w*.5,d,top)
        else:endwall(p,w/2*side,side,d,FIRST,top,river,idx)
        p.box('ivory',side*(w*.5-.461),0.,2.148,.534,1.907,4.288)
    def add(item,u,v,z,turn=0.):
        a,b=rotate(u,v,angle)
        item.add(*site(x+a,y+b),z,THETA+angle+turn)
    if river:
        ren_east.river(p,w,d,top,idx,add,riverside)
    else:
        for j in range(bays):
            u=(j-(bays-1)*.5)*PITCH
            for i in range(stories):
                z=FIRST+STEP*i
                key=1 if (i+3*j+idx)%9==1 else (2 if (i+j)%3 else (3 if i%2 else 0))
                add(sk[key],u,-d*.5,z)
                add(sk[4],u,d*.5,z,pi)
            z=FIRST+STEP*stories
            add(sk[5],u,-d*.5,z)
        for side in (-1,1):
            gap=w*.5-PITCH*bays*.5
            # Leave the small window and curtain wall clear at the river end.
            if outer and side==1:gap-=.298
            u=side*(PITCH*bays+gap)*.5
            p.box('ivory',u,-d*.5+.771,(top+FIRST)*.5,gap,1.6,top-FIRST)
            p.box('stone',u,d*.5-.433,(top+FIRST)*.5,gap,.907,top-FIRST)
        z=FIRST+STEP*stories
        p.box('shell',0.,d*.5-.362,(top+z)*.5,w,.723,top-z)
        p.box('shell',0.,-d*.5+.251,(top+z+2.78)*.5,w,.641,top-z-2.78)
    terrace(m,w,d,top,bays)
    if n==23 and mark=='乙':
        # South lettering read at F 50-51 s.
        q=part(s,'ren_b_letters','仁园乙 | 南端竖牌',x,y,angle+pi,(n,))
        for j,glyph in enumerate(title):
            relief(q,'scarlet',glyph,w*.5+.261,3.415,top-1.393-1.104*j,.164,
                   1.094,1.045,source='residence-signs.json')
    if outer or (river and idx==5):
        # F 114.80 s. Signs attached to the +X wall in each tower frame.
        key='yong_c_letters' if outer else 'ren_f_letters'
        q=part(s,key,title+' | 端墙竖牌',x,y,angle,(n,))
        mat,offset,h,spacing=('renblue',-1.42,1.894,1.391) if outer else ('scarlet',-2.099,1.567,1.334)
        for j,glyph in enumerate(title):
            relief(q,mat,glyph,w*.5+.264,offset,top-h-spacing*j,.18,
                   1.24,1.21,source='residence-signs.json')
    for j in range(4):
        if public:
            park.local(p,'bike',-2.35-3.72*j,-d*.5+.409,.062,-.346)
        else:
            park.local(p,'bike',2.35+3.72*j,-d*.5+.292,.062,.346)


def build(s,park):
    from residence_sets import record,shops
    for n,blocks in ((23,REN),(24,YONG)):
        sk=kit(s,n)
        riverside=ren_east.kit(s) if n==23 else None
        for i,row in enumerate(blocks):
            with record(s,n,chr(97+i),row[0]):
                tower(s,park,n,row,sk,i,riverside)
    import ren_yard
    ren_yard.build(s,park)
    shops(s)
