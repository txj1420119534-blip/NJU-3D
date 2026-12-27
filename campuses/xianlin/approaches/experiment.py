"""Eight connected experiment buildings. Two-storey passages stay open to roads."""
from math import pi

from kit import Batch, rings, edges, distance, simplify
from facade import glazing, rail, light_room, entrance, services, coping

LEVELS=(.097,4.45,8.65,12.61,16.57,20.53)
UMBER='pewter'
TERRACES={'w608727880','w608727881','w608727879'}


def window(g,style):
    # Nominal one-metre width. Real pitch is set by the length of this OSM edge.
    white=style>=6
    ac=style%2==0
    tone='limestone' if white else UMBER
    h=3.96
    left,right=(-.13,.35) if white else (-.195,.367)
    if style%3==2:
        left,right=-right,-left
    gap=right-left
    x=(left+right)*.5
    narrow=x-.416 if x>0. else x+.416
    z=.66 if white else .265
    top=3.41
    g.box(tone,0,.15,0.,1.,.31,z)
    g.box(tone,0,.15,top,1.,.31,h-top)
    if white:
        spans=((-0.5,left),(right,.5))
    else:
        spans=sorted([(-.5,-.5),(.5,.5),(left,right),(narrow-.085,narrow+.085)])
        spans=[(a[1],b[0]) for a,b in zip(spans,spans[1:])]
        g.box('glass_blue',narrow,.103,z,.163,.028,top-z)
        for shift in (-.081,.081):
            g.box('steel',narrow+shift,.092,z,.012,.056,top-z)
        for t in (.05,.31,.85):
            g.box('steel',narrow,.089,z+t*(top-z),.166,.066,.052)
    for l,r in spans:
        g.box(tone,(l+r)/2,.315,z,r-l,.63,top-z)
    g.box('ash',x,.53,z-.082,gap,1.14,.09)
    g.box(tone,x,.4,top-.006,gap,.81,.166)
    glazing(g,x,.64,z+.52,gap,top-z-.52,'glass_blue' if style%4 else 'glass_shadow',2,True,'steel')
    light_room(g,x,.78,z+.415,gap,top-z-.435,style%6,depth=1.62)
    if ac:
        g.box('porcelain',x,.38,z,.224,.392,.76)
        g.box('nickel',x,.18,z+.03,.193,.031,.688)
        for i in range(6):
            g.box('steel',x,.152,z+.12+i*.09,.173,.031,.03)
        g.box('aluminium',x,.017,z+.66,gap,.077,.061)
        for k in range(14):
            g.box('aluminium',x+gap*(k/13-.5),.019,z,.006,.035,.665)
    else:
        g.box('ashlar' if white else 'clay',x,.031,z,gap,.127,.572)
        g.box('nickel',x,.029,z+.57,gap,.156,.048)


def outside(g,row,index,lower):
    for ring in rings(row):
        for a,b in edges(simplify(ring)):
            q=g.side(a,b)
            x,y=index.local(*q.at(distance(a,b)/2,0))
            d=distance(a,b)
            kind=row['id']
            connector=kind in ('w608727877','w608727878')
            pale=y>30. or (x>133. and (x>190. or y<-32.))
            patio=kind in TERRACES
            if patio:
                n=max(1,round(d/3.78))
                for j in range(n):
                    centre=(j+.5)*d/n
                    q.box(UMBER,centre-.42*d/n,.22,0,.16*d/n,.46,4.36)
                    glazing(q,centre+.08*d/n,.22,.177,.84*d/n,3.99,'glass_sage',3)
                q.box(UMBER,d/2,.15,4.04,d,.32,.44)
                continue
            material='porcelain' if pale else UMBER
            # On the inner court, the backs of service cores are blind.
            blank=d<3.07
            if lower:
                if pale:
                    n=max(1,round(d/2.014))
                    for j in range(n):
                        centre=(j+.5)*d/n
                        q.box(UMBER,centre-.38*d/n,.92,-.06,.24*d/n,1.69,8.6)
                        for level in (0.,4.4):
                            q.box(UMBER,centre,.87,level,d/n,.63,1.02)
                            glazing(q,centre+.07*d/n,1.17,level+1.02,.87*d/n,3.17,'glass_shadow',2)
                    q.box(UMBER,d/2,.67,8.12,d,1.19,.334)
                    continue
                if blank:
                    q.box(material,d/2,.29,0,d,.52,8.65)
                    continue
                count=max(1,round(d/4.16))
                w=d/count
                door=(d>25 and abs(y)<32 and kind in ('w99814407','w99814403'))
                q.box(material,d/2,.25,8.05,d,.5,.61)
                for j in range(count):
                    xc=w*(j+.5)
                    if j==count//2 and door:
                        entrance(q,xc,.115,w,4.304,'graphite')
                        glazing(q,xc,.3,4.43,w,3.62,'glass_shadow',3)
                    elif abs(y)<25 and d>12:
                        q.box(material,xc-.44*w,.236,.04,.12*w,.49,8.12)
                        glazing(q,xc+.06*w,.405,.17,.88*w,7.88,'glass_sage',3,False)
                        for z in (2.07,4.39,6.22):
                            q.box('steel',xc+.06*w,.37,z,.88*w,.12,.059)
                        light_room(q,xc+.06*w,.53,.18,.88*w,7.84,j,depth=2.5)
                    else:
                        for k,z in enumerate(LEVELS[:2]):
                            q.repeat(f'xl_lab_{(j+2*k)%6+6*int(pale)}',lambda g,style=(j+2*k)%6+6*int(pale):window(g,style),
                                     xc,0.,z,w)
                            q.box(material,xc,.115,z+3.95,w,.281,LEVELS[k+1]-z-3.935)
                continue
            if blank:
                q.box(material,d/2,.32,8.44,d,.64,14.24)
                continue
            count=max(1,round(d/4.02))
            w=d/count
            for z in LEVELS[2:5]:
                for j in range(count):
                    xc=w*(j+.5)
                    if connector:
                        q.box(UMBER,xc,.131,z-.24,w,.32,.61)
                        glazing(q,xc,.105,z+.37,w,1.009,'glass_shop',3,False,'aluminium')
                        q.box('steel',xc,.06,z+1.37,w,.075,.07)
                        if j%2==0:
                            q.box(UMBER,xc-.43*w,.217,z,.39,.44,3.97)
                    elif pale and z<16. and any(abs(index.local(*q.at(xc,0.))[0]-u)<7.91
                             for u in ((-61.,13.,78.,159.) if y>30. else (156.,))):
                        # Recessed two-storey loggia on the south-east front.
                        glazing(q,xc,3.52,z,w,3.89,'glass_sage',3)
                        rail(q,xc,.23,z,w,'aluminium')
                        q.box('porcelain',xc,.19,z-.23,w,.37,.28)
                    else:
                        code=(j+int(z*.7))%6+6*int(pale)
                        q.repeat(f'xl_lab_{code}',lambda p:window(p,code),xc,0,z,w)
            if not connector:
                for j in range(1,round(d/25.)):
                    q.box('ashlar',j*d/round(d/25.),-.007,8.41,.092,.052,14.47)


