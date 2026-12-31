// Gulou VI. Byte helpers for the published gate, not a general purpose GLB loader.
// Uses only typed arrays, TextEncoder / Decoder. All binary writes are little endian
// except PNG. Inputs must pass the caller's size and SHA-256 checks.
'use strict'

const align = n => (n + 3) & ~3
const concat = blocks => {
  const bytes = new Uint8Array(blocks.reduce((n, b) => n + b.length, 0))
  let i = 0
  for (const b of blocks) { bytes.set(b, i); i += b.length }
  return bytes
}
const utf = s => new TextEncoder().encode(s)
const unutf = b => new TextDecoder('utf-8', {fatal: true}).decode(b)
const u32be = n => new Uint8Array([n>>>24,n>>>16,n>>>8,n])
const rgb8 = v => v < 0 ? 0 : v > 255 ? 255 : Math.round(v)
const crcTable = new Uint32Array(256)
for (let i = 0; i < 256; i++) {
  let c = i
  for (let b = 0; b < 8; b++) c = (c >>> 1) ^ ((c & 1) ? 0xedb88320 : 0)
  crcTable[i] = c
}
function crc32(bytes) {
  let c = -1
  for (let i = 0; i < bytes.length; i++) c = (c >>> 8) ^ crcTable[(c ^ bytes[i]) & 255]
  return (c ^ -1) >>> 0
}
// Stored deflate blocks keep the PNGs byte-identical across runtimes.
function deflateStore(bytes) {
  const out = new Uint8Array(bytes.length + 6 + 5 * Math.ceil(bytes.length / 65535))
  out[0] = 120; out[1] = 1
  let a = 1, b = 0, j = 2
  for (let i = 0; i < bytes.length; i += 65535) {
    const n = Math.min(65535, bytes.length - i)
    out[j++] = i + n >= bytes.length ? 1 : 0
    out[j++] = n; out[j++] = n >>> 8; out[j++] = ~n; out[j++] = ~n >>> 8
    out.set(bytes.subarray(i, i + n), j); j += n
    for (let k = i; k < i + n; k++) { a = (a + bytes[k]) % 65521; b = (b + a) % 65521 }
  }
  out.set(u32be(b * 65536 + a), j)
  return out
}
function png(w, h, bytes, channels=3) {
  if (!w || !h || ![3,4].includes(channels) || bytes.length !== channels*w*h) throw Error('PNG length')
  const chunk = (tag, data) => {
    const b = concat([utf(tag), data])
    return concat([u32be(data.length), b, u32be(crc32(b))])
  }
  const s = w*channels, raw = new Uint8Array((s+1)*h)
  for (let i = 0; i < h; i++) raw.set(bytes.subarray(s*i,s*(i+1)), (s+1)*i+1)
  return concat([new Uint8Array([137,80,78,71,13,10,26,10]),
    chunk('IHDR',concat([u32be(w),u32be(h),new Uint8Array([8,channels===4?6:2,0,0,0])])),
    chunk('IDAT',deflateStore(raw)), chunk('IEND',new Uint8Array(0))])
}
function readGate(glb) {
  const d = new DataView(glb.buffer,glb.byteOffset,glb.byteLength)
  const u = k => d.getUint32(k,true)
  if (u(0)!==0x46546c67 || u(4)!==2 || u(8)!==glb.length || u(16)!==0x4e4f534a) throw Error('GLB container')
  const n=u(12), m=JSON.parse(unutf(glb.subarray(20,20+n)))
  const data=glb.subarray(28+n)
  if (u(24+n)!==0x004e4942 || u(20+n)!==data.length || m.buffers.length!==1 ||
      m.buffers[0].byteLength > data.length || align(m.buffers[0].byteLength)!==data.length) throw Error('GLB binary')
  if(m.meshes.length!==15 || m.nodes[0].name!=='gulou_gate_hankou_06') throw Error('Hankou only')
  const view = i => {
    const v = m.bufferViews[i], a=v.byteOffset||0
    if(v.buffer!==0 || a<0 || a+v.byteLength>data.length) throw Error('View range')
    return data.subarray(a,a+v.byteLength)
  }
  const attr = i => {
    const a=m.accessors[i], b=view(a.bufferView), off=a.byteOffset||0
    const T=({5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array})[a.componentType]
    const k=({SCALAR:1,VEC2:2,VEC3:3,VEC4:4})[a.type]
    if(!T || !k || m.bufferViews[a.bufferView].byteStride || off<0 ||
       off+a.count*k*T.BYTES_PER_ELEMENT>b.length) throw Error('Accessor layout')
    return new T(b.buffer,b.byteOffset+off,k*a.count)
  }
  return {m,data,view,attr}
}
function writer(g) {
  const m=g.m, blocks=[g.data]
  let len=g.data.length
  function add(bytes, target) {
    const info={buffer:0,byteOffset:len,byteLength:bytes.length}
    if(target) info.target=target
    const index=m.bufferViews.push(info)-1
    blocks.push(bytes)
    if(bytes.length%4) blocks.push(new Uint8Array(align(bytes.length)-bytes.length))
    len+=align(bytes.length)
    return index
  }
  function pack() {
    m.buffers[0].byteLength=len
    const raw=utf(JSON.stringify(m)), j=align(raw.length)
    const out=new Uint8Array(28+j+len), h=new DataView(out.buffer)
    ;[0x46546c67,2,out.length,j,0x4e4f534a].forEach((v,k)=>h.setUint32(4*k,v,true))
    out.set(raw,20);out.fill(32,20+raw.length,20+j)
    h.setUint32(20+j,len,true);h.setUint32(24+j,0x004e4942,true)
    let p=28+j
    for (const b of blocks) { out.set(b,p); p+=b.length }
    return out
  }
  return {add,pack}
}
module.exports={align,concat,utf,unutf,u32be,rgb8,crc32,png,readGate,writer,deflateStore}
