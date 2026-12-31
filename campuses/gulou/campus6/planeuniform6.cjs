// Match the positive integer seed and 53-bit uniform draws in platanus.py.
// No user state is read. The integer seed in the asset recipe is the only input.
'use strict'
function stream(seed){
  if(!Number.isInteger(seed)||seed<0||seed>=4294967296)throw Error('Expected one seed word')
  const a=new Uint32Array(624),mul=Math.imul
  a[0]=19650218
  for(let i=1;i<624;i++)a[i]=mul(1812433253,a[i-1]^(a[i-1]>>>30))+i
  let i=1
  for(let j=0;j<624;j++){
    a[i]=(a[i]^mul(1664525,a[i-1]^(a[i-1]>>>30)))+seed
    if(++i===624){a[0]=a[623];i=1}
  }
  for(let j=0;j<623;j++){
    a[i]=(a[i]^mul(1566083941,a[i-1]^(a[i-1]>>>30)))-i
    if(++i===624){a[0]=a[623];i=1}
  }
  a[0]=2147483648;i=624
  function next(){
    if(i===624){
      for(let j=0;j<624;j++){
        const y=(a[j]&0x80000000)|(a[(j+1)%624]&0x7fffffff)
        a[j]=a[(j+397)%624]^(y>>>1)^((y&1)?0x9908b0df:0)
      }
      i=0
    }
    let v=a[i++]
    v^=v>>>11;v^=(v<<7)&0x9d2c5680;v^=(v<<15)&0xefc60000;v^=v>>>18
    return v>>>0
  }
  const random=()=>((next()>>>5)*67108864+(next()>>>6))/9007199254740992
  const uniform=(a,b)=>a+(b-a)*random()
  function index(n){
    if(!Number.isInteger(n)||n<=0||n>10000)throw Error('Choice')
    let f=Math.clz32(n),k
    do{k=next()>>>f}while(k>=n)
    return k
  }
  return {random,uniform,index,choice:b=>b[index(b.length)]}
}
module.exports={stream}