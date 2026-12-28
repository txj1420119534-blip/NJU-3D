// Check the exact offline planner against the complete campus support field.
// No browser or package install required. Use Node 18+ after building paths.
'use strict';
const {readFileSync}=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {gunzipSync}=require('node:zlib');
const {createHash}=require('node:crypto');
const planner=require('./routing.js');

function fixture(){
  const ones=new Uint8Array(9).fill(10), land=new Int16Array(9);
  const a=[0,0],b=[2,2];
  const plan=planner(3,3,land,ones);
  assert.deepEqual(plan(a,a).path,[a]);
  assert.deepEqual(plan(a,b).path,[a,b]);
  ones[1]=ones[3]=0;
  assert.throws(()=>plan(a,b),/connected/);
  assert.throws(()=>plan([3,0],b),/connected/);
  ones[1]=ones[3]=10;land[0]=55;
  assert.throws(()=>plan(a,b),/connected/);
}

function inspect(field,roads,offset){
  const meta=JSON.parse(readFileSync(field.replace(/\.gz$/,'.json')));
  const guide=JSON.parse(readFileSync(roads));
  const raw=readFileSync(field),{w,h,void:invalid,pitch}=meta;
  assert.equal(createHash('sha256').update(raw).digest('hex'),guide.walking);
  assert.equal(guide.glb,meta.glb);
  const bytes=gunzipSync(raw),fee=gunzipSync(Buffer.from(guide.costs,'base64'));
  const z=new Int16Array(w*h);
  assert.equal(fee.length,z.length);assert.equal(bytes.byteLength,2*z.length);
  let n=0;
  for(let i=0;i<fee.length;i++){
    z[i]=bytes.readInt16LE(i*2)+(i%w?z[i-1]:0);
    if(z[i]===invalid)assert.equal(fee[i],0);
    else {assert(fee[i]>=10);n++}
  }
  assert.equal(n,meta.report.connected);
  const index=(i,j)=>i<0||j<0||i>=w||j>=h?-1:j*w+i;
  const open=(i,j)=>fee[index(i,j)]>0;
  // All authored starts are within ten metres of an outdoor camera support.
  function anchor(row){
    const [id,x,y]=row.split(',');
    const u=(x-meta.x)/pitch,v=(y-meta.y)/pitch;
    let cost=Infinity,cell;
    for(let j=Math.floor(v)-25;j<=v+25;j++)for(let i=Math.floor(u)-25;i<=u+25;i++){
      if(!open(i,j))continue;
      const gap=open(i-1,j)&&open(i+1,j)&&open(i,j-1)&&open(i,j+1);
      const r=((u-i)**2+(v-j)**2)*pitch*pitch+(gap?0:2);
      if(r<cost){cost=r;cell=[i,j]}
    }
    assert(cost<100,id);return {id,cell}
  }
  const list=readFileSync(path.join(__dirname,'../outside.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(anchor);
  assert.equal(new Set(list.map(p=>p.id)).size,list.length);
  assert(Number.isInteger(offset)&&offset>0&&offset<list.length);
  const search=planner(w,h,z,fee);
  // Exercise the same filtered ground heights as advance(), including
  // boundary cells. The raw centre change can exceed the camera's step.
  function support(x,y){
    const c=z[index(Math.round(x),Math.round(y))];
    let sum=0,count=0;
    for(let j=Math.floor(y);j<=Math.floor(y)+1;j++){
      for(let i=Math.floor(x);i<=Math.floor(x)+1;i++){
        const n=index(i,j);
        if(n<0||!fee[n]||Math.abs(z[n]*.01-c*.01)>.32)continue;
        const t=(1-Math.abs(i-x))*(1-Math.abs(j-y));
        sum+=z[n]*t;count+=t
      }
    }
    return count?sum/count:c
  }
  if(meta.report.gym_support){
    // Separate from the route planner. Verify all three aisles at the
    // surveyed eastern stair, including the landing and the two guard rails.
    const origin=[-312.977,-138.071], axis=[-.46958,-.8829];
    const run=12.62,mid=1.65,rise=4.59,span=11.46/3;
    const point=(s,t)=>[
      (origin[0]+s*axis[0]+t*axis[1]-meta.x)/pitch,
      (origin[1]+s*axis[1]-t*axis[0]-meta.y)/pitch
    ];
    let worst=0,increment=0,checked=0;
    for(const offset of [-span+.42,0,span]){
      let last=null;
      for(let i=0;i<=400;i++){
        const s=-1.5+(run+3)*i/400;
        const [x,y]=point(s,offset);
        assert(open(Math.round(x),Math.round(y)),'Blocked gym stair at '+s);
        const flight=(run-mid)*.5;
        const expected=-3.6+rise*(Math.max(0,Math.min(s,flight))+Math.min(flight,Math.max(0,s-flight-mid)))/(run-mid);
        const actual=support(x,y)*.01;
        worst=Math.max(worst,Math.abs(expected-actual));
        if(last!==null)increment=Math.max(increment,Math.abs(last-actual));
        last=actual;checked++
      }
    }
    let locked=0;
    for(const side of [-span/2,span/2]){
      for(let i=0;i<=200;i++){
        const [x,y]=point(run*i/200,side);
        if(!open(Math.round(x),Math.round(y)))locked++
      }
    }
    console.log('East gym approach',{checked,worst,increment,locked});
    assert(worst<.15&&increment<.06&&locked===402,'Review the gym tread profile and railing clearance');
  }
  let total=0,samples=0,high=0,change=0;
  for(let k=0;k<list.length;k++){
    const a=list[k],b=list[(k+offset)%list.length];
    const {path:steps,scanned}=search(a.cell,b.cell);
    assert.deepEqual(steps[0],a.cell);assert.deepEqual(steps.at(-1),b.cell);
    let cells=0;
    for(let i=1;i<steps.length;i++){
      const [x,y]=steps[i-1],[u,v]=steps[i],d=Math.hypot(u-x,v-y);
      assert(d>0);cells+=d;
      for(const stride of [.22,.113,.043]){
        let px=x,py=y,previous=support(x,y);
        const m=Math.ceil(d/stride);
        for(let j=1;j<=m;j++){
          const xx=Math.round(x+(u-x)*j/m),yy=Math.round(y+(v-y)*j/m);
          assert(open(xx,yy)&&open(px,yy)&&open(xx,py),a.id+' to '+b.id);
          high=Math.max(high,Math.abs(z[index(xx,yy)]-z[index(px,py)]));
          const next=support(x+(u-x)*j/m,y+(v-y)*j/m);
          change=Math.max(change,Math.abs(next-previous));
          assert(change<28,a.id+' to '+b.id);
          px=xx;py=yy;samples++;previous=next
        }
      }
    }
    total+=cells;
    console.log(a.id,b.id,Math.round(cells*pitch),'m',steps.length,'points',scanned,'examined')
  }
  console.log({routes:list.length,samples,active:n,metres:Math.round(total*pitch),maxRawStepCm:high,maxStepCm:Math.ceil(change*1000)/1000});
}
fixture();
if(process.argv.length>2)inspect(process.argv[2],process.argv[3],Number(process.argv[4]||7));
