// All state is local to the offline scene. One camera can use one lift at a
// time. The cab and doors are part of the same scene stream as the stairs.
function cabDisplay(g,spec) {
  const p=g.p.indicator;
  if(!p)return null; // Previously exported cars have no segment vertices.
  const bytes=new Uint8Array(g.vertices.buffer,g.vertices.byteOffset,g.vertices.byteLength);
  return {floor:0, direction:0, label:spec.labels[0], update(height,direction){
    let floor=0;
    for(let i=1;i<spec.levels.length;i++){
      if(height<.5*(spec.levels[i-1]+spec.levels[i]))break;
      floor=i;
    }
    if(this.floor===floor&&this.direction===direction)return;
    const active=p.glyphs[floor]+(direction>0?'U':direction<0?'D':'');
    for(const [key,lo,hi] of p.spans){
      const tint=active.includes(key)?p.on:p.off;
      for(let v=lo;v<hi;v++)bytes.set(tint,v*16+12);
    }
    this.floor=floor;this.direction=direction;this.label=spec.labels[floor];
    g.recolour=true;
  }};
}

class LiftBank {
  constructor(specs, surface) {
    this.surface = surface;
    this.job = null;
    const index = new Map(surface.groups.map(g => [g.p.key, g]));
    this.cars = specs.map(spec => {
      const c = Math.cos(spec.angle), s = Math.sin(spec.angle);
      function moving(key) {
        const g = index.get(key);
        if (!g || g.p.instances !== 1) throw new Error('缺少可移动构件 ' + key);
        const t = g.transforms.slice(0, 3), b = g.spheres.slice(0, 3);
        return (slide, rise) => {
          const dx = -slide*s, dy = slide*c;
          const x = t[0]+dx, y = t[1]+dy, z = t[2]+rise;
          if (Math.abs(g.transforms[0]-x)+Math.abs(g.transforms[1]-y)+Math.abs(g.transforms[2]-z)<1e-6) return;
          g.transforms.set([x, y, z]);
          g.spheres.set([b[0]+dx, b[1]+dy, b[2]+rise]);
          g.moved = true;
          surface.cache = null;
        };
      }
      return {spec, c, s, at:0, move:moving(spec.car), display:cabDisplay(index.get(spec.car),spec),
              inner:spec.leaves.map(moving),
              gates:spec.doors.map(pair=>pair.map(moving))};
    });
  }
  nearby(eye) {
    if (this.job) return null;
    for (const car of this.cars) {
      const {spec, c, s} = car;
      const dx = eye[0]-spec.xy[0], dy = eye[1]-spec.xy[1];
      if (Math.abs(dx)+Math.abs(dy)>9) continue;
      const x = c*dx+s*dy, y = -s*dx+c*dy;
      const floor = spec.levels.findIndex(z=>Math.abs(eye[2]-EYE-z)<.098);
      if (floor < 0 || Math.abs(y)>1.52 || x<-.97 || x>4.15) continue;
      // Only allow closing when the passenger has cleared the moving leaves.
      const inside = car.at===floor && Math.abs(x)<.65 && Math.abs(y)<.79;
      const outside = x>1.72;
      return {car, floor, inside, outside};
    }
    return null;
  }
  request(eye, dest, now) {
    const q = this.nearby(eye);
    if (!q) return false;
    const {car, floor, inside, outside} = q;
    const {levels} = car.spec;
    if (!Number.isInteger(dest) || dest<0 || dest>=levels.length || dest===car.at) return false;
    if (!inside && !(outside && dest===floor)) return false;
    const from = levels[car.at], to = levels[dest];
    const ride = 1150+Math.abs(from-to)*414;
    this.job = {car, from, to, dest, start:now, ride, door:790,
                duration:ride+1580, passenger:inside, z0:eye[2], phase:'关门'};
    return true;
  }
  advance(eye, now, live=false) {
    if (!this.job) return;
    const j = this.job, car = j.car, d = car.spec;
    // A stalled software frame or a suspended tab can last longer than a
    // trip. Keep the last presented position and never skip the entire
    // closing, moving or opening phase. The guided player already uses its
    // own clock. leaveScene() is an explicit immediate completion.
    const previous=j.presented||0;
    if(live){
      const cap=Math.min(540,j.ride*.30);
      if(now-j.start>previous+cap)j.start=now-previous-cap;
    }
    const t=clamp(now-j.start,live?previous:0,j.duration);
    j.presented=t;
    const ease = u=>{u=clamp(u,0,1);return u*u*(3-2*u);};
    const leave = ease(t/j.door), arrive = ease((t-j.door-j.ride)/j.door);
    const change = (j.to-j.from)*ease((t-j.door)/j.ride);
    const rise = j.from+change-d.levels[0];
    car.move(0, rise);
    const moving=t>=j.door&&t<j.door+j.ride;
    car.display?.update(j.from+change,moving?Math.sign(j.to-j.from):0);
    for (let side=0; side<2; ++side) {
      const distance = (2*side-1)*d.travel;
      car.inner[side](distance*(arrive-leave),rise);
      // Lowest-floor doors are modelled open at rest. Every other pair
      // starts closed. Position relative to the asset, never integrate deltas.
      car.gates[car.at][side](distance*((car.at===0 ? 0 : 1)-leave),0);
      car.gates[j.dest][side](distance*(arrive-(j.dest===0 ? 1 : 0)),0);
    }
    if (j.passenger) eye[2] = j.z0+change;
    j.phase = t<j.door ? '关门' : t<j.door+j.ride ? (j.to>j.from ? '上行' : '下行') : '开门';
    if (t>=j.duration) {
      car.at=j.dest;
      this.job=null;
      this.surface.cache=null;
    }
  }
  leaveScene() {
    if (!this.job) return;
    this.job.passenger=false;
    this.advance([0,0,0], Infinity);
  }
}
