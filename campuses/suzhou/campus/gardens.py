"""Map-driven water gardens between #21 and #35, controls 54 and 55."""
from math import cos,sin,atan2,hypot

import shapely as sh
from geometry import rect,lerp,ccw
from terrain import chaikin,fill,polygons
from tech_frame import CENTER
from civic import xyz
from garden_frame import (POND,BED,LEVEL,DECK,CENTRES,NORTH,APPROACH,
                          E_BANK,W_BANK,E_ARCH,W_ARCH,E_ENTRY,W_ENTRY,
                          E_JOIN,E_AXIS,W_AXIS,E_EXIT,WEST_LINK,arch_route)
from garden_house import hip,post,lantern,pavilion,wall_gate,bench


def shoreline(side):
    return ccw(chaikin(POND[side],2,True))


def cut(side):
    return sh.Polygon([xyz(CENTER,x,y,0.)[:2] for x,y in shoreline(side)])


def paths(side):
    if side=='east':
        return [(E_BANK,2.426),(E_AXIS,2.977),(E_JOIN,2.65),(E_ENTRY,3.053),
                (E_EXIT,3.157),(NORTH[3:],2.648)]
    return [(W_BANK,2.391),(W_AXIS,2.881),(WEST_LINK[1:],3.167),(W_ENTRY,3.073),
            (NORTH[:4],2.648),([W_BANK[17],W_ARCH[-1]],2.81),
            ([APPROACH[-2],W_BANK[6]],2.061)]


def paved(lines):
    return sh.union_all([sh.LineString(a).buffer(w*.5,quad_segs=4)
                         for a,w in lines if a[0]!=a[-1]])


def paving(m,side):
    # Mitred joints in the minor paths do not leave a step at turns.
    poly=paved(paths(side))
    fill(m,'step',poly,.049)
    for p in polygons(poly):
        for ring in [p.exterior,*p.interiors]:
            r=list(ring.coords)
            for a,b in zip(r,r[1:]):
                m.poly('base',[(*a,-.173),(*b,-.173),(*b,.049),(*a,.049)])
                m.wall('stone',a,b,-.079,.052,.133,.053)
    centre=sh.LineString(E_BANK if side=='east' else W_BANK)
    for i in range(int(centre.length/.926)):
        q=centre.interpolate(.926*i)
        r=centre.interpolate(.926*i+.103)
        if q.distance(r)<.01:continue
        t=atan2(r.y-q.y,r.x-q.x)
        m.box('mist',q.x,q.y,.049,.021,1.983,.006,t)
    if side=='west':
        x,y=APPROACH[0]
        m.slab('walk',x-2.268,y-1.387,x+8.673,y+2.45,-.158,.05)
    # Frontage of each pond faces its own viewing terrace.
    if side=='east':
        terrace=rect(136.625,-119.338,11.924,7.281)
        balcony=rect(130.184,-88.421,6.682,5.824)
        side_view=rect(107.942,-109.571,8.281,4.617)
    else:
        terrace=rect(48.253,-131.276,8.543,6.814)
        balcony=rect(43.167,-113.85,7.891,2.269)
        side_view=rect(30.652,-121.342,5.227,4.316)
    for index,poly in enumerate((terrace,balcony,side_view)):
        p,q,r,b=poly
        m.prism('stone',poly,BED,DECK-.042)
        m.prism('teak' if index else 'walk',poly,DECK-.043,DECK)
        if index>0:
            for i in range(19):
                a=lerp(p,q,(i+.5)/19)
                B=lerp(b,r,(i+.5)/19)
                m.wall('cedar',a,B,DECK-.014,DECK+.003,.032)
        if not index:
            m.rail((*b,DECK),(*r,DECK),1.02,1.229,'walnut')
        if index==2:m.rail((*q,DECK),(*r,DECK),1.02,1.19,'walnut')


def basin(m,side):
    edge=shoreline(side)
    shape=sh.Polygon(edge)
    assert shape.is_valid and shape.area>145.
    fill(m,'water',shape,LEVEL)
    fill(m,'earth',shape,BED)
    for a,b in zip(edge,edge[1:]+edge[:1]):
        m.wall('lintel',a,b,BED-.042,-.083,.293,.121)
        m.wall('stone',a,b,-.101,-.029,.343,.052)
    return shape


