"""Small-scale interventions for the two teaching wings and four former halls.
The museum photographs A10581 and A10641 inform families of details.
Minute locations and objects are interpretive. Each wing remains independent.
"""
from math import pi,tau,sin,cos
from random import Random

from kit import Batch,COLOURS

COLOURS.update(study_petal='aed138',study_spring='829c29',study_juniper='253b43',
               study_lake='327479',study_red='9b2f2b',study_indigo='31425d',
               study_sea='68828b',study_jasmin='f0e8d0',study_biscuit='b99b6a',
               study_cork='ae8151',study_cream='eadbd8',study_poster='b45c43',
               study_gray='a4a4a1',study_wick='6c7474',study_oat='d9ceb9')


def cabinet(g,x,y,z,side):
    # Exterior steel door leaf over the flush cabinet. Small vent and lever.
    def box(k,u,w,t,b,h,d=.012):
        g.box(k,x+u,y-side*t,z+b,w,d,h)
    box('study_red',0,.565,.056,1.032,1.158,.114)
    box('signal',0,.51,.115,1.032,1.102)
    box('study_red',0,.462,.123,1.173,.639)
    box('study_cream',0,.262,.132,1.35,.052)
    for j in range(4):box('study_juniper',0,.301,.125,.621+.033*j,.011)
    box('silvery',.193*side,.04,.134,1.125,.094,.022)
    for i in (-1,1):box('steel',-.27*side,.021,.11,1.032+i*.421,.084,.022)


def board(g,x,y,z,side,seed):
    rng=Random(seed)
    def box(k,u,w,t,b,h,d=.01):
        g.box(k,x+u,y-side*t,z+b,w,d,h)
    box('walnut',0,2.36,.044,1.751,1.174,.092)
    box('study_cork',0,2.274,.092,1.751,1.09,.017)
    for i in range(6):
        if i==3 and not seed%2:continue
        u=(i-2.5)*.35+rng.uniform(-.017,.017)
        v=1.824+rng.uniform(-.095,.11)
        bg=rng.choice(['study_jasmin','porcelain','enamel'])
        title=rng.choice(['study_red','study_lake','study_juniper'])
        box(bg,u,.289,.103,v,.487)
        box(title,u,.223,.111,v+.148,.039)
        if i in (1,5):box(title,u,.183,.11,v+.013,.165)
        for j in range(4 if i in (1,5) else 10):
            l=rng.uniform(.132,.235)
            box('study_gray',u-.112+l*.5,l,.112,v-.194+.029*j,.007)
        g.ball('brass',x+u,y-.12*side,z+v+.215,.013,.009,.013,n=6,rings=4)


def hub(g,u,v,z):
    # Segmented upholstered seat inspired by the third level of SW.
    # Connect the stitched top to a continuous swept back and metal feet.
    def point(t,r,h):return (u+r*cos(t),v+r*sin(t),z+h)
    for i in range(18):
        a,b=tau*i/18+.004,tau*(i+1)/18-.004
        section=[(.26,.154),(.873,.154),(.949,.194),(.959,.369),(.923,.416),
                 (.887,.423),(.468,.419),(.422,.45),(.343,.797),(.30,.84),(.26,.84)]
        lines=[]
        for angle in (a,.5*(a+b),b):
            lines.append([point(angle,*p) for p in section])
        for line,start in enumerate(lines[:-1]):
            end=lines[line+1]
            for j in range(len(section)):
                k=(j+1)%len(section)
                g.face('study_spring' if j in (0,1,10) else 'study_petal',[start[j],end[j],end[k],start[k]])
        g.face('study_spring',lines[0])
        g.face('study_spring',lines[-1][::-1])
        if not i%3:
            g.rod('silvery',point(a,.762,.009),point(a,.709,.188),.021,n=9)
            g.rod('rubber',point(a,.762,0.),point(a,.762,.014),.03,n=10)
    g.rod('study_petal',(u,v,z+.797),(u,v,z+.839),.263,n=24)


def seat(g,x,y,z):
    for k in (-1,1):
        for s in (-1,1):
            g.rod('rail',(x+k*.758,y+.19*s,z),(x+k*.699,y+.124*s,z+.428),.021,n=7)
        g.box('steel',x+k*.699,y,z+.41,.047,.454,.049)
    for k in range(-3,4):
        g.box('oak',x,y+.073*k,z+.445,1.85,.068,.034)


