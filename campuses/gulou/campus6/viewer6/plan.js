// Orthographic ground chart, footprint picking, and labels in the same
// X-east / Y-north system as the perspective camera.
class Plan{
    constructor(tour){
        this.tour=tour;
        this.world=tour.data;
        this.labels=[];
        this.w=1344;this.h=1468;
        this.k=1.46;
        this.base=document.createElement('canvas');
        this.base.width=this.w;this.base.height=this.h;
        this.landmarks=labelOrder.map(id=>this.world.buildings.find(b=>b.code===id)).filter(Boolean);
        for(const b of this.world.buildings){
            const anchor=document.createElement('button');
            anchor.hidden=true;
            anchor.textContent=labelName(b);
            anchor.onclick=()=>tour.visit(b);
            byId('markers').append(anchor);
            this.labels.push(anchor);
        }
        this.plot();
        byId('mini').onclick=()=>{
            tour.release();tour.play(false);
            this.paint(byId('sheet'),tour.current,true);
            byId('plan').showModal();
        };
        byId('sheet').onclick=e=>{
            const r=e.target.getBoundingClientRect();
            const x=((e.clientX-r.left)*this.w/r.width-this.w/2)/this.k-194;
            const y=-( (e.clientY-r.top)*this.h/r.height-this.h/2)/this.k-274;
            const b=this.pick(x,y);
            byId('plan').close();
            if(b){tour.visit(b);return}
            if(tour.mode==='walk'){
                const floor=this.world.grid.nearest(x,y,9);
                if(floor){tour.stand(floor,tour.foot.yaw,.035);return}
                notice('该区域没有可用地面，已切换到沙盘');
            }
            tour.selection=-1;
            tour.setMode('orbit');
            const z=this.world.grid.lookup(x,y)??-3;
            tour.fly({center:[x,y,z+4],yaw:tour.orbit.yaw,pitch:-.758,distance:191,lens:29});
            tour.legend();
        };
    }
    xy(x,y){
        return [(x+194)*this.k+this.w/2,(-y-274)*this.k+this.h/2];
    }
    path(ctx,ring){
        ctx.beginPath();
        for(const [x,y] of ring)ctx.lineTo(...this.xy(x,y));
        ctx.closePath();
    }
    pick(x,y){
        // Bent buildings can have their label in an open courtyard.
        const label=this.world.buildings.find(b=>Math.hypot(x-b.place[0],y-b.place[1])<1.5);
        if(label)return label;
        let best=null,dist=6;
        for(let b of this.world.buildings){
            const poly=b.ring;
            let inside=false;
            for(let i=0,j=poly.length-1;i<poly.length;j=i++){
                const [a,c]=poly[i],[u,v]=poly[j];
                if((c>y)!==(v>y)&&x<(u-a)*(y-c)/(v-c)+a)inside=!inside;
                const t=range(((x-a)*(u-a)+(y-c)*(v-c))/Math.max(.01,(u-a)**2+(v-c)**2),0,1);
                const d=Math.hypot(x-mix(a,u,t),y-mix(c,v,t));
                if(d<dist){dist=d;best=b}
            }
            if(inside)return b;
        }
        return best;
    }
    plot(){
        const ctx=this.base.getContext('2d',{willReadFrequently:true});
        ctx.fillStyle='#102522';
        ctx.fillRect(0,0,this.w,this.h);
        ctx.lineWidth=1;ctx.strokeStyle='#bdd6ca15';
        for(let i=-800;i<300;i+=50){
            ctx.beginPath();ctx.moveTo(...this.xy(i,240));ctx.lineTo(...this.xy(i,-800));
            ctx.moveTo(...this.xy(-655,i));ctx.lineTo(...this.xy(281,i));ctx.stroke();
        }
        ctx.fillStyle='#28443d';ctx.strokeStyle='#8ba797';ctx.lineWidth=2;
        this.path(ctx,this.world.border);ctx.fill();ctx.stroke();
        const plan=this.world.plan;
        const colors=['','#51716a','#496961','#478691','#3b5a54','#325545'];
        for(let type of [5,4,3,2,1]){
            ctx.fillStyle=ctx.strokeStyle=colors[type];ctx.lineWidth=.96;
            ctx.beginPath();
            let batch=0;
            for(let i=0;i<plan.length;i+=9){
                if(plan[i+2]!==type)continue;
                ctx.moveTo(...this.xy(plan[i],plan[i+1]));
                ctx.lineTo(...this.xy(plan[i+3],plan[i+4]));
                ctx.lineTo(...this.xy(plan[i+6],plan[i+7]));
                ctx.closePath();
                if(++batch===128){ctx.fill();ctx.stroke();ctx.beginPath();batch=0}
            }
            ctx.fill();ctx.stroke();
        }
        for(const b of this.world.buildings){
            ctx.fillStyle=b.grade==='heritage'?'#e3b37a':'#7c9c92';
            ctx.strokeStyle='#14342f';ctx.lineWidth=1.65;
            this.path(ctx,b.ring);ctx.fill();ctx.stroke();
        }
        ctx.strokeStyle=ctx.fillStyle='#cccdb3';ctx.lineWidth=3.2;
        ctx.font='bold 29px Georgia';ctx.textAlign='center';ctx.fillText('N',60,53);
        ctx.beginPath();ctx.moveTo(60,68);ctx.lineTo(47,114);ctx.lineTo(60,105);ctx.lineTo(73,114);
        ctx.closePath();ctx.fill();
        ctx.font='26px system-ui';ctx.fillText('100 m',52+50*this.k,this.h-69);
        ctx.beginPath();ctx.moveTo(52,this.h-57);ctx.lineTo(52,this.h-49);
        ctx.lineTo(52+100*this.k,this.h-49);ctx.lineTo(52+100*this.k,this.h-57);ctx.stroke();
    }
    annotate(ctx){
        const keep=['north','hall','museum','88778617','88778614','156205227','156229064',
            '99978640','east','west','sw','88779103','99978639','88779104'];
        const labeled=[];
        ctx.textAlign='center';ctx.lineJoin='round';ctx.lineWidth=8;
        ctx.font='500 31px "Noto Sans CJK SC",system-ui,sans-serif';
        for(const code of keep){
            const b=this.landmarks.find(a=>a.code===code);
            if(!b)continue;
            const text=labelName(b),width=ctx.measureText(text).width/2;
            let [x,y]=this.xy(...b.place);
            x=range(x,width+20,this.w-width-20);
            y-=22;
            for(const dy of [0,66,-44,106]){
                let v=y+dy;
                if(v<43||v>this.h-14||labeled.some(([a,c,r])=>Math.abs(a-x)<r+width+10&&Math.abs(v-c)<46))continue;
                ctx.strokeStyle='#0c211fee';ctx.fillStyle='#fffcdf';
                ctx.strokeText(text,x,v);ctx.fillText(text,x,v);
                labeled.push([x,v,width]);break;
            }
        }
    }
    paint(dest,v,detailed){
        if(!v)return;
        const ctx=dest.getContext('2d');
        ctx.drawImage(this.base,0,0,dest.width,dest.height);
        ctx.save();
        ctx.scale(dest.width/this.w,dest.height/this.h);
        const b=this.world.buildings[this.tour.selection];
        if(b&&this.tour.mode==='orbit'){
            this.path(ctx,b.ring);
            ctx.strokeStyle='#f2ca8a';ctx.lineWidth=7;ctx.fillStyle='#eee5c2';ctx.fill();ctx.stroke();
        }
        if(detailed)this.annotate(ctx);
        const from=this.tour.mode==='orbit'?this.tour.orbit.center:v.p;
        const [x,y]=this.xy(...from);
        ctx.translate(range(x,16,this.w-16),range(y,16,this.h-16));
        ctx.rotate(-v.yaw);
        const r=detailed?13:27;
        ctx.beginPath();ctx.moveTo(0,0);ctx.arc(0,0,r*6,-Math.PI/2-.52,-Math.PI/2+.52);
        ctx.closePath();ctx.fillStyle='#e5f4cf68';ctx.fill();
        ctx.beginPath();ctx.arc(0,0,r,0,turn);
        ctx.fillStyle='#fff8e7';ctx.strokeStyle='#112923';ctx.lineWidth=detailed?5:9;
        ctx.stroke();ctx.fill();
        ctx.restore();
    }
    update(v){
        byId('north').querySelector('svg').style.transform='rotate('+v.yaw+'rad)';
        this.paint(byId('overview'),v,false);
        const tour=this.tour,all=this.world.buildings;
        const w=canvas.clientWidth,h=canvas.clientHeight;
        const visible=new Set(),boxes=[];
        const small=w<670,flight=tour.mode==='director';
        const first=tour.mode==='orbit'?all[tour.selection]:null;
        if((flight?tour.guideNames:tour.markers)&&!document.body.classList.contains('clean')){
            const options=first?[first,...this.landmarks]:this.landmarks.slice();
            if(!flight&&tour.mode==='orbit'&&tour.orbit.distance<240)
                options.push(...all.filter(b=>!b.name.startsWith('未署名')&&!options.includes(b)&&
                    norm3(minus(b.place,tour.orbit.center))<145));
            const limit=small?3:w<1000?5:6;
            for(const b of options){
                if(visible.has(b.index))continue;
                const d=minus(b.roof,v.p),z=dot(d,v.dir);
                if(z<1||(tour.mode!=='orbit'&&z>158))continue;
                const x=w*(1+dot(d,v.right)/(z*v.nx))*.5;
                const y=h*(1-dot(d,v.up)/(z*v.ny))*.5-18;
                const span=18+labelName(b).length*6.5;
                if(x<span+8||x>w-span-13||y<(small?159:110)||y>h-134)continue;
                if(x>w-113-span||x<w*.46&&y>h-249||x>w-184-span&&y>h-251)continue;
                if(boxes.some(([a,c,r])=>Math.abs(a-x)<r+span+11&&Math.abs(c-y)<57))continue;
                const node=this.labels[b.index];
                node.hidden=false;
                node.style.left=Math.round(x)+'px';node.style.top=Math.round(y)+'px';
                node.classList.toggle('current',b===first);
                visible.add(b.index);boxes.push([x,y,span]);
                if(visible.size>=limit)break;
            }
        }
        for(const id of this.previous||[])if(!visible.has(id))this.labels[id].hidden=true;
        this.previous=visible;
    }
}
