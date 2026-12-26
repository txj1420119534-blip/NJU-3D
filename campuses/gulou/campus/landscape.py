"""Campus context. Court markings, linked autumn canopies, walks and grade."""
from math import cos, sin, tau, pi, hypot
from random import Random
from mathutils import Vector
import bpy

from fabric import Parts, at


def gate(g,x,y,a,big):
    """An indicative pair of masonry piers at each mapped gate."""
    f=(x,y,a)
    span=6.2 if big else 3.95
    h=4.45 if big else 2.64
    for s in (-1,1):
        for i in (0,1):
            u=s*(span+i*3.1)
            px,py=at(f,u,0)
            z=h*(1-i*.27)
            for m,w,top,th in [('brick',1.13,z,z),('stone',1.46,.5,.5),
                               ('stone',1.24,z-.37,.16),('cap',1.42,z+.17,.24)]:
                g.box(m,px,py,top-th/2,w,w,th,a)
            g.rod('brass',(px,py,z+.17),(px,py,z+.5),.21,n=10)
        g.box('brick',*at(f,s*(span+5.9),0),.82,5.8,.6,1.64,a)
        g.box('stone',*at(f,s*(span+5.9),0),1.7,5.9,.78,.17,a)
        if big:
            for i in range(8):
                g.box('black',*at(f,s*(span+3.6+i*.58),0),1.96,.034,.042,.52,a)


def sports_field(g,idx,kind,f,ring):
    x,y,a,w,d=f
    if kind in ('running','soccer') and d>w:
        f=(x,y,a+pi/2,d,w)
        a,w,d=f[2:]
    def pos(u,v):
        return at(f,u,v)
    def rule(u,v,m,n,z=.124,width=.126):
        g.beam('white',pos(u,v),pos(m,n),z,width,.013)
    def arc(u,v,rad,lo=0,hi=tau,scale=1,z=.124):
        t=lo
        for i in range(1,45):
            nt=lo+(hi-lo)*i/44
            rule(u+rad*cos(t),v+scale*rad*sin(t),u+rad*cos(nt),v+scale*rad*sin(nt),z)
            t=nt
    def outline(u,v,half,depth,z=.124):
        for s in (-1,1):
            rule(u-half,v+s*depth,u+half,v+s*depth,z)
            rule(u+s*half,v-depth,u+s*half,v+depth,z)
    if kind=='athletics':
        return
    if kind=='running':
        # Radii derived from the mapped track. No claim of regulation length.
        radius=d/2
        end=w/2-radius
        for j in range(2):
            r=radius-8.9*j
            points=[]
            for s in (1,-1):
                for i in range(49):
                    u=pi*(i/48-.5)
                    points.append(pos(s*(end+r*cos(u)),s*r*sin(u)))
            g.face('oxide' if not j else 'soccer',[(*v,.058+j*.018) for v in points])
        for i in range(9):
            r=radius-i*1.1
            for s in (-1,1):
                rule(-end,s*r,end,s*r,z=.087,width=.085)
                arc(s*end,0,r,-pi/2 if s>0 else pi/2,pi/2 if s>0 else pi*1.5,z=.087)
        for i in range(8):
            rule(end+i*.95,radius-i*1.1,end+i*.95,radius-(i+1)*1.1,z=.092)
    elif kind=='soccer':
        # Inscribe goal corners inside the curved bends.
        length,breadth=w*.461,d*.413
        for i in range(16):
            g.box('stripe' if i%2 else 'soccer',*pos((i-7.5)*length/8,0),.095,
                  length/8,2*breadth+.78,.012,a)
        outline(0,0,length,breadth)
        rule(0,-breadth,0,breadth)
        arc(0,0,9.15)
        for s in (-1,1):
            for k,dep in ((5.5,9.16),(16.5,20.16)):
                line=s*(length-k)
                rule(line,-dep,line,dep)
                for j in (-1,1):
                    rule(line,j*dep,s*length,j*dep)
            xx=s*length
            for j in (-1,1):
                g.rod('white',(*pos(xx,3.66*j),.11),(*pos(xx,3.66*j),2.55),.089)
            g.rod('white',(*pos(xx,3.66),2.55),(*pos(xx,-3.66),2.55),.089)
    else:
        g.face('court',[(*pt,.067) for pt in ring])
        if d>w:
            a+=pi/2
            w,d=d,w
            f=x,y,a,w,d
        count=max(1,round(w/(21 if kind=='volleyball' else 29)))
        half,depth=w/(2*count)-1.1,min(8.18,d*.436)
        for i in range(count):
            u=(i+.5)*w/count-w/2
            g.box('pitch',*pos(u,0),.091,2*half,2*depth,.016,a)
            outline(u,0,half,depth)
            rule(u,-depth,u,depth)
            if kind=='basketball':
                arc(u,0,1.66)
                for s in (-1,1):
                    end=u+s*(half-.35)
                    arc(end,0,5.88,pi/2 if s>0 else -pi/2,1.5*pi if s>0 else pi/2)
                    g.rod('cream',(*pos(end,0),0),(*pos(end,0),3.25),.088)
                    g.box('white',*pos(end,0),3.13,.135,1.86,1.08,a)
            if kind=='volleyball':
                for side in (-1,1):
                    rule(u+side*3,-depth,u+side*3,depth)
                    g.rod('white',(*pos(u,side*depth),0),(*pos(u,side*depth),2.5),.06)
                g.rod('white',(*pos(u,-depth),2.45),(*pos(u,depth),2.45),.035)


