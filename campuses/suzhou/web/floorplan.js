// Share the model-derived plan layers and the boarding breaks with the
// offline catalogue. Measurements are in campus metres except the packed
// outlines in centimetres. Canvas remains north-up when the visitor turns.
class IndoorSections{
  constructor(doc){
    this.doc=doc;
    this.cache=new Map();
    if(!doc.cm||!doc.buildings.nanyong)throw Error('缺少平面切片');
  }
  key(spec){
    if(spec.building)return spec.building;
    if(spec.key==='reading'||spec.key==='platforms')return 'library';
    return spec.key==='canteen'?'canteen_17':'nanyong';
  }
  nearest(spec,z){
    const floors=this.doc.buildings[this.key(spec)];
    return floors.reduce((u,v)=>Math.abs(z-u.z)<Math.abs(z-v.z)?u:v);
  }
  static legs(spec){
    // At each lift event the approach runs via the door and car centre.
    // After the vertical ride the trace starts at the same XY on a new floor.
    const out=[];
    let i=-1,first=0;
    for(const p of spec.route){
      if(typeof p==='string'){
        i+=3;
        out.push(spec.dots.slice(first,i));
        first=i-1;
      }else i++;
    }
    out.push(spec.dots.slice(first));
    if(i!==spec.dots.length-1||out.length!==spec.events.length+1)throw Error('乘梯行程不完整');
    return out;
  }
  paths(slice){
    if(this.cache.has(slice))return this.cache.get(slice);
    const ink=new Path2D(),base=new Path2D();
    for(const ring of slice.fill){
      base.moveTo(ring[0]*.01,ring[1]*.01);
      for(let i=2;i<ring.length;i+=2)base.lineTo(ring[i]*.01,ring[i+1]*.01);
      base.closePath();
    }
    const a=slice.lines;
    for(let i=0;i<a.length;i+=4){
      ink.moveTo(a[i]*.01,a[i+1]*.01);
      ink.lineTo(a[i+2]*.01,a[i+3]*.01);
    }
    const shapes={ink,base};
    this.cache.set(slice,shapes);
    return shapes;
  }
  draw(c,slice,u,v,scale,color='#9aa9a7'){
    const {ink,base}=this.paths(slice);
    c.save();c.translate(u(0),v(0));c.scale(scale,-scale);
    c.fillStyle='#fafbf7';c.fill(base,'evenodd');
    c.strokeStyle=color;c.lineWidth=Math.max(.066,1.45/scale);
    c.lineCap='butt';c.stroke(ink);c.restore();
  }
}
