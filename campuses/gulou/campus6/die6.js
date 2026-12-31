/* Decode the dated stone once for the viewer or write a portable, binary glTF.
   Grid rows run bottom to top. Coordinates in metres, +X right, +Y up, +Z
   toward the lens. The original placement in Blender travels with the node.
   The normal map is OpenGL. The explicit bitangent points up the date. */
'use strict'
const Inscription=(()=>{
 const U8=Uint8Array,U32=Uint32Array,F32=Float32Array
 const check=(x,why)=>{if(!x)throw Error(why)}
 function mesh(info,packed){
   const [nx,ny]=info.grid,[w,h]=info.scale_m
   const count=nx*ny,panels=(nx-1)*(ny-1)
   check(nx===1031&&ny===293&&packed.length===2*count+Math.ceil(panels/8),'Inconsistent plate')
   const bits=packed.subarray(2*count)
   const p=new F32(count*3),n=new F32(count*3),t=new F32(count*4),uv=new F32(count*2)
   const i=new U32(panels*6)
   let k=0
   for(let y=0;y<ny;y++){
     let raw=0
     for(let x=0;x<nx;x++,k++){
       const u=x/(nx-1),v=y/(ny-1)
       raw=(raw+(packed[2*k]|packed[2*k+1]<<8))&65535
       p[3*k]=(u-.5)*w;p[3*k+1]=(v-.5)*h;p[3*k+2]=-(raw+info.origin_um)*1e-6
       uv[2*k]=u;uv[2*k+1]=1-v
     }
   }
   // Smooth quads with angle-weighted Newell normals. Corners on the
   // rim do not smooth into the side wall. Retain both original diagonals.
   const dx=w/(nx-1),dy=h/(ny-1),base=dx*dy
   let cell=0,j=0,main=0
   for(let y=0;y<ny-1;y++)for(let x=0;x<nx-1;x++,cell++){
     const a=y*nx+x,b=a+1,c=b+nx,d=a+nx
     const split=(bits[cell>>3]>>(cell&7))&1
     main+=split
     i[j++]=a;i[j++]=b;i[j++]=split?c:d
     i[j++]=split?a:b;i[j++]=c;i[j++]=d
     const za=p[3*a+2],zb=p[3*b+2],zc=p[3*c+2],zd=p[3*d+2]
     const xx=(za+zd-zb-zc)*dy,yy=(za+zb-zd-zc)*dx,zz=2*base
     const length=Math.sqrt(xx*xx+yy*yy+zz*zz)
     const corner=(l,m,r)=>{
       const cos=m*r/Math.sqrt((dx*dx+m*m)*(dy*dy+r*r))
       const wt=Math.acos(Math.min(1,Math.max(-1,cos)))/length
       n[3*l]+=xx*wt;n[3*l+1]+=yy*wt;n[3*l+2]+=zz*wt
     }
     corner(a,zb-za,zd-za);corner(b,za-zb,zc-zb)
     corner(c,zd-zc,zb-zc);corner(d,zc-zd,za-zd)
   }
   check(main===info.diagonals&&j===i.length,'Unexpected diagonal')
   for(k=0;k<count;k++){
     const x=n[3*k],y=n[3*k+1],z=n[3*k+2]
     const len=Math.sqrt(x*x+y*y+z*z),side=Math.sqrt(x*x+z*z)
     check(z>0&&len>0,'Check normals')
     n[3*k]=x/len;n[3*k+1]=y/len;n[3*k+2]=z/len
     t[4*k]=z/side;t[4*k+2]=-x/side;t[4*k+3]=1
   }
   // Split the four sides at each turn, copying the front coordinates
   // bit-for-bit. A planar rear fan has no collinear faces.
   const rim=[]
   for(let x=0;x<nx-1;x++)rim.push(x)
   for(let y=0;y<ny-1;y++)rim.push(y*nx+nx-1)
   for(let x=nx-1;x>0;x--)rim.push((ny-1)*nx+x)
   for(let y=ny-1;y>0;y--)rim.push(y*nx)
   const last=rim.length,centre=5*last,end=-info.rear_y_m
   const pos=new F32(3*(centre+1)),norm=new F32(pos.length),idx=new U32(last*9)
   const place=(q,s,X,Y,back=false)=>{
     pos[3*q]=p[3*s];pos[3*q+1]=p[3*s+1];pos[3*q+2]=back?end:p[3*s+2]
     norm[3*q]=X;norm[3*q+1]=Y
   }
   for(let a=0;a<last;a++){
     const b=(a+1)%last,from=rim[a],to=rim[b]
     const X=Math.sign(p[3*to+1]-p[3*from+1]),Y=Math.sign(p[3*from]-p[3*to])
     const s=4*a,r=4*last
     place(s,from,X,Y);place(s+1,to,X,Y)
     place(s+2,from,X,Y,true);place(s+3,to,X,Y,true)
     place(r+a,from,0,0,true);norm[3*(r+a)+2]=-1
     idx.set([s+1,s,s+2, s+1,s+2,s+3, r+b,r+a,centre],9*a)
   }
   pos[centre*3+2]=end;norm[centre*3+2]=-1
   return [{p,n,t,uv,i},{p:pos,n:norm,i:idx}]
 }
 function glb(info,parts,textures){
   const tags=['Albedo','Occlusion Roughness Metallic','Tangent +Y']
   const data=[],views=[],acc=[]
   let used=0
   function pack(a,target){
     const u=new U8(a.buffer,a.byteOffset,a.byteLength)
     data.push([u,used])
     const k=views.push({buffer:0,byteOffset:used,byteLength:u.byteLength,target})-1
     used+=(u.byteLength+3)&~3
     return k
   }
   function add(a,d,bounds=false){
     const b={bufferView:pack(a,d===1?34963:34962),componentType:d===1?5125:5126,count:a.length/d,type:['','SCALAR','VEC2','VEC3','VEC4'][d]}
     if(bounds){
       b.min=[Infinity,Infinity,Infinity];b.max=[-Infinity,-Infinity,-Infinity]
       for(let j=0;j<a.length;j++){
         const s=j%3
         b.min[s]=Math.min(b.min[s],a[j]);b.max[s]=Math.max(b.max[s],a[j])
       }
     }
     return acc.push(b)-1
   }
   const prim=parts.map(({p,n,t,uv,i},material)=>{
     const attr={POSITION:add(p,3,true),NORMAL:add(n,3)}
     if(t)attr.TANGENT=add(t,4)
     if(uv)attr.TEXCOORD_0=add(uv,2)
     return {attributes:attr,indices:add(i,1),material}
   })
   const images=textures.map((bin,k)=>({name:tags[k],mimeType:'image/png',bufferView:pack(bin)}))
   const name='gulou_bld_north_1919'
   const doc={
     asset:{version:'2.0',generator:'NJU-3D / Gulou 06 / Die'},
     scene:0,scenes:[{name:'Gulou | North 1919',nodes:[0]}],
     nodes:[{name,mesh:0,extras:{
       campus:'gulou',datum:'Model only, unverified in the field. Grid origin on face centre.',
       local_axes:'glTF x,y,z to Blender stone x+0.603,-z,y+0.015. Then apply rows below.',
       site_matrix_rows:info.local_to_campus,metres:true,source_sha256:info.blend,
       bake_sha256:info.sha256,bake_texture:info.texture
     }}],
     meshes:[{name:name+'_relief',primitives:prim}],
     materials:[
       {name:'gulou_mat_1919_carved',pbrMetallicRoughness:{baseColorTexture:{index:0},
         metallicRoughnessTexture:{index:1},metallicFactor:0,roughnessFactor:1},
         occlusionTexture:{index:1},normalTexture:{index:2}},
       {name:'gulou_mat_1919_return',pbrMetallicRoughness:{baseColorFactor:[.317,.292,.259,1],metallicFactor:0,roughnessFactor:.751}}
     ],
     samplers:[{magFilter:9729,minFilter:9987,wrapS:33071,wrapT:33071}],
     textures:images.map((im,k)=>({sampler:0,source:k})),images,accessors:acc,bufferViews:views,buffers:[{byteLength:used}]
   }
   const json=new TextEncoder().encode(JSON.stringify(doc)),h=(json.length+3)&~3
   const file=new U8(28+h+used),dv=new DataView(file.buffer)
   const word=(p,n)=>dv.setUint32(p,n,true)
   word(0,0x46546c67);word(4,2);word(8,file.length);word(12,h);word(16,0x4e4f534a)
   file.fill(32,20,20+h);file.set(json,20)
   word(20+h,used);word(24+h,0x004e4942)
   for(const [buf,pos] of data)file.set(buf,28+h+pos)
   return file
 }
 return {mesh,glb}
})()
if(typeof module!=='undefined'&&module.exports)module.exports=Inscription
