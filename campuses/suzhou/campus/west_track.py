"""West track details seen in V272.70. All coordinates relative to #32."""
from math import sin,cos,pi,atan2,radians
from geometry import GRID,rect,ring,arc,rotate
from civic import xyz
from athletics import oval_loop,ribbon,digit
from west_track_frame import POLES,GOALS,Z,FIELD,INNER,SEMI


def part(s,key,title,level=0):
    return s.site('06_sport','oval_west_'+key,'西运动场 | '+title,*FIELD,level=level,tags=(32,))


def prototype(s,key,title,rows,level=0):
    p=s.part('06_sport','oval_west_'+key,'西运动场 | '+title,level=level,tags=(32,),proto=True)
    for x,y,t in rows:p.add(*xyz(FIELD,x,y,0.),GRID+t)
    return p


def track(s,p):
    p.prism('step',oval_loop(47.386),-.158,-.061)
    p.prism('track_west',oval_loop(46.779),-.059,-.04)
    p.prism('violet_west',oval_loop(INNER),-.053,-.038)
    m=part(s,'stripe','八道胶跑和西侧直道')
    for i in range(9):
        r=INNER+1.22*i
        ribbon(m,'line',r,r+.05,-.032)
    # The gutter goes around the sprint extension. Do not draw a dark
    # strip through the crossing of the straight and the bend.
    inner,outer=oval_loop(46.354),oval_loop(46.741)
    for i,a in enumerate(outer):
        j=(i+1)%len(outer)
        b=outer[j]
        if min(a[0],b[0])<-36.42:continue
        m.poly('slate',[(*q,-.037) for q in (a,b,inner[j],inner[i])])
    m.slab('slate',-47.343,-60.224,-47.044,85.179,-.094,-.036)
    ribbon(m,'pearl',36.409,36.491,-.032)
    # The 110 m straight extends beyond both tangency points.
    m.slab('track_west',-47.703,-60.224,-36.41,85.179,-.161,-.046)
    m.slab('track_west',-36.41,73.123,-33.973,85.18,-.167,-.045)
    s.avoid(m,rect(-40.426,63.573,16.384,45.541))
    for i in range(9):
        x=-(INNER+.025+1.22*i)
        for y,d in ((-SEMI,-60.12),(SEMI,68.292)):
            m.wall('line',(x,y),(x,d),-.049,-.029,.054)
    for y in (-52.104,-41.708,58.292,68.292):
        m.box('line',-41.403,y,-.033,9.812,.051,.011)
    for j in range(8):
        x=-(37.135+j*1.22)
        digit(m,x,70.032,j+1)
        digit(m,x,-43.011,j+1)
        r=37.11+j*1.22
        theta=2*pi*max(0.,j*1.22-.1)/(r-.51)
        m.box('line',r*cos(theta),SEMI+r*sin(theta),-.032,1.21,.067,.01,theta)
        for i,turn in enumerate((.21,.74,2.44,3.61,5.49)):
            a=turn+j*.166
            y=r*sin(a)+(SEMI if sin(a)>0 else -SEMI)
            m.box('line' if i%2 else 'amber',r*cos(a),y,-.032,.981,.037,.01,a)
    finish(s)
    throw(s)
    jump(s)


def finish(s):
    # A bank of portable hurdles, parked beyond the finish.
    rows=[(-37.131-1.22*j,y,0.) for j in range(8) for y in (75.87,78.16,80.45,82.74)]
    m=prototype(s,'bar','直道北端 | 收纳栏架',rows,1)
    for sign in (-1,1):
        x=.538*sign
        m.box('anodized',x,.237,.027,.06,.551,.067)
        m.box('lane_blue',x,0.,.383,.047,.045,.753)
        m.box('steel',x,0.,.748,.033,.034,.237)
    m.box('white',0.,0.,.847,1.173,.058,.074)
    for j in (-2,0,2):m.box('lane_blue',j*.234,0.,.847,.216,.063,.078)


