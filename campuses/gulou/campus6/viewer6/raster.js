// Portable rendering path for machines without a GPU. Keep the depth,
// palette, pick ID and face normal separate. Light only visible pixels,
// including those of instanced trees and moving objects. No image proxy.
function chooseBackend(canvas,data){
    let gpu=false;
    if(location.hash!=='#cpu'){
        const test=document.createElement('canvas');
        test.width=test.height=1;
        const gl=test.getContext('webgl2');
        if(gl){
            const dbg=gl.getExtension('WEBGL_debug_renderer_info');
            const driver=dbg?gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL):'';
            gpu=location.hash==='#webgl'||!/swiftshader|llvmpipe|software/i.test(driver);
            gl.getExtension('WEBGL_lose_context')?.loseContext();
        }
    }
    return gpu?new Engine(canvas,data):new SoftCampus(canvas,data);
}

function sat(x){return x>1?1:x<0?0:x}
function cubic(u){u=sat(u);return u*u*(3-2*u)}
function gridNoise(x,y){
    let k=Math.imul(x,0x6b43a9b1)^Math.imul(y,0x59d2a5b9);
    k=Math.imul(k^(k>>>16),0x27d4eb2d);
    return ((k^(k>>>15))>>>0)*2.3283064365386963e-10;
}
function banks(x,y){
    let i=Math.floor(x),j=Math.floor(y),u=cubic(x-i),v=cubic(y-j);
    return mix(mix(gridNoise(i,j),gridNoise(i+1,j),u),mix(gridNoise(i,j+1),gridNoise(i+1,j+1),u),v);
}
// Interpolate reciprocal distance across each scanline. Light-space draws
// instead interpolate signed perpendicular distances to the sun plane.
class FilmSurface{
    constructor(w,h,cast){
        this.w=w;this.h=h;this.cast=cast;
        const n=w*h;
        this.z=new Float32Array(n);
        if(!cast){
            this.attr=new Uint32Array(n);
            this.norm=new Uint32Array(n);
            this.image=new ImageData(w,h);
        }
        this.edge=new Float64Array(15);
        this.clip=new Float64Array(12);
    }
    fill(a,b,c,d,e,f,g,h,i,ink,normal){
        if(b>e){let x=a,y=b,z=c;a=d;b=e;c=f;d=x;e=y;f=z}
        if(e>h){let x=d,y=e,z=f;d=g;e=h;f=i;g=x;h=y;i=z}
        if(b>e){let x=a,y=b,z=c;a=d;b=e;c=f;d=x;e=y;f=z}
        const st=Math.max(0,Math.ceil(b)),end=Math.min(this.h,Math.ceil(h));
        if(st>=end)return;
        const m=(g-a)/(h-b),k=(i-c)/(h-b);
        const u=d-a-m*(e-b);
        if(Math.abs(u)<1e-8)return;
        const slope=(f-c-k*(e-b))/u,inc=(e===b?0:(d-a)/(e-b)),out=(h===e?0:(g-d)/(h-e));
        const z=this.z,attr=this.attr,norm=this.norm,w=this.w;
        for(let y=st;y<end;y++){
            const main=a+(y-b)*m,other=y<e?a+(y-b)*inc:d+(y-e)*out;
            let x=Math.max(0,Math.ceil(Math.min(main,other)));
            const limit=Math.min(w,Math.ceil(Math.max(main,other)));
            if(x>=limit)continue;
            let depth=c+(y-b)*k+(x-main)*slope;
            const last=y*w+limit;
            for(let t=y*w+x;t<last;t++,depth+=slope){
                if(depth<=z[t])continue;
                z[t]=depth;
                if(!this.cast){attr[t]=ink;norm[t]=normal}
            }
        }
    }
    crossing(x,y,z,u,v,w,a,b,c,near,focal,ink,normal,bias){
        // Clip the actual triangle in view space. The camera can cross
        // large ground polygons when walking; discarding them opens holes.
        let s=this.edge,j=0,p=this.clip;
        s[0]=s[9]=x;s[1]=s[10]=y;s[2]=s[11]=z;
        s[3]=u;s[4]=v;s[5]=w;s[6]=a;s[7]=b;s[8]=c;
        for(let i=0;i<9;i+=3){
            const inside=s[i+2]>=near;
            if(inside){p[j++]=s[i];p[j++]=s[i+1];p[j++]=s[i+2]}
            if(inside!==(s[i+5]>=near)){
                const q=(near-s[i+2])/(s[i+5]-s[i+2]);
                p[j++]=mix(s[i],s[i+3],q);p[j++]=mix(s[i+1],s[i+4],q);p[j++]=near;
            }
        }
        for(let i=0;i<j;i+=3){
            const d=1/p[i+2];
            p[i]=(this.w-1)*.5+focal*p[i]*d;p[i+1]=(this.h-1)*.5-focal*p[i+1]*d;p[i+2]=d+bias;
        }
        for(let i=6;i<j;i+=3)this.fill(p[0],p[1],p[2],p[i-3],p[i-2],p[i-1],p[i],p[i+1],p[i+2],ink,normal);
    }
    triangles(v,ix,pos,start,len,labels,bias,projection){
        const cast=this.cast;
        const near=projection.near,focal=projection.focal;
        const X=(this.w-1)*.5,Y=(this.h-1)*.5;
        const xx=projection.halfX,yy=projection.halfY;
        const m=pos[0],n=pos[1],o=pos[2],p=pos[3],q=pos[4],r=pos[5],s=pos[6],t=pos[7],
              u=pos[8],w=pos[9],g=pos[10],h=pos[11];
        for(let j=start;j<start+len;j+=3){
            const i=ix[j]*4,k=ix[j+1]*4,l=ix[j+2]*4;
            let x=v[i],y=v[i+1],z=v[i+2];
            const ax=x*m+y*n+z*o+p,ay=x*q+y*r+z*s+t,az=x*u+y*w+z*g+h;
            x=v[k];y=v[k+1];z=v[k+2];
            const bx=x*m+y*n+z*o+p,by=x*q+y*r+z*s+t,bz=x*u+y*w+z*g+h;
            x=v[l];y=v[l+1];z=v[l+2];
            const cx=x*m+y*n+z*o+p,cy=x*q+y*r+z*s+t,cz=x*u+y*w+z*g+h;
            if(cast){
                if(Math.min(ax,bx,cx)>xx||Math.max(ax,bx,cx)<-xx||
                  Math.min(ay,by,cy)>yy||Math.max(ay,by,cy)<-yy)continue;
                this.fill(X+ax*focal,Y-ay*focal,az+2048,X+bx*focal,Y-by*focal,bz+2048,
                          X+cx*focal,Y-cy*focal,cz+2048,0,0);
                continue;
            }
            if(az<near&&bz<near&&cz<near)continue;
            if((ax>az*xx&&bx>bz*xx&&cx>cz*xx)||(ax<-az*xx&&bx<-bz*xx&&cx<-cz*xx)||
               (ay>az*yy&&by>bz*yy&&cy>cz*yy)||(ay<-az*yy&&by<-bz*yy&&cy<-cz*yy))continue;
            const x1=bx-ax,y1=by-ay,z1=bz-az,x2=cx-ax,y2=cy-ay,z2=cz-az;
            const nx=y1*z2-z1*y2,ny=z1*x2-x1*z2,nz=x1*y2-y1*x2;
            const mag=nx*nx+ny*ny+nz*nz;
            if(mag<1e-22)continue;
            const scale=(nx*ax+ny*ay+nz*az>0?-510:510)/Math.sqrt(mag);
            const normal=((nx*scale+512.5)|0)|(((ny*scale+512.5)|0)<<10)|(((nz*scale+512.5)|0)<<20);
            const ink=labels|v[i+3];
            if(az<near||bz<near||cz<near){
                this.crossing(ax,ay,az,bx,by,bz,cx,cy,cz,near,focal,ink,normal,bias);
                continue;
            }
            const da=1/az,db=1/bz,dc=1/cz;
            const a=X+focal*ax*da,b=Y-focal*ay*da,c=X+focal*bx*db,d=Y-focal*by*db;
            const e=X+focal*cx*dc,f=Y-focal*cy*dc;
            if(Math.ceil(Math.min(a,c,e))>Math.max(a,c,e)||Math.ceil(Math.min(b,d,f))>Math.max(b,d,f))continue;
            this.fill(a,b,da+bias,c,d,db+bias,e,f,dc+bias,ink,normal);
        }
    }
}

