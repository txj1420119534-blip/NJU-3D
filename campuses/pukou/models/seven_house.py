"""Former seventh refectory. Keep the original group ID for old bookmarks."""
import seven as b
import seven_west as w
import seven_roof
import seven_lobby
import seven_plant
import seven_room
import seven_return
import seven_outside
import seven_shell as shell
from seven_shell import KEY


def viewpoints(c):
    def add(k,label,u,v,z,tx,ty,t,lens=28.,ortho=None):
        c.camera("D7"+k,"原七食堂 · "+label,(*b.world(u,v),z),(*b.world(tx,ty),t),lens,ortho)
    add("Porch","柱廊与阶脚",11.889,-16.943,4.754,12.497,2.482,6.296,22.)
    add("Face","南面人视",6.955,-23.375,4.637,15.338,2.88,7.144,25.)
    add("East","东翼回望",-13.072,22.793,4.759,1.84,10.419,7.312,23.)
    add("EastFront","东侧柱廊",-10.133,22.214,4.761,1.313,11.717,7.086,19.)
    add("Basin","雨篷和洗手池",-2.517,21.315,4.756,-4.159,28.11,4.32,22.)
    add("Drive","东坡望圆头",-10.34,16.785,4.773,-3.731,28.164,6.296,23.)
    add("Glazing","取餐门前",11.376,.383,5.324,10.218,6.456,5.448,19.)
    add("Entry","就餐入口",8.226,3.455,5.324,10.242,6.622,5.668,20.)
    add("Displays","东面展板",1.461,4.922,5.324,5.46,9.637,4.735,21.)
    add("Foot","西梯下口",16.903,1.117,5.326,24.13,2.736,6.278,21.)
    add("Turn","弧梯平台",24.088,2.349,w.MID+1.66,30.813,5.286,8.654,19.)
    add("Shade","雨篷下",34.693,7.236,w.LEVEL+1.66,29.251,9.896,9.628,21.)
    add("Roof","采光顶",33.89,26.181,26.42,16.031,42.284,13.732,33.)
    add("Atrium","天窗下 · 室内推定",18.67,32.416,w.LEVEL+1.66,18.012,43.972,12.013,17.)
    add("Window","一楼取餐 · 推定",10.637,36.681,b.STEP+1.66,17.438,41.215,b.STEP+1.685,21.)
    add("Tables","一楼回望 · 推定",17.36,20.029,b.STEP+1.66,12.924,6.118,5.256,23.)
    add("Aisle","一楼过道 · 推定",10.432,25.266,b.STEP+1.66,15.252,17.884,4.652,22.)
    add("Lightwell","二层采光井 · 推定",10.468,42.572,w.LEVEL+1.66,18.191,44.942,10.393,17.)
    add("Ring","二楼座席 · 推定",26.653,17.426,w.LEVEL+1.66,32.81,22.161,9.253,21.)
    add("Queue","二楼档口 · 推定",18.537,41.635,w.LEVEL+1.66,18.519,54.693,10.113,19.)
    add("Rear","后勤侧 · 推定",24.472,87.45,11.04,21.692,53.628,9.421,24.)
    add("Market","西侧售卖窗",28.215,-8.113,4.698,23.276,1.534,5.808,26.)
    add("Canopy","梯外全景",50.31,-11.195,5.289,29.335,5.778,8.606,28.)
    add("Air","西南俯看",67.,-33.063,43.27,19.525,28.788,7.191,35.)
    add("SouthOrtho","南立面",16.1,-25.926,12.414,16.1,1.,12.414,ortho=58.563)
    add("EastOrtho","东立面",-19.748,34.955,12.414,3.,34.955,12.414,ortho=80.267)
    add("RearOrtho","北立面推定",16.1,85.,12.414,16.1,59.,12.414,ortho=58.563)
    add("WestOrtho","西立面",58.3,34.955,12.414,35.641,34.955,12.414,ortho=80.267)


def build(c,s):
    c.group(KEY,"学生食堂（原七食）","bld","VR 2-18 / 2-17 / 2-08 / 3-12 / 3-13 / 2-04 / 2 · w89782127",
            b.world(18.435,32.177),"historical elevations, estimated interior")
    shell.base(c)
    shell.porch(c)
    shell.straight(c)
    shell.back(c)
    shell.storefront(c)
    shell.turning(c)
    seven_roof.build(c)
    seven_plant.build(c)
    seven_outside.build(c)
    seven_lobby.build(c)
    seven_room.build(c)
    c.glazing(KEY)
    seven_return.build(c)
    viewpoints(c)
    import seven_walk
    c.seven=seven_walk.metadata(shell.LOWER,shell.UPPER,shell.LIMIT,shell.REAR)