def pages(g,x,y,z,c,a):
    # Folded enamelled cover, paper block, flyleaf and elastic.
    def b(key,dx,dy,t,w,h,d):
        g.box(key,x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a),z+t,w,h,d,a)
    b('paper',0,0,.014,.145,.209,.024)
    for t in (.002,.028):b(c,0,0,t,.151,.213,.004)
    b(c,-.073,0,.015,.007,.213,.028)
    b('study_oat',0,.039,.0303,.091,.035,.001)
    b('rubber',.058,0,.031,.006,.213,.002)


def enamel_cup(g,x,y,z,colour='study_lake'):
    # Open top and hollow rim. Handle points to the right.
    for j in range(16):
        a=j*tau/16;b=(j+1)*tau/16
        def p(t,h,r):return (x+r*cos(t),y+r*sin(t),z+h)
        for material,r,s,t,u in [('porcelain',.038,.044,0,.09),('enamel',.041,.036,.09,.011)]:
            g.face(material,[p(a,t,r),p(b,t,r),p(b,u,s),p(a,u,s)])
    g.rod('coffee',(x,y,z+.011),(x,y,z+.07),.038,n=16)
    g.ring(colour,(x,y,z+.09),.0425,.003,18)
    g.ring(colour,(x,y,z+.012),.039,.0018,16)
    for j in range(10):
        def t(i):return (x+.039+.029*sin(i*pi/10),y,z+.045+.029*cos(i*pi/10))
        g.rod('enamel',t(j),t(j+1),.005,n=6)


def school(tag,g):
    sw=tag=='sw'
    # Bright upper hall and narrow, pale cross corridor (archive A10581).
    for j in range(3):
        z=.48+4.04*j
        for side in (-1,1):
            y=-5+1.5*side
            for direction in (-1,1):
                # Stay on the uninterrupted wall piers between openings.
                x=direction*(13.12 if sw else 14.317)
                if side==direction:
                    cabinet(g,x,y,z,side)
                else:board(g,x,y,z,side,161*j+direction+int(sw))
                for i in (10,18):
                    u=direction*i+.982
                    g.box('study_juniper',u,y-side*.062,z+1.663,.532,.093,.173)
                    g.box('cream',u,y-side*.113,z+1.67,.343,.012,.025)
                    for q in (-1,1):
                        g.rod('silvery',(u+.213*q,y-side*.11,z+1.662),
                              (u+.213*q,y-side*.124,z+1.662),.008,n=6)
                for l,r in ((6.12,9.379),(10.621,17.379),(18.621,21.93)):
                    g.box('steel',direction*.5*(l+r),y-side*.039,z+1.055,r-l,.012,.018)
                g.box('study_wick',direction*14.08,y-side*.116,z+.006,15.84,.071,.012)
            for i in range(-19,20,2):
                g.box('joint',i,-5+side*.731,z+.002,.006,1.417,.003)
            for y0 in (-8.178,-11.861):
                p=3.02*side
                g.box('steel',p,y0,z+3.629,3.375,.125,.083)
                g.box('lampglass',p,y0,z+3.578,3.337,.109,.027)
                for q in (-1,1):
                    g.rod('steel',(p+1.36*q,y0,z+3.647),(p+1.36*q,y0,z+3.849),.008,n=7)
            if sw and j==2:
                if side<0:hub(g,-3.24,-10.718,z)
            else:seat(g,3.076*side,-12.55,z)
        for x in range(-20,21,4):
            g.box('study_oat',x,-5,z+3.745,.313,3.014,.192)
            for q in (-1,1):
                g.box('study_wick',x+q*.139,-5,z+3.627,.012,3.,.051)
    # Objects on real desk tops between the previous study's exercise books.
    for sign in (-1,1):
        for x in (-10,10):
            for i,j in [(0,-2),(1,2),(2,-1),(3,1)]:
                u,v=x+(i-1.5)*1.20+.3,-5+sign*5.16+.676*j
                z=.48+.132*(4-i)+.825
                pages(g,u+.032,v-.194,z,'study_indigo' if sign<0 else 'study_red',.15)
                enamel_cup(g,u+.074,v+.237,z)
                g.rod('study_red',(u-.148,v-.094,z+.005),(u-.143,v+.099,z+.005),.0048,n=6)
    return dict(third_level='A10581' if sw else 'paired wing study',notice_boards=6,
                cupboards=6,seat_ring=1 if sw else 0)


def rain(g,x,d):
    # Pipe offset beside the carved surround, with stand-off wall brackets.
    for j in range(5):
        low=.37+j*1.38
        g.rod('study_wick',(x,-d-.159,low),(x,-d-.159,low+1.381),.036,n=10)
        g.rod('silvery',(x,-d-.159,low),(x,-d-.159,low+.061),.042,n=10)
        g.rod('steel',(x,-d-.14,low+.04),(x,-d+.012,low+.04),.017,n=8)
    g.rod('study_wick',(x,-d-.159,.37),(x,-d-.288,.215),.036,n=10)


