// A display-only model of the sky and the light around four kinds of lamp.
// The field is a diffuse approximation on a 2 m grid. No shadow tests are
// done for the lamp heads. It does not change the export or the walk mesh.
function prepareSky(g,link,parts) {
 const sky=link('haze','horizon');
 const dots=link('halo','pole');
 const scale=2,cols=1024,rows=1152,west=-1160,near=-1560;
 const texture=g.createTexture(), field=new Uint8Array(cols*rows*2);
 // The four small uplights survive the reduction as their housings.
 // Recover the row from those housings in world metres. The orientation of
 // a spotlight comes from the row, not a constant in the camera's frame.
 function uplights(){
   const bed=parts.find(m=>m.name.endsWith('_xl_EntranceBorders'));
   if(!bed||bed.instances!==1||bed.xyz.size!==96)return [];
   const a=bed.matrices;
   const v=new Float32Array(bed.xyz.data.buffer,bed.xyz.data.byteOffset,bed.xyz.size*3);
   const xyz=[];
   for(let i=0;i<v.length;i+=3){
     xyz.push([0,1,2].map(k=>a[k+12]+a[k]*v[i]+a[k+4]*v[i+1]+a[k+8]*v[i+2]))
   }
   xyz.sort((a,b)=>a[0]-b[0]);
   const lights=[];
   for(let i=0;i<4;i++){
     const pts=xyz.slice(i*24,i*24+24),p=mul(pts.reduce(add),1/24);
     if(pts.some(q=>Math.hypot(...sub(p,q))>.6))return [];
     lights.push(p)
   }
   return lights
 }
 const south=uplights(),poles=[];
 C.dataset.uplights=south.length;
 for(const m of parts){
   if(!m.lamp)continue;
   const min=m.local.min,max=m.local.max;
   const x=.5*(min[0]+max[0]),y=max[1]-.15,z=.5*(min[2]+max[2]);
   const power=max[1]>8?1.:max[1]>5?.83:.58;
   const r=5.5+.62*y;
   for(let i=0;i<m.matrices.length;i+=16){
     const a=m.matrices;
     const at=k=>a[i+12+k]+x*a[i+k]+y*a[i+4+k]+z*a[i+8+k];
     const e=at(0),h=at(1),s=at(2);
     poles.push(e,h,s,power);
     const col=(e-west)/scale-.5,row=(s-near)/scale-.5;
     const hr=clamp((h+10)/110,0,1);
     for(let v=Math.ceil(row-r/scale);v<=row+r/scale;v++){
       for(let u=Math.ceil(col-r/scale);u<=col+r/scale;u++){
         if(u<0||v<0||u>=cols||v>=rows)continue;
         const w=Math.max(0,1.-((u-col)**2+(v-row)**2)*(scale/r)**2);
         const strength=Math.round(power*w*w*255);
         const j=(v*cols+u)*2;
         if(field[j]<strength){field[j]=strength;field[j+1]=Math.round(hr*strength)}
       }
     }
   }
 }
 g.activeTexture(g.TEXTURE1);g.bindTexture(g.TEXTURE_2D,texture);
 g.texImage2D(g.TEXTURE_2D,0,g.RG8,cols,rows,0,g.RG,g.UNSIGNED_BYTE,field);
 for(const [k,v]of [[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_MIN_FILTER,g.LINEAR],
                     [g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])
   g.texParameteri(g.TEXTURE_2D,k,v);
 g.activeTexture(g.TEXTURE0);
 const points=g.createVertexArray();
 g.bindVertexArray(points);
 const lamps=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,lamps);
 g.bufferData(g.ARRAY_BUFFER,new Float32Array(poles),g.STATIC_DRAW);
 g.enableVertexAttribArray(0);g.vertexAttribPointer(0,4,g.FLOAT,false,0,0);g.bindVertexArray(null);
 C.dataset.lamps=poles.length/4;
 function environment(dir,mist){
   const t=clamp((dir[1]+.149)/.281,0,1);
   const blue=clamp((dir[1]-.041)/.486,0,1);
   const colour=([x,y,z],[a,b,c],r)=>[x+(a-x)*r,y+(b-y)*r,z+(c-z)*r];
   let zenith=colour([.095,.149,.251],[.294,.49,.697],t);
   let low=colour([.222,.249,.373],[.98,.723,.56],t);
   low=colour(low,[.832,.891,.887],blue);
   zenith=colour(zenith,[.203,.453,.731],blue);
   if(mist){
     low=colour(low,[.848,.843,.784],.28*t);zenith=colour(zenith,low,.48)
   }
   return {low,zenith,dusk:1.-clamp((dir[1]+.037)/.184,0,1)}
 }
 function paint({low,zenith,dusk},dir,front,aspect,fov,hour,mist,camera,eye,cut,range){
   g.depthMask(false);g.useProgram(sky.program);
   const x=norm(cross(front,up)),y=cross(x,front),r=Math.tan(tau*.5*fov);
   const a=sky.uniform;
   g.uniform3fv(a('rightRay'),mul(x,r*aspect));
   g.uniform3fv(a('topRay'),mul(y,r));
   g.uniform3fv(a('front'),front);g.uniform3fv(a('dir'),dir);
   g.uniform3fv(a('low'),low);g.uniform3fv(a('blue'),zenith);
   g.uniform1f(a('hour'),hour);g.uniform1f(a('mist'),mist?1.:0.);
   g.drawArrays(g.TRIANGLES,0,3);
   if(dusk>0&&poles.length&&cut>0){
     const u=dots.uniform;
     g.useProgram(dots.program);g.bindVertexArray(points);
     g.uniformMatrix4fv(u('vp'),false,transpose(camera));
     g.uniform3fv(u('eye'),eye);g.uniform1f(u('tint'),dusk);
     g.uniform1f(u('pixels'),C.height/r);g.uniform1f(u('limit'),cut);g.uniform1f(u('reach'),range);
     g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE);
     g.drawArrays(g.POINTS,0,poles.length/4);
     g.disable(g.BLEND);g.bindVertexArray(null)
   }
   g.depthMask(true)
 }
 function setup(u,{dusk,low},limit){
   g.uniform1i(u('illumination'),1);
   if(south.length===4){
     const [x,,z]=norm(sub(south[3],south[0]));
     for(let i=0;i<4;i++)g.uniform3fv(u('uplight['+i+']'),south[i]);
     g.uniform3fv(u('axis'),norm([z,.341,-x]))
   }else g.uniform3fv(u('axis'),[0,0,0]);
   g.uniform4f(u('rect'),west,near,scale*cols,scale*rows);
   g.uniform1f(u('lit'),dusk);g.uniform1f(u('airLimit'),limit);g.uniform3fv(u('edgeColour'),low)
 }
 return {paint,environment,setup}
}
