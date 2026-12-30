// Conservative software occlusion. Only opaque triangles which would be sent
// to the depth buffer may be occluders. The coverage pass never changes the
// mesh used by the foot, lift or guide controllers.
function coverSources(g){
  const {p,ids,vertices:v}=g;
  if(p.instances!==1||g.tree||g.figure||g.prop||g.detail||
     /^(08_land|09_roads|12_context)$/.test(p.group))return null;
  const lift=p.key.startsWith('lift_');
  const stop=Math.min(p.slices[0][1][lift?2:3],lift?4500:9000);
  if(!stop)return null;
  // A regular quad was split as (a,b,c) and (a,c,d) before sorting by
  // triangle area. Pair only triangles sharing the same packed diagonal.
  // Unpaired triangles remain independent.
  const records=[],edges=new Map();
  const stride=p.n;
  for(let i=0;i<stop;i+=3){
    const a=ids[i],b=ids[i+1],c=ids[i+2];
    const prev=edges.get(a*stride+b);
    if(prev!==undefined&&prev!==i&&ids[prev]===a&&ids[prev+2]===b&&ids[prev+1]!==c){
      records.push([prev,i]);edges.delete(a*stride+b);
    }else edges.set(a*stride+c,i);
  }
  // Missing a possible occluder only leaves more geometry to draw.
  for(const i of edges.values())records.push([i,-1]);
  const rows=[];
  for(const [i,j] of records){
    const a=ids[i]*4,b=ids[i+1]*4,c=ids[i+2]*4,d=j>=0?ids[j+2]*4:c;
    const x=Math.min(v[a],v[b],v[c],v[d]),X=Math.max(v[a],v[b],v[c],v[d]);
    const y=Math.min(v[a+1],v[b+1],v[c+1],v[d+1]),Y=Math.max(v[a+1],v[b+1],v[c+1],v[d+1]);
    const z=Math.min(v[a+2],v[b+2],v[c+2],v[d+2]),Z=Math.max(v[a+2],v[b+2],v[c+2],v[d+2]);
    const start=Math.max(i,j);
    rows.push({a,b,c,d,start,x,X,y,Y,z,Z});
  }
  return rows.length?rows:null;
}