def crown(index,palette):
    """Folded leaf sprays under branching leaders, shared among site instances."""
    r=Random(135+index)
    g=Parts()
    tint='leaf%d_'%index
    height=r.uniform(10,14)
    e=index==2
    g.rod('trunk',(0,0,-.27),(0,0,height*.8),.23,.36,8)
    for k in range(24):
        a=k*2.4+r.uniform(-.4,.4)
        fraction=(k+.5)/24
        radius=(3.65*(1-fraction)**.72 if e else 3.56*(1-fraction**3))*r.uniform(.69,1.07)
        z=height*(.295+fraction*.665)
        p=(cos(a)*radius,sin(a)*radius,z)
        g.rod('trunk',(0,0,z-height*.212),p,.095,.19,5)
        for j in range(3):
            center=Vector(p)+Vector((r.uniform(-.72,.72),r.uniform(-.65,.65),r.uniform(-.53,.98)))
            rad=r.uniform(.83,1.43)*(.86 if e else 1.)
            shade=min(3,round(fraction*1.78)+r.randrange(2))
            # A small volume of shaded foliage inside each spray.
            base=[center+Vector((rad*cos(i*tau/6),rad*sin(i*tau/6),r.uniform(-.45,.34))) for i in range(6)]
            for i in range(6):
                g.face(tint+str(shade),[base[i],base[(i+1)%6],center+Vector((.15,.2,rad*.91))])
                g.face(tint+str(max(shade-1,0)),[base[(i+1)%6],base[i],center-Vector((.13,.1,rad*.84))])
            for k2 in range(12):
                phi=k2*2.4+r.uniform(-.48,.48)
                h=r.uniform(-.82,.95)
                u=Vector((cos(phi),sin(phi),0))
                v=Vector((-u.y,u.x,0))
                offset=center+u*(rad*(1-h*h)*.87)+Vector((0,0,h*rad))
                for m in range(3):
                    half=rad*r.uniform(.15,.35)
                    mid=offset+v*.32*(m-1)
                    tip=mid+u*(half*1.8)+Vector((0,0,r.uniform(-.34,.35)))
                    g.face(tint+str(min(3,max(0,shade+r.randrange(-1,2)))),
                           [mid-u*.36,mid-v*half,tip,mid+v*half])
    return g.mesh('gulou_veg_crown_%02d'%index,palette)


def ground(data,palette):
    g=Parts()
    west=data['west_grade']
    def z(x,y):
        a,b,t=west[:3]
        u,v=(x-a)*cos(t)+(y-b)*sin(t),-(x-a)*sin(t)+(y-b)*cos(t)
        return -1.59*min(1,max(0,(8-u)/18),max(0,(u+22)/7),max(0,(35-abs(v))/5))
    error=0.
    for k,surface in data['ground'].items():
        level={'green':-.047,'lawn':-.027,'pond':.093,'asphalt':-.018,'walk':-.006,
               'rim':.014,'parking':-.022}[k]
        for tri in surface:
            vertices=[(x,y,z(x,y)+level) for x,y in tri]
            g.face(k,vertices)
            cx,cy,cz=(sum(row)/3 for row in zip(*vertices))
            error=max(error,abs(cz-level-z(cx,cy)))
    if error>.001:
        raise ValueError(f'Surface triangle crosses a grade break by {error} m')
    for a,b in zip(data['border'],data['border'][1:]):
        g.face('earth',[(*a,-.047),(*a,-4.),(*b,-4.),(*b,-.047)])
    g.box('stone',-198,-300,-4.23,4600,4600,.16)
    terrain=g.emit('gulou_terrain_site_01',palette)
    terrain['max_grade_error_m']=error
    g=Parts()
    for record in data['sports']:
        sports_field(g,*record)
    for x,y in data['lamps']:
        h=z(x,y)
        g.rod('black',(x,y,h-.15),(x,y,h+4.3),.078,.58)
        g.rod('cream',(x,y,h+4.22),(x,y,h+4.55),.175,1.2,8)
        g.rod('black',(x,y,h+4.55),(x,y,h+4.78),.28,.07,8)
    for name,x,y in data['report']['gates']:
        if name:
            gate(g,x,y,.112 if name not in ('天津路门','西门') else 1.7,name=='汉口路门')
    x,y,a,w,d=data['pond']
    g.rod('stone',(x,y,0),(x,y,.65),min(w,d)*.18,n=32)
    for i in range(36):
        a=i*tau/36
        g.box('cap',x+9.63*cos(a),y+9.63*sin(a),.24,1.69,.48,.52,a+pi*.5)
        if not i%3:
            g.rod('sky',(x+2*cos(a),y+2*sin(a),.6),(x,y,2.27),.077,.47)
    g.emit('gulou_prop_sports_01',palette)
    prototypes=[crown(i,palette) for i in range(6)]
    for i,(x,y,var,scale) in enumerate(data['trees']):
        ob=bpy.data.objects.new('gulou_veg_tree_%04d'%i,prototypes[var])
        bpy.context.collection.objects.link(ob)
        ob.location=(x,y,z(x,y))
        ob.scale=(scale,scale,scale*(1+.17*sin(i*2.94)))
        ob.rotation_euler.z=i*2.39
