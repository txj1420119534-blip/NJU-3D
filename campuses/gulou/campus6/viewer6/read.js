// Each stored transform maps mesh-local XYZ to East, North and Up in metres.
const byId=name=>document.getElementById(name);
const delayDraw=()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
const tone=(s,n)=>{byId('welcome').querySelector('p').textContent=s;document.querySelector('.track div').style.width=n+'%'};
const range=(a,l,h)=>Math.max(l,Math.min(h,a));
const deg=Math.PI/180, turn=2*Math.PI;
const norm3=a=>Math.hypot(a[0],a[1],a[2]);
const unit3=a=>{let z=1/(norm3(a)||1);return a.map(x=>x*z)};
const minus=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const plus=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const times=(a,b)=>[a[0]*b,a[1]*b,a[2]*b];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mix=(a,b,t)=>a+t*(b-a);
function unpack(id){
    const tag=byId(id), text=tag.textContent;
    const bytes=Uint8Array.fromBase64?Uint8Array.fromBase64(text):decode64(text);
    tag.remove();
    return bytes;
}
function decode64(s){
    const txt=atob(s),bytes=new Uint8Array(txt.length);
    for(let i=0;i<txt.length;i++)bytes[i]=txt.charCodeAt(i);
    return bytes;
}
function unzip(id){
    if(!window.DecompressionStream)throw Error('此浏览器无法离线展开数据，请用新版 Chrome、Edge、Firefox 或 Safari 打开。');
    let stream=new Blob([unpack(id)]).stream().pipeThrough(new DecompressionStream('deflate'));
    return new Response(stream).arrayBuffer();
}
function unpackWorld(block,owners){
    const head=new Uint32Array(block,8,6);
    if(new TextDecoder().decode(new Uint8Array(block,0,8))!=='GULOU6V2')throw Error('模型格式不匹配');
    let [meta,nv,ni,ns,nc,np]=head;
    let k=32;
    const data=JSON.parse(new TextDecoder().decode(new Uint8Array(block,k,meta)));
    k+=meta;
    if(data.buildings.length!==131||data.palette.length!==np||ns!==owners.length||
        nc!==data.sample_count||data.cuts.at(-1).stop!==nc)throw Error('场景索引不完整');
    // Byte planes hold first differences for each coordinate and each index.
    const bytes=new Uint8Array(block);
    const xyzk=new Uint16Array(4*nv);
    for(let j=0;j<4;j++){
        let prev=0;
        for(let i=0;i<nv;i++){
            prev=(prev+bytes[k+i]+(bytes[k+nv+i]<<8))&65535;
            xyzk[4*i+j]=prev;
        }
        k+=2*nv;
    }
    const idx=new Uint32Array(ni);
    let last=0;
    for(let i=0;i<ni;i++){
        let x=k+i;
        last=(last+bytes[x]+(bytes[x+ni]<<8)+(bytes[x+2*ni]<<16)+(bytes[x+3*ni]<<24))>>>0;
        if(last>=nv)throw Error('面索引损坏');
        idx[i]=last;
    }
    k+=4*ni;
    data.transforms=new Float32Array(block,k,ns*12).slice();
    k+=48*ns;
    data.track=new Float32Array(block,k,nc*6).slice();
    k+=nc*24;
    if(k!==block.byteLength)throw Error('模型数据长度不正确');
    data.owner=owners;
    data.vertices=xyzk;
    data.indices=idx;
    data.vcount=nv;
    data.icount=ni;
    data.moving=[];
    data.extra=[];
    // Persist only the triangles needed to draw the plan once the buffers
    // have been uploaded. The logical centre of a map pixel is in metres.
    const floor=data.mesh[data.ground], parts=[];
    for(let i=floor.begin;i<floor.begin+floor.close;i+=3){
        const id=idx[i],tag=xyzk[id*4+3];
        const paint=data.tones[tag];
        const path=paint.includes('asphalt')?1:paint.includes('walk')?2:paint.includes('pond')?3:
            paint.includes('parking')?4:paint.includes('lawn')?5:0;
        if(!path)continue;
        for(let j=0;j<3;j++){
            let u=idx[i+j]*4;
            parts.push(floor.low[0]+xyzk[u]*floor.extent[0]/65535,
                       floor.low[1]+xyzk[u+1]*floor.extent[1]/65535,path);
        }
    }
    data.plan=new Float32Array(parts);
    return data;
}
function walkGrid(block){
    const [x,y,w,h,k,scale]=new Int32Array(block,0,6),values=new Int16Array(block,24);
    if(values.length!==w*h||scale!==200)throw Error('地面采样范围不符');
    for(let a=0;a<values.length;a+=w){
        for(let b=a+1;b<a+w;b++)values[b]+=values[b-1];
    }
    const lookup=(px,py)=>{
        let i=Math.round((px-x)*k),j=Math.round((py-y)*k);
        if(i<0||i>=w||j<0||j>=h)return null;
        let z=values[j*w+i];
        return z===-32768?null:z/scale;
    };
    function nearest(px,py,max=12){
        for(let i=0;i<=max*k;i++){
            const n=Math.max(1,Math.ceil(i*turn));
            for(let j=0;j<n;j++){
                const a=turn*j/n,u=px+i*Math.cos(a)/k,v=py+i*Math.sin(a)/k;
                const z=lookup(u,v);
                if(z===null)continue;
                if([[.16,.16],[-.16,.16],[-.16,-.16],[.16,-.16]].every(([du,dv])=>{
                    const h=lookup(u+du,v+dv);
                    return h!==null&&Math.abs(h-z)<.255;
                }))return [u,v,z];
            }
        }
        return null;
    }
    return {x,y,w,h,k,lookup,nearest};
}
function movingMesh(world,points,faces,colour,start,stop,pose,group){
    const low=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
    for(let k=0;k<points.length;k+=4)for(let j=0;j<3;j++){
        low[j]=Math.min(low[j],points[k+j]);hi[j]=Math.max(hi[j],points[k+j]);
    }
    const extent=hi.map((v,j)=>Math.max(.000001,v-low[j]));
    const vertex=new Uint16Array(points.length),ix=new Uint32Array(faces.length);
    for(let i=0;i<points.length;i+=4){
        for(let j=0;j<3;j++)vertex[i+j]=Math.round((points[i+j]-low[j])/extent[j]*65535);
        vertex[i+3]=points[i+3]+colour;
    }
    for(let i=0;i<ix.length;i++)ix[i]=faces[i]+world.vcount;
    let m={low,extent,group,begin:world.icount,delta:0,close:ix.length,distant:ix.length,
           instances:1,radius:0,at:0,start,stop,pose};
    world.extra.push({vertex,ix});
    world.moving.push(m);
    world.vcount+=vertex.length/4;
    world.icount+=ix.length;
}
function rider(world,block){
    const [before,stop,n,paint,tri]=new Uint32Array(block,0,5);
    let offset=20;
    const tints=new Float32Array(block,offset,paint*3),colour=world.palette.length;
    for(let i=0;i<paint;i++)world.palette.push([tints[i*3],tints[i*3+1],tints[i*3+2],0]);
    offset+=tints.byteLength;
    const poses=new Float32Array(block,offset,(stop-before)*n*12);
    offset+=poses.byteLength;
    let count=0;
    for(let j=0;j<n;j++){
        const [nv,ni]=new Uint32Array(block,offset,2);
        offset+=8;
        const p=new Float32Array(block,offset,nv*4);
        offset+=p.byteLength;
        const faces=new Uint32Array(block,offset,ni);
        offset+=faces.byteLength;
        count+=ni;
        movingMesh(world,p,faces,colour,before+1,stop,f=>{
            let a=((f-before)*n+j)*12;return poses.subarray(a,a+12);
        },'rider');
    }
    if(offset!==block.byteLength||count!==tri*3)throw Error('骑行动作不完整');
}
function falling(world,block){
    let rows=new TextDecoder().decode(block).trim().split(/\r?\n/).map(s=>s.trim().split(/\s+/));
    let [tag,nv,nt,n]=rows[0];
    let k=1;nv=+nv;nt=+nt;
    if(tag!=='GULOU06')throw Error('落叶版本不匹配');
    const p=new Float32Array(nv*4),t=new Uint32Array(nt*3);
    for(let i=0;i<nv;i++)p.set(rows[k++].map(Number),4*i);
    for(let i=0;i<nt;i++)t.set(rows[k++].map(Number),3*i);
    const leaves=new Map();
    for(let i=0;i<+n;i++){
        let a=rows[k++].map(Number),id=a[1],f=a[0],s=a[14];
        if(!leaves.has(id))leaves.set(id,{tint:a.slice(-3),start:f,poses:[]});
        let item=leaves.get(id);
        if(item.start+item.poses.length!==f)throw Error('落叶时刻错位');
        let tr=new Float32Array(12);
        for(let j=0;j<3;j++){
            tr[4*j]=s*a[5+j];tr[4*j+1]=s*a[8+j];tr[4*j+2]=s*a[11+j];tr[4*j+3]=a[j+2];
        }
        item.poses.push(tr);
    }
    for(const {tint,start,poses} of leaves.values()){
        const colour=world.palette.length;
        world.palette.push([...tint,1]);
        movingMesh(world,p,t,colour,Math.max(start,540),start+poses.length,f=>poses[f-start],'fall');
    }
}
async function restore(){
    tone('读取 131 栋建筑',15);
    await delayDraw();
    const owners=unpack('ids');
    let data=unpackWorld(await unzip('shapes'),owners);
    tone('还原地形与步行高度',43);
    await delayDraw();
    data.grid=walkGrid(await unzip('floor'));
    const doors='§DOORS§';
    data.buildings.forEach((b,i)=>{
        const [x,y,eye]=doors[i],z=data.grid.lookup(x,y);
        if(z===null||Math.abs(z+1.61-eye)>.001)throw Error('楼前地面缺失 · '+b.name);
        b.door=doors[i];
    });
    tone('校准摄影机与动态几何',67);
    await delayDraw();
    rider(data,await unzip('bike'));
    projector(data,await unzip('projector'));
    falling(data,await unzip('leaves'));
    tone('准备光影',85);
    await delayDraw();
    return data;
}

