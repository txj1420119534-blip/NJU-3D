"""Curved roads and brick paths within the lower residential courtyards."""
import shapely as sh
import student_paths as a
import green
from ribbons import cover,lane


def knot():
    return sh.union_all([a.network()[k].buffer(a.PATHS[k][0]*.5+.836)
                         for k in ("n4","w5","n6")])


def build(c,s):
    import entry_walk
    import yard_sheds
    import student_entries
    key=c.group(a.KEY,"一至七舍 · 林间支路与思源西弯道","terrain",
                "VR 3-12_d · 2024 guide",(-309.,-45.))
    sample=a.network(extended=True)
    for k,route in a.network().items():
        w,_,name,_=a.PATHS[k]
        lane(s,name,route,w)
        if k in ("n4","w5"):s.reserve[-1]=sample[k].buffer(w*.5+1.15)
    all_,layers=a.patches()
    # Keep the first surveyed bend and the head of the bicycle bay.
    prior=green.widening()
    for label,top in layers.items():
        cover(s,c.part(key,label),top.difference(prior),label,a.LEVEL)
    s.reserve.append(a.patches(extended=True)[0].buffer(.758))
    exits=[sh.Point(a.network()[k].coords[i]).buffer(w) for k,i,w in
           (("siyuan",-1,5.),("siyuan",0,5.),("e2",0,3.42),("n4",0,4.193),
            ("w5",-1,4.195),("n6",0,4.212))]
    edge=all_.buffer(.161).difference(all_).difference(sh.union_all(exits))
    if getattr(c,"gables",False):
        import bath
        edge=edge.difference(bath.opening())
    edge=edge.difference(student_entries.entries().buffer(.171))
    if c.stadium:
        import eight_lane
        import eight_field
        edge=edge.difference(eight_lane.outline().buffer(.061)).difference(eight_field.plans()[2].buffer(.126))
    cover(s,c.part(key,"edging",1),edge,"edge",a.LEVEL+.044)
    entry_walk.build(c,s)
    yard_sheds.build(c,s)
    def eye(name,title,x,y,u,v,lift,lens):
        c.camera(name,title,(x,y,s.z(x,y)+1.754),(u,v,s.z(u,v)+lift),lens)
    eye("GableTurn","六舍 · 林间弯道",-331.214,-20.83,-298.635,-11.281,2.831,22.)
    eye("GableSplit","思源 · 西侧岔路",-267.554,-.431,-288.556,-2.374,2.112,23.)
    eye("GableBrick","三舍 · 向西看砖路",-272.875,-45.728,-294.386,-42.163,4.829,19.)
    eye("GableLimb","二舍 · 坡道回望",-257.926,-102.54,-267.882,-115.812,2.554,21.)
    eye("GablePath","四舍 · 交叉口",-331.113,-97.062,-350.415,-98.556,6.102,19.)
    eye("GableRow","五舍 · 林径",-332.976,-101.588,-333.772,-82.158,3.577,21.)
    eye("GableSeven","七舍 · 北折角",-282.493,22.872,-313.393,11.472,6.638,21.)
    c.camera("GableRoads","学生公寓 · 三舍北侧俯看",(-276.51,7.953,97.776),
             (-300.151,-51.991,2.442),26.)
