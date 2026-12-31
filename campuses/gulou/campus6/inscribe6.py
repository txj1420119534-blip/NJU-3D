"""North wall, SW corner. One editable stone, four deeply carved letters.

Local axes +X along the face, +Y into the wall and +Z up. X=0 marks the
western edge of the 1.206 m stone from study/walls.py. Y=0 is the new
face. Z=0 is the line through the centre of the numeral field. All
smaller dimensions are estimates using the framed date as a scale bar.
"""
import math
from math import cos,sin,pi
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'study'))
from walls import date_outlines,SPAN,DEPTH


W=1.206
ANGLE=math.atan2(.15805443,.98743039)
REGISTER=(-SPAN/2+.608-W/2,-DEPTH/2-.222,.809)
REF=1.206/872


def xyz(u,v,depth=0.):
    # Approximate framing of the archiving photographer. Coordinates are
    # expressed on a 1080 wide reference grid. No photograph is sampled.
    return ((u-159)*REF,depth,(384-v)*REF)


def lattice(nx,ny):
    i=np.arange(nx*ny,dtype=np.int32).reshape((ny,nx))
    return np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),axis=-1).reshape((-1,4))


def fast_mesh(key,v,faces,triangles=None):
    pts=np.ascontiguousarray(v,dtype=np.float32).reshape((-1,3))
    quads=np.ascontiguousarray(faces,dtype=np.int32).reshape((-1,4))
    if not len(quads) or not np.isfinite(pts).all():raise ValueError(key)
    m=bpy.data.meshes.new(key)
    m.vertices.add(len(pts))
    m.vertices.foreach_set('co',pts.ravel())
    loops=quads.ravel()
    offsets=np.arange(0,quads.size,4,dtype=np.int32)
    if triangles is not None:
        tris=np.ascontiguousarray(triangles,dtype=np.int32).reshape((-1,3))
        loops=np.r_[loops,tris.ravel()]
        offsets=np.r_[offsets,np.arange(quads.size,len(loops),3,dtype=np.int32)]
    m.loops.add(len(loops))
    m.loops.foreach_set('vertex_index',loops)
    m.polygons.add(len(offsets))
    m.polygons.foreach_set('loop_start',offsets)
    m.update(calc_edges=True)
    if m.validate():raise ValueError('Corrected invalid data in '+key)
    return m


def grain(shape,count_x,count_z,rng):
    # Continuous cubic interpolation of a deterministic stone surface.
    table=rng.normal(0.,1.,size=(count_z+1,count_x+1)).astype('f')
    for axis,n in [(1,shape[1]),(0,shape[0])]:
        t=np.linspace(.0,table.shape[axis]-1.000001,n)
        i=t.astype(np.int32)
        w=(t-i).astype('f')
        w=w*w*(3.-2.*w)
        if axis==0:w=w[:,None]
        table=table.take(i,axis=axis)*(1.-w)+table.take(i+1,axis=axis)*w
    return table


def signed(x,z,rings):
    # Signed Euclidean distance to the same hand-drawn paths as study 03.
    d=np.full(x.shape,.1,dtype=np.float32)
    interior=np.zeros_like(x,dtype=bool)
    for ring in rings:
        for (a,b),(c,e) in zip(ring,ring[1:]+ring[:1]):
            dx,dz=c-a,e-b
            if (dx*dx+dz*dz)<1e-16:continue
            u=x-a;v=z-b
            if dz!=0.:interior^=((z>b)!=(z>e))&(u<dx*v/dz)
            t=np.clip((u*dx+v*dz)/(dx*dx+dz*dz),0.,1.)
            d=np.minimum(d,(u-t*dx)**2+(v-t*dz)**2)
    return np.sqrt(d)*np.where(interior,1.,-1.)


def step(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)


