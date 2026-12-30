let engine,world,tour;
async function start(){
    world=await restore();
    engine=chooseBackend(canvas,world);
    tone('描绘街巷与树影',94);
    await delayDraw();
    tour=new Navigation(world,engine);
    tour.attach();
    // Deep links use zero-based exposure numbers from the 24 fps film.
    // Never start moving when entering from a still or from the player.
    function joinFilm(){
        const m=/^#F([0-9]{4})$/.exec(location.hash);
        if(!m)return;
        const n=Number(m[1]);
        if(n>=world.sample_count){notice('此帧超出三维摄影机轨迹');return}
        tour.play(false);
        tour.setMode('director');
        tour.seek(n);
    }
    joinFilm();
    window.addEventListener('hashchange',joinFilm);
    engine.check();
    tone('校区已展开',100);
    await delayDraw();
    byId('welcome').hidden=true;
}
canvas.addEventListener('webglcontextlost',event=>{
    event.preventDefault();
    byId('welcome').hidden=false;
    tone('已暂停绘制。显卡资源不足，请关闭其他三维页面，再刷新此页。',100);
});
start().catch(err=>{
    console.error(err);
    tone('场景未能打开。'+err.message,100);
    document.body.dataset.error=err.message;
});
