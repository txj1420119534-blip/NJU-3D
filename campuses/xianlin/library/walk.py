"""Continuous left-hand approach. Per-frame projected coordinates for a 36 mm sensor."""
from math import cos, sin, pi, radians, sqrt, atan, degrees
import json
from plan import AZ, xyz

FPS=24
DURATION=53


def ease(a,b,x):
    t=min(1,max(0,(x-a)/(b-a)))
    return t*t*(3-2*t)


def frame(i):
    t=i/FPS
    # Arc length with brief ease-in/ease-out. Fillet radius 6.4 m. Apart from
    # subtle head drift the corridor centreline has a continuous tangent.
    s=1.455*(t-.63*ease(0,2.5,t)-.75*ease(50,53,t))
    d=s-42.25
    radius=6.4
    bend=min(max(0,d/radius),pi/2)
    x=-4.75+radius*(1-cos(bend))+max(0,d-radius*pi/2)
    y=min(-.75,-43.+s)+radius*sin(bend)+2.8*ease(6.,24.,x)
    # Smooth a piecewise linear staircase elevation over a 1.1 m wheelbase.
    def travel(q):
        return sum(max(0,min(1,(q-a)/5.55)) for a in (-37.25,-30.15,-23.05))*4.75/3
    z=sum(travel(y+k*.1375) for k in range(-4,5))/9+.05*ease(-12.,-10.5,y)
    eye=z+1.649+.011*sin(s*5.1)
    yaw=radians(1.8-1.8*ease(4.,24.,s)+78.5*ease(34.,54.,s)
                -8.*ease(55.,61.,s)-23.*ease(61.,75.,s))
    pitch=radians(12.-10.85*ease(10.,31.,s)+6.25*ease(35.,48.,s)
                  -6.3*ease(51.,63.,s)+1.4*ease(67.,74.,s))
    lens=23.2-2.6*ease(17.,35.,s)+4.6*ease(53.,73.,s)
    return dict(frame=i+1,t=round(t,6),eye=xyz(x,y,eye),
                aim=xyz(x+10*sin(yaw)*cos(pitch),y+10*cos(yaw)*cos(pitch),eye+10*sin(pitch)),
                lens=round(lens,6))


def validate(folder,frames=None,name='walk'):
    import bpy
    from mathutils import Vector
    scene=bpy.context.scene
    deps=bpy.context.evaluated_depsgraph_get()
    if frames is None:
        frames=[frame(i) for i in range(DURATION*FPS)]
    checks=0
    collisions=[]
    worst=0
    steps=[]
    def ray(a,b):
        nonlocal checks
        v=b-a
        checks+=1
        return scene.ray_cast(deps,a,v.normalized(),distance=v.length)
    floor = []
    if name == 'service':
        for fr in frames[::4]+[frames[-1]]:
            eye = Vector(fr['eye'])
            if eye.y*cos(AZ)-eye.x*sin(AZ) < -37.25:
                # The external approach belongs to the assembled campus.
                continue
            hit,p,n,idx,obj,_ = ray(eye,eye+Vector((0.,0.,-1.95)))
            if not hit or abs(eye.z-p.z-1.649) > .225:
                raise ValueError(('Unsupported route',fr['frame'],obj and obj.name,eye.z-p.z))
            floor.append(eye.z-p.z)
    # Central and shoulder-width headroom at fixed stations, plus the full
    # continuous camera path and its near plane.
    for i in range(1,len(frames)):
        prev,fr=frames[i-1:i+1]
        a,b=Vector(prev['eye']),Vector(fr['eye'])
        look=(Vector(fr['aim'])-b).normalized()
        last=(Vector(prev['aim'])-a).normalized()
        worst=max(worst,degrees(last.angle(look))*FPS)
        steps.append((b-a).length*FPS)
        for start,end in ((a,b),(b,b+look*.36)):
            hit,p,n,idx,obj,m=ray(start,end)
            if hit:
                collisions.append((i+1,obj.name,'eye'))
        if i%4==0:
            lateral=Vector((look.y,-look.x,0.)).normalized()
            for dz in (-1.16,0,.447):
                mid=b+Vector((0,0,dz))
                hit,p,n,idx,obj,m=ray(mid-.323*lateral,mid+.323*lateral)
                if hit:
                    collisions.append((i+1,obj.name,'width'))
    if collisions:
        raise ValueError(collisions[:15])
    lenses = [q['lens'] for q in frames]
    report=dict(frames=len(frames),rays=checks,min_speed_m_s=min(steps),max_speed_m_s=max(steps),
                max_turn_deg_s=worst,horizontal_fov_deg=[degrees(2*atan(18/f)) for f in (max(lenses),min(lenses))])
    if floor:
        report.update(support_rays=len(floor),eye_above_floor_m=[min(floor),max(floor)])
    print('Walk',report,flush=True)
    with (folder/(name+'.json')).open('x') as f:
        json.dump(dict(fps=FPS,sensor_mm=36,seconds=len(frames)//FPS,aspect=[16,9],up=[0,0,1],frames=frames),f)
    return report
