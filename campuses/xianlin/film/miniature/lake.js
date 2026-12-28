// A second, reflected camera for the Li Zhao basin and its western channel.
// Draw the same architecture, sunlight, tree LOD and sky into this target.
// Other water levels retain the general sky shader; never reflect a camera
// against the wrong elevation. This is a display effect, outside the GLB.
function lakeMirror(g){
 const h=-1.95;
 const fb=g.createFramebuffer();
 let ready=false,texture=null;
 const size=Math.min(832,g.getParameter(g.MAX_TEXTURE_SIZE));
 function allocate(){
   g.activeTexture(g.TEXTURE3);
   g.bindFramebuffer(g.FRAMEBUFFER,fb);
   texture=g.createTexture();
   g.bindTexture(g.TEXTURE_2D,texture);
   g.texStorage2D(g.TEXTURE_2D,1,g.RGBA8,size,size);
   for(const [key,value] of [[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_MIN_FILTER,g.LINEAR],
       [g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])
     g.texParameteri(g.TEXTURE_2D,key,value);
   g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,texture,0);
   const depth=g.createTexture();
   g.bindTexture(g.TEXTURE_2D,depth);
   g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,size,size);
   g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,depth,0);
   const ok=g.checkFramebufferStatus(g.FRAMEBUFFER)===g.FRAMEBUFFER_COMPLETE;
   g.bindFramebuffer(g.FRAMEBUFFER,null);
   g.bindTexture(g.TEXTURE_2D,null);
   g.activeTexture(g.TEXTURE0);
   if(!ok)throw Error('未能分配水面纹理。');
   ready=true
 }
 function sees(eye,camera,cut){
   if(eye[1]<h+.05||cut<h||eye[1]>117||Math.hypot(eye[0]-12,eye[2]-2)>218)return false;
   return clipPlanes(camera).every(([a,b,c,d])=>a*7+b*h+c*2+d+Math.abs(a)*130+Math.abs(c)*95>=-.016)
 }
 function begin(){
   if(!ready)allocate();
   g.activeTexture(g.TEXTURE3);g.bindTexture(g.TEXTURE_2D,null);g.activeTexture(g.TEXTURE0);
   g.bindFramebuffer(g.FRAMEBUFFER,fb);
   g.viewport(0,0,size,size);
   g.clearColor(.64,.79,.86,1.);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT)
 }
 function end(){
   g.bindFramebuffer(g.FRAMEBUFFER,null);
   g.activeTexture(g.TEXTURE3);g.bindTexture(g.TEXTURE_2D,texture);g.activeTexture(g.TEXTURE0)
 }
 return {h,sees,begin,end}
}