def frame(g,x,d):
    # Red rails and exposed brass ironmongery inside the stone jambs.
    for s in (-1,1):
        a=x+s*.993
        for k in range(4):
            y=-d-.22*k+.053
            g.box('red_sash',a,y,1.852,.04,.033,1.189)
        for k in range(3):
            g.box('redwood',a,-d-.384,.834+k*.168,.046,.735,.138)
        for u in (-.725,.012):
            g.box('red_sash',a,u-d,1.62,.056,.068,2.163)
            for z in (.899,1.63,2.323):
                g.rod('brass',(a-s*.017,u-d,z),(a-s*.039,u-d,z),.009,n=6)
        for lev in (1.362,1.562):
            g.rod('brass',(a-s*.015,-d-.794,lev),(a-s*.093,-d-.794,lev),.013,n=9)
        g.rod('brass',(a-s*.093,-d-.794,1.362),(a-s*.093,-d-.794,1.562),.017,n=9)
        g.box('bronze',a,-d-.389,.591,.049,.819,.083)
        for u in (1.217,1.26):
            g.box('limestone',x+u*s,-d-.171,1.914,.021,.035,2.65)
    for k in range(32):
        t=(k-15.5)*.095
        g.box('granite',x+t,-d-.371,3.212+.08*t*t,.097,.182,.074)
    for dy in (-.101,-.192):
        g.box('taupe',x,-d+dy,.485,1.885,.018,.009)
    rain(g,x-1.414,d)


def drink(g,x,y,z):
    # Vacuum flask with turned foot, collar, stopper and wire grip.
    for a,b,r,t,k in [(0,.027,.068,.074,'rail'),(.026,.281,.074,.076,'study_sea'),
                       (.28,.325,.076,.047,'silvery'),(.325,.348,.047,.047,'rubber'),
                       (.348,.393,.051,.051,'study_sea')]:
        g.rod(k,(x,y,z+a),(x,y,z+b),r,t/r,n=14)
    g.rod('study_sea',(x+.113,y,z+.089),(x+.113,y,z+.247),.013,n=8)
    for h in (.089,.247):
        g.rod('study_sea',(x+.067,y,z+h),(x+.113,y,z+h),.009,n=8)


def shelf(g,x,z,seed):
    rng=Random(seed)
    for s in (-1,1):
        g.box('study_juniper',x+s*1.117,4.892,z+1.313,.047,.395,2.63)
    for j in range(8):
        g.box('study_juniper',x,4.892,z+.346*j+.153,2.23,.391,.038)
        if j==7:break
        for k in range(25):
            b=.077*(k-12)
            if k>19 or rng.random()<.078:continue
            l=rng.uniform(.027,.067);h=rng.uniform(.191,.286)
            paint=rng.choice(['study_cream','study_biscuit','study_juniper','study_sea',
                              'canvas','porcelain','study_poster'])
            g.box(paint,x+b,4.883,z+.346*j+.172+h*.5,l,.249,h)
            if not k%3:
                g.box('paper',x+b,4.756,z+.346*j+.203,l*.78,.007,.031)


def old_room(g,x,z,tag):
    # The earlier study has a flat wool cover. Add a draped corner, a folded
    # cloth and everyday desk objects, while keeping the adjacent stool clear.
    a=x-.84
    color={'jia':'study_indigo','bing':'study_lake','xin':'study_red'}[tag]
    for i in range(16):
        def surface(j):
            u=j/16
            yy=2.071+.456*u
            return [(a+t,yy+.016*sin(t*9+u*1.2),z+h+.009*sin(t*18+u*5)+.002*sin(34*u))
                    for t,h in [(-.496,.432),(-.485,.613),(-.461,.647),(-.4,.652),
                        (-.26,.664),(-.099,.655),(.079,.652),(.227,.679),(.393,.666),
                        (.46,.662),(.493,.63),(.503,.551),(.531,.423)]]
        p,q=surface(i),surface(i+1)
        for k in range(len(p)-1):
            g.face('study_oat' if i in (2,4,13) else color,[p[k],p[k+1],q[k+1],q[k]])
    g.ball('study_jasmin',a,3.89,z+.673,.359,.198,.082,n=16,rings=9)
    for t in (-1,1):
        g.box('linen',a+.327*t,3.889,z+.702,.021,.276,.014)
    enamel_cup(g,x+1.073,4.242,z+.8135)
    drink(g,x+1.119,4.711,z+.8135)
    g.rod('study_red',(x+.566,4.241,z+.819),(x+.627,4.412,z+.819),.005,n=6)
    g.box('brass',x+.419,4.389,z+.826,.103,.009,.008,.074)
    # Shoes below the foot of the bed.
    for s in (-1,1):
        xx=a+s*.088
        g.ball('study_wick',xx,1.846,z+.035,.068,.145,.034,n=10,rings=5,angle=-.137*s)
        g.ball(color,xx,1.882,z+.078,.061,.097,.046,n=10,rings=5,angle=-.137*s)