class Cover{
  constructor(view,clip=-Infinity,side=52){
    this.w=this.h=side;
    this.z=new Float32Array(side*side).fill(Infinity);
    this.mat=view.mat;this.view=view;this.clip=clip;
    this.near=view.near+.025;
    this.empty=true;this.min=Infinity;
    this.tried=0;this.polygons=0;
  }
  raster(poly,far){
    // Keep one sheet only if fully in front, so no near-plane cuts can
    // introduce a hole at a folded diagonal.
    const near=this.near;
    if(poly.some(p=>p[2]<near)){
      if(poly.length===4){
        this.raster([poly[0],poly[1],poly[2]],far);
        this.raster([poly[0],poly[2],poly[3]],far);
        return;
      }
      const points=[];
      let a=poly.at(-1);
      for(const b of poly){
        if((a[2]<near)!==(b[2]<near)){
          const t=(near-a[2])/(b[2]-a[2]);
          points.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,near]);
        }
        if(b[2]>=near)points.push(b);
        a=b;
      }
      poly=points;
    }
    if(poly.length<3)return;
    const x=[],y=[],n=poly.length;
    for(const p of poly){
      x.push((p[0]/p[2]+1)*.5*this.w);y.push((p[1]/p[2]+1)*.5*this.h);
    }
    const first=Math.max(0,Math.ceil(Math.min(...y)+.036));
    const last=Math.min(this.h-1,Math.floor(Math.max(...y)-1.036));
    if(first>last||Math.min(...x)>this.w-1||Math.max(...x)<1)return;
    if(n===4){
      let sign=0;
      for(let i=0;i<4;i++){
        const a=(i+1)%4,b=(i+2)%4;
        const c=(x[a]-x[i])*(y[b]-y[i])-(y[a]-y[i])*(x[b]-x[i]);
        if(!c||sign*c<0)return;
        sign=c;
      }
    }
    // The intersection of a convex projection with both sides of a row
    // bounds the interval covered for the *entire* row. Shrink inwards so
    // touching edges and numerical noise cannot plug openings.
    this.polygons++;
    for(let j=first;j<=last;j++){
      let left=-1e10,right=1e10;
      for(const cut of [j-.036,j+1.036]){
        let lo=Infinity,hi=-Infinity;
        for(let i=0;i<n;i++){
          const k=i===n-1?0:i+1;
          if((y[i]>cut)===(y[k]>cut))continue;
          const xx=x[i]+(x[k]-x[i])*(cut-y[i])/(y[k]-y[i]);
          if(xx<lo)lo=xx;
          if(xx>hi)hi=xx;
        }
        if(lo>left)left=lo;
        if(hi<right)right=hi;
      }
      const a=Math.max(0,Math.ceil(left+.036)),b=Math.min(this.w-1,Math.floor(right-1.036));
      if(a>b)continue;
      this.min=Math.min(this.min,far);
      this.empty=false;
      const offset=j*this.w;
      for(let i=a;i<=b;i++)if(far<this.z[offset+i])this.z[offset+i]=far;
    }
  }
  add(g){
    if(g.p.instances!==1||g.level>3)return;
    if(g.cover===undefined)g.cover=coverSources(g);
    if(!g.cover)return;
    const v=g.vertices,m=this.mat;
    const [x,y,z,c,s]=g.transforms,l=Math.sqrt(c*c+s*s);
    const stop=g.p.slices[0][1][g.level];
    const [X,Y,Z]=this.view.e;
    const ex=((X-x)*c+(Y-y)*s)/(l*l),ey=((Y-y)*c-(X-x)*s)/(l*l),ez=(Z-z)/l;
    const range=16/l;
    function project(i){
      const a=x+c*v[i]-s*v[i+1],b=y+s*v[i]+c*v[i+1],d=z+l*v[i+2];
      return [m[0]*a+m[4]*b+m[8]*d+m[12],m[1]*a+m[5]*b+m[9]*d+m[13],
              m[3]*a+m[7]*b+m[11]*d+m[15]];
    }
    for(const r of g.cover){
      if(r.start>=stop||r.x>ex+range||r.X<ex-range||r.y>ey+range||r.Y<ey-range||
         r.z>ez+range||r.Z<ez-range||z+l*r.z<=this.clip+.022)continue;
      this.tried++;
      const poly=[project(r.a),project(r.b),project(r.c)];
      if(r.d!==r.c)poly.push(project(r.d));
      // A conservative upper bound on the forward depth of the polygon.
      let far=-Infinity,left=true,right=true,above=true,below=true;
      for(const [a,b,w] of poly){
        if(far<w)far=w;
        if(a>=-w)left=false;if(a<=w)right=false;if(b>=-w)below=false;if(b<=w)above=false;
      }
      if(left||right||above||below||far<this.near||far>28)continue;
      this.raster(poly,far+.048);
    }
  }
  hidden(x,y,z,a,b,c){
    if(this.empty)return false;
    // Project the entire world-space box. The projected bound is
    // deliberately larger than the object. Use its nearest depth.
    const m=this.mat;
    const w=m[3]*x+m[7]*y+m[11]*z+m[15],d=Math.abs(m[3])*a+Math.abs(m[7])*b+Math.abs(m[11])*c;
    const near=w-d-.025,far=w+d+.025;
    if(near<=this.min)return false;
    const u=m[0]*x+m[4]*y+m[8]*z+m[12],v=m[1]*x+m[5]*y+m[9]*z+m[13];
    const du=Math.abs(m[0])*a+Math.abs(m[4])*b+Math.abs(m[8])*c+.003;
    const dv=Math.abs(m[1])*a+Math.abs(m[5])*b+Math.abs(m[9])*c+.003;
    const X=this.w*.5,Y=this.h*.5;
    const left=Math.max(0,Math.floor(X*(1+(u-du)/(u>du?far:near))-.024));
    const right=Math.min(this.w-1,Math.floor(X*(1+(u+du)/(u< -du?far:near))+.024));
    const bot=Math.max(0,Math.floor(Y*(1+(v-dv)/(v>dv?far:near))-.024));
    const top=Math.min(this.h-1,Math.floor(Y*(1+(v+dv)/(v< -dv?far:near))+.024));
    if(left>right||bot>top)return false;
    for(let j=bot;j<=top;j++){
      const offset=j*this.w;
      for(let i=left;i<=right;i++)if(this.z[offset+i]>=near)return false;
    }
    return true;
  }
}

