"""Entry axis, two reading rooms, half-round stairs and upper hall."""
from math import pi, cos, sin


def cases(track):
    out = []
    def both(name, points):
        out.append(track(name, points))
        out.append(track(name+'_back', points[::-1]))
    both('colonnade', [(-19.84, 17., .012), (-19.84, 96., .012)])
    both('gate_cross', [(55., 39.5, 0.), (31.43, 39.5, 0.), (31.43, 34.12, 0.),
                        (-13.38, 34.12, 0.), (-13.38, 57., 0.), (-53.12, 57., .02),
                        (-55.12, 57., .02), (-55.12, 53., 0.), (-75.13, 53., 0.)])
    out.append(track('brick_pier', [(-16.8, 16., 0.), (-16.8, 33., 0.)], True))
    out.append(track('gate_stone', [(47.44, 57., .094), (40.04, 57., .094)], True))
    for side, name in [(-1, 'south'), (1, 'north')]:
        yi = 57+side*28.38
        cy = yi+side*2.85
        out.append(track('tianshu_'+name+'_screen', [(-34.31, 57., .015), (-34.31, yi, .031)], True))
        chain = [(-35.44, 57., .015), (-35.44, yi-1.1*side, .031)]
        for z, h in [(.031, 5.21), (5.21, 10.89)]:
            half = (8 if h == 5.21 else 9)
            dh = (h-z)/(16+half*2)
            chain += [(-28.35, yi-1.1*side, z), (-28.35, yi, z)]
            chain += [(-30.22+1.87*cos(pi*i/32), cy+side*1.87*sin(pi*i/32), z+(half+i*.5)*dh)
                      for i in range(33)]
            chain += [(-32.09, yi, h), (-32.09, yi-1.1*side, h)]
        chain += [(-30.81, yi-1.1*side, 10.89), (-30.81, 57., 10.89)]
        both('tianshu_'+name, chain)
    both('tianshu_hall', [(-30.81, 31., 10.89), (-30.81, 83., 10.89)])
    return out