def halls(tag,g):
    modern=tag=='wu'
    deep=tag in ('wu','xin')
    w,d=(45.,6.24) if deep else (31.56,5.98)
    units=3 if modern else 2
    n=15 if modern else (14 if deep else 10)
    steps=[w*((j+.5)/units-.5) for j in range(units)]
    for x in steps:frame(g,x,d)
    rooms=0
    for j in ((-1,0,1) if deep else (0,1)):
        z=.48+3.48*j
        for x in steps:
            # Bulks and stair marker. Leave the bypass behind the vestibule
            # unobstructed at both shoulder and head level.
            g.box('study_juniper',x,-.881,z+2.71,1.48,.242,.201)
            g.box('lampglass',x,-.751,z+2.71,.248,.033,.097)
            g.rod('study_wick',(x,-.862,z+2.805),(x,-.862,z+3.276),.022,n=8)
        for k in range(n):
            x=w*((k+.5)/n-.5)
            if j>=0:
                if modern or (k+j)%3==1:
                    enamel_cup(g,x+.471,3.736,z+.8,'study_red')
                    g.rod('study_wick',(x+.265,3.367,z+.804),(x+.377,3.366,z+.804),.006,n=6)
                    g.ball('study_wick',x+.299,3.437,z+.818,.046,.068,.024,n=9,rings=4)
                    # Inset unobtrusive layout on the already modelled display.
                    g.box('study_sea',x-.058,3.669,z+1.161,.33,.009,.2)
                    for t in range(7):
                        g.box('porcelain',x-.15+.009*t,3.663,z+1.094+.019*t,
                              .073+.017*t,.005,.006)
                else:
                    rooms+=1
                    old_room(g,x,z,tag)
            if modern:continue
            if not k%2:
                g.box('study_cream',x,0,z+2.964,.178,1.94,.362)
                for q in (-1,1):
                    g.box('study_gray',x+q*.108,0,z+3.184,.043,1.94,.171)
            for s in (-1,1):
                if s<0 and any(abs(x-u)<.2 for u in steps):continue
                for dx in (-1,1):
                    g.box('steel',x+dx*.574,.903*s,z+1.256,.019,.051,2.512)
                for h in (2.487,2.579):g.box('wood',x,.9*s,z+h,.92,.032,.019)
        if modern:
            for k in range(-6,7):
                t=k*2.5
                g.box('porcelain',t,0,z+3.23,.137,8.924,.111)
            for s in (-1,1):shelf(g,s*4.53,z,101+j+int(s))
        else:
            # Suspended paired conduits with junction boxes.
            for side in (-1,1):
                for t in (.789,.838):
                    g.rod('study_wick',(-w*.5+.416,t*side,z+2.891),
                          (w*.5-.416,t*side,z+2.891),.013,n=7)
                for x in (-w*.35,0,w*.35):
                    g.box('steel',x,.836*side,z+2.894,.154,.14,.073)
    return dict(street_doors=len(steps),rooms=rooms,open_plan=modern,
                length=w,stairs=steps,basis='A10641 plus selected interior readings')


def layers(workshop):
    turns=dict(sw=1,se=-1,jia=-1,bing=0,wu=1,xin=1)
    report={}
    for tag,turn in turns.items():
        g=Batch()
        col='Asset '+tag
        frame=(turn*pi/2,1.)
        if tag in ('sw','se'):
            report[tag]=school(tag,g)
            for j in range(3):
                z=.48+4.04*j
                for k in (-1,1):
                    y=-10.1
                    workshop.light(tag,'link_'+str(j)+'_'+str(k+1),col,frame,
                                (3.019*k,y,z+3.486),(2.84*k,y,z+.3),302.,2.61,(1.,.961,.875))
        else:
            report[tag]=halls(tag,g)
        workshop.add(tag,'studies',g,col,frame)
    return report