def throw(s):
    m=part(s,'fan','投掷圈和双扇区')
    for sign in (-1,1):
        o=sign*28.186;y=58.127
        m.cylinder('line',o,y,-.053,-.033,1.094,36)
        m.cylinder('alabaster',o,y,-.047,-.029,1.051,36)
        m.circlewall('step',o,y,1.112,1.112,.102,-.03,.064,
                     -.427 if sign<0 else pi-.427,.427 if sign<0 else pi+.427,n=15)
        # The sectors stop short of each other at the centre of the bend.
        t=0. if sign<0 else pi-radians(34.92)
        T=t+radians(34.92)
        edge=arc(o,y,25.735,25.735,t,T,32)
        m.prism('sector_west',[(o,y)]+edge,-.067,-.034)
        for a in (t,T):
            m.wall('sand',(o+1.33*cos(a),y+1.33*sin(a)),
                   (o+25.735*cos(a),y+25.735*sin(a)),-.041,-.031,.045)


def jump(s):
    m=part(s,'jump','东直道 | 跳远助跑道与沙坑')
    m.slab('violet_west',46.731,-42.56,53.336,42.97,-.166,-.043)
    s.avoid(m,rect(53.,0.,14.46,87.556))
    for x in (48.337,51.293):
        for j in (-1.,1.):
            m.box('line',x+j*.618,0.,-.04,.048,66.319,.013)
            m.box('white',x,j*31.624,-.034,1.244,.198,.012)
            m.box('ochre',x,j*31.783,-.032,1.246,.102,.011)
    for sign in (-1.,1.):
        y=sign*37.465
        m.box('ash_west',49.827,y,-.071,3.284,8.916,.074)
        m.box('sand',49.827,y,-.05,3.11,8.65,.046)
        for j in (-1.,1.):
            m.box('step',49.827+j*1.605,y,-.041,.083,8.901,.036)
            m.box('step',49.827,y+4.412*j,-.041,3.21,.095,.036)
        for j in range(45):
            m.box('sector_west',49.83,y-4.149+.19*j,-.027,2.991,.008,.003)

def lamps(s):
    rows=[(x,y,atan2(-y,-x)) for x,y in POLES]
    m=prototype(s,'light','四座灯塔 | 六灯盘和维护环',rows)
    # The axis at the middle of the heads is the intersection point.
    m.tube('anodized',(0.,0.,-.117),(0.,0.,Z),.245,.106,n=16)
    m.cylinder('steel',0.,0.,-.084,.112,.462,16)
    for i in range(8):
        a=i*pi/4
        m.cylinder('iron',.374*cos(a),.374*sin(a),.104,.196,.042,7)
    m.cylinder('gunmetal',0.,0.,Z-1.734,Z-1.412,.389,16)
    m.circlewall('anodized',0.,0.,.89,.89,.427,Z-1.52,Z-1.445,n=20)
    m.circlewall('iron',0.,0.,.88,.88,.038,Z-.913,Z-.862,n=20)
    for i in range(8):
        a=i*pi/4
        m.cylinder('steel',.869*cos(a),.869*sin(a),Z-1.46,Z-.882,.027,6)
    for sign in (-1,1):
        m.box('steel',.022,sign*.619,Z,.129,.128,2.31)
        m.beam('anodized',(0.,0.,Z-2.19),(.024,sign*1.077,Z-.812),.106)
        for i in (-1,0,1):
            y=sign*.722;z=Z+i*.783
            m.box('iron',0.,y,z,.133,1.494,.104)
            m.box('anodized',.116,y,z,.248,1.337,.639)
            m.box('opal',.259,y,z,.066,1.245,.553)
            for j in range(9):m.box('steel',-.038,y+(j-4)*.139,z,.064,.044,.548)
    m.beam('alum',(0.,0.,Z-.321),(0.,0.,Z+1.737),.101)
    m.beam('alum',(0.,-.598,Z+1.737),(0.,.598,Z+1.737),.071)
    for sign in (-1,1):m.box('pearl',0.,sign*.45,Z+1.868,.239,.372,.36)


