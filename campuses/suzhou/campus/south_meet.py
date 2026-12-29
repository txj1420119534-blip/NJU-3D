"""The meeting rooms east of the projecting screen in A29 and A30.

Plan divisions are rounded to student-sized bays. The last bay at the corner
of the main corridor remains open to give a continuous view of the field.
"""
from math import pi
from link_frame import point
from lab_equipment import place
from south_labs import partition

SPLITS=(-36.12,-30.221,-24.251,-18.129)


def build(s,levels,chairs):
    a=s.east('meet_shell','南翼西段 | 研讨与会议室隔墙')
    m=s.east('meet_tables','南翼西段 | 桌柜与会议屏',level=1)
    f=s.east('meet_light','南翼西段 | 顶板和灯具',level=1)
    for j,z in enumerate(levels[1:-1],1):
        h=levels[j+1]-.726
        f.slab('white',-48.996,-129.816,-20.182,-123.674,h,h+.224)
        for x in SPLITS:
            a.slab('ivory',x-.087,-129.909,x+.087,-124.024,z,h+.43)
            f.slab('grey_tile',x-.106,-129.844,x+.106,-124.016,z,z+.142)
        for i,(x,X) in enumerate(zip(SPLITS,SPLITS[1:])):
            partition(a,m,x,X,124.066,z,h+.395,[x+1.172],1)
            u=(x+X)/2+.384
            m.box('oak',u,-126.865,z+.739,1.393,2.874,.078)
            m.box('anodized',u,-126.865,z+.778,.117,2.598,.017)
            for d in (125.903,126.865,127.827):
                for side in (-1,1):
                    m.box('steel',u+.429*side,-d,z+.369,.076,.069,.738)
                    place(chairs,u+1.117*side,d,z,0 if side>0 else pi)
            m.box('cedar',X-.132,-126.881,z+1.604,.12,3.792,2.772)
            m.box('charcoal',X-.204,-126.881,z+1.716,.106,2.262,1.39)
            m.box('display',X-.267,-126.881,z+1.716,.029,2.162,1.206)
            for k in (-1,1):
                m.box('iron',X-.199,-126.876+1.516*k,z+2.005,.27,.242,.334)
            m.box('teak',u,-129.656,z+.476,X-x-.989,.365,.933)
            m.box('oak',u,-129.641,z+.961,X-x-.96,.397,.061)
            for k in range(5):
                m.box('slate',u+(k-2)*.93,-129.456,z+.741,.19,.047,.037)
        # Only an open waiting area immediately outside the west hall.
        for x in (-42.953,-38.673):
            m.box('teak',x,-128.686,z+.429,3.476,.683,.13)
            m.box('denim',x,-128.744,z+.494,3.507,.587,.092)
            m.box('oak',x,-129.014,z+.741,3.541,.081,.674)
            for k in (-1,1):
                m.box('iron',x+1.361*k,-128.73,z+.201,.071,.541,.394)
            for k in range(9):
                m.box('teak',x+(k-4)*.393,-128.267,z+.762,.025,.045,.172)
                m.box('steel',x+(k-4)*.393,-128.307,z+.574,.025,.112,.346)
        for k in range(12):
            x=-47.595+k*2.804
            f.box('steel',x,-126.805,h-.093,.147,4.934,.177)
            f.box('opal',x,-126.805,h-.197,.104,4.816,.054)
        for k in range(8):
            f.box('anodized',-46.416+k*3.289,-121.034,h+.227,2.276,.761,.204)
            f.box('opal',-46.416+k*3.289,-121.034,h+.132,2.211,.685,.034)
    for key,label,p,q,lens in [
            ('MeetRoom','南翼西段 · 会议室',(-29.213,-124.691,6.848),(-25.936,-127.272,6.584),16.964),
            ('MeetDoor','南翼西段 · 会议室入口',(-22.761,-122.372,11.169),(-23.642,-128.149,11.136),16.836),
            ('MeetView','南翼西段 · 朝运动场转角',(-16.914,-122.324,15.438),(-15.392,-129.276,15.252),20.034),
            ('MeetBench','南翼西段 · 阶梯教室外',(-45.371,-124.637,6.909),(-38.983,-126.914,6.586),20.174)]:
        s.camera(key,label,point(*p),point(*q),lens)
