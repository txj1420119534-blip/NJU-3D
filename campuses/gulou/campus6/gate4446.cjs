// Read only the 8-bit baseline, 4:4:4, interleaved JPEGs of the SHA-pinned GLB.
// Intended for the reference renderer. Never used for arbitrary uploads.
'use strict'
const {rgb8}=require('./gatebytes6.cjs')
function rgb444(bytes) {
  let pos=0
  function byte() {
    if(pos>=bytes.length)throw Error('JPEG end')
    return bytes[pos++]
  }
  const word=()=>byte()*256+byte()
  if(word()!==0xffd8)throw Error('SOI')
  let width=0,height=0
  const quant=[],huff=[],comp=[],zz=[0,1,8,16,9,2,3,10,17,24,32,25,18,11,4,5,
    12,19,26,33,40,48,41,34,27,20,13,6,7,14,21,28,35,42,49,56,57,50,43,36,29,
    22,15,23,30,37,44,51,58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63]
  for (;;) {
    if (byte()!==255)throw Error('marker')
    const tag=byte(), size=word()-2, end=pos+size
    if(size<0 || end>bytes.length)throw Error('chunk length')
    if(tag===219){
      while(pos<end) {
        const id=byte()
        if(id>3)throw Error('DQT')
        const tab=quant[id]=new Int32Array(64)
        for(let i=0;i<64;i++)tab[zz[i]]=byte()
      }
    } else if(tag===192){
      if(byte()!==8)throw Error('precision')
      height=word(); width=word()
      if(width!==512 || height!==512 || byte()!==3)throw Error('gate texture dimensions')
      for(let i=0;i<3;i++){
        if(byte()!==i+1 || byte()!==17)throw Error('channels')
        comp.push({q:byte(),dc:0,block:new Float64Array(64)})
      }
    } else if(tag===196){
      while(pos<end) {
        const t=byte(),lens=Array.from({length:16},byte)
        let tables=huff[t]=[],code=0
        for(let i=0;i<16;i++){
          tables.push({start:code,symbols:Array.from({length:lens[i]},byte)})
          code=(code+lens[i])*2
        }
      }
    } else if(tag===218){
      if(!width||byte()!==3)throw Error('SOS')
      for(let i=0;i<3;i++){
        if(byte()!==i+1)throw Error('interleave')
        let use=byte()
        comp[i].d=huff[use>>4]; comp[i].a=huff[16+(use&15)]
      }
      if(byte()!==0||byte()!==63||byte()!==0||pos!==end)throw Error('scan')
      break
    }
    if(pos>end)throw Error('overlap')
    pos=end
  }
  let c=0,left=0
  function bit(){
    if(!left){c=byte();if(c===255&&byte()!==0)throw Error('restart');left=8}
    return (c>>--left)&1
  }
  const coeff = n => {
    if(!n)return 0
    let v=0
    for(let i=0;i<n;i++)v=v*2+bit()
    return v<(1<<(n-1))?v+1-(1<<n):v
  }
  function symbol(tab) {
    let v=0
    for(let i=0;i<16;i++){
      v=v*2+bit()
      const k=v-tab[i].start
      if(k>=0 && k<tab[i].symbols.length)return tab[i].symbols[k]
    }
    throw Error('Huffman length')
  }
  const basis=new Float64Array(64), freq=new Float64Array(64), tmp=new Float64Array(64)
  for(let x=0;x<8;x++)for(let u=0;u<8;u++)
    basis[x*8+u]=u?0.5*Math.cos(Math.PI*(x+0.5)*u/8):Math.SQRT1_2*0.5
  function decode(k) {
    const q=quant[k.q], b=k.block
    freq.fill(0); k.dc+=coeff(symbol(k.d));freq[0]=k.dc*q[0]
    let j=1
    while(j<64) {
      let r=symbol(k.a)
      if(!r)break
      if(r===240){j+=16;continue}
      j+=r>>4
      if(j>=64)throw Error('AC overflow')
      const p=zz[j++]
      freq[p]=q[p]*coeff(r&15)
    }
    if(j===1){b.fill(rgb8(128+freq[0]/8));return}
    for(let row=0;row<64;row+=8)for(let x=0;x<8;x++){
      let s=0
      for(let u=0;u<8;u++)s+=basis[8*x+u]*freq[row+u]
      tmp[row+x]=s
    }
    for(let y=0;y<8;y++)for(let x=0;x<8;x++){
      let s=0
      for(let v=0;v<8;v++)s+=basis[8*y+v]*tmp[v*8+x]
      b[8*y+x]=rgb8(s+128)
    }
  }
  const data=new Uint8Array(3*width*height)
  for(let y=0;y<height;y+=8)for(let x=0;x<width;x+=8){
    for(const k of comp)decode(k)
    for(let i=0;i<64;i++){
      const lum=comp[0].block[i], u=comp[1].block[i]-128,v=comp[2].block[i]-128
      const j=3*((y+(i>>3))*width+x+(i&7))
      data[j]=rgb8(lum+1.402*v);data[j+1]=rgb8(lum-0.344136*u-0.714136*v);data[j+2]=rgb8(lum+1.772*u)
    }
  }
  if(word()!==0xffd9 || pos!==bytes.length)throw Error('EOI')
  return {width,height,data}
}
module.exports={rgb444}