def lettering(x,z,rough):
    one,nine,counter=date_outlines()
    depth=np.zeros(x.shape,dtype='f')
    unit=np.zeros_like(depth)
    for k,u in enumerate([248.,337.,429.,517.]):
        cx,_,cz=xyz(u,386-1.8*k)
        select=np.where(abs(x[0]-cx)<.061)[0]
        sl=slice(select[0],select[-1]+1)
        q=z[:,sl]-cz
        p=x[:,sl]-cx-.018*q
        rings=[nine,counter] if k%2 else [one]
        dist=signed(p/.855,q/.83,rings)*.83
        # Rough, open arris cut with a V chisel. The bottom of the cut
        # stays stone-coloured. The shadow comes from the mesh.
        dist=dist+.00061*rough[:,sl]+.00168
        carve=np.maximum(0.,dist)*1.56
        bed=.0166+.00123*rough[:,sl]
        depth[:,sl]=np.minimum(carve,bed)
        unit[:,sl]=step(dist/.0067)
        if carve.max()<.009:raise ValueError(('Inscription unresolved',k))
    return depth,unit


def surface(nx=1031,ny=293):
    rng=np.random.default_rng(19192006)
    # Metres. The lower and upper bevels are included in this sampler.
    xx=np.linspace(0,W,nx,dtype='f')
    zz=np.linspace(-.164,.194,ny,dtype='f')
    x,z=np.meshgrid(xx,zz)
    def field(u,v):return grain(x.shape,u,v,rng)
    hard=field(412,121)
    speck=field(911,240)
    middle=field(172,54)
    u=(x/REF+159)
    w=(384-z/REF)
    v=u+.34*middle+.24*speck
    y=w+.32*middle+.18*speck
    # Inset field and narrow inner wall. Chamfer the upper edge.
    dist=np.minimum(np.minimum(v-196,580-v),np.minimum(y-308,463-y))
    bed=step((dist+.8)/5.65)
    groove=.00832*bed
    line=np.exp(-((dist-2.78)/1.71)**2)
    groove+=line*.00229
    # Separate hand dressing on the right. Eighteen flutes including
    # tool drift, worn corners and small descending chisel marks.
    edge=np.minimum(np.minimum(v-618.,1032.-v),np.minimum(y-307.,464.-y))
    tool=step((edge+.19)/3.43)
    sweep=field(29,17)
    phase=(v-618.+.66*sweep+1.54*np.sin(.0185*w+.031*v)+1.1*np.sin(.062*v))*(18./414.)
    wave=phase-np.floor(phase)
    cuts=np.minimum(wave*3.02,(1.-wave)*1.50)
    chiselled=np.cos(2*pi*(y*.059+phase*.34+.117*field(39,28)))
    groove+=tool*(.00365+.0159*cuts+.00091*chiselled+.00048*hard+.0012*sweep)
    letters,carved=lettering(x,z,(.45*hard+.47*middle+.18*speck))
    margin=np.minimum(np.minimum(x,W-x),z+.164)
    scuffs=np.maximum(.0,field(192,57)*.00177+field(58,18)*.00185)
    corner=np.maximum(0.,.0051+scuffs-margin)*.956+np.maximum(0.,z-.157)*.986
    face=field(25,8)*.000318+.000141*speck+.000133*hard
    # Fine vertical tool tracks in the dressed borders.
    tracks=field(698,17)
    face+=(1.-tool)*(1.-bed)*.000476*tracks
    pit=np.clip((speck+.37*middle-1.94),0.,1.)
    dep=corner+face+groove+letters+pit*.00204
    val=(.742*carved+.15*line+.013*(1.-bed)+.239*bed+.25*pit+.18*tool*cuts+
         .253*step((y-461.)/45.)+.094*step((290.-y)/28.))
    return np.stack((x,dep,z),axis=-1),np.clip(val,0.,1.),letters