def labs(kit,data):
    info=data['index']['groups'][0]
    group=kit.begin(info)
    f=group.turn(*info['anchor'],info['yaw'])
    for row in data['buildings']:
        part=Batch(kit)
        if row['id'] in TERRACES:
            part.slab('sandstone',row,4.18,4.45)
            coping(part,row,4.45,.72,UMBER)
            part.emit(row['id'])['osm_id']=row['id']
            continue
        for z in LEVELS[2:]:
            part.slab('ash' if z==LEVELS[-1] else 'paver',row,z-.23,z)
        outside(part,row,f,False)
        link=row['id'] in ('w608727877','w608727878')
        coping(part,row,LEVELS[-1],.56 if link else 3.28,UMBER)
        if not link:
            for ring in rings(row):
                for a,b in edges(ring):
                    edge=part.side(a,b)
                    width=distance(a,b)
                    edge.box('porcelain',width/2,.19,LEVELS[-1],width,.048,3.215)
        if not link:
            services(part,row,LEVELS[-1],7,main=row['id'] in ('w99814403','w99814407'))
        part.emit(row['id'])['osm_id']=row['id']
    for i,row in enumerate(data['courts']):
        part=Batch(kit)
        part.slab('basalt',row,-1.29,LEVELS[0])
        if row['id'] not in TERRACES:
            part.slab('paver',row,LEVELS[1]-.25,LEVELS[1])
        outside(part,row,f,True)
        part.emit('court_'+str(i))['footprint']=row['id']
    for x,y,dx,dy in [(-24.5,-22.71,6.15,8.78),(45.6,-22.62,5.75,8.92),
                      (44.2,22.64,5.72,7.71),(121.,22.,6.12,7.5)]:
        for side in (-1,1):
            for h in (-dy,0.,dy):
                f.box(UMBER,x+side*dx,y+h,-.58,.91,.94,9.21)
            f.box('ash',x+side*dx,y,7.94,.91,2*dy+.47,.58)
        for j in range(3):
            f.box('lamp_white',x,y+5.96*(j-1),8.21,1.21,.61,.045)
    for x,y,dy in [(-2.26,4.73,14.61),(96.42,-.09,10.82)]:
        for s in (-1,1):
            for j in (-1,0,1):
                f.box(UMBER,x+s*1.74,y+j*dy,-.62,.49,.81,9.27)
    # Stone paving and paired benches on the lower roof decks.
    for x,y,w,d in ((14.55,3.7,28.,29.3),(78.5,-.03,30.,23.1),(144.,0.,12.,22.)):
        for i in range(round(w/2.9)+1):
            f.box('ashlar',x-w/2+w*i/round(w/2.9),y,4.448,.146,d,.026)
        for j in range(round(d/2.9)+1):
            f.box('ashlar',x,y-d/2+d*j/round(d/2.9),4.448,w,.145,.028)
        for s in (-1,1):
            f.box('caramel',x,y+1.83*s,4.896,3.56,.48,.076)
            for t in (-1,1):
                f.box('ash',x+1.42*t,y+1.83*s,4.45,.32,.41,.46)
    # West and east edges of the third courtyard have different entrance depths.
    q=f.turn(-42.87,-.14,pi/2)
    for p in (-8.3,0.,8.3):
        q.box(UMBER,p,-1.03,-.31,.72,2.4,8.94)
    q.box(UMBER,0,-.93,8.13,17.51,2.53,1.01)
    q.letters('基础实验楼',0,-2.28,8.71,.655,'aluminium')
    for p in (-4.15,4.15):
        q.box('glass_shop',p,-.94,4.15,7.61,2.39,.115)
    group.emit('porticos')