def tiny(s):
    rows=[(x,y,pi if x<0 else 0.) for x,y in GOALS]
    q=prototype(s,'train','四座移动练习球门 | 门框',rows)
    m=prototype(s,'train_mesh','四座移动练习球门 | 兜网',rows,1)
    for sign in (-1.,1.):
        y=sign*2.48
        q.cylinder('line',0.,y,-.04,2.026,.053,8)
        q.beam('line',(0.,y,-.009),(1.489,y,-.009),.071)
        q.beam('line',(0.,y,2.01),(1.487,y,.009),.05)
        q.beam('line',(0.,y,2.01),(.584,y,2.01),.056)
        for i in range(1,14):
            z=2.016*i/14;x=1.491-.454*z
            m.beam('net_hem',(0.,y,z),(x,y,z),.006)
        for i in range(1,10):
            x=1.493*i/10
            m.beam('net_hem',(x,y,.047),(x,y,min(2.012,(1.498-x)/.454)),.006)
    q.beam('line',(0.,-2.48,2.01),(0.,2.48,2.01),.099)
    q.beam('line',(1.49,-2.48,.014),(1.49,2.48,.014),.072)
    for j in range(15):
        z=2.016*j/14;x=1.491-.454*z
        m.beam('net_hem',(x,-2.48,z),(x,2.48,z),.006 if j<14 else .018)
    for j in range(1,34):
        y=4.96*(j/34.-.5)
        m.beam('net_hem',(.576,y,2.016),(1.49,y,.016),.0056)
        m.beam('net_hem',(0.,y,2.016),(.576,y,2.016),.0061)

def bank(s,park):
    from library_green import flag
    from west_court import tree
    m=part(s,'bank','东直道旗台与沿街植树带')
    # A continuous promenade between the trees and the commercial service lane.
    m.slab('walk',58.124,-78.224,62.271,93.164,-.149,-.026)
    m.slab('walk',-7.523,93.164,62.271,96.275,-.143,-.029)
    m.slab('walk',53.251,-4.72,58.124,4.722,-.14,-.037)
    s.avoid(m,rect(58.147,1.2,9.451,162.023))
    s.avoid(m,rect(60.011,87.17,5.201,14.59))
    s.avoid(m,rect(27.22,94.773,70.622,3.909))
    s.avoid(m,rect(46.881,61.7,21.72,37.61))
    s.avoid(m,rect(46.881,-61.7,21.72,37.61))
    x=55.415
    m.slab('step',53.11,-3.072,x+1.3,3.072,-.163,.051)
    m.slab('pearl',53.491,-2.81,x+1.02,2.81,.029,.182)
    m.slab('stone',53.794,-2.52,x+.863,2.52,.177,.316)
    for i in (-1,0,1):
        y=i*1.591;h=13.62 if i==0 else 12.349
        m.cylinder('steel',x,y,.307,.692,.175,12)
        m.tube('pearl',(x,y,.61),(x,y,h),.085,.046,10)
        m.cylinder('brass',x,y,h-.061,h+.114,.093,12)
    flag(m,x,0.,13.406)
    for i,y in enumerate((-77.68,-72.561,-67.571,-62.02,-56.474,-51.127,-45.883,
                          -40.778,-35.396,-29.875,-24.436,-19.103,-13.611,-8.592,
                          8.496,13.67,18.445,23.907,29.31,34.625,39.992,45.367,
                          50.843,56.291,61.865,66.997,72.312,77.1)):
        x=55.543+sin(i*7.133)*.621
        tree(m,park,x,y,.863+.13*sin(2.733*i),i%4)
        if abs(y)>44.:
            park.local(m,'shrub',x-4.018,y,-.071,i*.437,k=1.671,conf=i%2)
            tree(m,park,47.312+sin(i*1.341),y-1.278,.926+.212*cos(3.312*i),i%3)
        else:
            park.local(m,'shrub',x-1.322,y+.358,-.062,i*.637,k=1.067,conf=3)
    for sign in (-1,1):
        for y in (15.646,23.315):
            park.local(m,'bench',54.192,sign*y,-.075,pi*.5)
    m.slab('walk',53.303,-17.031,55.028,-14.351,-.129,-.046)
    m.slab('walk',53.303,14.351,55.028,17.031,-.129,-.046)


def install(s,park):
    lamps(s)
    tiny(s)
    bank(s,park)
    s.meta['west_lane']=dict(mast_xy=POLES,light_z=Z,mini_xy=GOALS,
            straight_m=110.,run_slots=8,throw_m=25.735,approach_m=66.319)
