const canvas=byId('campus');
const posmod=(a,m)=>((a%m)+m)%m;
const rotateTo=(x,y)=>posmod(y-x+Math.PI,turn)-Math.PI;
const labelName=b=>b.code==='88778617'?'图书馆':b.name.replace(/^未署名建筑\s*/,'楼栋 ');
const modeButtons=[...document.querySelectorAll('#modes button')];
const frameTime=n=>[Math.floor(n/1440),Math.floor(n/24)%60].map(i=>String(i).padStart(2,'0')).join(':');
const mainStops=[
    ['gate','汉口路校门'],['avenue','梧桐大道'],['north','中央草坪'],['lineage','二源壁'],
    ['bell','钟亭'],['redmaple','天文楼前'],['basket','林下单车'],['bronze','百年大鼎'],
    ['memory','纪念碑'],['hall','大礼堂前'],['threshold','北大楼石阶'],['corridor','北大楼走廊']
];
const labelOrder=['north','hall','museum','east','west','88778617','88778614','jia','wu','bing','xin','se','sw',
    '156205227','88779103','156229064','99978640','88779104','88779108','187808012','99978639'];
const baseHeights={north:31.85,hall:21,museum:17,east:24,west:23,jia:15,wu:14,bing:14,xin:14,se:15,sw:14};
function footprint(b){
    let height=baseHeights[b.code]||(b.levels||4)*3.41+1.8;
    const [x,y,z]=b.place;
    let radius=0;
    for(const [u,v] of b.ring)radius=Math.max(radius,Math.hypot(u-x,v-y));
    return {height,radius,roof:[x,y,z+height],origin:[x,y,z+.38*height]};
}
function notice(str){
    const node=byId('toast');
    clearTimeout(notice.timeout);
    node.textContent=str;
    node.hidden=false;
    notice.timeout=setTimeout(()=>node.hidden=true,2600);
}
class Tour{
    constructor(world,renderer){
        this.data=world;
        this.engine=renderer;
        this.selection=-1;
        this.markers=true;
        this.guideNames=false;
        this.light=0;
        this.orbit=this.initial();
        this.foot=null;
        this.shot=0;
        this.frame=0;
        this.playing=false;
        this.pan=[0,0];
        this.mode='orbit';
        this.keys=new Set();
        this.fingers=new Map();
        this.joy=[0,0];
        this.waiting=false;
        this.motion=0;
        this.opening=null;
        this.t=0;
        this.flight=null;
        this.reduced=renderer.cpu||matchMedia('(prefers-reduced-motion: reduce)').matches;
        this.data.buildings.forEach((b,i)=>Object.assign(b,{index:i},footprint(b)));
        this.presets=new Map(world.cuts.map((s,i)=>[s.name,i]));
        this.stops=mainStops.map(([code,name])=>{
            let cut=this.data.cuts[this.presets.get(code)];
            let n=code==='threshold'?cut.first:code==='north'?cut.first+8:cut.probes[1];
            return {code,name,n};
        });
        this.grid=world.grid;
    }
    initial(){
        // A view aligned with the historic court's long axis.
        return {center:[-30,-103,6],yaw:.106,pitch:-.642,distance:389,lens:29};
    }
    path(f){
        const [x,y,z,a,b,l]=this.data.track.slice(f*6,f*6+6);
        return {p:[x,y,z],yaw:a*deg,pitch:b*deg,lens:l};
    }
    view(w,h){
        if(this.mode==='director'){
            const {p,yaw,pitch,lens}=this.path(this.frame);
            return cameraView(p,yaw+this.pan[0],range(pitch+this.pan[1],-1.55,1.55),lens,w,h);
        }
        if(this.mode==='walk'){
            const f=this.foot;
            return cameraView([f.x,f.y,f.z+1.61],f.yaw,f.pitch,f.lens,w,h);
        }
        const {center,yaw,pitch,distance,lens}=this.orbit;
        let v=cameraView(center,yaw,pitch,lens,w,h);
        return cameraView(minus(center,times(v.dir,distance)),yaw,pitch,lens,w,h);
    }
    setMode(mode){
        if(mode!==this.mode){
            this.play(false);
            this.flight=null;
            this.release();
            this.mode=mode;
        }
        document.body.dataset.mode=mode;
        byId('names').setAttribute('aria-pressed',mode==='director'?this.guideNames:this.markers);
        byId('reel').hidden=mode!=='director';
        byId('dock').hidden=mode==='director';
        for(const el of modeButtons)el.setAttribute('aria-pressed',el.dataset.mode===mode);
        byId('instruction').textContent={
            orbit:'拖动旋转 · 右键平移 · 滚轮缩放',
            walk:'W A S D 行走 · 按住 Shift 快走 · 拖动转头',
            director:'空格播放或暂停 · 暂停时拖动转头 · 方向键切镜'
        }[mode];
        this.invalidate();
    }
    switchMode(mode){
        if(mode==='director'){
            if(this.mode!=='director'){this.setMode(mode);this.seek(this.frame)}
            this.play(!this.playing);
        }else if(mode==='walk'){
            if(this.mode==='walk')return;
            if(this.mode==='director'){
                const f=this.path(this.frame);
                const p=this.grid.nearest(f.p[0],f.p[1],2);
                if(p&&Math.abs(f.p[2]-p[2]-1.61)<1.27){
                    this.stand(p,f.yaw+this.pan[0],f.pitch+this.pan[1]);return;
                }
                const near=this.data.buildings.map(b=>[b,Math.hypot(b.place[0]-f.p[0],b.place[1]-f.p[1])]);
                const closest=near.sort((a,b)=>a[1]-b[1])[0][0];
                if(this.toDoor(closest)){notice('该机位远离地面，已定位到附近步行点');return}
            }
            if(this.selection>=0&&this.toDoor(this.data.buildings[this.selection]))return;
            if(!this.foot){this.toStop(this.stops[1]);return}
            this.setMode('walk');
        }else{
            if(this.mode==='director'&&this.selection>=0)this.orbit=this.forBuilding(this.data.buildings[this.selection]);
            if(this.mode==='walk'){
                const {x,y,z,yaw}=this.foot;
                this.orbit={center:[x,y,z+5],yaw,pitch:-.66,distance:136,lens:29};
            }
            this.setMode('orbit');
        }
        this.legend();
    }
    home(){
        this.selection=-1;
        this.setMode('orbit');
        this.fly(this.initial());
        this.legend();
    }
    forBuilding(b){
        const az=b.outward||[.12,-.99];
        let a=Math.atan2(az[0],-az[1]);
        const distance=range(2.35*b.radius+1.38*b.height,58,290);
        return {center:b.origin.slice(),yaw:a-.29,pitch:-.49,distance,lens:31};
    }
    fly(goal){
        const t=performance.now(),a=this.orbit;
        if(this.reduced){this.orbit=goal;this.flight=null}
        else this.flight={t,a,goal,dy:rotateTo(a.yaw,goal.yaw),
            rise:range(.29*norm3(minus(goal.center,a.center)),0,155)};
        this.invalidate();
    }
    visit(b){
        this.selection=b.index;
        this.setMode('orbit');
        this.fly(this.forBuilding(b));
        this.legend();
    }
    toStop(stop){
        const {p,yaw,pitch}=this.path(stop.n);
        const floor=this.grid.nearest(p[0],p[1],7);
        if(!floor){notice('此处没有连通的地面，请选择邻近位置');return false}
        this.stand(floor,yaw,pitch,stop.name);
        return true;
    }
    toDoor(b){
        // All views belong to the main walking component. The centre
        // ray of each view was checked against the full stage at bake time.
        const [x,y,eye,yaw,pitch]=b.door;
        this.stand([x,y,eye-1.61],yaw*deg,pitch*deg,b.name,b.index);
        return true;
    }
    stand([x,y,z],yaw,pitch,location=null,id=-1){
        this.selection=id;
        this.foot={x,y,z,ground:z,start:[x,y],yaw,pitch:range(pitch,-1.24,1.32),lens:21,location};
        this.setMode('walk');
        this.legend();
    }
    move(u,v){
        // Sample at less than half a cell, and try both wall tangents.
        const f=this.foot,dx=Math.cos(f.yaw)*u-Math.sin(f.yaw)*v,
              dy=Math.sin(f.yaw)*u+Math.cos(f.yaw)*v;
        const n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.074));
        const attempt=(x,y)=>{
            const z=this.grid.lookup(x,y);
            if(z===null||Math.abs(z-f.ground)>.254)return false;
            f.x=x;f.y=y;f.ground=z;
            return true;
        };
        let ok=false;
        for(let j=0;j<n;j++){
            const x=f.x+dx/n,y=f.y+dy/n;
            if(attempt(x,y)||(Math.abs(dx)>.00001&&attempt(x,f.y))||
                    (Math.abs(dy)>.00001&&attempt(f.x,y)))ok=true;
        }
        if((f.location||this.selection>=0)&&Math.hypot(f.start[0]-f.x,f.start[1]-f.y)>10){
            f.location=null;
            this.selection=-1;
            this.legend();
        }
        return ok;
    }
    translate(dx,dy){
        const a=this.orbit,c=a.center;
        c[0]=range(c[0]+Math.cos(a.yaw)*dx-Math.sin(a.yaw)*dy,-620,239);
        c[1]=range(c[1]+Math.sin(a.yaw)*dx+Math.cos(a.yaw)*dy,-740,191);
        c[2]=range(c[2],-6,59);
    }
    zoom(delta){
        if(this.mode==='director')return;
        this.flight=null;
        const a=Math.exp(range(delta,-.7,.7));
        if(this.mode==='walk')this.foot.lens=range(this.foot.lens/a,14,58);
        else this.orbit.distance=range(this.orbit.distance*a,12,1450);
        this.invalidate(true);
    }
    drag(dx,dy,move){
        this.flight=null;
        if(this.mode==='orbit'){
            let a=this.orbit;
            if(move){
                const k=36*a.distance/(a.lens*canvas.clientWidth);
                this.translate(-k*dx,k*dy/Math.max(.43,-Math.sin(a.pitch)));
                if(this.selection>=0&&norm3(minus(a.center,this.data.buildings[this.selection].origin))>45){
                    this.selection=-1;this.legend();
                }
            }else{
                a.yaw+=.005*dx;
                a.pitch=range(a.pitch-.0045*dy,-1.535,-.117);
            }
        }else if(this.mode==='walk'){
            const f=this.foot;
            f.yaw-=dx*.0038;f.pitch=range(f.pitch-dy*.0038,-1.4,1.465);
        }else{
            this.play(false);
            this.pan[0]-=dx*.0036;this.pan[1]=range(this.pan[1]-dy*.0036,-1.47,1.47);
        }
        this.invalidate(true);
    }
    play(yes){
        if(!yes&&!this.playing)return;
        this.playing=yes&&this.mode==='director';
        if(this.playing){
            if(this.frame>=this.data.sample_count-1)this.seek(0);
            this.epoch=performance.now()-this.frame*(1000/24);
            this.pan=[0,0];
        }
        byId('go').querySelector('use').setAttribute('href',this.playing?'#pause':'#play');
        byId('go').setAttribute('aria-label',this.playing?'暂停':'播放');
        this.invalidate();
    }
    seek(n){
        this.frame=range(Math.floor(n),0,this.data.sample_count-1);
        this.pan=[0,0];
        this.shot=this.data.cuts.findIndex(s=>this.frame<s.stop);
        this.legend();
        byId('progress').value=this.frame;
        byId('tc').textContent=frameTime(this.frame)+' / '+frameTime(this.data.sample_count);
        if(this.playing)this.epoch=performance.now()-this.frame*1000/24;
        this.invalidate();
    }
    toShot(i){
        this.setMode('director');
        this.seek(this.data.cuts[range(i,0,this.data.cuts.length-1)].first);
        this.invalidate();
    }
    legend(){
        const mode=this.mode,foot=this.foot,b=this.data.buildings[this.selection];
        let cap='',sub='',label='';
        if(mode==='director'){
            const i=this.shot,s=this.data.cuts[i];
            byId('sequence').textContent=String(i+1).padStart(2,'0')+' / '+this.data.cuts.length;
            byId('prev').disabled=i===0;
            byId('next').disabled=i===this.data.cuts.length-1;
            cap='梧桐深处　/　'+String(i+1).padStart(2,'0');
            label=s.title;
            sub='摄影机跟拍　·　实时三维';
        }else if(mode==='walk'){
            cap='步行　/　视高 1.61 m';
            label=foot.location||'校园漫步';
            sub=matchMedia('(pointer:coarse)').matches?'左侧摇杆行走 · 拖动画面转头':'W A S D 行走 · 拖动转头';
        }else if(b){
            label=b.name;
            cap='鼓楼　/　'+String(this.selection+1).padStart(3,'0');
            sub=b.grade==='heritage'?'历史建筑　·　细部重建':
                ({A:'重点外立面',B:'街景立面',C:'轮廓与窗列'}[b.grade]||'建筑复原')+
                (b.levels?'　·　约 '+b.levels+' 层':'')+
                (b.source==='estimate'?'　·　推定':'');
        }else{
            cap='GULOU　/　06';label='金陵秋色';sub='南京大学鼓楼校区　·　131 栋建筑';
        }
        byId('eyebrow').textContent=cap;
        byId('location').textContent=label;
        byId('caption').textContent=sub;
        byId('atdoor').hidden=mode!=='orbit'||!b?.entry||!b?.outward;
        for(const link of byId('presets').children)
            link.classList.toggle('active',link.dataset.label===label);
    }
    release(){
        this.keys.clear();
        this.fingers.clear();
        this.joy=[0,0];
        byId('pad').firstElementChild.style.transform='';
        this.padId=null;this.press=null;
    }
    tick(now,dt){
        if(this.flight){
            const {t,a,goal,dy,rise}=this.flight;
            const r=range((now-t)/1030,0,1),u=r*r*(3-2*r);
            this.orbit={center:plus(a.center,times(minus(goal.center,a.center),u)),
                yaw:a.yaw+u*dy,pitch:mix(a.pitch,goal.pitch,u),lens:mix(a.lens,goal.lens,u),
                distance:mix(a.distance,goal.distance,u)+rise*4*u*(1-u)};
            if(r===1)this.flight=null;
        }
        if(this.playing){
            let n=Math.max(this.frame,Math.floor((now-this.epoch)*.024));
            if(n!==this.frame){
                let epoch=this.epoch;
                this.seek(n);
                this.epoch=epoch;
            }
            if(n>=this.data.sample_count-1)this.play(false);
        }
        const k=(...codes)=>+codes.some(s=>this.keys.has(s));
        const u=k('KeyD','ArrowRight')-k('KeyA','ArrowLeft')+this.joy[0];
        const v=k('KeyW','ArrowUp')-k('KeyS','ArrowDown')+this.joy[1];
        if(this.mode==='walk'){
            const m=(k('ShiftLeft','ShiftRight')?3.67:1.66)*dt/Math.max(1,Math.hypot(u,v));
            if(u||v)this.move(u*m,v*m);
            this.foot.z=mix(this.foot.z,this.foot.ground,1-Math.exp(-dt*17));
            if(Math.abs(this.foot.z-this.foot.ground)<.0008)this.foot.z=this.foot.ground;
        }else if(this.mode==='orbit'&&this.keys.size){
            const m=this.orbit.distance*dt*(k('ShiftLeft','ShiftRight')?.92:.447);
            if(u||v){this.flight=null;this.translate(m*u,m*v)}
            this.orbit.yaw+=(k('KeyQ')-k('KeyE'))*dt;
            if(k('Minus','Equal'))this.zoom((k('Minus')-k('Equal'))*dt*1.23);
        }
    }
}
