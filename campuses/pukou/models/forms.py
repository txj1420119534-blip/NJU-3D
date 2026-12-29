"""Lightweight mesh vocabulary shared by the map, Blender and offline movie.

All primitive walls are modelled in engineering coordinates. The scene graph
holds instances, UV axes and edits remain local to the buildings.
"""
from contextlib import contextmanager
from math import sin, cos, pi, sqrt, hypot, atan2, tau
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from shapely import constrained_delaunay_triangles, orient_polygons

from materials import MAT, MATERIALS


class Part:
    """One editable mesh with small reusable components batched by function."""
    def __init__(self, group, name, detail):
        self.group, self.name, self.detail = group, name, detail
        self.vertices, self.faces, self.materials = [], [], []
        self.matrix = (0,0,0,1,0)

    @contextmanager
    def at(self, x=0, y=0, z=0, yaw=0):
        old = self.matrix
        ox,oy,oz,c,s = old
        u,v=cos(yaw),sin(yaw)
        self.matrix=(ox+c*x-s*y,oy+s*x+c*y,oz+z,c*u-s*v,s*u+c*v)
        try:
            yield self
        finally:
            self.matrix=old

    def pos(self,x,y,z=0):
        ox,oy,oz,c,s=self.matrix
        return (ox+c*x-s*y,oy+s*x+c*y,oz+z)

    def add(self, points, faces, mat):
        start=len(self.vertices)
        ox,oy,oz,c,s=self.matrix
        if self.matrix==(0,0,0,1,0):
            self.vertices.extend(points)
        else:
            self.vertices.extend((ox+c*x-s*y,oy+s*x+c*y,z+oz) for x,y,z in points)
        material=MAT[mat]
        for f in faces:
            a=start+f[0]
            for i in range(1,len(f)-1):
                self.faces.append((a,start+f[i],start+f[i+1]))
                self.materials.append(material)

    def box(self,x,y,z,w,d,h,mat,yaw=0):
        if min(w,d,h)<=0:
            raise ValueError((self.name,mat,w,d,h))
        if yaw:
            with self.at(x,y,z,yaw):
                self.box(0,0,0,w,d,h,mat)
            return
        l,r=x-.5*w,x+.5*w
        a,b=y-.5*d,y+.5*d
        v,u=z-.5*h,z+.5*h
        self.add(((l,a,v),(r,a,v),(r,b,v),(l,b,v),(l,a,u),(r,a,u),(r,b,u),(l,b,u)),
                 ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),mat)

    def block(self,x1,x2,y1,y2,z1,z2,mat):
        self.box((x1+x2)/2,(y1+y2)/2,(z1+z2)/2,x2-x1,y2-y1,z2-z1,mat)

    def panel(self,points,mat):
        self.add(points,[range(len(points))],mat)

    def top(self,x,y,z,w,d,mat):
        self.panel([(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z)],mat)

    def wall(self,x,y,z,w,h,mat):
        """Plane facing local south."""
        self.panel([(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),
                    (x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],mat)

    def frustum(self,x,y,z,low,upper,h,mat,n=16,angle=0):
        rx,ry=(low,low) if isinstance(low,(float,int)) else low
        tx,ty=(upper,upper) if isinstance(upper,(float,int)) else upper
        ring=[(cos(angle+tau*i/n),sin(angle+tau*i/n)) for i in range(n)]
        a=[(x+rx*c,y+ry*s,z) for c,s in ring]
        b=[(x+tx*c,y+ty*s,z+h) for c,s in ring]
        f=[tuple(reversed(range(n))),tuple(range(n,n*2))]
        f.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.add(a+b,f,mat)

    def cyl(self,x,y,z,r,h,mat,n=16):
        self.frustum(x,y,z,r,r,h,mat,n)

    def tube(self,a,b,radius,mat,n=8,end=None):
        ax,ay,az=a
        bx,by,bz=b
        dx,dy,dz=bx-ax,by-ay,bz-az
        d=hypot(dx,dy);length=hypot(d,dz)
        if length<1.e-7:return
        ux,uy=(-dy/d,dx/d) if d>1.e-6 else (1,0)
        vx,vy,vz=-dz*uy/length,dz*ux/length,(dx*uy-dy*ux)/length
        ring=[]
        for i in range(n):
            angle=tau*i/n; c=cos(angle);s=sin(angle)
            ring.append((c*ux+s*vx,c*uy+s*vy,s*vz))
        p=[(x+r*u,y+r*v,z+r*w) for (x,y,z),r in ((a,radius),(b,end or radius)) for u,v,w in ring]
        f=[tuple(reversed(range(n))),tuple(range(n,n*2))]
        f.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        self.add(p,f,mat)

    def girder(self,a,b,z0,z1,width,mat):
        dx,dy=b[0]-a[0],b[1]-a[1]
        self.box((a[0]+b[0])/2,(a[1]+b[1])/2,(z0+z1)/2,hypot(dx,dy),width,z1-z0,mat,atan2(dy,dx))

    def oval(self,x,y,z,rx,ry,rz,mat,n=10,layers=5,rng=None,rough=0):
        p=[(x,y,z-rz)];f=[]
        for j in range(1,layers):
            v=pi*(j/layers-.5)
            for i in range(n):
                u=tau*(i+(j%2)*.4)/n
                r=1+(rng.random()-.5)*rough if rng else 1
                p.append((x+r*rx*cos(v)*cos(u),y+r*ry*cos(v)*sin(u),z+r*rz*sin(v)))
        top=len(p);p.append((x,y,z+rz))
        for i in range(n):
            k=1+i;l=1+(i+1)%n
            f.append((0,l,k))
            for j in range(layers-2):
                f.append((k,l,l+n,k+n));k+=n;l+=n
            f.append((k,l,top))
        self.add(p,f,mat)

    def prism(self,points,z0,z1,mat):
        poly=points if hasattr(points,"exterior") else Polygon(points)
        if not poly.is_valid or poly.area<1.e-8 or z1<=z0:
            raise ValueError((self.name,mat,poly.wkt[:60],z0,z1))
        poly=orient_polygons(poly)
        p=[];f=[];index={}
        for ring in [poly.exterior,*poly.interiors]:
            ring=list(ring.coords)[:-1]
            n=len(p)
            for x,y in ring:
                index[(x,y)]=len(p)
                p.extend(((x,y,z0),(x,y,z1)))
            for k in range(n,len(p),2):
                l=n if k+2==len(p) else k+2
                f.append((k,l,l+1,k+1))
        for t in orient_polygons(constrained_delaunay_triangles(poly)).geoms:
            a,b,c=[index[q] for q in list(t.exterior.coords)[:3]]
            f.extend(((c,b,a),(a+1,b+1,c+1)))
        self.add(p,f,mat)

    def arch(self,x,y,z,width,depth,height,spring,opening,mat,n=24,rise=None):
        """Wall with real semicircular or elliptical opening, south to north."""
        r=opening/2
        rise=rise or r
        assert height>spring+rise and opening<width
        self.block(x-width/2,x-r,y-depth/2,y+depth/2,z,z+height,mat)
        self.block(x+r,x+width/2,y-depth/2,y+depth/2,z,z+height,mat)
        p=[];f=[]
        for j in range(n+1):
            a=pi*(1-j/n);xx=x+r*cos(a);zz=z+spring+rise*sin(a)
            p.extend([(xx,y-depth/2,zz),(xx,y+depth/2,zz),(xx,y+depth/2,z+height),(xx,y-depth/2,z+height)])
            if j:
                q=(j-1)*4
                for k in range(4):
                    l=(k+1)%4
                    f.append((q+k,q+l,q+l+4,q+k+4))
        f.extend([(3,2,1,0),tuple(range(4*n,4*n+4))])
        self.add(p,f,mat)


class Campus:
    """Named groups correspond to campus assets, parts are editable objects."""
    def __init__(self):
        self.parts={}
        self.groups={}
        self.cameras={}
        self.barriers=[]
        self.lanes=[]

    def group(self,key,title,kind="bld",ref="",xy=(0,0),confidence="estimate"):
        if key in self.groups:
            raise ValueError(f"Duplicate group {key}")
        category="prop" if kind in ("context","life") else kind
        self.groups[key]={"key":key,"id":f"pukou_{category}_{key.lower()}_01","title":title,"kind":kind,
                          "ref":ref,"xy":xy,"confidence":confidence,"parts":[]}
        return key

    def part(self,group,label="body",detail=0):
        name=group+"_"+label
        if name in self.parts:return self.parts[name][0]
        part=Part(group,name,detail)
        self.parts[name]=[part,[]]
        self.groups[group]["parts"].append(name)
        return part

    def instance(self,part,x,y,z,yaw=0,scale=1):
        self.parts[part.name][1].append((x,y,z,yaw,scale))

    def glazing(self,group):
        """Give transmissive sheets a separate, sortable mesh per elevation.

        Splitting by dominant plane keeps opposite facades independent when
        the viewer steps inside. Preserve indices, normals and instance poses.
        """
        pane=MAT["curtain"]
        for name,(part,instances) in list(self.parts.items()):
            if part.group!=group or name.endswith("_glazing") or pane not in part.materials:
                continue
            points=np.asarray(part.vertices,dtype=float)
            faces=np.asarray(part.faces)
            mats=np.asarray(part.materials)
            glass=mats==pane
            tri=points[faces[glass]]
            normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            axis=np.argmax(np.abs(normal),axis=1)
            offset=tri.mean(axis=1)[np.arange(len(axis)),axis]
            planes=np.c_[axis,np.rint(offset*.5).astype(int)]
            def assign(target,fs,ms):
                ids,remap=np.unique(fs,return_inverse=True)
                target.vertices=points[ids].tolist()
                target.faces=remap.reshape(-1,3).tolist()
                target.materials=ms.tolist()
            assign(part,faces[~glass],mats[~glass])
            for j,plane in enumerate(np.unique(planes,axis=0)):
                label=f"{name[len(group)+1:]}_{j:02}_glazing"
                if group+"_"+label in self.parts:raise ValueError("duplicate pane group")
                other=self.part(group,label,part.detail)
                use=np.all(planes==plane,axis=1)
                assign(other,faces[glass][use],mats[glass][use])
                self.parts[other.name][1].extend(instances)

    def obstacle(self,key,x,y,w,d,z,h,yaw=0):
        self.barriers.append((key,x,y,w,d,z,h,yaw))

    def camera(self,name,title,eye,target,lens=34,ortho=None):
        assert name not in self.cameras
        self.cameras[name]=dict(title=title,eye=eye,target=target,lens=lens,ortho=ortho)

    def write(self,path,metadata):
        from frame import dump
        target=Path(path); target.mkdir(parents=True,exist_ok=False)
        record={"version":1,"materials":MATERIALS,"assets":self.groups,"parts":[],"cameras":self.cameras,
                "barriers":self.barriers,"lanes":self.lanes,"metadata":metadata}
        graph={}; up=0;total=0
        for i,(name,(part,instances)) in enumerate(self.parts.items()):
            if not part.faces:
                self.groups[part.group]["parts"].remove(name)
                continue
            key="m"+str(i)
            points=np.array(part.vertices,dtype="<f4")
            faces=np.array(part.faces,dtype="<i4")
            mats=np.array(part.materials,dtype="<u2")
            assert np.isfinite(points).all() and faces.min()>=0 and faces.max()<len(points)
            graph[key+"v"]=points
            graph[key+"f"]=faces
            graph[key+"m"]=mats
            up+=len(faces);total+=len(faces)*max(1,len(instances))
            record["parts"].append(dict(name=name,key=key,group=part.group,detail=part.detail,instances=instances,
                                        faces=len(faces),bounds=[points.min(0).tolist(),points.max(0).tolist()]))
        record["unique_triangles"]=up
        record["evaluated_triangles"]=total
        np.savez_compressed(target/"meshes.npz",**graph)
        dump(target/"scene.json",record)
        print(f"{len(self.groups)} assets, {len(record['parts'])} parts, {up:,} source triangles, {total:,} evaluated",flush=True)
