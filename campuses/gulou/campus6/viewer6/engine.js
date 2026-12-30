// One packed vertex buffer and one reusable instance stream for all three
// passes. Transforms and camera coordinates are expressed in campus metres.
const cityVertex='§VOXEL_VS§',cityFragment='§VOXEL_FS§';
const screenVertex='§FULL_VS§',screenFragment='§TONE_FS§';
const quickFragment='§FAST_FS§';
const zAxis=[0,0,1];
const lights=[
    {direction:[-.54,-.828,.505],sky:[.78,.885,1.02],sun:[1.24,1.024,.714],air:.88,gain:1.04,name:'晨光'},
    {direction:[.27,-.68,1.68],sky:[.93,1.,1.1],sun:[1.11,1.06,.98],air:.69,gain:1.025,name:'晴昼'},
    {direction:[-.87,.26,.276],sky:[.72,.733,.868],sun:[1.78,.91,.36],air:1.04,gain:1.08,name:'斜阳'}
];
function shader(gl,v,f,cast=false){
    const pg=gl.createProgram();
    for(const [kind,source] of [[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){
        const stage=gl.createShader(kind);
        gl.shaderSource(stage,cast?source.replace('\n','\n#define DEPTH\n'):source);
        gl.compileShader(stage);
        if(!gl.getShaderParameter(stage,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(stage));
        gl.attachShader(pg,stage);
        gl.deleteShader(stage);
    }
    gl.linkProgram(pg);
    if(!gl.getProgramParameter(pg,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pg));
    const u={program:pg};
    for(let i=0;i<gl.getProgramParameter(pg,gl.ACTIVE_UNIFORMS);i++){
        const name=gl.getActiveUniform(pg,i).name;
        u[name]=gl.getUniformLocation(pg,name);
    }
    return u;
}
function image2d(gl,w,h,format,values=null,cast=false){
    const tex=gl.createTexture(),bind=gl.TEXTURE_2D;
    const depth=format===gl.DEPTH_COMPONENT24;
    gl.bindTexture(bind,tex);
    gl.texImage2D(bind,0,format,w,h,0,depth?gl.DEPTH_COMPONENT:gl.RGBA,
        depth?gl.UNSIGNED_INT:format===gl.RGBA32F?gl.FLOAT:gl.UNSIGNED_BYTE,values);
    for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])
        gl.texParameteri(bind,key,cast?gl.LINEAR:gl.NEAREST);
    for(const key of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(bind,key,gl.CLAMP_TO_EDGE);
    if(cast){
        gl.texParameteri(bind,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
        gl.texParameteri(bind,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL);
    }
    return tex;
}
function makeFrame(gl,w,h,cast=false){
    const bind=gl.FRAMEBUFFER,buffer=gl.createFramebuffer();
    gl.bindFramebuffer(bind,buffer);
    let scene=null;
    if(!cast){
        scene=image2d(gl,w,h,gl.RGBA8);
        gl.framebufferTexture2D(bind,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,scene,0);
    }else{
        gl.drawBuffers([gl.NONE]);
        gl.readBuffer(gl.NONE);
    }
    const depth=image2d(gl,w,h,gl.DEPTH_COMPONENT24,null,cast);
    gl.framebufferTexture2D(bind,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,depth,0);
    if(gl.checkFramebufferStatus(bind)!==gl.FRAMEBUFFER_COMPLETE)throw Error('浏览器不支持所需的深度缓冲');
    gl.bindFramebuffer(bind,null);
    return {w,h,buffer,scene,depth};
}
function lightView(center,r,sun){
    const side=unit3(cross(zAxis,sun)),up=cross(sun,side);
    const mat=new Float32Array(16);
    const axes=[times(side,1/r),times(up,1/r),times(sun,-1/1520)];
    axes.forEach((a,i)=>{
        for(let j=0;j<3;j++)mat[4*j+i]=a[j];
        mat[12+i]=-dot(a,center);
    });
    mat[15]=1;
    return {mat,side,up,center,r};
}
// The archive doors are closed for the two photographic views alone.
// The open version is used both to navigate and to bake head clearance.
function closedArts(frame){return frame>=3234&&frame<3414}
function windowBay(f){return f>=2700&&f<2790?2700:f>=2790&&f<2868?2790:0}
function lightTime(frame){return frame>=540&&frame<870?frame:closedArts(frame)?3234:windowBay(frame)||-1}
function decodeInstance(out,offset,part,m,tr,owner,seed=0,bounds=null,base=0){
    const {low,extent,group}=part;
    for(let k=0;k<3;k++){
        let av=m[tr+k*4],bv=m[tr+k*4+1],cv=m[tr+k*4+2];
        let a=av*extent[0],b=bv*extent[1],c=cv*extent[2];
        let d=m[tr+k*4+3]+av*low[0]+bv*low[1]+cv*low[2];
        let p=offset+4*k;
        out[p]=a/65535;out[p+1]=b/65535;out[p+2]=c/65535;out[p+3]=d;
        if(bounds){
            bounds[base+k]=d+.5*(a+b+c);
            bounds[base+3+k]=.5*(Math.abs(a)+Math.abs(b)+Math.abs(c));
        }
    }
    out[offset+12]=owner;
    out[offset+13]=group==='tree'?2:group==='skyline'||group==='city'?5:
        part.label==='gulou_bld_chapel_screen_02'?4:group==='hall'?7:0;
    out[offset+14]=part.label?.includes('way_surface')?1:part.label?.includes('_pad_')?.54:0;
    out[offset+15]=(seed*.61803398875+.2573)%1;
}
function plane(n,origin,pad){
    return [...n,...n.map(Math.abs),pad-dot(n,origin)];
}
function inside(planes,box,k){
    for(let i=0;i<planes.length;i++){
        let p=planes[i];
        if(p[0]*box[k]+p[1]*box[k+1]+p[2]*box[k+2]+p[3]*box[k+3]+p[4]*box[k+4]+p[5]*box[k+5]+p[6]<0)return false;
    }
    return true;
}
function cameraView(p,yaw,pitch,lens,w,h){
    const right=[Math.cos(yaw),Math.sin(yaw),0];
    const dir=[-right[1]*Math.cos(pitch),right[0]*Math.cos(pitch),Math.sin(pitch)];
    const up=cross(right,dir);
    // Move the near plane forward high above the tallest roof. At 500 m
    // a walk-sized near plane cannot separate the painted track markings
    // from the rubber surface in a 24-bit depth buffer.
    const nx=18/lens,ny=nx*h/w,far=4700;
    const near=p[2]>117?range((p[2]-112)*.35,1.4,44):p[2]>32?.55:.044;
    const projection=[1/nx,1/ny,(far+near)/(far-near),-2*far*near/(far-near)];
    const planes=[plane(dir,p,-near),plane(times(dir,-1),p,far)];
    for(const s of [-1,1]){
        planes.push(plane(plus(times(dir,nx),times(right,s)),p,0));
        planes.push(plane(plus(times(dir,ny),times(up,s)),p,0));
    }
    return {p,yaw,pitch,lens,dir,right,up,nx,ny,projection,planes};
}
// Optional index stream for devices without hardware acceleration. All
// positions and per-face materials reference the same original vertices.
// Limit the pass to large surfaces while actively steering, retaining
// the full terrain and road mesh plus the distant botanical prototypes.
function movingIndices(data){
    const vertices=data.vertices,indices=data.indices;
    const keep=new Uint32Array(data.mesh.reduce((n,m)=>n+m.distant,0));
    let cursor=0;
    for(const m of data.mesh){
        const start=cursor;
        if(['ground','tree','sports','gate','room'].includes(m.group)||m.label.includes('way_surface')){
            m.speed=Object.freeze({begin:m.begin,length:m.distant});
            continue;
        }
        const limit=m.group==='city'?12:m.group==='district'?.76:.217;
        const x=m.extent[0]/65535,y=m.extent[1]/65535,z=m.extent[2]/65535;
        if(!['bed','skyline'].includes(m.group)){
            for(let i=m.begin;i<m.begin+m.distant;i+=3){
                const a=4*indices[i],b=4*indices[i+1],c=4*indices[i+2];
                const u=(vertices[b]-vertices[a])*x,v=(vertices[b+1]-vertices[a+1])*y,w=(vertices[b+2]-vertices[a+2])*z;
                const s=(vertices[c]-vertices[a])*x,t=(vertices[c+1]-vertices[a+1])*y,p=(vertices[c+2]-vertices[a+2])*z;
                const q=v*p-w*t,r=w*s-u*p,g=u*t-v*s;
                if(q*q+r*r+g*g<4*limit*limit)continue;
                keep[cursor++]=a/4;keep[cursor++]=b/4;keep[cursor++]=c/4;
            }
        }
        m.speed={begin:data.icount+start,length:cursor-start};
    }
    return keep.subarray(0,cursor);
}
class Engine{
    constructor(canvas,data){
        this.canvas=canvas;
        const gl=this.gl=canvas.getContext('webgl2',{antialias:false,alpha:false,depth:false,preserveDrawingBuffer:true});
        if(!gl)throw Error('此设备未启用 WebGL 2，请在支持硬件加速的浏览器中打开。');
        const inf=gl.getExtension('WEBGL_debug_renderer_info');
        this.cpu=!!(inf&&/swiftshader|llvmpipe|software/i.test(gl.getParameter(inf.UNMASKED_RENDERER_WEBGL)));
        this.small=this.cpu||navigator.deviceMemory<5||gl.getParameter(gl.MAX_TEXTURE_SIZE)<4096;
        this.sunProgram=shader(gl,cityVertex,cityFragment,true);
        this.city=shader(gl,cityVertex,cityFragment);
        if(this.cpu)this.quick=shader(gl,cityVertex,quickFragment);
        this.tone=shader(gl,screenVertex,screenFragment);
        gl.disable(gl.DITHER);
        gl.disable(gl.CULL_FACE);
        gl.disable(gl.BLEND);
        gl.clearDepth(1.);
        const vertices=gl.createBuffer(),indices=gl.createBuffer();
        this.vao=gl.createVertexArray();
        gl.bindVertexArray(this.vao);
        const vb=gl.ARRAY_BUFFER,ib=gl.ELEMENT_ARRAY_BUFFER;
        gl.bindBuffer(vb,vertices);
        gl.bufferData(vb,8*data.vcount,gl.STATIC_DRAW);
        gl.bufferSubData(vb,0,data.vertices);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0,4,gl.UNSIGNED_SHORT,false,8,0);
        gl.bindBuffer(ib,indices);
        const lean=this.cpu?movingIndices(data):null;
        gl.bufferData(ib,4*data.icount+(lean?.byteLength||0),gl.STATIC_DRAW);
        gl.bufferSubData(ib,0,data.indices);
        let p=data.vertices.byteLength,q=data.indices.byteLength;
        for(const {vertex,ix} of data.extra){
            gl.bufferSubData(vb,p,vertex);
            gl.bufferSubData(ib,q,ix);
            p+=vertex.byteLength;q+=ix.byteLength;
        }
        if(p!==8*data.vcount||q!==4*data.icount)throw Error('几何缓冲区不完整');
        if(lean?.length)gl.bufferSubData(ib,q,lean);
        this.static=data.mesh;this.moving=data.moving;
        this.bbox=new Float32Array(data.owner.length*6);
        this.master=new Float32Array(data.owner.length*16);
        this.nearby=new Uint8Array(data.owner.length);
        for(const m of this.static){
            for(let j=m.at;j<m.at+m.instances;j++)
                decodeInstance(this.master,j*16,m,data.transforms,j*12,data.owner[j],j,this.bbox,j*6);
        }
        this.used=new Float32Array((data.owner.length+data.moving.length)*16);
        this.transforms=gl.createBuffer();
        gl.bindBuffer(vb,this.transforms);
        gl.bufferData(vb,this.used.byteLength,gl.DYNAMIC_DRAW);
        for(let i=1;i<=4;i++){
            gl.enableVertexAttribArray(i);
            gl.vertexAttribDivisor(i,1);
        }
        gl.bindVertexArray(null);
        this.paints=image2d(gl,data.palette.length,1,gl.RGBA32F,new Float32Array(data.palette.flat()));
        const lamp=this.lamp=data.lamp;
        this.slides=gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D,this.slides);
        gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB8,lamp.w,lamp.h*2,0,gl.RGB,gl.UNSIGNED_BYTE,lamp.picture);
        gl.generateMipmap(gl.TEXTURE_2D);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
        lamp.picture=null;
        data.vertices=data.indices=data.extra=data.transforms=null;
        const wide=this.small?2048:3584,local=this.small?1280:2048;
        this.wide=makeFrame(gl,wide,wide,true);
        this.local=makeFrame(gl,local,local,true);
        this.viewport=null;
        this.lighting=-1;
        this.detail=null;
        this.counter=0;
        this.stats={};
        this.check();
    }
    check(){
        const err=this.gl.getError();
        if(err)throw Error('显卡资源不足或着色器出错，代码 '+err);
    }
    use(t,slot,u){
        const gl=this.gl;
        gl.activeTexture(gl.TEXTURE0+slot);
        gl.bindTexture(gl.TEXTURE_2D,t);
        gl.uniform1i(u,slot);
    }
    size(w,h,active){
        let cap=this.cpu?(active?310000:1150000):this.small?(active?870000:1750000):(active?1950000:3730000);
        const s=Math.min(devicePixelRatio||1,Math.sqrt(cap/(w*h)),4096/Math.max(w,h));
        const x=Math.max(2,Math.round(w*s)),y=Math.max(2,Math.round(h*s));
        if(this.viewport&&x===this.viewport.w&&y===this.viewport.h)return;
        const gl=this.gl,old=this.viewport;
        if(old){
            gl.deleteFramebuffer(old.buffer);
            gl.deleteTexture(old.scene);gl.deleteTexture(old.depth);
        }
        this.canvas.width=x;this.canvas.height=y;
        this.viewport=makeFrame(gl,x,y);
    }
    drawGeometry(planes,eye,frame,level,fast=false){
        const gl=this.gl,box=this.bbox,states=this.nearby,master=this.master;
        const packed=this.used,calls=[];
        let count=0,faces=0;
        // 0 = culled, 1 = simplified, 2 = regular, 3 = botanical close-up.
        this.roomSets??=this.static.some(m=>m.bay);
        const bay=this.roomSets?windowBay(frame):0;
        for(const m of this.static){
            if((m.bay||0)!==bay)continue;
            if(m.door&&(m.door==='closed')!==closedArts(frame))continue;
            if(fast&&!m.speed.length)continue;
            const end=m.at+m.instances,radius=m.radius*level;
            let far=0,close=0,detail=0;
            const inner=(m.inner||0)*Math.min(level,1.26);
            for(let j=m.at;j<end;j++){
                let k=6*j;
                if(!inside(planes,box,k)){states[j]=0;continue}
                if(radius>0){
                    let x=Math.max(0,Math.abs(box[k]-eye[0])-box[k+3]),
                        y=Math.max(0,Math.abs(box[k+1]-eye[1])-box[k+4]),
                        z=Math.max(0,Math.abs(box[k+2]-eye[2])-box[k+5]);
                    const d2=x*x+y*y+z*z;
                    if(d2<inner*inner){states[j]=3;detail++;continue}
                    if(d2<radius*radius){states[j]=2;close++;continue}
                }
                states[j]=1;far++;
            }
            if(!(close+far+detail))continue;
            let a=16*count,b=a+16*far,c=b+16*close;
            if(far&&m.distant)calls.push(fast?[count,m.speed.begin*4,m.speed.length,far]:
                [count,m.begin*4,m.distant,far]);
            if(close&&m.close)calls.push([count+far,(m.begin+m.delta)*4,m.close,close]);
            if(detail)calls.push([count+far+close,m.first*4,m.full,detail]);
            for(let j=m.at;j<end;j++){
                const state=states[j];
                if(!state)continue;
                let dest=state===1?a:state===2?b:c;
                for(let k=0;k<16;k++)packed[dest+k]=master[16*j+k];
                if(state===1)a+=16;else if(state===2)b+=16;else{packed[dest+13]=3;c+=16}
            }
            count+=far+close+detail;
        }
        if(frame>=0)for(const m of this.moving){
            if(frame<m.start||frame>=m.stop)continue;
            decodeInstance(packed,count*16,m,m.pose(frame),0,1,count);
            calls.push([count++,m.begin*4,m.close,1]);
        }
        if(this.raster)return this.raster(calls,count);
        gl.bindVertexArray(this.vao);
        gl.bindBuffer(gl.ARRAY_BUFFER,this.transforms);
        if(count)gl.bufferSubData(gl.ARRAY_BUFFER,0,packed,0,count*16);
        for(let i=0;i<calls.length;i++){
            let [start,offset,n,num]=calls[i];
            for(let j=1;j<=4;j++)gl.vertexAttribPointer(j,4,gl.FLOAT,false,64,start*64+(j-1)*16);
            gl.drawElementsInstanced(gl.TRIANGLES,n,gl.UNSIGNED_INT,offset,num);
            faces+=n*num/3;
        }
        gl.bindVertexArray(null);
        return {faces,instances:count,batches:calls.length};
    }
    clear(target,cast){
        const gl=this.gl;
        gl.bindFramebuffer(gl.FRAMEBUFFER,target.buffer);
        gl.viewport(0,0,target.w,target.h);
        gl.enable(gl.DEPTH_TEST);
        gl.depthFunc(gl.LEQUAL);
        gl.clear(gl.DEPTH_BUFFER_BIT|(cast?0:gl.COLOR_BUFFER_BIT));
    }
    cast(view,target,eye,f,level){
        const gl=this.gl,u=this.sunProgram;
        gl.useProgram(u.program);
        this.clear(target,true);
        gl.uniformMatrix4fv(u.uLight,false,view.mat);
        const planes=[];
        for(const a of [view.side,view.up]){
            planes.push(plane(a,view.center,view.r),plane(times(a,-1),view.center,view.r));
        }
        return this.drawGeometry(planes,eye,f,level);
    }
    lightingPass(v,light,sun,center,frame,active){
        if(this.lighting!==light){
            this.shadow=lightView([-190,-275,5],735,sun);
            this.cast(this.shadow,this.wide,v.p,-1,0);
            this.lighting=light;
            this.detail=null;
        }
        if(this.cpu&&active)return false;
        const orbit=center!==null;
        const dist=orbit?norm3(minus(v.p,center)):0;
        if(dist>367||v.p[2]>225)return false;
        const focus=orbit?center:plus(v.p,times(v.dir,24));
        let r=dist<100?68:dist<196?110:187;
        const tick=lightTime(frame);
        const old=this.detail;
        const stale=!old||old.r!==r||norm3(minus(old.center,focus))>r*.29||
            ((old.tick<0)!==(tick<0))||Math.abs(old.tick-tick)>(active&&this.cpu?10:0);
        if(stale){
            this.detail=lightView(focus,r,sun);
            this.detail.tick=tick;
            this.cast(this.detail,this.local,v.p,tick,.78);
        }
        return true;
    }
    render(v,{frame=-1,light=0,target=null,selection=0,active=false,exposure=1}){
        const gl=this.gl,s=lights[light],sun=unit3(s.direction);
        this.size(this.canvas.clientWidth||1,this.canvas.clientHeight||1,active);
        const local=this.lightingPass(v,light,sun,target,frame,active);
        const common=u=>{
            gl.useProgram(u.program);
            gl.uniform3fv(u.uRight,v.right);
            gl.uniform3fv(u.uUp,v.up);
            gl.uniform3fv(u.uDir,v.dir);
            gl.uniform4fv(u.uLens,v.projection);
            gl.uniform3fv(u.uSun,sun);
            gl.uniform3fv(u.uSunColour,s.sun);
            gl.uniform1f(u.uTime,light);
        };
        const {w,h,scene,depth}=this.viewport;
        this.clear(this.viewport,false);
        const bulb=this.lamp,showing=frame>=bulb.start&&frame<bulb.stop;
        const fast=this.cpu&&active&&!showing;
        if(showing&&!this.cinema)this.cinema=shader(gl,cityVertex,
            cityFragment.replace('\n','\n#define PROJECTION\n'));
        let u=showing?this.cinema:fast?this.quick:this.city;
        common(u);
        gl.uniform3fv(u.uEye,v.p);
        gl.uniform3fv(u.uAmbient,s.sky);
        gl.uniformMatrix4fv(u.uWide,false,this.shadow.mat);
        if(!fast){
            gl.uniformMatrix4fv(u.uDetail,false,(this.detail||this.shadow).mat);
            gl.uniform1f(u.uLocal,local?1:0);
        }
        gl.uniform1i(u.uSelection,selection);
        gl.uniform1f(u.uMist,s.air);
        this.use(this.paints,0,u.uPalette);
        this.use(this.wide.depth,1,u.uA);
        if(!fast)this.use(this.local.depth,2,u.uB);
        if(showing){
            gl.uniformMatrix4fv(u.uProjection,false,bulb.mat);
            gl.uniform2f(u.uSlides,range((frame-bulb.start-21)/38,0,1),range((frame-bulb.change-28)/28,0,1));
            this.use(this.slides,3,u.uProjector);
        }
        const level=range(Math.sqrt(v.lens/26),.85,1.72)*(active&&this.small?.71:1.);
        this.stats=this.drawGeometry(v.planes,v.p,frame,fast?0:level,fast);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        gl.disable(gl.DEPTH_TEST);
        gl.viewport(0,0,w,h);
        u=this.tone;
        common(u);
        gl.uniform2f(u.uInverse,1/w,1/h);
        gl.uniform1f(u.uGain,s.gain*exposure);
        gl.uniform1f(u.uQuality,this.small&&active?0:1);
        this.use(scene,0,u.uScene);
        this.use(depth,1,u.uDepth);
        gl.drawArrays(gl.TRIANGLES,0,3);
        this.counter++;
        if(this.pending)gl.deleteSync(this.pending);
        this.pending=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);
        gl.flush();
    }
    queued(){
        if(!this.pending)return false;
        const gl=this.gl;
        if(gl.clientWaitSync(this.pending,0,0)===gl.TIMEOUT_EXPIRED)return true;
        gl.deleteSync(this.pending);
        this.pending=null;
        return false;
    }
    pick(x,y){
        const gl=this.gl,b=this.viewport;
        if(!b)return -1;
        const box=this.canvas.getBoundingClientRect(),pixel=new Uint8Array(4);
        gl.bindFramebuffer(gl.FRAMEBUFFER,b.buffer);
        gl.readPixels(range(Math.floor((x-box.left)*b.w/box.width),0,b.w-1),
            range(Math.floor((box.bottom-y)*b.h/box.height),0,b.h-1),1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        return pixel[3]-2;
    }
}