// A nearby reflecting plane may be outside the camera, behind a wall or
// behind a floor. Keep every possible receiver, including small faces not
// listed in the map of lakes and polished floors.
function mirrorSurfaces(groups){
  const result={9:[],19:[]};
  for(const g of groups){
    const {vertices:v,ids,transforms:h,p}=g;
    const tag=new Uint8Array(v.buffer,v.byteOffset,v.byteLength);
    let has=false;
    for(let i=15;i<tag.length;i+=16){
      if(tag[i]===9||tag[i]===19){has=true;break;}
    }
    if(!has)continue;
    const buckets=new Map();
    for(let i=0;i<ids.length;i+=3){
      const c=ids[i+2],kind=tag[16*c+15];
      if(kind!==9&&kind!==19)continue;
      const a=ids[i],b=ids[i+1];
      const id=kind+'_'+Math.floor((v[4*a]+v[4*b]+v[4*c])/12)+'_'+
               Math.floor((v[4*a+1]+v[4*b+1]+v[4*c+1])/12)+'_'+
               Math.round((v[4*a+2]+v[4*b+2]+v[4*c+2])/3);
      let r=buckets.get(id);
      if(!r){
        r={kind,x:Infinity,X:-Infinity,y:Infinity,Y:-Infinity,z:Infinity,Z:-Infinity};
        buckets.set(id,r);
      }
      for(const j of [a*4,b*4,c*4]){
        r.x=Math.min(r.x,v[j]);r.X=Math.max(r.X,v[j]);
        r.y=Math.min(r.y,v[j+1]);r.Y=Math.max(r.Y,v[j+1]);
        r.z=Math.min(r.z,v[j+2]);r.Z=Math.max(r.Z,v[j+2]);
      }
    }
    for(const r of buckets.values())for(let j=0;j<h.length;j+=5){
      const u=h[j+3],w=h[j+4],scale=Math.hypot(u,w);
      const x=(r.x+r.X)/2,y=(r.y+r.Y)/2,z=(r.z+r.Z)/2;
      const dx=r.X-x,dy=r.Y-y,dz=r.Z-z;
      result[r.kind].push({group:g,i:j,x:u*x-w*y,y:u*y+w*x,z:z*scale,
        dx:Math.abs(u)*dx+Math.abs(w)*dy+.02,dy:Math.abs(u)*dy+Math.abs(w)*dx+.02,
        dz:dz*scale+.02});
    }
  }
  return result;
}

function hasMirrorReceiver(rows,cover,plane,planes){
  const level=plane.z;
  boxes:for(const d of rows[plane.kind]){
    const h=d.group.transforms,j=d.i;
    const z=d.z+h[j+2];
    if(Math.abs(z-level)>d.dz+.013)continue;
    const x=d.x+h[j],y=d.y+h[j+1];
    for(const p of planes){
      if(p[0]*x+p[1]*y+p[2]*z+p[3]+p[4]*d.dx+p[5]*d.dy+p[6]*d.dz<-.003)
        continue boxes;
    }
    if(!cover.hidden(x,y,z,d.dx,d.dy,d.dz))return true;
  }
  return false;
}

function coverBox(g){
  const [lo,hi]=g.p.bounds,h=g.transforms;
  const u=h[3],w=h[4],scale=Math.hypot(u,w);
  const x=(lo[0]+hi[0])/2,y=(lo[1]+hi[1])/2,z=(lo[2]+hi[2])/2;
  const a=hi[0]-x,b=hi[1]-y;
  return {x:u*x-w*y,y:u*y+w*x,z:scale*z,
    dx:Math.abs(u)*a+Math.abs(w)*b+.01,dy:Math.abs(u)*b+Math.abs(w)*a+.01,
    dz:scale*(hi[2]-z)+.01};
}

function coverWhole(g,mask,planes){
  const d=g.box||(g.box=coverBox(g)),h=g.transforms;
  const x=d.x+h[0],y=d.y+h[1],z=d.z+h[2];
  for(const p of planes)if(p[0]*x+p[1]*y+p[2]*z+p[3]+p[4]*d.dx+p[5]*d.dy+p[6]*d.dz<-.003)return true;
  return mask.hidden(x,y,z,d.dx,d.dy,d.dz);
}
