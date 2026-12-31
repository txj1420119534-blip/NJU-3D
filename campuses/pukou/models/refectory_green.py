"""Along the service court. Stem centres from winter photographs, tree
species and temporary parking are illustrative. No copied sign or plate.
"""
from math import cos,sin,pi
from random import Random
import dining as d
import refectory_east as g
from dining_apron import KEY,Q,part,barrier
from arbor import add,direction


def twig(p):
    """Sparse shrubs along the descending lane in 2-12_b."""
    r=Random(561371)
    for i in range(11):
        yaw=i*2.39996
        start=.195*cos(yaw),.195*sin(yaw),-.124
        step=r.uniform(.191,.357)
        for j in range(4):
            end=add(start,direction(yaw+.19*j,r.uniform(.62,.96)),step)
            p.tube(start,end,.017-.003*j,"trunk_brown",6,end=.014-.003*j)
            for k in (-1,1):
                a=yaw+k*1.127
                tip=add(end,direction(a,.416),r.uniform(.121,.307))
                p.tube(end,tip,.007,"trunk_grey",5,end=.004)
                for s in (-1,1):
                    if r.random()>.43+.139*j:continue
                    t=a+.841*s
                    u=add(tip,direction(t,.478),.091)
                    p.oval(*u,.081,.037,.028,"leaf2_2" if i%3 else "leaf3_1",6,3,r,.22)
            start=end


def ground(c,s):
    from ball_grove import bare
    from landscape import hedge
    stems=c.part(KEY,"yard_winter")
    bare(stems,790924,False)
    scrub=c.part(KEY,"yard_branch",1)
    twig(scrub)
    shrubs=c.part(KEY,"yard_bush")
    hedge(shrubs,Random(68177),"hedge")
    # Keep a whitewash band and genuinely bare crown, even in the
    # through view from the 19 entrance. The stem on the near island in
    # 2-12_r already belongs to glade.TREES. Do not add a second one.
    def set_at(proto,x,y,turn,scale,r,h):
        x,y=d.meal_world(x,y)
        z=s.z(x,y)
        c.instance(proto,x,y,z+.023,turn,scale)
        c.obstacle(KEY,x,y,2*r,2*r,z-.073,h,d.ANGLE)
    for x,y,a,k in (
        (48.744,45.083,1.75,1.067),
        (55.203,-21.016,3.434,.916),(51.602,-33.743,-.391,.941),
        (29.030,45.129,-2.689,.973),(35.116,44.717,2.854,.927),
        (9.527,45.234,1.421,.911),(2.154,45.107,.018,.827)):
        set_at(stems,x,y,a,k,.247*k,2.898)
    for x,y,a,k in ((49.071,42.196,.415,1.048),(47.43,43.751,2.175,.829),
                    (43.832,42.971,1.725,.886),(53.462,32.55,.721,.752),
                    (50.816,34.168,.437,.701),(31.236,43.615,-.679,.929)):
        set_at(scrub,x,y,a,k,.336*k,1.231)
    for x,y,a,k in ((27.831,42.519,1.469,1.304),(30.849,42.217,.435,1.167),
                    (7.246,42.113,.737,1.281),(10.064,42.715,2.522,1.416),
                    (54.075,-24.866,1.492,.65)):
        set_at(shrubs,x,y,a,k,.838*k,1.52*k)


def bikes(c,walls):
    from life import bicycle
    from eight_street import moped
    with part(c,"yard_curb",1) as p:
        # Two paired scooters perpendicular to the curb cut. Keep the
        # path into the narrow flight clear of handlebars.
        for x,y,r in ((53.351,30.046,-1.553),(51.415,29.967,-1.712),
                      (52.775,-17.184,.134),(54.046,-17.184,.058),
                      (55.048,-17.024,-.131)):
            walls.repeat(p,"yard_moped",(x,y,g.ROAD+.003,r),moped,0.,detail=0)
            c.obstacle(KEY,*d.meal_world(x,y),.679,1.641,d.Z+g.ROAD,1.281,d.ANGLE+r)
        for i in range(8):
            v=28.331+.743*i
            walls.repeat(p,"cycle_chrome",(-8.832+.032*sin(i),v,.007,Q+.061*cos(i)),
                         bicycle,"chrome")
        p.box(-9.926,31.047,.005,.078,6.617,.009,"court_yellow")
        p.box(-8.928,34.321,.005,1.981,.071,.009,"court_yellow")
        barrier(c,-9.805,-7.944,27.926,33.923,0.,1.163)


def manholes(c):
    # Small iron covers on the neighbouring concrete surface.
    with part(c,"yard_lids",1) as p:
        for x,y,r in ((55.52,37.061,.342),(56.693,41.944,.514),
                      (52.824,42.494,.284),(54.782,32.191,.19)):
            with p.at(x,y,g.ROAD):
                p.cyl(0.,0.,-.023,r,.029,"iron",24)
                p.cyl(0.,0.,.006,r-.029,.005,"weatherbar",24)
                for i in range(6):
                    a=i*pi/3
                    p.cyl((r-.062)*cos(a),(r-.062)*sin(a),.01,.018,.006,"ink",7)
                for i in range(-3,4):
                    p.box(0.,r*.152*i,.012,r*1.27,.017,.007,"rail",.27)
