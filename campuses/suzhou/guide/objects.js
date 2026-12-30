// Extra routing cost and exclusions are used offline. They never remove
// constraints of the original Surface, which rechecks each published link.
class Clearance{
  constructor(geometry=true){
    this.cells=new Map();
    if(!geometry)return;
    for(const g of groups){
      const k=g.p.key;
      if(g.p.proxy||!(/^(sitting_|person_|shrub_|reed|bike$)/.test(k)))continue;
      const [lo,hi]=g.p.bounds;
      const [cx,cy]=V.mul(V.add(hi,lo),.5);
      for(let i=0;i<g.p.instances;i++){
        const [x,y,z,c,s]=g.transforms.subarray(i*5,i*5+5);
        const t=Math.hypot(c,s);
        const u=x+cx*c-cy*s,v=y+cx*s+cy*c;
        const h=[z+lo[2]*t-.075,z+hi[2]*t+EYE-.3];
        if(k.startsWith('shrub')||k.startsWith('reed')){
          this.circle(u,v,h,.5*t*Math.max(hi[0]-lo[0],hi[1]-lo[1])+.155);
        }else{
          const r=(hi[0]-lo[0])*.5+.2/t,q=(hi[1]-lo[1])*.5+.2/t;
          this.add(u,v,h,Math.hypot(r,q)*t,(x,y)=>
              Math.abs(c*x+s*y)<r*t*t&&Math.abs(c*y-s*x)<q*t*t);
        }
      }
    }
  }
  circle(x,y,h,r){
    this.add(x,y,h,r,(dx,dy)=>dx*dx+dy*dy<r*r);
  }
  add(x,y,h,r,test){
    const item={x,y,h,test};
    for(let i=Math.floor((x-r)/4);i<=Math.floor((x+r)/4);i++)
      for(let j=Math.floor((y-r)/4);j<=Math.floor((y+r)/4);j++){
        const k=4096*i+j;
        if(!this.cells.has(k))this.cells.set(k,[]);
        this.cells.get(k).push(item);
      }
  }
  hit([x,y,z]){
    const row=this.cells.get(4096*Math.floor(x/4)+Math.floor(y/4));
    if(row)for(const p of row)if(z>p.h[0]&&z<p.h[1]&&p.test(x-p.x,y-p.y))return true;
    return false;
  }
}
const extras=new Clearance();
