"""Optional portrait head for the fictional adult on the avenue.

Head coordinates use the existing rig frame, +X forward and +Y to the
rider's left. The outline, sculpted bridge, lids, brows, lips and ears
are generated in millimetres, then converted to the metres of the rig.
No photographs, scans, identity data or external assets.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from math import pi,sin,cos,exp,sqrt


def rgb(color):
    return (np.frombuffer(bytes.fromhex(color),dtype=np.uint8).astype(float)/255)**2.2


class Skin:
    def __init__(self):
        self.xyz=[];self.tri=[];self.ink=[];self.offset=0

    def patch(self,xyz,dye,wrap=False):
        rows,cols,_=xyz.shape
        v=np.arange(rows*cols).reshape(rows,cols)+self.offset
        if wrap:v=np.hstack((v,v[:,0:1]))
        a,b,c,d=v[:-1,:-1],v[:-1,1:],v[1:,1:],v[1:,:-1]
        t=np.vstack((np.stack((a,b,c),axis=-1).reshape(-1,3),
                     np.stack((c,d,a),axis=-1).reshape(-1,3)))
        self.offset+=rows*cols
        self.xyz.append(xyz.reshape(-1,3))
        self.tri.append(t)
        if isinstance(dye,str):colors=np.broadcast_to(rgb(dye),(len(t),3))
        else:
            p=dye.reshape(-1,3)
            colors=np.concatenate((p,p))
            if len(colors)!=len(t):raise ValueError('Face tones')
        self.ink.append(colors)

    def oval(self,center,extent,col,spin=0,n=22):
        p=np.arange(n)*2*pi/n
        v,u=np.meshgrid(np.linspace(-pi/2,pi/2,n//2+1),p,indexing='ij')
        x=np.cos(u)*np.cos(v)*extent[0]
        y=np.sin(u)*np.cos(v)*extent[1]
        z=np.sin(v)*extent[2]
        self.patch(np.stack((x*cos(spin)-y*sin(spin),y*cos(spin)+x*sin(spin),z),-1)+center,col,True)

    def line(self,pts,radius,col,steps=8):
        # Parallel transport around the gently curving facial strokes.
        pts=np.asarray(pts,float)
        r=np.broadcast_to(np.asarray(radius,float),(len(pts),))
        d=np.gradient(pts,axis=0)
        d=d/np.linalg.norm(d,axis=1)[:,None]
        u=np.zeros_like(d)
        last=np.eye(3)[np.argmin(abs(d[0]))]
        for i,axis in enumerate(d):
            tangent=last-axis*(axis@last)
            u[i]=last=tangent/np.linalg.norm(tangent)
        v=np.cross(d,u)
        arc=np.arange(steps)*(2*pi/steps)
        tube=u[:,None]*np.cos(arc)[None,:,None]+v[:,None]*np.sin(arc)[None,:,None]
        self.patch(pts[:,None]+tube*r[:,None,None],col,True)

    def result(self):
        p=np.concatenate(self.xyz)*.001
        t=np.concatenate(self.tri)
        a,b,c=p[t].transpose(1,0,2)
        keep=np.linalg.norm(np.cross(b-a,c-a),axis=-1)>1.e-13
        colors=np.concatenate(self.ink)[keep]
        return p,t[keep],colors


# Vertical section at the chin, mouth, cheekbones, forehead and calvarium.
# Height, fore-aft centre, forward radius, transverse half-width, roundness.
SECTION=[
    [-17,44,1.1,2.1,1.],[-14,43,23,22,.98],[-10,43,37,29,.95],[-3,39,47,37,.921],
    [4,31,57,44,.924],[12,19,68,51,.91],[23,6,80,58,.89],
    [34,1,88,62,.922],[54,0,90,68,.896],[71,-1,94,72,.868],
    [87,-3,94,74,.89],[106,-5,99,76,.893],[130,-6,98,77,.90],
    [153,-9,91,75,.94],[179,-11,76,67,.98],[199,-9,52,45,1.],
    [203,-8,33,34,1.]]
contour=PchipInterpolator(np.array(SECTION)[:,0],np.array(SECTION)[:,1:])


def sculpt(y,z):
    # Smooth, continuous surface for the zygoma, eye sockets, nose,
    # alae, philtrum, lips and lower jaw. Millimetres on the facial plane.
    def lobe(y0,z0,a,b):
        return np.exp(-((abs(y)-y0)/a)**2-((z-z0)/b)**2)
    return (3.55*lobe(38,71,23,18)-4.67*lobe(31,92,20,12)
        +2.8*lobe(28,105,16,8)+9.5*lobe(0,81,9.1,23)
        +17.8*lobe(0,65,10,10)+6.9*lobe(10.1,59,6.3,5)
        -1.6*lobe(0,50,2.5,5.6)+3.4*lobe(0,40,17,8.5)
        -1.74*lobe(0,23,14,6.5)+2.4*lobe(0,10,18,9.7))


def forward(y,z):
    x,r,w,k=np.moveaxis(contour(z),-1,0)
    return x+r*np.maximum(0,1-(np.abs(y)/w)**(2/k))**(k/2)+sculpt(y,z)


def head():
    g=Skin()
    angle=np.linspace(-pi,pi,176,endpoint=False)
    angle-=.72*np.sin(angle)
    levels=np.unique(np.r_[np.arange(-17,133,1.75),np.arange(134,201,3),203])
    z,a=np.meshgrid(levels,angle,indexing='ij')
    x,r,w,k=np.moveaxis(contour(z),-1,0)
    y=w*np.sign(np.sin(a))*np.abs(np.sin(a))**k
    x+=r*np.sign(np.cos(a))*np.abs(np.cos(a))**k+sculpt(y,z)*np.clip(np.cos(a)*3,0,1)
    # Warmth localized below the eyes, with a quiet, cool jaw line.
    sz=(z[:-1]+z[1:])*.5
    red=np.exp(-((np.abs(y[:-1])-39)/18)**2-((sz-69)/12)**2)
    red+=.6*np.exp(-(y[:-1]/11)**2-((sz-64)/8)**2)
    hue=rgb('d19572')*(1+red[:,:,None]*[.026,-.137,-.122])
    hue*=1.-np.clip((26-sz[:,:,None])/44,0,1)*np.array([.081,.073,.044])
    g.patch(np.stack((x,y,z),-1),hue,True)
    for s in (-1,1):
        g.oval((-7,s*74,76),(15,11.5,29),'c17d5b')
        g.oval((-4,s*83.5,77),(8.8,3,17.1),'a76650')
        g.oval((4,s*85.2,70),(4.7,2.2,6),'c78561')
        # Small dark apertures under the alar lobes.
        u=np.linspace(0,1,10)
        a=s*(5.7+6.2*u);b=57.3+1.2*np.sin(pi*u)
        g.line(np.column_stack((forward(a,b)+.28,a,b)),.76+np.sin(pi*u)*.45,'734335')
        # Almond-shaped eye with slightly raised outer canthus. Paint the
        # iris within the lid, rather than placing a sphere over the face.
        u=np.linspace(0,1,34)
        a=s*(16.8+28.2*u)
        arc=np.maximum(0,np.sin(pi*u))**.79
        b=91.2+1.45*u
        upper=b+4.68*arc;lower=b-3.14*arc
        y=np.tile(a,(10,1))
        z=lower+np.linspace(0,1,10)[:,None]*(upper-lower)
        x=forward(y,z)+.67+1.63*arc+np.sin(np.linspace(0,pi,10))[:,None]*.33
        dy=(abs(y[:-1,:-1])+.4-30.65)
        dz=z[:-1,:-1]+.37-92.45
        dist=np.hypot(dy,dz)
        ink=np.where((dist<5.85)[:,:,None],rgb('49312a'),rgb('d1b5a2'))
        ink[dist<3.6]=rgb('281c1a')
        ink[(dy+1.7*s)**2+(dz-1.55)**2<.95]=rgb('edcfb0')
        g.patch(np.stack((x,y,z),-1),ink)
        for row,color,radius in ((-1,'3c2924',.97),(0,'9f5944',.47)):
            curve=np.stack((x[row]+.24,a,z[row]),-1)
            g.line(curve,radius*(.4+.74*arc),color)
        c=upper+2.+1.96*arc
        g.line(np.stack((forward(a,c)+.45,a,c),-1),.39*(.3+.72*arc),'ae6d51')
        # Brows and light temple fringe underneath the helmet.
        a=s*(13.8+36.7*u);b=104.7+4.34*np.sin(.97*pi*u)-.59*u
        g.line(np.stack((forward(a,b)+.88,a,b),-1),(1.54+1.05*arc)*(1-.64*u**3),'3f302b',9)
        for i in range(3):
            a=s*(58.+2.6*i+4.31*np.sin(u*pi*.57))
            b=139.-u*(26+8.46*i)
            g.line(np.stack((forward(a,b)+1.16,a,b),-1),2.7-u*2.37,'282023')
    a=np.linspace(-20.8,20.8,48)
    weight=np.maximum(0,1-(a/20.8)**2)**.742
    b=37.9+1.21*(a/20.)**2+.515*np.cos(a*.293)
    for sign,color in ((1,'9c5549'),(-1,'b16659')):
        delta=weight*(4.12-1.4*np.exp(-(a/3.4)**2) if sign>0 else 4.65)
        z=b+sign*np.linspace(0,1,7)[:,None]*delta
        y=np.tile(a,(7,1))
        x=forward(y,z)+.55+weight*(.86+.67*np.sin(np.linspace(0,pi,7))[:,None])
        g.patch(np.stack((x,y,z),-1),color)
    g.line(np.stack((forward(a,b)+.84+.81*weight,a,b),-1),.32+.29*weight,'64332b')
    return g.result()


def replace(pts,faces,colors,pigments):
    # Keep hair and tie. Replace the face and half-straps within the
    # original head joint, including the helmet's smooth rolled rim.
    keep=np.ones(len(colors),bool)
    for key in ('skin','warm','eye','lip','brow','trim','cap'):
        keep&=np.max(abs(colors-rgb(pigments[key])),axis=1)>1.e-6
    old,inv=np.unique(faces[keep].ravel(),return_inverse=True)
    new,t,ink=head()
    v,j,c=helmet(pigments)
    return (np.vstack((pts[old],new,v)),np.vstack((inv.reshape(-1,3),t+len(old),j+len(old)+len(new))),
            np.vstack((colors[keep],ink,c)))

def grip(side,pigments):
    """Closed hand around the swept grip; index and middle over the lever.

    Coordinates are millimetres in a plane defined by the grip rather than
    the wrist. Map back to each of the two existing, rigid hand joints.
    """
    sign={'l':1,'r':-1}[side]
    axis=np.array([-77.,sign*109.,0.])/np.hypot(77,109)
    fore=np.array([109.,sign*77.,0.])/np.hypot(77,109)
    center=np.array([43.,-sign*50.,-12.])
    center-=axis*(axis@center)
    g=Skin()
    skin=pigments['skin']
    warm=pigments['warm']
    # Dorsum, palm and pad at the base of the thumb.
    g.oval((-13,8,33),(38,41,14),skin,.16,28)
    g.oval((-32,18,31),(26,31,18),skin,.41,26)
    g.oval((-19,-15,21),(18,20,19),skin,.05,22)
    def finger(nodes,radii,shade):
        grid=np.asarray(nodes,float)
        u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(grid,axis=0),axis=1))]
        v=np.linspace(0,u[-1],32)
        point=PchipInterpolator(u,grid,axis=0)(v)
        r=PchipInterpolator(u,radii)(v)
        g.line(point,r,shade,12)
        g.oval(point[-1],(r[-1],)*3,shade,16)
    # Two joints over the brake handle and two following the rubber barrel.
    for i,(y,b) in enumerate(((-25,9.7),(-6,10.3),(13.6,9.3),(31.3,7.83))):
        z=33-1.42*abs(i-1)
        if i<2:
            end=52 if i==0 else 53
            nodes=[(-7,y+1,z),(12,y,32),(34,y-.65,22),
                   (end-1,y-1,7),(end,y-2,-10),(43,y-2,-26)]
        else:
            nodes=[(-6,y,z),(10,y,27),(23,y-.8,15),(27,y-1.6,-1),
                   (21,y-1.3,-17),(9 if i==2 else 15,y-.7,-24)]
        finger(nodes,np.array([1.24,1.1,1.,.937,.85,.77])*b,skin)
        g.oval((8,y,31.5),(9,b,b*.92),skin,.08,16)
    finger([(-26,-9,25),(-28,-21,11),(-22,-31,-10),(-9,-32,-24),
            (7,-24,-26),(12,-15,-24)],[15,13,12,10,9,8.2],warm)
    v,t,c=g.result()
    v*=1000
    # Keep all skin outside the 17 mm rubber grip. Account for the tubular
    # brake lever too, whose angle and length differ from the swept bar.
    v=center+v[:,0:1]*fore+v[:,1:2]*axis+v[:,2:3]*np.array([0,0,1])
    pin=np.array([53.,-sign*56.,-12.])
    cable=np.array([-10.,sign*101.,-24.])
    for _ in range(5):
        for p,d,r,segment in [(center,axis,17.39,False),(pin,cable,6.28,True)]:
            w=(v-p)@d/(d@d)
            if segment:w=np.clip(w,0,1)
            a=p+w[:,None]*d
            b=v-a
            v=a+b*np.maximum(1.,r/np.maximum(.0001,np.linalg.norm(b,axis=1,keepdims=True)))
    if sign<0:t=t[:,[0,2,1]]
    return v*.001,t,c

def helmet(ink):
    """Continuous liner, moulded shell and visor on one elliptic profile."""
    g=Skin()
    trim=ink['trim']
    shell=ink['cap']
    # Lower edge is higher at the brow. Above the lip reduce the tilt so
    # both halves of the dome meet without a sawtooth intersection.
    profile=np.array([[111.,96.,78.,11.],[118.,117.,92.,12.],[122.,127.,97.,11.],
        [128.,132.,99.,10.],[131.,135.,101.,10.],[135.,136.,102.,10.],
        [148.,136.,102.,8.],[164.,134.,101.,7.],[185.,129.,99.,6.],
        [203.,118.,93.,4.],[218.,100.,82.,3.],[232.,80.,68.,1.5],
        [242.,55.,48.,.8],[249.,28.,25.,.4],[251.,12.,10.,.1],[251.6,.25,.22,0.]])
    curve=PchipInterpolator(profile[:,0],profile[:,1:],axis=0)
    rows=np.unique(np.r_[profile[:,0],np.arange(122.,245.,3.)])
    theta=np.arange(120)*2*pi/120.
    z,phi=np.meshgrid(rows,theta,indexing='ij')
    a,b,slope=np.moveaxis(curve(z),-1,0)
    def surface(z,phi):
        a,b,slope=np.moveaxis(curve(z),-1,0)
        return np.stack((-8+a*np.cos(phi),b*np.sin(phi),z+slope*np.cos(phi)),-1)
    paint=np.broadcast_to(rgb(shell),(len(rows)-1,len(theta),3)).copy()
    paint[rows[:-1]<131]=rgb(trim)
    paint[(rows[:-1]>=128)&(rows[:-1]<131)]=rgb('778076')
    g.patch(surface(z,phi),paint,True)
    # A thin raised visor with a curved return rather than two intersecting
    # ellipsoids. The lateral ends are buried under the helmet lip.
    phi=np.linspace(-1.105,1.105,64)
    base=surface(126.+0*phi,phi)
    shape=np.maximum(0.,np.cos(phi*1.426))
    step=np.stack((6.+26.*shape,3*np.sin(phi),-.78*shape),axis=-1)
    g.patch(np.stack([base+step*u+delta for u,delta in [
        (-.37,[0,0,1.6]),(.4,[0,0,1.3]),(.965,[0,0,1.6]),(1,[0,0,.4]),
        (1,[0,0,-.76]),(.971,[0,0,-1.08]),(.38,[0,0,-1.5]),(-.4,[0,0,-1.3])]]),trim)
    # Vents flush to the surface, edge bead, chin strap and fastener.
    for s in (-1,1):
        for z0,h,depth in [(184.,17.,.8),(221.,17.5,1.15)]:
            q=np.linspace(-1,1,30)
            center=s*(pi/2+.111+q*.46)
            height=z0+q*3.
            zz=height+np.linspace(-1,1,7)[:,None]*np.sqrt(1.001-q*q)*(h*.42)
            pp=np.broadcast_to(center,zz.shape)
            p=surface(zz,pp)
            p[:,:,1]+=s*(depth+.54)
            p[:,:,2]+=depth*.72
            g.patch(p,trim)
        # Flat webbing and the shorter rear branch meet below the ear.
        left=[(25,s*89.5,128),(19,s*87.,87),(13,s*78.,49),
              (18,s*64.,8),(30,s*44.,-12),(41,0.,-23)]
        right=[(-50,s*81,123),(-38,s*85.,93),(-25,s*83.,70),(12,s*78.,49)]
        for piece in (left,right):
            q=np.arange(len(piece))
            path=PchipInterpolator(q,np.array(piece),axis=0)(np.linspace(0,q[-1],22))
            g.line(path,3.92 if piece is left else 3.54,trim,10)
            g.line(path+[3.65,0,0],2.18,trim,9)
        g.oval((14,s*77.,48),(7.8,5.1,6.4),'303535',n=18)
    g.oval((41,0.,-23),(6.25,11.,4.2),'6c372d',n=18)
    return g.result()


def harness(ink):
    """Continuous curved shoulder pads with bound edges and a lower belt."""
    g=Skin()
    for s in [-1,1]:
        track=np.asarray([(-142,68,424),(-139,90,479),(-108,104,515),(-52,121,539),
           (12,132,539),(62,134,519),(91,135,477),(103,139,386),(88,148,339),
           (54,166,281),(5,170,252),(-55,159,234),(-105,144,202),(-160,108,161)],float)
        track[:,1]*=s
        t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(track,axis=0),axis=1))]
        at=np.linspace(0,t[-1],96)
        p=PchipInterpolator(t,track,axis=0)(at)
        def unit(v):
            return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1.e-9)
        tangent=unit(np.gradient(p,axis=0))
        f=PchipInterpolator([0.,t[8],t[10],t[-1]],[0,.15,1.,1.])(at)
        lateral=np.stack((f*0,s*(1-f),f),axis=-1)
        outward=unit(np.cross(tangent,lateral))
        width=unit(np.cross(outward,tangent))
        angle=np.arange(24)*pi/12
        a=np.sign(np.cos(angle))*np.abs(np.cos(angle))**.465
        b=np.sign(np.sin(angle))*np.abs(np.sin(angle))**.465
        w=PchipInterpolator([0.,t[3],t[6],t[8],t[9],t[-1]],[16.,22.,21.,18.5,13.,12.])(at)
        h=PchipInterpolator([0.,t[3],t[7],t[8],t[10],t[-1]],[6.,9.8,8.9,6.,4.,4.])(at)
        xyz=p[:,None,:]+(width*w[:,None])[:,None]*a[None,:,None]+(outward*h[:,None])[:,None]*b[None,:,None]
        g.patch(xyz,ink['strap'],True)
        for sign in (-1,1):
            edge=p+width*w[:,None]*sign
            g.line(edge,1.56,ink['hem'],10)
        # Adjuster near the lower end of the padded strap.
        for index in (8,):
            j=int(np.argmin(abs(at-t[index])))
            for delta in (-8.,8.):
                cross=p[j]+delta*tangent[j]
                g.line([cross-23*width[j],cross+23*width[j]],3.15,'636454',10)
            for sign in (-1.,1.):
                cross=p[j]+21.6*sign*width[j]
                g.line([cross-10*tangent[j],cross+10*tangent[j]],3.15,'636454',10)
    return g.result()