def close_patch(front,base=.168):
    # A stepped rim uses the existing front vertices. Its back face
    # is planar and never crosses the tool marks.
    ny,nx=front.shape[:2]
    i=np.arange(nx*ny,dtype=np.int32).reshape((ny,nx))
    rim=np.r_[i[0,:-1],i[:-1,-1],i[-1,:0:-1],i[:0:-1,0]]
    back=front.reshape((-1,3))[rim].copy()
    back[:,1]=base
    b=np.arange(front.size//3,front.size//3+len(rim),dtype=np.int32)
    side=np.stack((np.roll(rim,-1),rim,b,np.roll(b,-1)),axis=-1)
    return rim,b,back,side


def close_grid(name,f,base,weather=None,smooth=True):
    ny,nx=f.shape[:2]
    rim,b,back,side=close_patch(f,base)
    quads=lattice(nx,ny)
    v=np.vstack((f.reshape((-1,3)),back,back.mean(axis=0)))
    # A fan avoids zero-area triangles between collinear perimeter
    # points when an engine tessellates the model.
    cap=np.column_stack((np.roll(b,-1),b,np.full_like(b,len(v)-1)))
    mesh=fast_mesh(name,v,np.vstack((quads,side)),cap)
    if len(mesh.vertices)-len(mesh.edges)+len(mesh.polygons)!=2:raise ValueError('Open solid '+name)
    if smooth:
        mesh.polygons.foreach_set('use_smooth',np.arange(len(mesh.polygons))<len(quads))
    if weather is not None:
        a=mesh.attributes.new('tool_patina','FLOAT','POINT')
        vec=weather.astype('f').ravel()
        a.data.foreach_set('value',np.r_[vec,vec[rim],np.zeros(1,dtype='f')])
    mesh.update()
    return mesh


def carve(low=False):
    f,wear,letters=surface(703,209) if low else surface()
    # Float, point, actual millimetres below the already dressed panel.
    mesh=close_grid('North | Inscription · V cuts',f,.159,wear)
    a=mesh.attributes.new('cut_mm','FLOAT','POINT')
    data=np.zeros(len(mesh.vertices),dtype='f')
    data[:letters.size]=letters.ravel()*1000.
    a.data.foreach_set('value',data)
    mesh['engraving_max_mm']=float(data.max())
    mesh['surface_samples']=letters.size
    return mesh


def bead():
    rng=np.random.default_rng(1401)
    # Continuous semi-round moulding. The lower lip projects past
    # the date field, just above the upper bevel.
    a=np.linspace(-pi*.498,pi*.498,65)
    x,t=np.meshgrid(np.linspace(.002,W+.004,580,dtype='f'),a)
    def field(u,v):return grain(x.shape,u,v,rng)
    noise=field(402,48)
    lines=field(591,7)
    impact=np.maximum(0.,.68*lines+.35*noise-.43)*np.exp(-((t+.796)/.34)**2)
    r=.081-.00753*impact+.00104*noise+.00086*field(49,8)
    front=np.stack((x,.023-r*np.cos(t),.275+.0816*np.sin(t)),axis=-1)
    dirt=np.clip(.076-.196*np.sin(t)+.18*impact+np.clip(noise-1.42,0.,.9)*.38,0,1)
    return close_grid('North | Moulding',front,.142,dirt)

def masonry(name,x0,x1,z0,z1,depth,seed,lip=.008):
    rng=np.random.default_rng(seed)
    a=x1-x0;b=z1-z0
    x,z=np.meshgrid(np.linspace(x0,x1,int(a*267+7),dtype='f'),
                    np.linspace(z0,z1,int(b*291+5),dtype='f'))
    def field(u,v):return grain(x.shape,u,v,rng)
    fine=field(261,68);pore=field(48,19)
    edges=np.minimum(np.minimum(x-x0,x1-x),np.minimum(z-z0,z1-z))
    rough=np.maximum(0.,.00331*pore+.00378*fine+.00593*field(31,5))
    surface=np.maximum(.0,lip+rough-edges)*.957+.00139*fine+.00268*pore+.00325*field(9,5)
    damage=np.clip((lip+.005+rough-edges)*51.,0.,1.)
    value=np.clip(damage*.37+np.maximum(0.,fine-1.13)*.24+.186*field(5,4)+.226,0.,1.)
    return close_grid('Ashlar | '+name,np.stack((x,surface+depth,z),axis=-1),.208,value)
