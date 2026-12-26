"""Gulou context buildings for medium and long shots. All dimensions in metres.

Plan rings are projected from OSM. Floor counts and facade styles are explicitly
provisional unless marked otherwise in the inventory. No source images required.
"""
from math import sin, cos, pi, hypot, tau
from random import Random

import bpy
from mathutils import Vector

COLORS = {
    'stone':'baae97','brick':'776f69','slate':'414751','ridge':'333845','warm':'a76245',
    'cap':'d4ceba','stucco':'ddceb4','dorm':'c4a282','cream':'ebe1ca','red':'782e21',
    'light':'bfc2ba','band':'7b8788','wood':'542d20','black':'252930','ochre':'bea470',
    'pane':'324451','blue':'5a7683','sky':'839aa5','glass':'425462','plant':'486342',
    'green':'839355','asphalt':'626467','walk':'c8baa6','rim':'ded5c3','parking':'9a9285',
    'lawn':'a3ad62','pond':'407889','oxide':'ad4b3b','white':'f5f1d8','soccer':'49805a',
    'court':'397d73','pitch':'418596','line':'f2dcab','stripe':'639657','shrub':'456535',
    'zinc':'83837c','felt':'736c61','sand':'aa9982','concrete':'a29f92',
    'trunk':'665039','outline':'775e45','earth':'9b866b','brass':'d4ad63',
}
FOLIAGE = ['31452e 496431 759344 a0ae51','364e2e 657933 92a53e b9b859',
           '1b3b2c 284f33 437341 75934b','673727 8f4a22 cc7029 eca539',
           '194337 286137 49783f 9ca953','604b21 946321 cca232 e1bf48']


def swatches():
    palette={}
    for t,colors in enumerate(FOLIAGE):
        for i,color in enumerate(colors.split()):
            COLORS[f'leaf{t}_{i}']=color
    for name,rgb in COLORS.items():
        mat=bpy.data.materials.new('gulou_mat_site_'+name+'_01')
        mat.use_nodes=True
        mat.diffuse_color=tuple((v/255.)**2.2 for v in bytes.fromhex(rgb))+(1.,)
        node=mat.node_tree.nodes.get('Principled BSDF')
        node.inputs['Base Color'].default_value=mat.diffuse_color
        node.inputs['Roughness'].default_value=.78
        if name in ('pane','glass','sky','blue','pond'):
            node.inputs['Metallic'].default_value=.33
            node.inputs['Roughness'].default_value=.2 if name!='pond' else .13
        if name in ('brick','slate','green','lawn','asphalt','walk','light','stucco','pond'):
            n,link=mat.node_tree.nodes,mat.node_tree.links.new
            uv=n.new('ShaderNodeTexCoord')
            uv.location=(-940,0)
            noise=n.new('ShaderNodeTexNoise')
            noise.location=(-700,0)
            noise.inputs['Scale'].default_value={'green':.095,'lawn':.25,'pond':2.}.get(name,.68)
            noise.inputs['Detail'].default_value=5
            link(uv.outputs['Object'],noise.inputs[0])
            ramp=n.new('ShaderNodeValToRGB')
            ramp.location=(-440,0)
            for j,e in enumerate(ramp.color_ramp.elements):
                e.position=.27+.46*j
                strength=.54 if name in ('brick','green','slate','lawn') else .26
                e.color=tuple(x*(1+strength*(2*j-1)) for x in mat.diffuse_color[:3])+(1.,)
            link(noise.outputs[0],ramp.inputs[0])
            link(ramp.outputs[0],node.inputs['Base Color'])
        palette[name]=mat
    return palette


