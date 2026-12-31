// Orthogonal white planes at known coordinates. No screenshot fixture.
// Exercise perspective shift and both WebGL 2 multisample paths.
'use strict';
const {chromium}=require('playwright');
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const out=process.argv[2];

function run(aa){
  const canvas=document.createElement('canvas');
  const w=canvas.width=512,h=canvas.height=320;
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:aa});
  if(!gl)throw Error('no webgl');
  const samples=gl.getParameter(gl.SAMPLES);
  const contact=new ContactPass(gl,samples);
  const vp=shaderPipeline(gl,`#version 300 es
    layout(location=0) in vec3 at;
    uniform mat4 m;
    void main(){gl_Position=m*vec4(at,1.);}`,
    `#version 300 es
    precision highp float;
    out vec4 col;
    void main(){col=vec4(.80,.80,.80,1.);}`);
  const vertices=[];
  function rect(a,b,c,d){vertices.push(...a,...b,...c,...a,...c,...d);}
  rect([-6,-1,0],[6,-1,0],[6,3,0],[-6,3,0]);
  rect([-6,3,0],[6,3,0],[6,3,5],[-6,3,5]);
  const vao=gl.createVertexArray();
  gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);
  gl.clearColor(.8,.8,.8,1.);gl.enable(gl.DEPTH_TEST);
  const docs=[];
  for(const offset of [[0,0],[.085,.04],[-.078,-.045]]){
    const view=frameBasis({eye:[0,0,1.45],target:[0,3,0],lens:22,offset},w/h);
    if(!contact.begin(w,h))throw Error('contact target '+contact.failed);
    gl.clear(gl.DEPTH_BUFFER_BIT|gl.COLOR_BUFFER_BIT);
    gl.bindVertexArray(vao);gl.useProgram(vp.program);
    gl.uniformMatrix4fv(vp.loc.m,false,view.mat);
    gl.drawArrays(gl.TRIANGLES,0,vertices.length/3);
    contact.finish(view);
    const err=gl.getError();
    if(err!==gl.NO_ERROR)throw Error('WebGL '+err);
    const pixels=new Uint8Array(w*h*4);
    gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    const y=Math.round((.5+.5*view.oy)*h),sums=[];
    for(let j=0;j<h;j++){
      let sum=0;
      for(let i=72;i<w-72;i++)sum+=pixels[(j*w+i)*4];
      sums.push(sum/(w-144));
    }
    const min=Math.min(...sums),row=sums.indexOf(min);
    const flat=sums.filter((_,j)=>Math.abs(y-j)>=89);
    docs.push({offset,samples,min,row,y,flat:[Math.min(...flat),Math.max(...flat)],
      img:canvas.toDataURL('image/png')});
  }
  contact.dispose();return docs;
}

async function test(){
  fs.mkdirSync(out);
  const files=['reflection.js','draw.js','ambient.js'];
  const script=files.map(f=>fs.readFileSync(path.join(__dirname,f),'utf8')).join('\n');
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME,
    args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage',
          '--disable-background-networking']});
  try{
    const results=[];
    for(const aa of [false,true]){
      const page=await browser.newPage({offline:true,serviceWorkers:'block'});
      await page.addScriptTag({content:script});
      const records=await page.evaluate(run,aa);
      for(const [i,r] of records.entries()){
        const file=path.join(out,'corner-'+Number(aa)+'-'+i+'.png');
        fs.writeFileSync(file,Buffer.from(r.img.split(',')[1],'base64'),{flag:'wx'});
        delete r.img;
        console.log(aa,r);
        assert.ok(r.min>95&&r.min<188&&Math.abs(r.row-r.y)<=5,'wrong crease position');
        assert.ok(r.flat[0]>=201&&r.flat[1]<=205,'uniform face not flat');
        assert.equal(r.samples>1,aa);
        results.push(r);
      }
      await page.close();
    }
    fs.writeFileSync(path.join(out,'calibration.json'),JSON.stringify(results,null,2),{flag:'wx'});
  }finally{await browser.close();}
}
test().catch(err=>{console.error(err);process.exitCode=1;});
