"""A second continuous take through the revised hall. Keep walk.json intact."""
from bisect import bisect
from math import cos, sin, radians, pi, hypot
from walk import ease, FPS
from plan import xyz

DURATION = 72


def profile(t):
    # The south door and the admissible bend into the east wing are fixed.
    # Steer north only after passing the end of the courtyard glass.
    radius = 6.4
    angle = min(max(t-42.25,0)/radius,pi/2)
    x = -4.75+radius*(1-cos(angle))+max(0,t-42.25-radius*pi/2)
    y = min(-.75,-43+t)+radius*sin(angle)+7.79*ease(1.92,14.27,x)+.68*ease(27.,37.,x)
    height = 4.75/3
    z = sum(height*min(1.,max(0.,(y+j*.1375-start)/5.55))
            for j in range(-4,5) for start in (-37.25,-30.15,-23.05))/9
    return x,y,z+.05*ease(-12.,-10.5,y)


def take():
    # Reparameterise by 3D distance. Cosine ramps bring the camera to rest
    # without re-starting the walk at the doorway or on an intermediate landing.
    n = 3200
    end = 42.25+pi*3.2+35.29
    pts = [profile(end*i/n) for i in range(n+1)]
    arc = [0.]
    for a,b in zip(pts,pts[1:]):
        arc.append(arc[-1]+hypot(*[v-u for u,v in zip(a,b)]))
    ramp = 2.4
    speed = arc[-1]/(DURATION-ramp)
    def leaving(t):
        return t*.5-ramp/(2*pi)*sin(pi*t/ramp)
    for i in range(DURATION*FPS):
        t = i/FPS
        if t < ramp:
            distance = speed*leaving(t)
        elif t > DURATION-ramp:
            distance = arc[-1]-speed*leaving(DURATION-t)
        else:
            distance = speed*(t-ramp*.5)
        j = min(n-1,bisect(arc,distance)-1)
        u = (distance-arc[j])/(arc[j+1]-arc[j])
        q = end*(j+u)/n
        x,y,h = profile(q)
        z = h+1.649+.006*sin(distance*5.2)
        yaw = radians(2.-2.*ease(2.,19.,q)+62.*ease(34.,53.,q)
                      -12.*ease(53.,58.,q)+28.*ease(59.,75.,q)-26.*ease(76.,87.,q))
        pitch = radians(11.5-10.7*ease(8.,30.,q)+5.7*ease(37.,49.,q)
                        +4.75*ease(51.,61.,q)-19.1*ease(65.,87.,q))
        lens = 23.2-2.69*ease(16.,32.,q)-1.69*ease(45.,54.,q)+9.32*ease(62.,87.,q)
        yield dict(frame=i+1,t=round(t,6),eye=xyz(x,y,z),
                   aim=xyz(x+10*sin(yaw)*cos(pitch),y+10*cos(yaw)*cos(pitch),z+10*sin(pitch)),
                   lens=round(lens,6))