class Parts:
    """World-space solids and trim collected by building or linked prototype."""
    def __init__(self):
        self.v,self.f,self.m=[],[],[]

    def add(self,k,vertices,faces):
        off=len(self.v)
        self.v.extend(vertices)
        self.f.extend([tuple(off+n for n in face) for face in faces])
        self.m.extend([k]*len(faces))

    def face(self,k,pts):
        self.add(k,pts,[tuple(range(len(pts)))])

    def wall(self,k,ring,low,top):
        n=len(ring)
        caps=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        self.add(k,[(x,y,z) for z in (low,top) for x,y in ring],
                 caps+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])

    def box(self,k,x,y,z,w,d,h,a=0):
        u,v=cos(a),sin(a)
        self.wall(k,[(x+i*w*u/2-j*d*v/2,y+i*w*v/2+j*d*u/2)
                     for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],z-h/2,z+h/2)

    def rod(self,k,p,q,r,taper=1,n=6):
        a,b=Vector(p),Vector(q)
        axis=(b-a).normalized()
        ref=Vector((0,0,1)) if abs(axis.z)<.95 else Vector((1,0,0))
        u=axis.cross(ref).normalized()
        v=axis.cross(u)
        pts=[center+scale*(cos(tau*i/n)*u+sin(tau*i/n)*v)
             for center,scale in ((a,r),(b,taper*r)) for i in range(n)]
        self.add(k,pts,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+
                 [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])

    def beam(self,k,a,b,z,w,h):
        from math import atan2
        x,y=a
        u,v=b
        length=hypot(u-x,v-y)
        if length>1e-4:
            self.box(k,(x+u)/2,(y+v)/2,z,length,w,h,atan2(v-y,u-x))

    def mesh(self,name,palette):
        m=bpy.data.meshes.new(name)
        m.from_pydata(self.v,[],self.f)
        slots={}
        for k in dict.fromkeys(self.m):
            slots[k]=len(slots)
            m.materials.append(palette[k])
        m.polygons.foreach_set('material_index',[slots[x] for x in self.m])
        m.update()
        return m

    def emit(self,name,palette):
        ob=bpy.data.objects.new(name,self.mesh(name,palette))
        bpy.context.collection.objects.link(ob)
        return ob


def at(frame,u,v):
    x,y,a=frame[:3]
    return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)


def hip(g,f,z,w,d,h,colour='slate',index=0):
    """Curved eave skirts, hipped ends and a capped ridge."""
    x,y,a=f[:3]
    if w<d:
        a+=pi/2
        w,d=d,w
    half=w/2+.72
    depth=d/2+.72
    run=half-.59*depth
    rings=[]
    for k in range(5):
        t=k/4
        extent=half-(half-run)*t
        width=depth*(1-t)
        rings.append([(*at((x,y,a),i*extent,j*width),z+h*(.58*t+.42*t*t))
                      for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])
    for k in range(4):
        for i in range(4):
            j=(i+1)%4
            face=[rings[k][i],rings[k][j],rings[k+1][j],rings[k+1][i]]
            g.face(colour,face[:3] if face[-1]==face[-2] else face)
            g.rod('ridge',rings[k][i],rings[k+1][i],.145,n=5)
    for i in (0,2):
        g.beam('wood',rings[0][i][:2],rings[0][i+1][:2],z-.09,.18,.25)
    g.rod('ridge',*rings[-1][:2],.26,n=8)
    for s in (-1,1):
        g.box('ridge',*at((x,y,a),s*run,0),z+h+.19,.51,.46,.65,a)


def gable(g,f,z,length,depth,rise,kick=0.,middle=0.,lift=0.,shift=0.):
    """A stepped ridge along local X. The lower eave can turn up at both ends."""
    half=length/2
    edge=depth/2
    # Additional span on the eastern (local -Y) side for the East lecture room.
    def pos(u,v,h):
        return (*at(f,u,v),z+h)
    def elevation(u,v,h):
        t=1-abs(v)/edge
        flare=max(0,(abs(u)-half+3.6)/3.6)**2
        return h*(.46*t+.54*t*t)+kick*flare*(1-t)**2
    breaks=[-half,-half+1.4,-half+3.6,half-3.6,half-1.4,half] if kick else [-half,half]
    if middle:
        breaks=sorted(set(breaks+[-middle,middle]))
    for lo,hi in zip(breaks,breaks[1:]):
        high=middle>0 and -middle<=(lo+hi)/2<=middle
        height=rise+lift if high else rise
        peak=shift if high else 0.
        for s in (-1,1):
            last=None
            for n in range(7):
                t=n/6
                y=s*edge*(1-t)+peak*t
                row=[pos(u,y,elevation(u,s*edge*(1-t),height)) for u in (lo,hi)]
                if last:
                    points=last+list(reversed(row))
                    g.face('slate',points if s<0 else points[::-1])
                else:
                    g.rod('wood',*row,.15)
                for i,u in enumerate((lo,hi)):
                    if last and (abs(u)==half or high and abs(u)==middle):
                        points=[last[i],row[i],pos(u,y,0)]
                        if n>1 or kick and abs(u)==half:
                            points.append(pos(u,last_y,0))
                        g.face('red',points if s*u>0 else points[::-1])
                        g.rod('ridge',last[i],row[i],.125)
                last,last_y=row,y
        g.rod('ridge',pos(lo,peak,height),pos(hi,peak,height),.25,n=8)
        for u in (lo,hi):
            if abs(u)==half or high and abs(u)==middle:
                g.box('ridge',*at(f,u,peak),z+height+.31,.43,.55,.86,f[2])
                g.rod('ridge',pos(u,peak,height+.51),pos(u+.33*(1 if u>0 else -1),peak,height+.96),.21,.63)