class SoftCampus{
    constructor(canvas,data){
        this.cpu=true;
        this.canvas=canvas;
        this.screen=canvas.getContext('2d',{alpha:false,willReadFrequently:false});
        if(!this.screen)throw Error('浏览器未启用画布绘制');
        this.palette=data.palette;this.lamp=data.lamp;
        this.static=data.mesh;this.moving=data.moving;
        this.nearby=new Uint8Array(data.owner.length);
        this.used=new Float32Array((data.owner.length+data.moving.length)*16);
        this.master=new Float32Array(data.owner.length*16);
        this.bbox=new Float32Array(data.owner.length*6);
        for(const m of this.static)for(let j=m.at;j<m.at+m.instances;j++)
            decodeInstance(this.master,j*16,m,data.transforms,j*12,data.owner[j],j,this.bbox,j*6);
        this.extra=new Map();
        let first=data.vertices.length/4;
        for(let i=0;i<data.extra.length;i++){
            let {vertex,ix}=data.extra[i];
            for(let j=0;j<ix.length;j++)ix[j]-=first;
            this.extra.set(data.moving[i].begin,{vertex,ix});
            first+=vertex.length/4;
        }
        if(first!==data.vcount)throw Error('动态几何不完整');
        this.simple=movingIndices(data);
        this.initial=data.icount;
        this.vertices=data.vertices;this.index=data.indices;
        data.extra=data.vertices=data.indices=data.transforms=null;
        this.counter=0;this.stats={};
    }
    queued(){return false}
    check(){
        if(this.screen.isContextLost?.())throw Error('画布资源不足');
    }
    pick(x,y){
        const b=this.view;
        if(!b)return -1;
        const r=this.canvas.getBoundingClientRect();
        const i=range(Math.floor((x-r.left)*b.w/r.width),0,b.w-1);
        const j=range(Math.floor((y-r.top)*b.h/r.height),0,b.h-1);
        return ((b.attr[i+b.w*j]>>>16)&255)-2;
    }
    raster(calls,count){
        const view=this.projection,axes=[view.right,view.up,view.dir],origin=view.p;
        const draw=this.pass,pose=new Float64Array(12),m=this.used;
        let faces=0;
        for(let z=0;z<calls.length;z++){
            let [start,offset,n,num]=calls[z];
            offset>>>=2;
            let points=this.vertices,ix=this.index;
            if(offset>=this.initial){ix=this.simple;offset-=this.initial}
            else if(offset>=ix.length){
                const extra=this.extra.get(offset);
                points=extra.vertex;ix=extra.ix;offset=0;
            }
            for(let j=start;j<start+num;j++){
                const k=j*16;
                for(let d=0;d<3;d++){
                    const a=axes[d];
                    for(let c=0;c<4;c++)
                        pose[4*d+c]=a[0]*m[k+c]+a[1]*m[k+4+c]+a[2]*m[k+8+c];
                    pose[4*d+3]-=dot(a,origin);
                }
                const labels=(m[k+12]<<16)|(m[k+13]<<24)|((m[k+15]*16|0)<<28);
                draw.triangles(points,ix,pose,offset,n,labels,m[k+14]*2e-7,view);
            }
            faces+=n*num/3;
        }
        return {faces,instances:count,batches:calls.length};
    }
    geometry(...params){return Engine.prototype.drawGeometry.call(this,...params)}
    lighting(v,light,target,frame,active){
        const data=lights[light],sun=unit3(data.direction);
        let center=target||plus(v.p,times(v.dir,20));
        const dist=norm3(minus(center,v.p));
        let r=dist<90?59:dist<200?128:dist<360?231:555;
        const old=this.shadow,tick=lightTime(frame);
        if(old&&light===old.light){
            if(active&&closedArts(old.tick)===closedArts(tick)&&windowBay(old.tick)===windowBay(tick))return old;
            if(old.r===r&&norm3(minus(center,old.center))<r*.24&&tick===old.tick)return old;
        }
        const size=r>300?1792:1360;
        const view=lightView(center,r,sun);
        const planes=[];
        for(const a of [view.side,view.up])for(const s of [-1,1])planes.push(plane(times(a,s),center,r));
        this.projection={right:view.side,up:view.up,dir:sun,p:center,halfX:r,halfY:r,focal:size/(2*r)};
        const field=this.field?.w===size?this.field:new FilmSurface(size,size,true);
        this.field=this.pass=field;field.z.fill(0);
        this.geometry(planes,v.p,tick,r<220?.69:0,active);
        this.shadow={light,sun,center,r,tick,size,right:view.side,up:view.up,
                     z:field.z,focal:this.projection.focal,scale:2*r/size};
        return this.shadow;
    }
    render(v,{frame=-1,light=0,target=null,selection=0,active=false,exposure=1}){
        const start=performance.now(),c=this.canvas;
        const scale=Math.min(active?.83:1.25,Math.sqrt((active?148000:1152000)/Math.max(1,c.clientWidth*c.clientHeight)));
        const w=Math.max(2,Math.round(c.clientWidth*scale)),h=Math.max(2,Math.round(c.clientHeight*scale));
        if(c.width!==w||c.height!==h){c.width=w;c.height=h}
        if(this.view?.w!==w||this.view?.h!==h)this.view=new FilmSurface(w,h,false);
        const shadow=this.lighting(v,light,target,frame,active);
        const depthDone=performance.now(),focal=w/(2*v.nx);
        this.projection={...v,near:-v.projection[3]/(1+v.projection[2]),halfX:v.nx,halfY:v.ny,focal};
        this.pass=this.view;
        this.view.z.fill(0);this.view.attr.fill(0);
        const power=active?0:range(Math.sqrt(v.lens/26),.85,1.72);
        this.stats=this.geometry(v.planes,v.p,frame,power,active);
        const surfaces=performance.now();
        this.light(v,lights[light],shadow,frame,selection,exposure,active);
        this.screen.putImageData(this.view.image,0,0);
        this.counter++;
        this.stats.ms=[depthDone-start,surfaces-depthDone,performance.now()-surfaces].map(Math.round);
        this.stats.backend='software';
    }

