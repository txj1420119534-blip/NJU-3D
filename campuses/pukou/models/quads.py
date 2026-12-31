"""Humanities block on the west side of the central axis."""
import humanities as h
import quad_skin
import quad_floor
import quad_porch


def humanities(c):
    key=c.group(h.KEY,"文科综合楼",ref="w835972451 · VR 1-03 / 07 / 08 / 09 / 3-12",
                xy=h.at(h.DOOR_X,h.SPAN*.5))
    quad_skin.upper(c)
    quad_floor.build(c)
    quad_porch.build(c)
    c.glazing(key)
    c.quad=h.metadata()
    v=(h.SPAN+h.PROJECT+h.FIRST)*.5
    u=h.DOOR_X
    eye=h.SILL+1.626
    c.camera("QuadFront","文科综合楼 · 南立面",h.world(u,-28.,5.639),h.world(u,0.,5.639),34,91.)
    c.camera("QuadEnd","文科综合楼 · 东立面",h.world(95.,v,5.639),h.world(78.,v,5.639),34,62.)
    c.camera("QuadWestWall","文科综合楼 · 西立面",h.world(-23.,v,5.639),h.world(0.,v,5.639),34,62.)
    c.camera("QuadBack","文科综合楼 · 北立面",h.world(u,64.,5.639),h.world(u,40.,5.639),34,91.)
    c.camera("QuadRamp","文科综合楼 · 侧坡",h.world(56.074,-7.832,eye-.416),
             h.world(43.341,-5.501,eye-.226),22)
    c.camera("QuadHall","文科综合楼 · 进院通廊推定",h.world(u+.694,-3.46,eye),
             h.world(u-.469,12.734,eye+.216),18)
    c.camera("QuadInside","文科综合楼 · 庭院向东推定",h.world(28.,19.873,eye),
             h.world(63.,30.747,4.046),21)
    c.camera("QuadTurn","文科综合楼 · 东门望向雕塑",h.world(76.192,h.DOOR_Y-.167,eye),
             h.world(107.,h.DOOR_Y-7.581,eye+.662),19)
    c.camera("QuadSteps","文科综合楼 · 南门上阶",h.world(u,h.LANE,eye-.435),
             h.world(u,1.729,eye+.381),18.65)
    c.camera("QuadIncline","文科综合楼 · 上侧坡",h.world(h.RAMP_TOE+1.084,h.RAMP_Y,eye-.435),
             h.world(41.,h.RAMP_Y,eye-.025),19.6)
    c.camera("QuadApproach","文科综合楼 · 东门直道",h.world(92.121,h.DOOR_Y,eye-.435),
             h.world(h.EAST,h.DOOR_Y,eye+.642),23.)
