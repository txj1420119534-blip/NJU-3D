// Baseline JFIF proof images, full-resolution colour (4:4:4).
// Build canonical Huffman codes from each plate's coefficient counts, so no
// image library, browser profiles or per-platform metadata affect the proof.
'use strict'
function jpeg444(width,height,pixels,quality=94) {
  if(width<1||height<1||width>16384||height>16384||pixels.length!==width*height*3||
     quality<12||quality>100)throw Error('JPEG parameters')
  const out=[]
  function word(x){out.push((x>>8)&255,x&255)}
  function marker(tag,b){out.push(255,tag);word(b.length+2);out.push(...b)}
  const zz=[0,1,8,16,9,2,3,10,17,24,32,25,18,11,4,5,
    12,19,26,33,40,48,41,34,27,20,13,6,7,14,21,28,35,42,49,56,57,50,43,36,29,
    22,15,23,30,37,44,51,58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63]
  const scale=quality<50?5000/quality:200-2*quality
  const tab=[
    [16,11,10,16,24,40,51,61,12,12,14,19,26,58,60,55,14,13,16,24,40,57,69,56,
     14,17,22,29,51,87,80,62,18,22,37,58,68,109,103,77,24,35,55,64,81,104,113,92,
     49,64,78,87,103,121,120,101,72,92,95,98,112,100,103,99],
    [17,18,24,47,99,99,99,99,18,21,26,66,99,99,99,99,24,26,56,99,99,99,99,99,
     47,66,99,99,99,99,99,99,...Array(32).fill(99)]]
    .map(x=>x.map(n=>Math.max(1,Math.min(255,Math.floor((n*scale+50)/100)))))
  const basis=new Float64Array(64),row=new Float64Array(64)
  for(let x=0;x<8;x++)for(let i=0;i<8;i++)
    basis[8*i+x]=i===0? .5*Math.SQRT1_2:.5*Math.cos((x+.5)*i*Math.PI/8)
  const planes=Array.from({length:3},()=>new Float64Array(64))
  const counts=Array.from({length:4},()=>new Int32Array(257))
  const blocks=Math.ceil(height/8)*Math.ceil(width/8)
  const symbols=new Uint32Array(blocks*3*66)
  const prev=[0,0,0],tmp=new Int32Array(64)
  let used=0
  function push(t,sym,value,n){
    counts[t][sym]++
    const bits=value>=0?value:value+(1<<n)-1
    symbols[used++]=((t<<25)|(sym<<17)|(n<<12)|bits)>>>0
  }
  for(let y0=0;y0<height;y0+=8)for(let x0=0;x0<width;x0+=8){
    for(let y=0;y<8;y++)for(let x=0;x<8;x++){
      const j=3*(Math.min(height-1,y0+y)*width+Math.min(width-1,x0+x)),k=8*y+x
      const r=pixels[j],g=pixels[j+1],b=pixels[j+2]
      planes[0][k]=.299*r+.587*g+.114*b-128
      planes[1][k]=-.168736*r-.331264*g+.5*b
      planes[2][k]=.5*r-.418688*g-.081312*b
    }
    for(let c=0;c<3;c++){
      const src=planes[c],q=tab[c?1:0],t=c?2:0
      for(let y=0;y<64;y+=8)for(let u=0;u<8;u++){
        let val=0
        for(let x=0;x<8;x++)val+=src[y+x]*basis[8*u+x]
        row[y+u]=val
      }
      for(let v=0;v<8;v++)for(let u=0;u<8;u++){
        let val=0
        for(let y=0;y<8;y++)val+=row[8*y+u]*basis[8*v+y]
        tmp[8*v+u]=Math.round(val/q[8*v+u])
      }
      const delta=tmp[0]-prev[c],n=32-Math.clz32(Math.abs(delta))
      push(t,n,delta,n);prev[c]=tmp[0]
      let zeros=0
      for(let i=1;i<64;i++){
        const v=tmp[zz[i]]
        if(!v){zeros++;continue}
        while(zeros>=16){push(t+1,240,0,0);zeros-=16}
        const len=32-Math.clz32(Math.abs(v))
        if(len>10)throw Error('AC category')
        push(t+1,(zeros<<4)+len,v,len);zeros=0
      }
      if(zeros)push(t+1,0,0,0)
    }
  }
  function huffman(freq,tag) {
    // Add a dummy leaf so all-one bit strings remain reserved for padding.
    const real=[]
    for(let k=0;k<256;k++)if(freq[k])real.push(k)
    real.sort((a,b)=>freq[b]-freq[a]||a-b)
    let lengths
    for(let floor=0;;floor=2*floor+1){
      const nodes=real.map(k=>({w:Math.max(floor,freq[k]),id:k}))
      nodes.push({w:Math.max(floor,1),id:256})
      while(nodes.length>1){
        nodes.sort((a,b)=>b.w-a.w||a.id-b.id)
        const l=nodes.pop(),r=nodes.pop()
        nodes.push({w:l.w+r.w,id:Math.min(l.id,r.id),l,r})
      }
      lengths=[]
      function walk(n,d){if(n.l){walk(n.l,d+1);walk(n.r,d+1)}else lengths.push(d)}
      walk(nodes[0],0)
      lengths.sort((a,b)=>a-b);lengths.pop()
      if(lengths[lengths.length-1]<=16)break
    }
    const n=Array(16).fill(0),table=[]
    let code=0,d=0
    for(let j=0;j<real.length;j++){
      const len=lengths[j]
      code<<=(len-d);d=len
      if(code>=(1<<len)-1)throw Error('JPEG Huffman limits')
      table[real[j]]=[code++,len];n[len-1]++
    }
    marker(196,[tag,...n,...real])
    return table
  }
  out.push(255,216)
  marker(224,[74,70,73,70,0,1,1,0,0,1,0,1,0,0])
  marker(219,[0,...zz.map(z=>tab[0][z]),1,...zz.map(z=>tab[1][z])])
  marker(192,[8,height>>8,height&255,width>>8,width&255,3,1,17,0,2,17,1,3,17,1])
  const tables=counts.map((f,t)=>huffman(f,[0,16,1,17][t]))
  marker(218,[3,1,0,2,17,3,17,0,63,0])
  let buf=0,left=0
  function bits(v,n){
    buf=(buf<<n)|v;left+=n
    while(left>=8){
      left-=8
      const b=(buf>>>left)&255
      out.push(b);if(b===255)out.push(0)
    }
  }
  for(let i=0;i<used;i++){
    const x=symbols[i],t=tables[x>>>25][(x>>>17)&255]
    bits(t[0],t[1]);bits(x&4095,(x>>>12)&15)
  }
  if(left)bits((1<<(8-left))-1,8-left)
  out.push(255,217)
  return new Uint8Array(out)
}
module.exports={jpeg444}
