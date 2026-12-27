"""Local-frame editable solids. Each copy uses the source mesh and metric UV0."""
from math import atan2, cos, sin, tau, sqrt
import bpy
import numpy as np
from plan import AZ, xyz

ROOT = 'xianlin_bld_duxia_01_'
COLLS = {}
MATERIALS = {}
TEMPLATES = {}
COUNTS = {}


def collection(key):
    if key not in COLLS:
        c = bpy.data.collections.new(key)
        if key.startswith('XL_'):
            bpy.context.scene.collection.children.link(c)
        else:
            collection('XL_Library').children.link(c)
        COLLS[key] = c
    return COLLS[key]


def metric_uv(mesh):
    # Project onto the dominant plane, preserving one metre per UV unit.
    p = np.empty(len(mesh.vertices)*3, dtype='f')
    v = np.empty(len(mesh.loops), dtype='i')
    n = np.empty(len(mesh.polygons)*3,dtype='f')
    lengths = np.empty(len(mesh.polygons),dtype='i')
    mesh.vertices.foreach_get('co',p)
    mesh.loops.foreach_get('vertex_index',v)
    mesh.polygons.foreach_get('normal',n)
    mesh.polygons.foreach_get('loop_total',lengths)
    a = np.abs(n.reshape(-1,3)).argmax(axis=1).repeat(lengths)
    x,y,z = p.reshape(-1,3)[v].T
    uv = np.stack([np.where(a==0,y,x),np.where(a==2,y,z)],axis=1)
    mesh.uv_layers.new(name='UV0',do_init=False).data.foreach_set('uv',uv.ravel())


def instance(section,label,mesh,point=(0,0,0),angle=0):
    ident = COUNTS.get(label,0)+1
    obj = bpy.data.objects.new(ROOT+label+(f'_{ident:04}' if ident>1 else ''),mesh)
    obj.location = xyz(*point)
    obj.rotation_euler.z = AZ+angle
    collection(section).objects.link(obj)
    COUNTS[label] = ident
    return obj


class Batch:
    def __init__(self):
        self.v = []
        self.f = []
        self.m = []

    def faces(self,mat,points,faces):
        i = len(self.v)
        self.v.extend(points)
        for f in faces:
            self.f.append(tuple(i+j for j in f))
            self.m.append(mat)

    def solid(self,mat,base,top):
        n = len(base)
        self.faces(mat,base+top,[range(n-1,-1,-1),range(n,2*n)] +
                   [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])

    def patch(self,mat,p,low,high):
        n = len(p['points'])
        self.faces(mat,[(x,y,z) for z in (low,high) for x,y in p['points']],
                   [f[::-1] for f in p['faces']]+[[v+n for v in f] for f in p['faces']]+
                   [(i,j,j+n,i+n) for loop in p['loops'] for i,j in zip(loop,loop[1:]+loop[:1])])

    def box(self,mat,x,y,z,dx,dy,dz,angle=0):
        if min(dx,dy,dz)<1e-5:
            raise ValueError((mat,x,y,z,dx,dy,dz))
        c,s = cos(angle),sin(angle)
        r,t = .5*dx,.5*dy
        pts = [(x+c*u-s*v,y+s*u+c*v) for u,v in ((-r,-t),(r,-t),(r,t),(-r,t))]
        self.solid(mat,[(u,v,z-.5*dz) for u,v in pts],[(u,v,z+.5*dz) for u,v in pts])

    def post(self,mat,x,y,z,rad,h,n=16,top=None):
        def ring(r,w):
            return [(x+cos(tau*i/n)*r,y+sin(tau*i/n)*r,w) for i in range(n)]
        self.solid(mat,ring(rad,z),ring(top or rad,z+h))

    def line(self,mat,a,b,w,h):
        # Covers a line in XY. Z may slope at constant vertical thickness.
        x,y,z = a
        u,v,t = b
        dx,dy = u-x,v-y
        q = .5*w/sqrt(dx*dx+dy*dy)
        dx,dy = -dy*q,dx*q
        pts = [(x-dx,y-dy,z),(u-dx,v-dy,t),(u+dx,v+dy,t),(x+dx,y+dy,z)]
        self.solid(mat,[(l,m,n-h*.5) for l,m,n in pts],[(l,m,n+h*.5) for l,m,n in pts])

    def curtain(self,mat,a,b,c,d,z0,z1,t):
        # Ordered along the facade in plan at the bottom and at the top.
        def ring(p,q,z):
            x,y = p
            u,v = q
            k = .5*t/sqrt((u-x)**2+(v-y)**2)
            dx,dy = -(v-y)*k,(u-x)*k
            return [(x-dx,y-dy,z),(u-dx,v-dy,z),(u+dx,v+dy,z),(x+dx,y+dy,z)]
        self.solid(mat,ring(a,b,z0),ring(c,d,z1))

    def finish(self,key,section=None):
        if not self.f:
            raise ValueError(key)
        mesh = bpy.data.meshes.new(ROOT+key)
        mesh.from_pydata(self.v,[],self.f)
        ids = {k:i for i,k in enumerate(dict.fromkeys(self.m))}
        for k in ids:
            mesh.materials.append(MATERIALS[k])
        mesh.polygons.foreach_set('material_index',np.array([ids[k] for k in self.m],dtype='i'))
        mesh.update()
        if mesh.validate():
            raise ValueError('Invalid geometry '+key)
        metric_uv(mesh)
        if section:
            instance(section,key,mesh)
        else:
            TEMPLATES[key] = mesh
        return mesh


def place(section,key,x,y,z,angle=0):
    return instance(section,key,TEMPLATES[key],(x,y,z),angle)