def bridge(m,side):
    points=list(arch_route(side))
    path=W_ARCH if side=='west' else E_ARCH
    axes=[atan2(v-y,u-x) for (x,y),(u,v) in zip(path,path[1:])]
    def borders(i):
        x,y=path[i]
        a=axes[max(0,i-1)]
        b=axes[min(i,len(axes)-1)]
        t=atan2(sin(a)+sin(b),cos(a)+cos(b))
        w=1.275/cos(t-a)
        return [(x+w*sin(t),y-w*cos(t)),(x-w*sin(t),y+w*cos(t))]
    # Cut each whole run to its two mitres before subdividing. Independent
    # offsets at a short station spacing fold back at the inside of a turn.
    strips=[]
    j=0
    for x,y,z in points:
        if j<len(path)-2 and hypot(x-path[j+1][0],y-path[j+1][1])<1e-5:j+=1
        d=hypot(path[j+1][0]-path[j][0],path[j+1][1]-path[j][1])
        t=hypot(x-path[j][0],y-path[j][1])/d
        strips.append([(*lerp(a,b,t),z) for a,b in zip(borders(j),borders(j+1))])
    for i,((a,b),(A,B)) in enumerate(zip(strips,strips[1:])):
        corners=[a,A,B,b]
        m.inclined('step' if i%3 else 'stone',[q[:2] for q in corners],
                   [q[2] for q in corners],.176)
        for p,q in ((a,A),(b,B)):
            x,y,z=p
            u,v,w=q
            inset=.104 if 3<=i<len(strips)-4 else .149
            m.beam('lintel',(x,y,z-inset),(u,v,w-inset),.157,.278)
            if 3<=i<len(strips)-4:
                for h,W,H in ((.23,.117,.124),(.697,.087,.052),(1.078,.133,.109)):
                    m.beam('walnut',(x,y,z+h),(u,v,w+h),W,H)
                for j in (1,2,3):
                    l,r,c=lerp(p,q,j/4)
                    m.box('redwood',l,r,c+.603,.058,.058,.866)
            if 3<=i<=len(strips)-4:
                m.box('walnut',x,y,z+.607,.125,.125,1.274)
                m.box('teak',x,y,z+1.249,.183,.183,.068)
            if i%5==2:
                m.box('lintel',x,y,(BED+z)*.5,.337,.321,z-BED)
    return points


def gallery(m):
    # Short timber gallery over the inlet. Each bay has two posts,
    # a roof ridge and carried rafters. Outer posts sit on stone plinths.
    for j,(a,b) in enumerate(zip(E_AXIS[2:],E_AXIS[3:])):
        d=hypot(b[0]-a[0],b[1]-a[1])
        if not d:continue
        u=(b[0]-a[0])/d
        v=(b[1]-a[1])/d
        n=max(1,round(d/3.477))
        def pt(t,z,w):
            return a[0]+t*d*u-v*w,a[1]+t*d*v+u*w,z
        c,h=3.144,4.141
        for side in (-1,1):
            for k in range(n+1):
                if k==n and j<3:continue
                x,y,_=pt(k/n,0.,1.267*side)
                if k==0 and j:
                    a0=E_AXIS[j+1]
                    b0=atan2(a[1]-a0[1],a[0]-a0[0])
                    b1=atan2(v,u)
                    # Intersect the two offset rails at a turn.
                    t=atan2(sin(b0)+v,cos(b0)+u)
                    w=1.267*side/cos(t-b1)
                    x,y=a[0]-w*sin(t),a[1]+w*cos(t)
                m.box('lintel',x,y,-.351,.39,.38,.843)
                post(m,x,y,c,True)
                if (j+k)%2==0:lantern(m,*pt(k/n,3.201,.944*side))
            m.beam('walnut',pt(0,c,side*1.261),pt(1,c,side*1.261),.216,.219)
            for lo,hi,z,Z in [(0.,.937,h,h-.519),(.937,1.972,h-.519,c+.123)]:
                p=[pt(t,H,side*w) for t,w,H in [(0,lo,z),(1,lo,z),(1,hi,Z),(0,hi,Z)]]
                m.inclined('tile',[a[:2] for a in p],[a[2] for a in p],.188)
            for k in range(3*n+1):
                m.beam('walnut',pt(k/(3*n),h-.247,0),pt(k/(3*n),c-.11,side*1.94),.083)
                m.beam('slate',pt(k/(3*n),h+.041,0),pt(k/(3*n),c+.163,side*1.977),.068)
            m.beam('walnut',pt(0,c-.035,side*1.963),pt(1,c-.035,side*1.963),.164,.135)
            if j in (0,2):bench(m,pt(.091,0,side*1.247)[:2],pt(.909,0,side*1.247)[:2])
        m.beam('slate',pt(0,h+.077,0.),pt(1,h+.077,0.),.238,.181)
    for x,y in (E_AXIS[3],E_AXIS[-1]):
        hip(m,x,y,4.992,4.992,3.326,1.514,True)


def build(s,park):
    result={}
    for side,tag,name in [('east',54,'东园'),('west',55,'西园')]:
        def piece(suffix,title):
            key=side+'_garden'+('_'+suffix if suffix else '')
            return s.site('10_places',key,name+' | '+title,*CENTER,tags=(tag,))
        m=piece('','水池与石驳岸')
        water=basin(m,side)
        p=piece('road','岸路及看台')
        paving(p,side)
        q=piece('bridge','转折石桥')
        arch=bridge(q,side)
        hall=piece('house','水榭、坐栏及曲面瓦顶')
        pavilion(hall,side)
        if side=='east':
            wall_gate(hall,101.372,-115.226)
            gallery(piece('gallery','临水长廊'))
            s.avoid(m,rect(126.425,-99.235,59.652,49.326))
        else:
            wall_gate(hall,70.861,-110.671)
            s.avoid(m,rect(45.113,-115.541,54.176,38.322))
        import garden_plant
        planting=piece('bank','叠石、竹影和荷塘')
        n=garden_plant.build(planting,side,park,water,paved(paths(side)))
        if side=='east' and any(p.key=='forum_link' for p in s.parts):
            from conference import piece as meeting
            garden_plant.forecourt(meeting(s,'waiting','东步道与等候凳基座'),park)
        result[side]=dict(map_id=tag,area=round(water.area,3),level=LEVEL,trees=n,
                          anchor=(*CENTRES[side],DECK),bridge_z=max(q[2] for q in arch),
                          deck=DECK,bridge_width=2.55)
    s.meta['garden_pair']=result