HISTORIC = {88778542,88778543,88778546,88778548,88778553,88778615,88778616,
            88778618,88779171,88779170,156050920,156229064,187808012,156563541}
SPECIAL = {88778542:3,88778543:3,88778615:3,88778616:3,88778614:26,88778618:4,88779170:4,156229064:2,
           88779108:2,88779103:3,88779165:3,88778553:3,88778617:6,1191601260:5,
           88779110:8,88779106:10,99988072:8,156050913:7,156050889:7}


def block(o,palette):
    idx=o['id']
    rng=Random(idx)
    x,y,a,w,d=o['frame']
    ring=o['ring']
    g=Parts()
    old=idx in HISTORIC
    tower=idx==88778614
    dorm=o['kind'] in ('dormitory','apartments')
    storeys=int(o['levels'] or SPECIAL.get(idx,2 if old or min(w,d)<12 else
                                          6 if dorm else rng.choice([4,5,5,6])))
    interval=(103./storeys if tower else 4.08 if idx in (88778616,88778615)
              else 3.12 if dorm else rng.uniform(3.5,3.96))
    h=interval*storeys+.38
    col=('brick' if old else 'light' if tower else rng.choice(('dorm','warm','stucco'))
         if dorm else rng.choice(('light','cream','stucco','stone','warm')))
    g.wall(col,ring,-.32,h)
    roof_colour=('brick' if old else ('zinc','felt','sand','concrete')[idx%4])
    g.wall(roof_colour,ring,h,h+.26)
    for p,q in zip(ring,ring[1:]+ring[:1]):
        length=hypot(q[0]-p[0],q[1]-p[1])
        if length<.3:
            continue
        u,v=(q[0]-p[0])/length,(q[1]-p[1])/length
        def point(dx,out,z):
            return (p[0]+dx*u+out*v,p[1]+dx*v-out*u,z)
        def fascia(k,lo,hi,z,t,off):
            g.face(k,[point(lo,off,z),point(hi,off,z),point(hi,off,t),point(lo,off,t)])
        g.beam('stone',p,q,.24,.17,.5)
        g.beam('wood' if old else 'cap',p,q,h,.48,.34)
        if not old and not tower:
            g.beam('light',p,q,h+.44,.26,.56)
            g.beam('cap',p,q,h+.78,.31,.118)
        n=max(1,round(length/(2.84 if old else 3.38)))
        if length<1.8:
            continue
        for level in range(storeys):
            z=.38+level*interval
            if level and (dorm or old or tower or level%2==0):
                g.beam('stone' if old else 'cap',p,q,z+.035,.27,.17)
            for k in range(n):
                centre=(k+.5)*length/n
                radius=length/n*(.315 if old else .415 if tower else .347)
                base=z+interval*.229
                top=z+interval*.855
                isdoor=not level and length>9.5 and k==n//2
                if isdoor:
                    base=.04
                lo,hi=centre-radius,centre+radius
                fascia('red' if old else 'band',lo-.088,hi+.088,base-.073,top+.127,.025)
                fascia(rng.choice(('pane','glass','blue','sky') if not old else ('pane','glass','black')),
                       lo,hi,base,top,.038)
                fascia('wood' if old else 'cap',centre-.047,centre+.047,base,top,.051)
                if old or dorm:
                    fascia('red' if old else 'light',lo,hi,top-.42,top-.348,.052)
                if not dorm and not tower and length>15 and not level and k%3==0:
                    g.beam('stone' if old else 'cap',point(lo-.24,0,0)[:2],
                           point(lo-.062,0,0)[:2],h/2,.285,h-.35)
                if isdoor:
                    g.beam('stone',point(lo-.39,0,top)[:2],point(hi+.39,0,top)[:2],top+.23,2.5,.19)
                if dorm and level and n>7 and k%3!=0:
                    g.beam('light',point(lo-.17,.42,z)[:2],point(hi+.17,.42,z)[:2],z,.98,.14)
                    fascia('band',lo-.11,hi+.11,z,z+.68,.89)
    if tower:
        for xx in (-1,1):
            for yy in (-1,1):
                g.box('cream',*at(o['frame'],xx*(w/2-1),yy*(d/2-3.8)),h/2,2.2,2,h,a)
        g.box('band',x,y,104.75,w-.1,d-3,2.64,a)
        g.box('cream',x,y,106.47,w+1.5,d-.95,.87,a)
        g.box('blue',x,y,107.7,22,21,1.6,a)
        g.add('slate',[(*at(o['frame'],i*13,j*11.8),108.5)
                        for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]+[(x,y,113.6)],
              [(i,(i+1)%4,4) for i in range(4)])
    elif old:
        if idx in (88778618,88779170):
            # Three separate axes for the asymmetric H plans, offsets from the map.
            spans=([(-1,33,51.6,21.6),(1.2,-32.1,49.1,23.2),(-5.9,.96,21.4,48)] if idx==88778618
                   else [(0,30.6,50.6,22.2),(-1.5,-30.9,47.6,21.7),(5.1,.2,21.0,48)])
            for u,v,dx,dy in spans:
                hip(g,(*at(o['frame'],u,v),a),h+.25,dx,dy,5.2)
        elif idx==88778615:
            # The lecture hall projects behind the tall centre of the long elevation.
            gable(g,(*at(o['frame'],-3.3,0),a+pi/2),h+.24,d+2.1,21.1,6.45,
                  kick=1.38,middle=8.71,lift=5.67,shift=-3.45)
            hip(g,(*at(o['frame'],7.85,1.8),a),h+.19,10,16.85,5.62)
            g.box('cap',*at(o['frame'],-w/2-.49,0),2.58,1.14,5.45,5.2,a)
            g.box('red',*at(o['frame'],-w/2-1.09,0),1.92,.19,3.9,3.92,a)
            hip(g,(*at(o['frame'],-w/2-.65,0),a),5.21,2.3,5.7,1.14)
        elif idx==88778616:
            gable(g,o['frame'],h+.23,w+2.2,d+2.3,6.8,kick=1.47,middle=8.55,lift=4.6)
            for j in (-1,1):
                g.box('brick',*at(o['frame'],0,10.4*j),6.18,16.3,3.7,12.48,a)
                hip(g,(*at(o['frame'],0,10.5*j),a),12.44,17.45,6.7,3.2)
                for i in range(-4,5):
                    g.box('wood',*at(o['frame'],i*1.69,12.38*j),7.17,.28,.33,10.48,a)
                    if i<4:
                        g.box('pane',*at(o['frame'],i*1.69+.85,12.27*j),8.74,1.34,.15,4.9,a)
        elif idx in (88778542,88778543,88778546,88778548):
            frame=(x,y,a+pi/2) if w<d else (x,y,a)
            length,depth=max(w,d),min(w,d)
            gable(g,frame,h+.25,length+.64,depth+1.28,depth*.47,kick=.21)
            # The former dormitories have ventilating cupolas or multiple cross roofs.
            if idx in (88778542,88778543):
                for j in (-1,0,1):
                    gable(g,(*at(frame,j*length/3,0),frame[2]+pi/2),
                          h+.3,depth+1.1,length/3+.16,depth*.531,kick=.49)
            else:
                z=h+.22+depth*.47
                g.box('cap',x,y,z+.49,2.,2.,1.31,a)
                hip(g,(x,y,a),z+1.1,1.3,1.3,.63)
        else:
            hip(g,o['frame'],h+.22,w,d,min(w,d)*.294)
    else:
        # Keep roof plant entirely over the footprint even on a concave plan.
        c=o['plant']
        if c[2]>2.25:
            size=min(7.,1.2*c[2])
            g.box('band',*c[:2],h+.98,size,size*.92,1.72,a)
            g.box('cap',*c[:2],h+1.94,size+.32,size*.92+.32,.21,a)
            for i in range(-1,2):
                xx,yy=at((*c[:2],a),size*.31*i,0)
                g.box('zinc',xx,yy,h+2.29,size*.26,size*.67,.5,a)
                for s in (-1,1):
                    vx,vy=at((xx,yy,a),0,size*.144*s)
                    g.rod('black',(vx,vy,h+2.535),(vx,vy,h+2.60),size*.106,n=8)
        if dorm and w>30 and w*d<1.025*abs(sum(ring[i-1][0]*b-x1*ring[i-1][1]
                                                 for i,(x1,b) in enumerate(ring)))/2:
            for s in (-1,1):
                for i in range(-3,4):
                    px,py=at(o['frame'],w*.117*i,s*d*.324)
                    g.box('blue',px,py,h+.72,w*.093,1.85,.19,a)
                    for j in (-1,0,1):
                        u,v=at((px,py,a),j*w*.024,0)
                        g.box('band',u,v,h+.83,.043,1.86,.068,a)
    ob=g.emit('gulou_bld_osm_%s_01'%idx,palette)
    ob['osm_way']=str(idx)
    ob['label']=o['label']
    ob['height_source']='OSM height' if tower else 'OSM storeys, assumed floor height' if o['levels'] else 'inferred'
    ob['storeys_model']=storeys
    return ob
