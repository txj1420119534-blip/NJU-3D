// Local contact tests in metre coordinates. Rendering LOD has no effect on
// these queries. Foot samples use the real decks, stairs and terrain triangles.
const EYE=1.63;
function nearSegment(x,y,a,b,c,d,r2){
  const dx=c-a,dy=d-b;
  const t=Math.max(0,Math.min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy||1)));
  return (x-a-t*dx)**2+(y-b-t*dy)**2<r2;
}
// Intersect the triangle with a finite vertical cylinder. When a tall or
// oblique panel spans the whole body, clipping introduces two more edges
// across the triangle. Checking the original edges alone leaves holes.
function bodyHit(T,x,y,base,top,R){
  let x0=NaN,y0=0,x1=NaN,y1=0;
  const r2=R*R;
  for(let i=0;i<3;i++){
    let p=T[i],q=T[(i+1)%3];
    if(p[2]>q[2]){const v=p;p=q;q=v;}
    if(q[2]<base||p[2]>top)continue;
    const dz=q[2]-p[2],dx=q[0]-p[0],dy=q[1]-p[1];
    let a=p[0],b=p[1],c=q[0],d=q[1];
    if(p[2]<base){
      const t=(base-p[2])/dz;
      a+=dx*t;b+=dy*t;
      if(x0===x0&&nearSegment(x,y,x0,y0,a,b,r2))return true;
      x0=a;y0=b;
    }
    if(q[2]>top){
      const t=(top-p[2])/dz;
      c=p[0]+dx*t;d=p[1]+dy*t;
      if(x1===x1&&nearSegment(x,y,x1,y1,c,d,r2))return true;
      x1=c;y1=d;
    }
    if(nearSegment(x,y,a,b,c,d,r2))return true;
  }
  // The cylinder axis itself can pierce a sloping face while all four or
  // five projected edges are farther away than the test radius.
  const A=T[0],B=T[1],C=T[2];
  const u=B[0]-A[0],v=B[1]-A[1],m=C[0]-A[0],n=C[1]-A[1];
  const det=u*n-v*m;
  if(Math.abs(det)<1e-12)return false;
  const r=((x-A[0])*n-(y-A[1])*m)/det;
  const s=(u*(y-A[1])-v*(x-A[0]))/det;
  if(r<0||s<0||r+s>1)return false;
  const z=A[2]+r*(B[2]-A[2])+s*(C[2]-A[2]);
  return z>=base&&z<=top;
}
// The local cache survives several steps. Query just one one-metre cell
// per contact, keeping the original triangle order within each cell.
// Candidate walls are expanded by the widest contact radius.
class ContactGrid{
  constructor(x,y,padding){
    this.x=x-5;this.y=y-5;this.padding=padding;
    this.cells=Array.from({length:100},()=>[]);
  }
  push(a){
    const p=this.padding;
    const l=Math.max(0,Math.floor(a.minX-p-this.x));
    const r=Math.min(9,Math.floor(a.maxX+p-this.x));
    const b=Math.max(0,Math.floor(a.minY-p-this.y));
    const t=Math.min(9,Math.floor(a.maxY+p-this.y));
    for(let j=b;j<=t;j++)for(let i=l;i<=r;i++)this.cells[i+10*j].push(a);
  }
  at(x,y){
    return this.cells[Math.floor(x-this.x)+10*Math.floor(y-this.y)];
  }
}
class Surface{
  constructor(groups){
    this.groups=groups;
    this.cache=null;
    this.stepFree=false;
  }
  // Original face order groups nearby components. Cache small runs of faces
  // in mesh coordinates, so instances can share the same conservative bounds.
  ranges(g){
    if(g.ranges)return g.ranges;
    const {ids,vertices:v}=g, stride=48*3;
    const runs=new Float32Array(6*Math.ceil(ids.length/stride));
    for(let i=0,j=0;i<ids.length;i+=stride,j+=6){
      let a=Infinity,b=Infinity,c=Infinity,A=-Infinity,B=-Infinity,C=-Infinity;
      const end=Math.min(i+stride,ids.length);
      for(let k=i;k<end;++k){
        const t=ids[k]*4;
        a=Math.min(a,v[t]);b=Math.min(b,v[t+1]);c=Math.min(c,v[t+2]);
        A=Math.max(A,v[t]);B=Math.max(B,v[t+1]);C=Math.max(C,v[t+2]);
      }
      runs.set([a,b,c,A,B,C],j);
    }
    return g.ranges={stride,runs};
  }
  refresh(x,y,z){
    if(this.cache&&Math.hypot(x-this.cache[0],y-this.cache[1])<4.2&&Math.abs(z-this.cache[2])<5)return;
    this.cache=[x,y,z];
    this.floors=new ContactGrid(x,y,.00003);
    this.walls=new ContactGrid(x,y,.386);
    this.trunks=[];
    // Keep at least .385 m outside the 4.2 m reuse radius, and 2.35 m
    // above/below the 5 m vertical range (including the snap operation).
    const R=4.82,H=7.65;
    for(const g of this.groups){
      const {p,ids,vertices:v,spheres,transforms:h}=g;
      if(p.proxy||p.group==='12_context'||p.key==='ridge_grass'||p.key==='reed')continue;
      const landscape=p.group.startsWith('07_');
      if(landscape&&!g.tree&&!['bench','light','mountain_lamp','mountain_ties'].includes(p.key))continue;
      const byte=new Uint8Array(v.buffer,v.byteOffset,v.byteLength);
      for(let j=0;j<p.instances;j++){
        const q=j*4,b=j*5;
        const rad=spheres[q+3];
        if(Math.abs(spheres[q]-x)>rad+R||Math.abs(spheres[q+1]-y)>rad+R||
           Math.abs(spheres[q+2]-z)>rad+H)continue;
        const X=h[b],Y=h[b+1],Z=h[b+2],C=h[b+3],S=h[b+4],scale=Math.hypot(C,S);
        if(g.tree||p.key==='light'){
          if(Z<z+2.7&&Z+5>z)this.trunks.push([X,Y,g.tree?.33:.25]);
          continue;
        }
        const lx=((x-X)*C+(y-Y)*S)/(scale*scale),ly=(-(x-X)*S+(y-Y)*C)/(scale*scale);
        const lz=(z-Z)/scale,d=R*1.5/scale,dh=H/scale;
        const convert=a=>[X+v[a]*C-v[a+1]*S,Y+v[a]*S+v[a+1]*C,Z+scale*v[a+2]];
        const {runs,stride}=this.ranges(g);
        for(let i=0,r=0;i<ids.length;i+=3){
          if(i%stride===0){
            const skip=runs[r]>lx+d||runs[r+3]<lx-d||runs[r+1]>ly+d||runs[r+4]<ly-d||
                       runs[r+2]>lz+dh||runs[r+5]<lz-dh;
            r+=6;
            if(skip){i+=stride-3;continue;}
          }
          const a=ids[i]*4,b0=ids[i+1]*4,c=ids[i+2]*4;
          if(Math.min(v[a],v[b0],v[c])>lx+d||Math.max(v[a],v[b0],v[c])<lx-d||
             Math.min(v[a+1],v[b0+1],v[c+1])>ly+d||Math.max(v[a+1],v[b0+1],v[c+1])<ly-d||
             Math.min(v[a+2],v[b0+2],v[c+2])>lz+dh||Math.max(v[a+2],v[b0+2],v[c+2])<lz-dh)continue;
          const kind=byte[a*4+15];
          if(kind===12||kind===15)continue;
          const A=convert(a),B=convert(b0),D=convert(c);
          const minX=Math.min(A[0],B[0],D[0]),maxX=Math.max(A[0],B[0],D[0]);
          const minY=Math.min(A[1],B[1],D[1]),maxY=Math.max(A[1],B[1],D[1]);
          if(minX>x+R||maxX<x-R||minY>y+R||maxY<y-R)continue;
          const e=V.sub(B,A),f=V.sub(D,A),normal=V.cross(e,f),nz=normal[2];
          const minZ=Math.min(A[2],B[2],D[2]),maxZ=Math.max(A[2],B[2],D[2]);
          if(Math.abs(nz)>1e-5&&Math.abs(nz)>.665*V.norm(normal)){
            this.floors.push({A,e,f,minX,maxX,minY,maxY,minZ,maxZ,water:kind===9,det:1/nz,key:p.key});
          }else if(maxZ-minZ>.077){
            this.walls.push({T:[A,B,D],minX,maxX,minY,maxY,minZ,maxZ,key:p.key});
          }
        }
      }
    }
  }
  floor(x,y,h,range=.48,step=.296){
    this.refresh(x,y,h);
    let best=-Infinity,water=-Infinity,limit=Infinity,source='';
    for(const a of this.floors.at(x,y)){
      if(x<a.minX-.00002||x>a.maxX+.00002||y<a.minY-.00002||y>a.maxY+.00002||
          a.maxZ<h-range||a.minZ>h+2.35)continue;
      const dx=x-a.A[0],dy=y-a.A[1];
      const r=(dx*a.f[1]-dy*a.f[0])*a.det;
      const s=(dy*a.e[0]-dx*a.e[1])*a.det;
      if(r<-.00002||s<-.00002||r+s>1.00002)continue;
      const z=a.A[2]+r*a.e[2]+s*a.f[2];
      if(a.water){water=Math.max(water,z);continue;}
      if(z>h+step)limit=Math.min(limit,z);
      else if(z>=h-range&&z>best){best=z;source=a.key;}
    }
    if(!isFinite(best)||best<water+.001||limit-best<EYE+.084)return null;
    return {z:best,key:source};
  }
  blocked(x,y,h){
    const R=this.stepFree ? .385 : .18;
    for(const q of this.trunks)if((q[0]-x)**2+(q[1]-y)**2<(q[2]+R-.18)**2)return true;
    const base=h+(this.stepFree ? .034 : .316),top=h+EYE+.075;
    for(const a of this.walls.at(x,y)){
      if(a.maxZ<base||a.minZ>top||a.maxX<x-R||a.minX>x+R||a.maxY<y-R||a.minY>y+R)continue;
      if(bodyHit(a.T,x,y,base,top,R))return true;
    }
    return false;
  }
  snap(eye){
    const [x,y,z]=eye;
    const a=this.floor(x,y,z-EYE,2.3,.49);
    if(!a||this.blocked(x,y,a.z))return null;
    return [x,y,a.z+EYE];
  }
  move(eye,dx,dy){
    let [x,y,z]=eye;
    const n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.104));
    const contact=(u,v)=>{
      let h=this.stepFree?this.floor(u,v,z-EYE,.028,.026):this.floor(u,v,z-EYE);
      if(!h)return false;
      // A finite shoe can bridge a narrow expansion joint. Never project
      // across water or a void with no surface immediately below the foot.
      if(h.z<z-EYE-.17){
        const dist=Math.hypot(u-x,v-y)||1;
        const toe=this.floor(u+.084*(u-x)/dist,v+.084*(v-y)/dist,z-EYE);
        if(toe&&toe.z>h.z)h=toe;
      }
      if(this.blocked(u,v,h.z))return false;
      // Sample the contact patch as well as the centre. Reject steps, gaps
      // and exposed edges in the optional level-access movement profile.
      if(this.stepFree){
        for(const [a,b] of [[.285,0],[-.285,0],[0,.285],[0,-.285]]){
          if(!this.floor(u+a,v+b,h.z,.047,.047))return false;
        }
      }
      x=u;y=v;z=h.z+EYE;return true;
    };
    for(let j=0;j<n;j++){
      if(contact(x+dx/n,y+dy/n))continue;
      if(Math.abs(dx)>.0001)contact(x+dx/n,y);
      if(Math.abs(dy)>.0001)contact(x,y+dy/n);
    }
    return [x,y,z];
  }
}
