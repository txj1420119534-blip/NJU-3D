"""Two plate levels and a service roof seen from 3-13, 2-17 and 3-12."""
from random import Random
import bath as a


def flat(c,key,x0,x1,y0,y1,top,mat):
    p=c.part(a.KEY,key)
    floor=top-.667
    # The edge of the felt stops behind the coping. Keep each roof as
    # a removable part and avoid an exposed dark band on the returns.
    p.block(x0+.043,x1-.043,y0+.043,y1-.043,floor-.18,floor,mat)
    for y in (y0+.073,y1-.073):
        p.box((x0+x1)/2.,y,top-.371,x1-x0,.146,.742,"cool")
    for x in (x0+.073,x1-.073):
        if key=="high":
            for y in (y0+a.J*.5+.073,y1-a.J*.5-.073):
                p.box(x,y,top-.371,.146,a.J-.146,.742,"cool")
            p.box(x,(y0+y1)/2.,top-.813,.146,y1-y0-2*a.J,.256,"cool")
        else:
            p.box(x,(y0+y1)/2.,top-.371,.146,y1-y0-.292,.742,"cool")
    d=c.part(a.KEY,key+"_felt",1)
    for k in range(1,round(x1-x0)):
        x=x0+(x1-x0)*k/round(x1-x0)
        d.box(x,(y0+y1)/2.,floor,.022,y1-y0-.34,.009,"rail")
    return floor


def slope(c,side):
    # The tile ends appear ivory, terra cotta and unpainted grey in
    # different seasons. Show mixed replacement courses, no dating.
    face=a.E if side==1 else a.W
    seed=Random(49191+side)
    p=c.part(a.KEY,"slope_e" if side==1 else "slope_w")
    y0,y1=a.S+a.J,a.N-a.J
    z=a.H
    outer,inner=face+side*.121,face-side*.821
    pitch=.779/.942
    def xyz(u,y,d):
        return outer-side*u,y,z-.779+u*pitch+d
    def panel(u,v,b,d,offset,mat):
        ring=[xyz(u,b,offset),xyz(u,d,offset),xyz(v,d,offset),xyz(v,b,offset)]
        p.panel(ring if side>0 else ring[::-1],mat)
    panel(0.,.942,y0,y1,-.027,"retaining_mortar")
    p.box(inner,(y0+y1)/2,z-.439,.109,y1-y0,.817,"concrete")
    p.box(outer,(y0+y1)/2,z-.868,.084,y1-y0,.151,"cool")
    for y in (y0,y1):
        pts=[xyz(0.,y,-.048),xyz(.942,y,-.827),xyz(.942,y,.011)]
        p.panel(pts if (y==y0)==(side==-1) else pts[::-1],"stone")
    for j in range(7):
        for k in range(81):
            low=y0+(y1-y0)*k/81.
            high=y0+(y1-y0)*(k+1)/81.
            base="ridge_glaze" if side>0 else "cap_slab2"
            mat=seed.choice(("retaining_sand","cap_slab2","ash1","cool")) if seed.random()<.24 else base
            panel(j*.1345+.004,(j+1)*.1345-.003,low+.004,high-.004,0.,mat)
        p.tube(xyz(j*.1345,y0,.004),xyz(j*.1345,y1,.004),.009,"retaining_mortar",5)


def reservoir(c,z):
    p=c.part(a.KEY,"water_tank")
    f=c.part(a.KEY,"tank_hardware",1)
    x0,x1,y0,y1,top=a.TW,a.TE,a.TS,a.TN,a.TZ
    base=top-1.692
    p.block(x0,x1,y0,y1,base,top,"ash2")
    for i in range(3):
        x=x0+.176+(x1-x0-.352)*i/2.
        for y in (y0+.157,y1-.157):
            p.box(x,y,(base+z)/2.,.185,.192,base-z+.141,"cool")
    for k in range(2):
        y=(y0+y1)*.5+(-1 if k==0 else 1)*.603
        f.box(x0+.542,y,top+.065,.463,.387,.134,"gunmetal")
        f.box(x0+.547,y,top+.139,.517,.415,.032,"cool")
    for i in range(8):
        x=x0+(x1-x0)*i/7.
        for y in (y0-.009,y1+.009):
            f.box(x,y,(top+base)/2,.043,.046,top-base+.038,"silver")
    for i in range(7):
        y=y0+(y1-y0)*i/6.
        for x in (x0-.009,x1+.009):
            f.box(x,y,(top+base)/2,.051,.042,top-base+.022,"silver")
    for u in (-.272,.272):
        f.box(x1+.205,y1-.974+u,(top+z)/2.,.062,.071,top-z+.229,"chrome")
    for i in range(8):
        f.box(x1+.205,y1-.974,z+.184+.292*i,.053,.56,.042,"chrome")
    p.cyl(x1-.561,y0+.73,top,.362,.272,"gunmetal",12)
    f.cyl(x1-.561,y0+.73,top+.265,.427,.061,"chrome",12)


def equipment(c,z):
    p=c.part(a.KEY,"roof_hot_water",1)
    # One raised cylindrical heater and a rack of south-facing tubes.
    x,y=-402.17,-71.325
    p.tube((x-1.015,y,z+1.211),(x+1.015,y,z+1.211),.217,"metal",16)
    for side in (-1.,1.):
        u=x+side*.893
        p.tube((u,y,z),(u,y,z+1.21),.039,"metal",6)
        p.tube((u,y,z+1.21),(u,y-1.219,z+.153),.059,"signal_stop",6)
    for i in range(21):
        u=x-.837+i*.0837
        p.tube((u,y-.088,z+1.122),(u,y-1.206,z+.157),.039,"green_glass",7)
    p.tube((x-.92,y-1.206,z+.157),(x+.92,y-1.206,z+.157),.055,"rust",8)
    for u in (-406.955,-400.166):
        for v in (-77.586,-75.317):
            p.cyl(u,v,z-.084,.067,.844,"silver",7)
        p.tube((u,-76.,z+.677),(u,-79.536,z+.677),.059,"chrome",8)
        p.tube((u,-75.317,z+.676),(u,-70.732,z+.676),.038,"iron",6)
    for y in (-77.586,-75.317):
        p.tube((-406.989,y,z+.67),(-400.103,y,z+.67),.058,"metal",8)
    p.box(-403.064,-93.59,z+.177,.86,.887,.356,"slate")
    p.box(-403.064,-93.59,z+.405,.914,.963,.108,"metal")
    p.cyl(-398.04,-81.67,z-.038,.294,.617,"ash2",14)
    p.cyl(-398.04,-81.67,z+.56,.105,.195,"brass",10)


def build(c):
    z=flat(c,"high",a.W,a.E,a.S,a.N,a.H,"charcoal_felt")
    flat(c,"service",a.BACK,a.W,a.S+.216,a.N,a.LOW,"tar")
    for side in (-1,1):slope(c,side)
    reservoir(c,z)
    equipment(c,z)
