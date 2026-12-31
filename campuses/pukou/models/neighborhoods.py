"""Campus precincts west of the teaching spine. Dimensions from the guide
and mapped footprints, storeys and circulation reconstructed from photographs.
"""
from blocks import pitch_roof


def dorms(c,s):
    import yun_body
    yun_body.build(c,s)
    from jinling import houses
    houses(c,s)
    import four_wings
    four_wings.build(c,s)
    import yun_drive
    yun_drive.paving(s)
    yun_drive.cameras(c,s)
    import yun_shuttle
    yun_shuttle.build(c,s)
    import yun_huts
    yun_huts.build(c,s)
    import yun_green
    yun_green.build(c,s)
    import yun_woodland
    yun_woodland.build(c,s)
    import yun_patch
    yun_patch.shore(c,s)


def food(c,s):
    from refectory import refectory
    refectory(c,s)
    import bath_lane,bath_body
    bath_lane.build(c,s)
    bath_body.build(c,s)
    import seven_house
    seven_house.build(c,s)
    s.free(-445,-178,41,13)
    import seven_steps
    seven_steps.build(c,s)


def clinic(c,s):
    import clinic_yard
    clinic_yard.build(c,s)
    from west_court import build as xiping
    from south_two import build as secondary_gate
    xiping(c,s)
    secondary_gate(c,s)


def atelier(c,s):
    from artcourt import precinct
    precinct(c,s)
    key=c.group("nursery","实训大棚",ref="w593198425",xy=(-453,-350))
    p=c.part(key,"hotbeds")
    for j in range(6):
        x=-480+j*10.86
        p.box(x,-350,1.12,10.61,30.11,3.48,"frost")
        pitch_roof(p,p,x,-350,2.89,10.84,30.47,1.79,"sky_glass")
        for k in range(12):
            y=-365+2.69*k
            for i in (-1,1):
                p.tube((x+i*5.39,y,2.9),(x,y,4.7),.08,"metal",5)
                p.box(x+i*5.32,y,1.21,.085,.12,3.39,"metal")
    c.obstacle(key,-453,-350,66,31,-.3,5.1)
    s.hard(-453,-371,67,7)


def neighborhoods(c,s):
    dorms(c,s)
    food(c,s)
    clinic(c,s)
    atelier(c,s)
