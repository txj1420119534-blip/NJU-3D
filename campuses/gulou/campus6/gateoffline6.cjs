// Browser primitives for the local material edition. The reader accepts
// only the embedded page payload and checks exact decompressed length.
'use strict'
function inflate(z,size) {
  if(z.length<6||z[0]%16!==8||(z[0]*256+z[1])%31||z[1]&32)throw Error('Header')
  const out=new Uint8Array(size),len=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258]
  let bit=16,p=0
  function read(n){
    const i=bit>>3,m=bit&7;bit+=n
    if(bit>(z.length-4)*8)throw Error('Truncated')
    return (z[i]|z[i+1]<<8|z[i+2]<<16)>>>m&((1<<n)-1)
  }
  function codes(widths){
    const counts=new Int32Array(16),next=new Int32Array(16)
    let max=0
    for(const b of widths)if(b){counts[b]++;max=Math.max(b,max)}
    for(let i=1;i<=max;i++)next[i]=(next[i-1]+counts[i-1])*2
    const table=new Int32Array(1<<max)
    for(let i=0;i<widths.length;i++){
      const n=widths[i]
      if(!n)continue
      let u=next[n]++,r=0
      for(let j=0;j<n;j++){r=r*2+(u&1);u>>>=1}
      for(let j=r;j<table.length;j+=1<<n)table[j]=(i<<4)|n
    }
    return ()=>{
      const i=bit>>3,m=bit&7,j=(z[i]|z[i+1]<<8|z[i+2]<<16)>>>m&(table.length-1)
      const v=table[j];bit+=v&15
      if(!v||bit>(z.length-4)*8)throw Error('Code')
      return v>>4
    }
  }
  let last=0
  while(!last){
    last=read(1)
    const kind=read(2)
    if(kind===0){
      bit=(bit+7)&~7
      const n=read(16),r=read(16)
      if(n+r!==65535||n+p>size||bit/8+n>z.length-4)throw Error('Block')
      out.set(z.subarray(bit/8,bit/8+n),p);p+=n;bit+=n*8
      continue
    }
    let lit,dist
    if(kind===1){
      lit=codes(Array.from({length:288},(_,k)=>k<144?8:k<256?9:k<280?7:8))
      dist=codes(Array(32).fill(5))
    }else if(kind===2){
      const n=read(5)+257,m=read(5)+1,q=read(4)+4
      const order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15],h=Array(19).fill(0)
      for(let j=0;j<q;j++)h[order[j]]=read(3)
      const code=codes(h),sizes=[]
      while(sizes.length<n+m){
        let b=code()
        if(b<16)sizes.push(b)
        else{
          const repeat=b===16?3+read(2):b===17?3+read(3):11+read(7)
          if(b===16&&!sizes.length)throw Error('Repeat')
          for(let j=0;j<repeat;j++)sizes.push(b===16?sizes[sizes.length-1]:0)
        }
      }
      if(sizes.length!==n+m)throw Error('Codes')
      lit=codes(sizes.slice(0,n));dist=codes(sizes.slice(n))
    }else throw Error('Block type')
    for(;;){
      let k=lit()
      if(k===256)break
      if(k<256){if(p>=size)throw Error('Output');out[p++]=k;continue}
      k-=257
      let n=len[k]+read(k===28?0:Math.max(0,(k>>2)-1)),j=dist(),e=(j>>1)-1
      const d=j<=3?j+1:1+((2+(j&1))<<e)+read(e)
      if(!n||d>p||p+n>size||j>29)throw Error('Window')
      while(n--){out[p]=out[p-d];p++}
    }
  }
  if(p!==size||Math.ceil(bit/8)+4!==z.length)throw Error('Size')
  let a=1,b=0
  for(let j=0;j<size;j++){a=(a+out[j])%65521;b=(b+a)%65521}
  if(b*65536+a!==new DataView(z.buffer,z.byteOffset+z.length-4,4).getUint32(0))throw Error('Adler')
  return out
}
const checksum=src=>{
  // File checksum for a complete byte array, below 512 MiB.
  if(src.length>=0x20000000)throw Error('File size')
  const k=new Int32Array([0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2])
  const state=new Uint32Array([0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19])
  const n=src.length,body=n&~63,last=new Uint8Array((n-body+72)&~63)
  last.set(src.subarray(body));last[n-body]=128
  const end=new DataView(last.buffer),view=new DataView(src.buffer,src.byteOffset,n)
  end.setUint32(last.length-4,n*8)
  const w=new Int32Array(64)
  for(let off=0;off<body+last.length;off+=64){
    const q=off<body?view:end,j=off<body?off:off-body
    for(let i=0;i<16;i++)w[i]=q.getInt32(j+4*i)
    for(let i=16;i<64;i++){
      const x=w[i-15],y=w[i-2]
      const s0=(x>>>7|x<<25)^(x>>>18|x<<14)^x>>>3
      const s1=(y>>>17|y<<15)^(y>>>19|y<<13)^y>>>10
      w[i]=(s1+w[i-7]+s0+w[i-16])|0
    }
    let a=state[0]|0,b=state[1]|0,c=state[2]|0,d=state[3]|0,e=state[4]|0,f=state[5]|0,g=state[6]|0,h=state[7]|0
    for(let i=0;i<64;i++){
      const p=(a>>>2|a<<30)^(a>>>13|a<<19)^(a>>>22|a<<10)
      const t=(e>>>6|e<<26)^(e>>>11|e<<21)^(e>>>25|e<<7)
      const x=(h+t+((e&f)^(~e&g))+k[i]+w[i])|0,y=(p+((a&b)^(a&c)^(b&c)))|0
      h=g;g=f;f=e;e=d+x|0;d=c;c=b;b=a;a=x+y|0
    }
    state[0]+=a;state[1]+=b;state[2]+=c;state[3]+=d
    state[4]+=e;state[5]+=f;state[6]+=g;state[7]+=h
  }
  return [...state].map(q=>q.toString(16).padStart(8,'0')).join('')
}
module.exports={inflate,checksum}
