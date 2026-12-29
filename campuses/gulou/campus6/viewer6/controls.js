// Pointer, keyboard, touchscreen and accessible HTML controls.
class Navigation extends Tour{
    invalidate(moving=false){
        if(moving)this.motion=performance.now()+139;
        if(this.waiting)return;
        this.waiting=true;
        requestAnimationFrame(t=>this.draw(t));
    }
    draw(t){
        this.waiting=false;
        const dt=this.t?range((t-this.t)/1000,0,.156):0;
        this.t=t;
        this.tick(t,dt);
        // Coalesce input while the previous GPU command list is in flight.
        if(this.engine.queued()){this.invalidate();return}
        const v=this.view(canvas.clientWidth||1,canvas.clientHeight||1);
        const onFilm=this.mode==='director',walking=this.mode==='walk';
        // Redraw only for input, a moving lens or the final full-quality pass.
        const active=!!(this.flight||this.playing||this.keys.size||this.joy.some(Boolean)||
            t<this.motion||(walking&&this.foot.z!==this.foot.ground));
        const index=onFilm?this.frame:-1;
        if(active&&this.playing&&this.presented===index&&this.lastLight===this.light){
            this.invalidate();return;
        }
        this.presented=index;this.lastLight=this.light;
        let exposure=1;
        if(onFilm){
            const name=this.data.cuts[this.shot].name;
            if(['foyer','stalls','lectern','balcony','history','timber','archive','math','lecture',
                'office','bottle','reading','chalk','frominside','corridor','sunlight'].includes(name))exposure=1.132;
            if(name==='threshold')exposure=1+.115*range((index-4930)/205,0,1);
        }
        this.engine.render(v,{frame:index,light:this.light,selection:this.mode==='orbit'&&this.selection>=0?this.selection+2:0,
            target:this.mode==='orbit'?this.orbit.center:null,active,exposure});
        this.current=v;
        if(this.chart)this.chart.update(v);
        if(active)this.invalidate();
    }
    keyboard(e){
        const k=e.code;
        if(document.querySelector('dialog[open]'))return;
        if(this.opening){
            if(k==='Escape'){e.preventDefault();this.closeList()}
            return;
        }
        if(e.metaKey||e.ctrlKey||e.altKey)return;
        if(k==='Tab'||k==='Enter')return;
        if(e.target===byId('progress')&&['ArrowRight','ArrowLeft','ArrowUp','ArrowDown'].includes(k))return;
        if(k==='Space'&&e.target.closest('button')&&e.target.matches(':focus-visible'))return;
        if(k==='Escape'){
            if(document.body.classList.contains('clean'))this.clean(false);
            else if(this.mode==='director')this.switchMode('orbit');
            else this.home();
            return;
        }
        if(!e.repeat){
            if(k==='KeyF'){e.preventDefault();this.list(this.mode==='director');return}
            if(k==='KeyH'){this.clean(!document.body.classList.contains('clean'));return}
            if(k==='Digit1'){this.switchMode('orbit');return}
            if(k==='Digit2'){this.switchMode('walk');return}
            if(k==='Digit3'){this.switchMode('director');return}
        }
        if(this.mode==='director'){
            if(k==='Space'){if(!e.repeat)this.play(!this.playing)}
            else if(k==='ArrowRight'||k==='ArrowLeft'){this.toShot(this.shot+(k==='ArrowRight'?1:-1))}
            else return;
            e.preventDefault();return;
        }
        if(['KeyA','KeyD','KeyW','KeyS','ArrowLeft','ArrowRight','ArrowUp','ArrowDown',
            'Minus','Equal','KeyQ','KeyE','ShiftLeft','ShiftRight'].includes(k)){
            e.preventDefault();
            this.keys.add(k);this.invalidate();
        }
    }
    clean(enabled){
        document.body.classList.toggle('clean',enabled);
        byId('show').hidden=!enabled;
        if(!enabled)this.invalidate();
    }
    touches(){
        const loc=[...this.fingers.values()],a=loc[0];
        if(!a)return null;
        const b=loc[1]||a;
        return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y)};
    }
    touchHandlers(){
        canvas.addEventListener('contextmenu',e=>e.preventDefault());
        canvas.addEventListener('pointerdown',e=>{
            e.preventDefault();
            canvas.focus({preventScroll:true});
            canvas.setPointerCapture(e.pointerId);
            this.fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});
            this.press=this.fingers.size===1&&!e.button?[e.clientX,e.clientY]:null;
        });
        canvas.addEventListener('pointermove',e=>{
            if(!this.fingers.has(e.pointerId))return;
            let a=this.touches();
            this.fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});
            let b=this.touches();
            if(this.press){
                if(Math.hypot(e.clientX-this.press[0],e.clientY-this.press[1])<4)return;
                this.press=null;
            }
            if(a.d>6&&b.d>6)this.zoom(Math.log(a.d/b.d));
            this.drag(b.x-a.x,b.y-a.y,!!(e.buttons&6)||e.shiftKey||this.fingers.size>1);
        });
        const lift=e=>{
            if(!this.fingers.delete(e.pointerId))return;
            if(this.press&&e.type==='pointerup'){
                if(this.mode==='orbit'){
                    const id=this.engine.pick(e.clientX,e.clientY);
                    if(id>=0&&id<this.data.buildings.length)this.visit(this.data.buildings[id]);
                    else if(this.selection>=0){this.selection=-1;this.legend();this.invalidate()}
                }else if(this.mode==='director')this.play(!this.playing);
            }
            this.press=null;
        };
        for(const t of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(t,lift);
        canvas.addEventListener('wheel',e=>{
            e.preventDefault();this.zoom(e.deltaY*(e.deltaMode?.054:.00147));
        },{passive:false});
        const pad=byId('pad');
        const steer=e=>{
            if(e.pointerId!==this.padId)return;
            const rect=pad.getBoundingClientRect(),r=rect.width*.328;
            const x=(e.clientX-rect.left-rect.width*.5)/r,y=(e.clientY-rect.top-rect.height*.5)/r;
            const f=1/Math.max(1,Math.hypot(x,y));
            pad.firstElementChild.style.transform='translate('+x*r*f+'px,'+y*r*f+'px)';
            this.joy=[x*f,-y*f];this.invalidate();
        };
        pad.onpointerdown=e=>{
            pad.setPointerCapture(e.pointerId);this.padId=e.pointerId;steer(e);
        };
        pad.onpointermove=steer;
        pad.onlostpointercapture=e=>{
            if(this.padId!==e.pointerId)return;
            this.joy=[0,0];this.padId=null;
            pad.firstElementChild.style.transform='';
            this.invalidate();
        };
    }
    list(film=false){
        this.release();this.play(false);
        this.opening=film?'cuts':'locations';
        byId('scrim').hidden=byId('drawer').hidden=false;
        byId('stage').inert=byId('toolbar').inert=true;
        byId('heading').textContent=film?'摄影机目录':'地点索引';
        byId('categories').hidden=film;
        this.filter='all';
        byId('find').value='';
        byId('find').placeholder=film?'搜索镜头或序号':'搜索建筑、地名';
        this.showList();
        if(!matchMedia('(pointer:coarse)').matches)byId('find').focus();
    }
    closeList(){
        this.opening=null;
        byId('scrim').hidden=byId('drawer').hidden=true;
        byId('stage').inert=byId('toolbar').inert=false;
        canvas.focus({preventScroll:true});
    }
    showList(){
        const box=byId('places'),film=this.opening==='cuts';
        const needle=byId('find').value.toLowerCase().trim().replace(/\s+/g,'');
        for(const el of byId('categories').children)
            el.setAttribute('aria-pressed',el.dataset.category===this.filter);
        const list=document.createDocumentFragment();
        const row=(n,name,tag,match,fn,active=false)=>{
            if(![name,String(n),match].join(' ').toLowerCase().replace(/\s+/g,'').includes(needle))return;
            const bt=document.createElement('button'),idx=document.createElement('span'),small=document.createElement('small');
            idx.className='order';idx.textContent=n;
            small.textContent=tag;
            bt.append(idx,name,small);
            if(active)bt.setAttribute('aria-current','true');
            bt.onclick=()=>{this.closeList();fn()};
            list.append(bt);
        };
        if(film){
            this.data.cuts.forEach((c,i)=>row(String(i+1).padStart(2,'0'),c.title,frameTime(c.first),c.name,
                ()=>this.toShot(i),this.shot===i));
        }else{
            if(this.filter!=='main')for(const stop of this.stops)
                row('◇',stop.name,'取景点',stop.code,()=>this.toStop(stop));
            if(this.filter!=='stop'){
                const byWeight=b=>b.grade==='heritage'?labelOrder.indexOf(b.code):100+b.index;
                const ai=this.data.buildings.slice().sort((a,b)=>byWeight(a)-byWeight(b));
                for(const b of ai){
                    const primary=b.grade==='heritage';
                    if(this.filter==='main'&&!primary)continue;
                    row(String(b.index+1).padStart(3,'0'),b.name,primary?'重点建筑':(b.levels?'约 '+b.levels+' 层':'楼栋'),
                        b.id+' '+b.code,()=>this.visit(b),this.selection===b.index);
                }
            }
        }
        if(!list.childElementCount)list.append('没有找到此地点，试试输入更短的名称。');
        box.replaceChildren(list);box.scrollTop=0;
        if(!needle&&film)box.querySelector('[aria-current]')?.scrollIntoView({block:'center'});
    }
    attach(){
        for(let btn of modeButtons)btn.onclick=()=>this.switchMode(btn.dataset.mode);
        const click=(id,f)=>byId(id).addEventListener('click',f);
        click('home',()=>this.home());
        click('light',()=>{
            this.light=(this.light+1)%lights.length;
            byId('light').querySelector('span').textContent=lights[this.light].name;
            this.invalidate();
        });
        click('north',()=>{
            if(this.mode==='orbit')this.fly({...this.orbit,yaw:0});
            else if(this.mode==='walk'){this.foot.yaw=0;this.invalidate()}
        });
        click('closer',()=>this.zoom(-.27));click('further',()=>this.zoom(.27));
        click('names',()=>{
            if(this.mode==='director')this.guideNames=!this.guideNames;
            else this.markers=!this.markers;
            byId('names').setAttribute('aria-pressed',this.mode==='director'?this.guideNames:this.markers);
            this.invalidate();
        });
        click('clean',()=>this.clean(true));click('show',()=>this.clean(false));
        click('atdoor',()=>this.toDoor(this.data.buildings[this.selection]));
        click('catalog',()=>this.list());click('chapters',()=>this.list(true));
        click('go',()=>this.play(!this.playing));
        click('prev',()=>this.toShot(this.shot-1));
        click('next',()=>this.toShot(this.shot+1));
        click('scrim',()=>this.closeList());
        byId('drawer').querySelector('.close').onclick=()=>this.closeList();
        for(const el of byId('categories').children)el.onclick=()=>{
            this.filter=el.dataset.category;this.showList();
        };
        byId('find').oninput=()=>this.showList();
        byId('find').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)byId('places').querySelector('button')?.click()};
        const progress=byId('progress');
        progress.max=this.data.sample_count-1;
        progress.oninput=()=>{this.play(false);this.seek(+progress.value);this.invalidate(true)};
        for(const dialog of document.querySelectorAll('dialog')){
            dialog.querySelector('.close').onclick=()=>dialog.close();
            dialog.addEventListener('click',e=>{
                if(e.target!==dialog)return;
                let b=dialog.getBoundingClientRect();
                if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)dialog.close();
            });
        }
        click('manual',()=>{this.release();this.play(false);byId('about').showModal()});
        if(!document.fullscreenEnabled)byId('full').hidden=true;
        else click('full',async()=>{
            try{
                if(document.fullscreenElement)await document.exitFullscreen();
                else await document.documentElement.requestFullscreen();
            }catch(e){notice('当前设备无法全屏显示')}
        });
        const presets=['north','hall','avenue','museum','88778617','east','west','redmaple','gate'];
        for(const code of presets){
            const b=this.data.buildings.find(a=>a.code===code);
            const stop=this.stops.find(s=>s.code===code);
            const bt=document.createElement('button');
            bt.textContent=b?labelName(b):stop.name;
            bt.dataset.label=b?b.name:stop.name;
            bt.onclick=()=>b?this.visit(b):this.toStop(stop);
            byId('presets').append(bt);
        }
        addEventListener('keydown',e=>this.keyboard(e));
        addEventListener('keyup',e=>{this.keys.delete(e.code)});
        addEventListener('blur',()=>this.release());
        document.addEventListener('visibilitychange',()=>{if(document.hidden){this.release();this.play(false)}});
        addEventListener('resize',()=>this.invalidate());
        this.touchHandlers();
        this.chart=new Plan(this);
        this.legend();
        this.draw(performance.now());
    }
}