    light(view,s,shadow,frame,selection,exposure,quick){
        const {w,h,z,attr,norm,image}=this.view;
        const out=image.data,swatch=this.palette,sun=shadow.sun,bulb=this.lamp;
        const {p,right,up,dir,nx,ny}=view;
        const {focal,scale,center,size}=shadow,sx=shadow.right,sy=shadow.up,depth=shadow.z;
        const gain=s.gain*exposure;
        const on=frame>=bulb.start&&frame<bulb.stop?cubic((frame-bulb.start-21)/38):0;
        const slide=cubic((frame-bulb.change-28)/28);
        const air=shadow.light===2?[.806,.735,.64]:[.69,.75,.79];
        const q=bulb.mat;
        const ceiling=(x,y)=>x<0?0:x>y?y:x;
        const response=k=>{const a=Math.sqrt(k/(.91+k));return (a*(1.185-.11*a)*gain-.39)*1.092+.392};
        const compare=(j,gap)=>depth[j]>gap?0:1;
        for(let j=0;j<h;j++){
            const by=1-(j+.5)*2/h,y=by*ny;
            for(let i=0;i<w;i++){
                const bx=(i+.5)*2/w-1,x=bx*nx;
                const u=dir[0]+x*right[0]+y*up[0],v=dir[1]+x*right[1]+y*up[1],d=dir[2]+y*up[2];
                const length=Math.sqrt(1+x*x+y*y);
                const a=j*w+i,o=4*a;
                let R,G,B;
                if(z[a]===0){
                    const t=cubic(.075+1.47*d/length),mu=sat((u*sun[0]+v*sun[1]+d*sun[2])/length);
                    const flare=.025/(1.031-mu)+.015/(1.008-mu);
                    R=.918-.407*t+flare;G=.911-.21*t+flare*.765;B=.851-.027*t+flare*.41;
                    if(shadow.light===2){R+=.07;G=G*.885;B=B*.853}
                }else{
                    const t=1/z[a],r=t*length,tag=attr[a],orientation=norm[a];
                    const ax=((orientation&1023)-512)/510,ay=(((orientation>>>10)&1023)-512)/510,
                          az=((orientation>>>20)-512)/510;
                    const A=right[0]*ax+up[0]*ay+dir[0]*az,
                          C=right[1]*ax+up[1]*ay+dir[1]*az,D=up[2]*ay+dir[2]*az;
                    const cosine=A*sun[0]+C*sun[1]+D*sun[2];
                    const id=(tag>>>16)&255,kind=(tag>>>24)&15,tint=(tag>>>28)/15;
                    const paint=swatch[tag&65535],mat=paint[3]|0;
                    const plant=mat===1||mat===18||(kind===2&&mat!==17&&mat!==22);
                    const X=p[0]+u*t,Y=p[1]+v*t,Z=p[2]+d*t;
                    const ex=X-center[0],ey=Y-center[1],ez=Z-center[2];
                    const fx=(sx[0]*ex+sx[1]*ey)*focal+(size-1)*.5;
                    const fy=(size-1)*.5-(sy[0]*ex+sy[1]*ey+sy[2]*ez)*focal;
                    let light=1;
                    if(fx>=0&&fy>=0&&fx<size-1&&fy<size-1){
                        const px=fx|0,py=fy|0,k=py*size+px;
                        const gap=2048+ex*sun[0]+ey*sun[1]+ez*sun[2]+.021+scale*(.45+1.32*(1-Math.abs(cosine)));
                        light=mix(mix(compare(k,gap),compare(k+1,gap),fx-px),
                                  mix(compare(k+size,gap),compare(k+size+1,gap),fx-px),fy-py);
                    }
                    const incidence=sat(-(ax*x+ay*y+az)/length);
                    let glint=1-incidence;glint*=glint;glint*=glint;
                    let sky=.38+.42*(.645+.355*D);
                    const direct=1.27*(plant?.12+.88*sat(cosine):sat(cosine))*light;
                    let l=paint[0],m=paint[1],n=paint[2];
                    let h0=Math.abs(D)>.59?X:Math.abs(A)>.707?Y:X,h1=Math.abs(D)>.59?Y:Z;
                    if(plant){
                        const lift=quick?1:.73+.39*banks(X*1.36+Y*.49,Z*1.54)+.24*banks(X*3.85+Z,Y*3.85+Z);
                        l*=lift*(.84+.313*tint);m*=lift*(.95+.065*tint);n*=lift*(.948-.182*tint);
                    }else if(!quick&&r<180){
                        if(mat===5||mat===13||mat===10||mat===11){
                            const k=.788+.276*banks(X*.44,Y*.44)+.16*banks(X*3.62,Y*3.62);
                            l*=k;m*=k;n*=k*(mat===5?.856:1);
                        }else if(mat===17||mat===22){
                            const stripes=banks(h0*7,h1*1.64),k=.72+.48*stripes;
                            const stain=mat===22?cubic((banks(h0*1.84,h1*1.84)+.44*banks(h0*4.87,h1*4.87)-.808)*45):0;
                            l*=k*(1-.3*stain);m*=k*(1-.39*stain);n*=k*(1-.47*stain);
                        }else if((mat===3||mat===9||mat===12||mat===24)&&r<40){
                            const yp=h1*11.4,row=Math.floor(yp),xp=h0*3.77+.5*(row&1),col=Math.floor(xp);
                            const seam=Math.min(yp-row,row+1-yp,2*(xp-col),2*(col+1-xp))<.057?.041:0;
                            const mixin=1-cubic((r-10)/28),k=1+mixin*.24*(gridNoise(col,row)-.5);
                            l=l*k+seam*mixin;m=m*k+seam*mixin;n=n*k+seam*mixin;
                        }
                    }
                    R=l*(s.sky[0]*sky+s.sun[0]*direct);G=m*(s.sky[1]*sky+s.sun[1]*direct);B=n*(s.sky[2]*sky+s.sun[2]*direct);
                    if(plant){
                        const k=light*(.19+.44*sat(-cosine));
                        R+=1.22*l*k+.082*glint*light;G+=.92*m*k+.055*glint*light;B+=.49*n*k+.02*glint*light;
                    }else if(mat===45){
                        const q=sat(.26+.87*(d/length+2*D*incidence)),k=.038*glint;
                        R=.021+.148*q+k;G=.029+.188*q+k;B=.028+.215*q+k;
                    }else if(mat===46){
                        const q=cubic(.5+.5*(.145076215*(X-60.890148)-.989420474*(Y+38.863121)));
                        R=.143-.106*q+.026*R;G=.019-.007*q+.026*G;B=.027+.065*q+.026*B;
                    }else if(mat===48||mat===49){
                        R=.654*l+.167*R;G=.654*m+.167*G;B=.654*n+.167*B;
                    }else if(mat===2||mat===19||mat===27){
                        const q=sat(.26+.87*(d/length+2*D*incidence)),k=.25+.54*glint;
                        R=mix(R,.042+.478*q,k);G=mix(G,.063+.631*q,k);B=mix(B,.055+.725*q,k);
                    }else if(mat===8){R+=1.46*l;G+=1.46*m;B+=1.46*n}
                    else if(mat===13){
                        const k=(quick?.5:cubic((banks(X*.184,Y*.184)-.407)*3.5))*(.28+.88*glint)*(.518+.32*light);
                        R+=.087*k;G+=.14*k;B+=.196*k;
                    }
                    if(kind===5){
                        const neutral=.25*R+.65*G+.1*B;
                        R=.87*mix(R,neutral,.35);G=.944*mix(G,neutral,.35);B=mix(B,neutral,.35);
                    }
                    if(on>0){
                        if(kind===4){
                            const qx=q[0]*X+q[4]*Y+q[8]*Z+q[12],qy=q[1]*X+q[5]*Y+q[9]*Z+q[13];
                            const u=.5+qx/.955,v=.5-qy/.955;
                            const index=3*(ceiling(Math.floor(v*bulb.h),bulb.h-1)*bulb.w+ceiling(Math.floor(u*bulb.w),bulb.w-1));
                            const other=index+bulb.w*bulb.h*3;
                            const level=u<0||v<0||u>1||v>1?0:(1-.54*(qx*qx+qy*qy))*1.11/65025;
                            const rgb=bulb.picture;
                            R=mix(R,.036*R+level*mix(rgb[index]**2,rgb[other]**2,slide),on);
                            G=mix(G,.036*G+level*mix(rgb[index+1]**2,rgb[other+1]**2,slide),on);
                            B=mix(B,.036*B+level*mix(rgb[index+2]**2,rgb[other+2]**2,slide),on);
                        }else if(kind===7){
                            R*=1-.497*on;G*=1-.537*on;B*=1-.512*on;
                        }
                    }
                    const haze=1-Math.exp(-s.air*Math.max(0,r-.54*Math.max(0,p[2]-Z))*(kind===5?.00134:.00072));
                    const lit=id===selection?1.067:1;
                    let shade=1;
                    if(!quick&&i>4&&i<w-5&&j>4&&j<h-5&&r<480){
                        const step=1/(.48+.008*r);
                        for(let b=0;b<4;b++){
                            const offset=b===0?3:b===1?3*w:b===2?4*w+3:4*w-3;
                            const x=(t-1/z[a+offset])*step,y=(t-1/z[a-offset])*step;
                            if(x>-3&&x<3&&y>-3&&y<3)shade-=.055*sat(Math.min(1,x)+Math.min(1,y)-.03);
                        }
                    }
                    R=response(mix(R,air[0],haze)*lit)*shade;
                    G=response(mix(G,air[1],haze)*lit)*shade;
                    B=response(mix(B,air[2],haze)*lit)*shade;
                }
                const vignette=255*(1-.064*(bx*bx+by*by));
                out[o]=R*vignette;out[o+1]=G*vignette;out[o+2]=B*vignette;out[o+3]=255;
            }
        }
    }
}
