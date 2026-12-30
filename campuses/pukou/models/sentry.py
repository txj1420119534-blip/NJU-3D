"""Small courtyard between the west basketball hill and Xishan Road."""
from math import pi,atan2,hypot
import shapely as sh

import sentry_site as q


def forecourt(c,s):
    p=c.part(q.KEY,"yard")
    a=q.THROAT-q.WIDTH*.5
    b=a+q.WIDTH
    v=q.MOUTH
    patch=sh.Polygon([(a,v),(b,v),(b,v+.436),(-.924,-7.936),(-.677,-5.863),
          (-.677,24.72),(-30.763,24.72),(-30.763,-7.338),
          (-11.42,-7.338),(-9.815,-7.78),(a,-9.323)])
    with p.at(q.X,q.Y,q.TARMAC,q.YAW):
        p.prism(patch,-.673,0.,"concrete")
    p.vertices[:]=[(x,y,z+q.patio(q.local(x,y)[1])-q.TARMAC) for x,y,z in p.vertices]
    s.free(*q.world(-13.503,9.145),38.051,40.628,q.YAW,margin=1.243)
    c.camera("XishanAir","篮球场西侧 · 俯瞰坡脚院子",q.world(12.,-34.,31.731),q.world(-13.,9.53,4.623),34.)
    c.camera("XishanRoad","十一舍西路北行",(-480.724,135.544,6.108),q.world(-7.32,-1.11,5.913),28.)
    c.camera("XishanEnd","西山路 · 东厢屋脊与白墙",q.world(-7.665,-7.377,5.64),q.world(-4.,4.78,6.42),26.)


def build(c,s):
    c.group(q.KEY,"保卫处 · 西山路折角院","bld","校图 2024 · 全景 3-11 · 3 · 3-05",
            q.world(-14.928,8.241),"Courtyard heights, back and use estimated. Public exterior only.")
    forecourt(c,s)
