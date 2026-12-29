// Local contact tests in metre coordinates. Rendering LOD has no effect on
// these queries. Foot samples use the real decks, stairs and terrain triangles.
const EYE=1.63;
class Surface{
  constructor(groups){
    this.groups=groups;
    this.cache=null;
  }
  refresh(x,y,z){
    if(this.cache&&Math.hypot(x-this.cache[0],y-this.cache[1])<4.2&&Math.abs(z-this.cache[2])<5)return;
    this.cache=[x,y,z];this.floors=[];this.walls=[];this.trunks=[];
    const R=6.7;
    for(const g of this.groups){
      const {p,ids,vertices:v,spheres,transforms:h}=g;
      if(p.proxy||p.group==='12_context'||p.key==='ridge_grass'||p.key==='reed')continue;
      const landscape=p.group.startsWith('07_');
      if(landscape&&!g.tree&&!['bench','light'].includes(p.key))continue;
      const byte=new Uint8Array(v.buffer,v.byteOffset,v.byteLength);
      for(let j=0;j<p.instances;j++){
        const q=j*4,b=j*5;
        const rad=spheres[q+3];
        if(Math.abs(spheres[q]-x)>rad+R||Math.abs(spheres[q+1]-y)>rad+R||
           Math.abs(spheres[q+2]-z)>rad+17)continue;
        const X=h[b],Y=h[b+1],Z=h[b+2],C=h[b+3],S=h[b+4],scale=Math.hypot(C,S);
        if(g.tree||p.key==='light'){
          if(Z<z+2.7&&Z+5>z)this.trunks.push([X,Y,g.tree?.33:.25]);
          continue;
        }
        const lx=((x-X)*C+(y-Y)*S)/(scale*scale),ly=(-(x-X)*S+(y-Y)*C)/(scale*scale);
        const lz=(z-Z)/scale,d=R*1.5/scale;
        const convert=a=>[X+v[a]*C-v[a+1]*S,Y+v[a]*S+v[a+1]*C,Z+scale*v[a+2]];
        for(let i=0;i<ids.length;i+=3){
          const a=ids[i]*4,b0=ids[i+1]*4,c=ids[i+2]*4;
          if(Math.min(v[a],v[b0],v[c])>lx+d||Math.max(v[a],v[b0],v[c])<lx-d||
             Math.min(v[a+1],v[b0+1],v[c+1])>ly+d||Math.max(v[a+1],v[b0+1],v[c+1])<ly-d||
             Math.min(v[a+2],v[b0+2],v[c+2])>lz+16||Math.max(v[a+2],v[b0+2],v[c+2])<lz-15)continue;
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
    for(const a of this.floors){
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
    let R=.18;
    for(const q of this.trunks)if((q[0]-x)**2+(q[1]-y)**2<q[2]*q[2])return true;
    const base=h+.316,top=h+EYE+.075;
    for(const a of this.walls){
      if(a.maxZ<base||a.minZ>top||a.maxX<x-R||a.minX>x+R||a.maxY<y-R||a.minY>y+R)continue;
      // Clip the triangle edges to the body. Horizontal projections of a
      // vertical face are segments, including the edge of an inclined rail.
      for(let i=0;i<3;i++){
        const p=a.T[i],q=a.T[(i+1)%3],dz=q[2]-p[2];
        if(Math.min(p[2],q[2])>top||Math.max(p[2],q[2])<base)continue;
        const r=dz?clamp((base-p[2])/dz,0,1):0;
        const s=dz?clamp((top-p[2])/dz,0,1):1;
        const dx=q[0]-p[0],dy=q[1]-p[1];
        const t=clamp(((x-p[0])*dx+(y-p[1])*dy)/(dx*dx+dy*dy||1),Math.min(r,s),Math.max(r,s));
        if((x-p[0]-t*dx)**2+(y-p[1]-t*dy)**2<R*R)return true;
      }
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
      let h=this.floor(u,v,z-EYE);
      if(!h)return false;
      // A finite shoe can bridge a narrow expansion joint. Never project
      // across water or a void with no surface immediately below the foot.
      if(h.z<z-EYE-.17){
        const dist=Math.hypot(u-x,v-y)||1;
        const toe=this.floor(u+.084*(u-x)/dist,v+.084*(v-y)/dist,z-EYE);
        if(toe&&toe.z>h.z)h=toe;
      }
      if(this.blocked(u,v,h.z))return false;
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