// Real screen position and basis from the movie's two mounted slides.
function projector(data,bytes){
    const [ix,w,h,start,change,stop]=new Uint32Array(bytes,8,6);
    const geom=new Float32Array(bytes,32,14);
    const centre=Array.from(geom.slice(0,3)),side=Array.from(geom.slice(3,6)),
          up=Array.from(geom.slice(6,9)),lamp=Array.from(geom.slice(9,12));
    const picture=new Uint8Array(bytes,88);
    const panel=data.mesh.find(m=>m.label==='gulou_bld_chapel_screen_02');
    if(picture.length!==w*h*6||!panel||panel.close!==6)throw Error('未找到放映银幕');
    const axis=unit3(cross(side,up)),offset=minus(centre,lamp);
    const depth=times(axis,1/dot(axis,offset));
    const right=times(minus(side,times(depth,dot(offset,side))),1/geom[12]);
    const vertical=times(minus(up,times(depth,dot(offset,up))),1/geom[13]);
    // Off-axis projector. x/z and y/z are signed components on the screen.
    const mat=new Float32Array(16);
    [right,vertical,depth].forEach((a,i)=>{
        for(let j=0;j<3;j++)mat[4*j+i]=a[j];
        mat[12+i]=-dot(a,lamp);
    });
    mat[15]=1;
    data.lamp={mat,start,change,stop,w,h,picture};
    const colour=data.palette.length;
    data.palette.push([.017,.018,.019,0],[.045,.054,.066,0],[.594,.491,.33,8]);
    const pts=[],tri=[];
    function box(x,y,z,a,b,c,k){
        const base=pts.length/4;
        for(let i=0;i<8;i++)
            pts.push(x+((i&1)?a:-a),y+((i&2)?b:-b),z+((i&4)?c:-c),k);
        for(const [p,q,r,s] of [[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
            tri.push(base+p,base+q,base+r,base+p,base+r,base+s);
    }
    box(.278,0,.012,.224,.269,.126,0);
    box(.152,0,-.132,.134,.231,.018,1);
    box(.152,0,-.918,.043,.048,.768,1);
    box(.085,0,-1.698,.15,.235,.012,0);
    box(.028,0,0,.026,.067,.067,1);
    const startIndex=pts.length/4;
    for(let n=0;n<18;n++){
        const angle=n*turn/18;
        pts.push(.001,.051*Math.cos(angle),.051*Math.sin(angle),2);
        if(n>1)tri.push(startIndex,startIndex+n-1,startIndex+n);
    }
    const tr=new Float32Array(12);
    for(let i=0;i<3;i++)tr.set([axis[i],side[i],up[i],lamp[i]],4*i);
    movingMesh(data,pts,tri,colour,start,stop,()=>tr,'projector');
}
