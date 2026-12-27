"""Tree exclusion at Xingyun Lou. Campus XY metres, outer ring, CCW.

The origin and yaw are the conference plate's fixed frame (the long face
points ENE). Source plan © OpenStreetMap contributors, ODbL 1.0, as in
survey/. The architectonic bounds are estimates from the eastern study.
"""
from math import cos, sin


def conference_ring():
    """Closed world XY ring including west stair, entrance and reception awning.

    Buffer by crown clearance in the caller. No margin has been applied here.
    """
    x, y, a = 269.2827326275364, 43.22076917788359, .3158255750403083
    c, s = cos(a), sin(a)
    local = [(-100.65, -30.7), (25., -30.7), (25., -37.), (57., -37.),
             (57., -30.7), (71.25, -30.7), (71.25, 37.5), (-100.65, 37.5)]
    return [(x+c*u-s*v, y+s*u+c*v) for u, v in local + [local[0]]]


if __name__ == '__main__':
    import json
    print(json.dumps(conference_ring()))
