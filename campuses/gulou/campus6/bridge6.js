// Installed only in the two adjacent files of an extracted Tour.
// Never send a local pathname to a network service or open another window.
(()=>{
    const {first,last}=document.currentScript.dataset;
    const movie=document.getElementById('movie');
    const a=document.createElement('a');
    const get=()=>movie?frame:tour?.frame;
    const refresh=()=>{
        const f=get();
        a.hidden=!(f>=+first&&f<+last);
        a.href=(movie?'Gulou-06':'Screen')+'.html#F'+String(f).padStart(4,'0');
    };
    a.id='crossing';
    a.textContent=movie?'进入三维 ↗':'正片 ↗';
    a.title=movie?'在三维沙盘中打开这一帧，可转头或切到步行':'在放映室打开当前三维机位';
    const css=document.createElement('style');
    css.textContent='#crossing:not([hidden]){display:inline-flex;align-items:center;white-space:nowrap;'+
        'text-decoration:none;letter-spacing:.03em;font-size:12px;color:#ffda91;min-height:27px}'+
        '#crossing:focus-visible,#crossing:hover{text-decoration:underline;text-underline-offset:4px}'+
        '#reel #crossing{margin:0 0 0 10px}#atlas #crossing{margin:0 4px}'+
        '@media(max-width:520px){#reel #crossing{margin:0 8px 0 0}#zone{display:none}}'+
        '@media(max-width:372px){#sequence{display:none}#reel #chapters{padding:0 6px}}';
    document.head.append(css);
    const watch=document.getElementById(movie?'num':'tc');
    if(movie)document.getElementById('zone').after(a);
    else document.getElementById('reel').append(a);
    a.addEventListener('focus',refresh);
    a.addEventListener('pointerenter',refresh);
    a.addEventListener('click',e=>{
        if(movie)movie.pause();
        else tour.play(false);
        refresh();
        if(a.hidden)e.preventDefault();
    });
    new MutationObserver(refresh).observe(watch,{childList:true,subtree:true});
    refresh();
})();
