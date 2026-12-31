// Regenerate the fully offline study from the committed gate and proof sheets.
// This generator reads the trusted local modules by name. No network or npm.
'use strict'
const fs=require('node:fs')
const path=require('node:path')
const {recover}=require('./enamel6.cjs')
const cards=[
  [
    "校名全景",
    "金字与抹灰",
    "檐口的影子掠过字面。留意「南」左边的亮带和「京」字下方的颗粒。",
    "Sunlight",
    0,
    {
      "id": "Hankou-Aurum",
      "eye": [
        -3.81,
        6.48,
        4.33
      ],
      "target": [
        -0.9,
        6.585,
        1.664
      ],
      "lens": 52,
      "focus": 4.1,
      "yaw": 56.5,
      "pitch": 5.2,
      "ev": -1.6
    },
    "Source",
    "Mineral"
  ],
  [
    "金属拉丝",
    "京 · 横画",
    "沿着横画看光泽的方向，观察边缘转折和局部失光。",
    "Enamel",
    1,
    {
      "id": "Draw",
      "eye": [
        -1.302,
        6.3,
        2.35
      ],
      "target": [
        -0.591,
        6.55,
        1.632
      ],
      "lens": 73,
      "yaw": 73,
      "pitch": 6.1,
      "ev": -1.42,
      "focus": 1.045,
      "nearLimit": 0
    },
    "Source",
    "Enamel"
  ],
  [
    "红色清漆",
    "紧 · 右柱",
    "红色底漆有细小起伏。清漆在笔画的折面上留下第二层反光。",
    "Enamel",
    2,
    {
      "id": "Glaze",
      "eye": [
        5.95,
        3.5,
        1.612
      ],
      "target": [
        5.35,
        3.74,
        1.006
      ],
      "lens": 67,
      "yaw": -54,
      "pitch": 26,
      "ev": -1,
      "focus": 0.858,
      "nearLimit": 0
    },
    "Source",
    "Enamel"
  ],
  [
    "砂浆颗粒",
    "檐下墙身",
    "保留原来的纵向雨痕，在细孔和砂粒之间观察斜光。",
    "Mineral",
    1,
    {
      "id": "Pore",
      "eye": [
        -1.27,
        6.28,
        2.389
      ],
      "target": [
        -0.534,
        6.581,
        1.535
      ],
      "lens": 82,
      "focus": 1.15,
      "nearLimit": 0,
      "yaw": 72,
      "pitch": 13,
      "ev": -1.13
    },
    "Enamel",
    "Mineral"
  ],
  [
    "路面标线",
    "磨损与露底",
    "标线跟随底层沥青起伏。右边的漆面有细小露底。",
    "Enamel",
    3,
    {
      "id": "Inlay",
      "eye": [
        -4.088,
        0.223,
        7.78
      ],
      "target": [
        -3.9,
        0,
        6.57
      ],
      "lens": 45,
      "yaw": -38,
      "pitch": 14,
      "ev": -1.1,
      "focus": 1.07,
      "nearLimit": 2.5
    },
    "Source",
    "Enamel"
  ],
  [
    "警示涂层",
    "路桩黄环",
    "黄色套环原来和地面漆共用纹理。观察细砂和涂层的差别。",
    "Mineral",
    0,
    {
      "id": "Band",
      "eye": [
        -3.164,
        0.704,
        7.082
      ],
      "target": [
        -3.641,
        0.6,
        6.691
      ],
      "lens": 63,
      "focus": 0.57,
      "nearLimit": 1.15,
      "yaw": 11,
      "pitch": 23,
      "ev": -0.87
    },
    "Enamel",
    "Mineral"
  ],
  [
    "套环倒角",
    "路桩截面",
    "对照原来十边形的路桩和新做的六十四段圆弧。两边的材质相同。",
    "Roadside",
    1,
    {
      "id": "Band",
      "eye": [
        -3.164,
        0.704,
        7.082
      ],
      "target": [
        -3.641,
        0.6,
        6.691
      ],
      "lens": 63,
      "focus": 0.57,
      "nearLimit": 1.15,
      "yaw": 11,
      "pitch": 23,
      "ev": -0.5
    },
    "Mineral",
    "Roadside"
  ],
  [
    "轮胎与轮毂",
    "伸缩门下沿",
    "同一套材质，右侧重新制作轮胎、金属轮毂和支架，并根据铺地校正了高度。",
    "Roadside",
    0,
    {
      "id": "Axle",
      "eye": [
        -2.26,
        0.245,
        -0.57
      ],
      "target": [
        -3.31,
        0.149,
        -1.406
      ],
      "lens": 65,
      "focus": 1.238,
      "nearLimit": 1.5,
      "yaw": 24,
      "pitch": 11,
      "ev": 0.36
    },
    "Mineral",
    "Roadside"
  ],
  [
    "字影",
    "京 · 侧光",
    "低角度光线下，检查笔画的反射和投影。",
    "Enamel",
    0,
    {
      "id": "Jing",
      "eye": [
        -2.06,
        6.3,
        2.79
      ],
      "target": [
        -0.59,
        6.568,
        1.632
      ],
      "lens": 55,
      "yaw": 45,
      "pitch": 19,
      "ev": -1.42,
      "focus": 1.86,
      "nearLimit": 0
    },
    "Source",
    "Enamel"
  ],
  [
    "墙身接缝",
    "墙面起伏",
    "把分界线移到「紧」字右边，对照抹灰在横向接缝附近的细小起伏。",
    "Mineral",
    2,
    {
      "id": "Jin",
      "eye": [
        6.39,
        3.55,
        1.81
      ],
      "target": [
        5.32,
        3.716,
        1.01
      ],
      "lens": 46,
      "yaw": -59,
      "pitch": 23,
      "ev": -1.1,
      "focus": 1.32,
      "nearLimit": 2.05
    },
    "Enamel",
    "Mineral"
  ]
]
const sheets={Sunlight:[960,405],Enamel:[512,288],Mineral:[704,396],Roadside:[704,396]}
function registrySource(read){
 const files=['gatebytes6.cjs','gate4446.cjs','gatelacquer6.cjs','gatecoat6.cjs','gatecast6.cjs','gateroad6.cjs','gateshade6.cjs','gatepack6.cjs','gateoffline6.cjs','gatebuild6.cjs','gatephoto6.cjs','gatejpeg6.cjs']
 const sources=files.map(f=>JSON.stringify('./'+f)+':function(module,require){\n'+read(f)+'\n}').join(',\n')
 return "function registry(){\nconst factories={\n"+sources+"\n}\nconst done=Object.create(null)\nfunction req(k){if(!Object.prototype.hasOwnProperty.call(factories,k))throw Error('Unknown part')\nif(!done[k]){const m=done[k]={exports:{}};factories[k](m,req)}return done[k].exports}\nreturn req\n}"
}
const template=String.raw`<!doctype html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data: blob:; script-src 'unsafe-inline' blob:; worker-src blob:; base-uri 'none'; form-action 'none'; connect-src 'none'">
<title>檐下的金 · 南京大学鼓楼校区</title>
<style>__STYLE__</style>
</head>
<body>
<main>
<header>
 <div class="brand">
  <svg class="mark" viewBox="0 0 62 48" aria-hidden="true"><path d="M2 42H60M4 37H58M7 36V23H17M11 36V27H17M17 36V15H45V36M21 36V20H41V36M26 36V25H36V36M45 23H55V36M45 27H51V36M8 18H16M46 18H54M8 15H54M12 11H50M27 7H35M31 6V2M6 22H16M46 22H56"/></svg>
  <div><strong>南京大学 · 鼓楼</strong><small>汉口路校门　/　材质试片 06</small></div>
 </div>
 <div class="buttons">
   <button class="rim" id="shoot" aria-label="调光试拍" aria-expanded="false" aria-controls="panel"><svg viewBox="0 0 24 24"><path d="M3 7h4l2-3h6l2 3h4v13H3Z"/><circle cx="12" cy="13" r="4"/></svg><span class="t">调光试拍</span></button>
   <button class="fill" id="open"><svg viewBox="0 0 24 24"><path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/></svg>模型与贴图</button>
 </div>
</header>
<noscript>本地对照和模型构建需要启用 JavaScript。</noscript>
<div class="head">
 <div class="row"><h1 id="title">檐下的金</h1><span class="idx" id="number">01 <span>/ 10</span></span></div>
 <div class="switch" aria-label="查看方式" id="switch">
  <button data-cut="100">之前</button><button data-cut="50" aria-pressed="true">对照</button><button data-cut="0">之后</button>
 </div>
</div>
<figure>
 <div class="screen wide" id="scene">
  <div class="frame" id="frame">
   <canvas id="before" class="actual" aria-label="左侧对照"></canvas>
   <canvas id="after" class="actual" aria-label="右侧对照"></canvas>
   <span id="a" class="tag left"></span><span id="b" class="tag right"></span>
   <div class="guide" id="guide" aria-hidden="true"><i><svg viewBox="0 0 24 24"><path d="m8 7-5 5 5 5m8-10 5 5-5 5"/></svg></i></div>
   <input type="range" min="0" max="100" step="0.25" value="50" aria-label="拖动比较前后两幅画面" id="slider">
  </div>
  <button id="leave">退出全屏</button>
 </div>
 <figcaption class="toolbar">
  <p><strong id="caption">校名全景</strong><span id="description" aria-live="polite">正在读取本地照片</span></p>
  <div class="cues"><span class="mono" id="lens"></span>
    <button id="prev" class="rim" aria-label="上一组" title="上一组"><svg viewBox="0 0 24 24"><path d="m14 5-7 7 7 7"/></svg></button>
    <button id="next" class="rim" aria-label="下一组" title="下一组"><svg viewBox="0 0 24 24"><path d="m10 5 7 7-7 7"/></svg></button>
    <button id="expand" class="rim" aria-label="进入全屏" title="进入全屏"><svg viewBox="0 0 24 24"><path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/></svg></button>
  </div>
 </figcaption>
</figure>
<section id="panel" class="panel" hidden>
 <div class="bar"><div class="actions"><select id="model" aria-label="模型版本"><option value="Source">原始校门</option><option value="Enamel">第一遍上色</option><option value="Mineral">新版材质</option><option value="Roadside">新版近景</option></select>
 <select id="level" aria-label="渲染质量"><option value="0">试光 · 512 px</option><option value="1">检查 · 960 px</option><option value="2">精拍 · 1920 px</option></select></div>
 <div class="actions"><button id="reset">恢复机位</button><button class="fill" id="fire">拍摄</button><button class="rim" id="closePanel">收起</button></div></div>
 <div class="controls" id="dials"></div>
 <div id="shootJob" class="job" hidden><progress id="photoProgress" max="100" value="0"></progress><div class="row"><span id="photoState" role="status"></span><button id="stop" class="rim">停止试拍</button></div></div>
 <div class="bar"><p class="small" id="explain">用三维模型重新计算光影。首次拍摄需要生成模型，请在电脑上使用。</p><div class="actions" id="saves" hidden><a class="link rim" id="saveShot" download>保存照片</a><a class="link rim" id="savePose" download>相机参数</a><button id="compare">回到对照</button></div></div>
</section>
<nav id="strip" aria-label="选择对照组"></nav>
<footer><span>拖动分界线对照画面 · 方向键切换机位</span><div class="tools"><span class="mono">NJU–3D　/　GULOU</span><button id="about">资料与精度</button></div></footer>
</main>
<dialog id="downloads" aria-labelledby="filesHeading"><div class="sheet">
 <div class="top"><h2 id="filesHeading">模型与贴图</h2><button class="x" data-back="downloads" aria-label="关闭">✕</button></div>
 <p>选择一个版本，在本地生成文件。校验通过后点保存。建议使用桌面浏览器，构建时请保持页面打开。</p>
 <div id="editions"></div>
 <div id="fileJob" class="job" hidden><progress id="fileProgress" max="100" value="0"></progress><div class="row"><span id="fileState" role="status"></span><button id="abort" class="rim">取消</button><a class="link fill" id="store" download hidden>保存文件</a></div><code id="stamp"></code></div>
 <p>GLB 内嵌贴图，可用 Blender 的 glTF 2.0 导入器打开。贴图包附参数、线性遮罩和两种法线方向。</p>
</div></dialog>
<dialog id="notes" aria-labelledby="credits"><div class="sheet">
 <div class="top"><h2 id="credits">资料与精度</h2><button class="x" data-back="notes" aria-label="关闭">✕</button></div>
 <p>南京大学鼓楼校区 · 汉口路校门局部。本页离线工作，全部照片来自同一处三维场景。每组参考图采用相同的机位、光向和曝光。</p>
 <p>原始校门和两版上色模型各有 44,200 个三角面。套环和轮胎两组近景零件另有几何修改。近景版共 125,800 个三角面，保留校门位置和 30 张图。材质颜色、损耗和零件尺寸均为建模估算，未现场标定。路桩黄环尚未模拟逆反射。</p>
 <p>调光试拍从内嵌模型重新计算可见面、光照、遮蔽和高光，使用 CPU 光栅化和几何求交。试片采用不同的采样数和印片曲线。参考图为 JPEG。试拍使用统一的新版曲线，亮度可能与参考图不同。</p>
 <p>工程资料可在联网时查阅。<a href="https://github.com/txj1420119534-blip/NJU-3D/blob/56aff8db538ade0177fa17bceeeb0bb63226cbc3/campuses/gulou/notes/enamel-06.md" rel="noopener noreferrer" target="_blank">模型与方法</a>　<a href="https://github.com/txj1420119534-blip/NJU-3D/blob/56aff8db538ade0177fa17bceeeb0bb63226cbc3/campuses/gulou/campus6/patina6.json" rel="noopener noreferrer" target="_blank">Poly Haven · CC0 样本</a>　© <a href="https://www.openstreetmap.org/copyright" rel="noopener noreferrer" target="_blank">OpenStreetMap contributors · ODbL</a></p>
</div></dialog>
<div id="alerts" role="alert" hidden><span></span> <button id="dismiss">关闭</button></div>
<script id="payload" type="application/json">__DATA__</script>
<script>
__BUNDLE__
__CONTROLS__
</script>
</body>
</html>
`
const style=String.raw`*{box-sizing:border-box}html{color-scheme:dark;--ink:#f4efe3;--mute:#bbb7ac;--line:#343630;--gold:#edc77e;--page:#111311;--well:#1b1d19;--mono:ui-monospace,Consolas,monospace;--serif:"Noto Serif CJK SC","Songti SC","STSong",SimSun,serif;background:var(--page);color:var(--ink);font:15px/1.55 system-ui,"PingFang SC","Microsoft YaHei",sans-serif}body,h1,h2,h3,p,figure,fieldset{margin:0}body{min-height:100svh}button,select,input,a{font:inherit;color:inherit}button,a,select{touch-action:manipulation}button,a.link,select{border:1px solid transparent;border-radius:5px;min-height:40px;background:transparent;padding:8px 15px;text-decoration:none;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px;white-space:nowrap}button:hover,a.link:hover{background:#333630}button:disabled,select:disabled{opacity:.43;cursor:wait}button.rim,a.rim,select{border-color:#494c43;background:var(--well)}button.rim:hover,a.rim:hover{background:#31332d}.fill,.fill:hover,.link.fill,.link.fill:hover{background:var(--gold);color:#201b11;font-weight:580}.fill:hover,.link.fill:hover{filter:brightness(1.08)}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--gold);outline-offset:4px}button:disabled:hover{filter:none}svg{height:19px;width:19px;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}main{max-width:1540px;margin:auto;padding:0 clamp(20px,4vw,70px)}header,footer,.head,.toolbar,.cues,.row,.switch,.buttons,.top,.bar,.actions,nav,.brand,.labIntro{display:flex;align-items:center;gap:12px}header,footer,.head,.toolbar,.cues,.top,.bar{justify-content:space-between}header{padding:22px 0;border-bottom:1px solid var(--line)}.mark{width:50px;height:42px;color:var(--gold);stroke-width:1.35;flex-shrink:0}.brand{gap:16px;letter-spacing:.1em}.brand strong{font:600 19px/1.4 var(--serif);letter-spacing:.15em}.brand small{display:block;color:var(--mute);font-size:11px;letter-spacing:.08em}.mono,.over,.idx,output{font-family:var(--mono);font-size:12px;letter-spacing:.04em;font-variant-numeric:tabular-nums}.over{color:var(--gold);font-size:11px;letter-spacing:.16em}.head{margin:25px 0 19px;align-items:flex-end}.head h1{font:550 clamp(29px,3vw,45px)/1.24 var(--serif);letter-spacing:.07em}.head .row{gap:18px;align-items:baseline}.idx{color:var(--gold);font-size:14px}.idx span{color:#989a8f}.switch{background:#1a1d19;border:1px solid var(--line);padding:3px;border-radius:6px;gap:2px}.switch button{padding:5px 14px;min-height:32px;color:var(--mute);font-size:13px}.switch [aria-pressed=true]{background:#393b34;color:var(--ink)}.screen{position:relative;grid-template:minmax(0,1fr) / minmax(0,1fr);background:#090a09;isolation:isolate;display:grid;place-items:center;width:100%;height:clamp(340px,51svh,760px);overflow:hidden;border-radius:4px}.screen.wide{height:auto;aspect-ratio:64/27;max-height:61svh}.frame{position:relative;width:100%;height:100%;display:flex;justify-content:center;align-items:center;overflow:hidden;background:#121310;isolation:isolate}.actual{position:absolute;display:block;width:100%;height:100%;object-fit:contain}.frame input[type=range]{position:absolute;inset:0;opacity:0;cursor:ew-resize;width:100%;height:100%;margin:0;touch-action:pan-y;z-index:5}.frame input[type=range]::-webkit-slider-thumb{appearance:none;width:1px;height:100%}.frame input[type=range]:focus-visible{opacity:.001}.frame:focus-within{outline:2px solid var(--gold);outline-offset:-3px}.frame #after{clip-path:inset(0 0 0 var(--cut,50%))}.guide{position:absolute;top:0;bottom:0;width:2px;transform:translateX(-1px);left:var(--cut,50%);background:#fff7d7;box-shadow:0 0 4px #0005;pointer-events:none}.guide i{display:grid;place-items:center;position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);height:38px;width:38px;background:#fffae9;color:#201c16;border-radius:50%;box-shadow:0 3px 12px #0004}.guide svg{width:21px}.tag{position:absolute;top:14px;color:#fff9e9;font-size:12px;padding:6px 11px;border-radius:3px;background:#101110bd;pointer-events:none}.left{left:14px}.right{right:14px}.gold{color:var(--gold)}.toolbar{gap:16px;margin-top:14px}.toolbar p{color:var(--mute);font-size:14px}.toolbar strong{color:var(--ink);margin-right:12px;font-size:15px;letter-spacing:.04em}.cues{gap:10px}.cues button{padding:6px 9px;height:36px;min-height:32px}.cues svg{width:17px}.cues span{color:var(--mute);white-space:nowrap}#strip{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:10px;padding:23px 0 21px;overflow-x:auto;scrollbar-width:thin;scrollbar-color:#4f5046 transparent}.thumb{padding:0 0 3px;min-width:0;display:flex;gap:7px;flex-direction:column;align-items:flex-start;color:var(--mute);text-align:left;border:0}.thumb:hover{background:none}.thumb canvas{display:block;aspect-ratio:16/10;width:100%;height:auto;object-fit:cover;border-radius:3px;opacity:.72}.thumb span{display:block;width:100%;font-size:12px;overflow:hidden;text-overflow:ellipsis;letter-spacing:.025em}.thumb i{font:11px var(--mono);color:#9c9e93;margin-right:6px}.thumb:hover canvas,.thumb[aria-current=true] canvas{opacity:1}.thumb[aria-current=true] canvas{outline:2px solid var(--gold);outline-offset:-2px}.thumb[aria-current=true],.thumb[aria-current=true] i{color:var(--gold)}footer{padding:16px 0 28px;color:#a3a69b;font-size:12px;border-top:1px solid var(--line);flex-wrap:wrap;gap:6px}footer button{font-size:12px;min-height:26px;padding:0 5px;color:var(--mute)}dialog{padding:0;max-width:min(630px,94vw);width:100%;color:var(--ink);border:1px solid #46483f;background:#191b18;border-radius:10px;max-height:90svh;box-shadow:0 18px 65px #0006}dialog::backdrop{background:#000a;backdrop-filter:blur(4px)}.sheet{padding:clamp(18px,3vw,30px)}.sheet h2,.bar h2{font:600 26px var(--serif);letter-spacing:.06em}.x{min-height:32px;padding:6px 9px}.sheet p,.small{font-size:13px;color:var(--mute);line-height:1.7;margin:10px 0}.sheet ol{padding-left:21px;color:var(--mute);line-height:2}.sheet a:not(.link){color:var(--gold);overflow-wrap:anywhere}.entry{display:flex;justify-content:space-between;gap:12px;align-items:center;padding:14px 0;border-top:1px solid var(--line)}.entry strong{font-weight:550}.entry span{display:block;font-size:13px;color:var(--mute);margin-top:3px}.entry small{font:12px var(--mono);color:var(--gold);margin-left:6px}.entry button{font-size:13px;min-width:110px}.job{display:grid;gap:12px;padding-top:10px}.job .row{flex-wrap:wrap}.job code{font:11px/1.45 var(--mono);color:var(--mute);overflow-wrap:anywhere}.job .row .small{margin:0}progress{width:100%;height:5px;accent-color:var(--gold)}.panel{padding:18px 20px;border:1px solid var(--line);background:var(--well);margin-top:20px;border-radius:6px}.panel .row{flex-wrap:wrap;gap:14px}.controls{display:grid;grid-template-columns:repeat(5,1fr);gap:25px;margin:14px 0}.controls label{display:flex;flex-direction:column;gap:7px;min-width:0;color:var(--mute);font-size:13px}.controls span{display:flex;justify-content:space-between;gap:5px}.controls output{color:var(--gold)}.controls input{width:100%;margin:0;accent-color:var(--gold)}.panel .small{margin:5px 0 0}.panel select{font-size:13px;padding:7px 10px}.bar{flex-wrap:wrap}.panel .actions{gap:8px;flex-wrap:wrap}.busy{color:var(--gold)}[hidden]{display:none!important}#alerts{max-width:740px;background:#442522;padding:12px;border:1px solid #b8805e;position:fixed;bottom:20px;left:50%;transform:translateX(-50%);border-radius:5px;z-index:20}#alerts button{min-height:26px;padding:2px 9px}#scene:fullscreen{background:#080907;border-radius:0;width:100vw;height:100svh;max-height:none;aspect-ratio:auto}#scene:fullscreen .frame{margin:auto}#scene:fullscreen #leave{position:absolute;bottom:20px;right:20px;z-index:6;background:#171916de}#scene:not(:fullscreen) #leave{display:none}.tools{display:flex;align-items:center;gap:8px}.docName{font:12px var(--mono);color:var(--gold)}@media(max-width:1050px){#strip{grid-template-columns:repeat(10,117px);gap:12px}.controls{grid-template-columns:repeat(3,1fr)}.toolbar{align-items:flex-start}.screen{height:clamp(285px,50svh,620px)}.entry span{max-width:320px}}@media(max-width:690px){main{padding:0 14px}header{padding:15px 0}.brand{gap:9px}.brand strong{font-size:16px}.brand small{font-size:10px;letter-spacing:.03em}.mark{width:36px;height:32px}.buttons{gap:7px}.buttons button{font-size:13px;min-height:36px;padding:7px 10px}.buttons .t{display:none}.head{margin:16px 0 12px;align-items:center}.head .row{gap:7px}.idx{font-size:11px}.head h1{font-size:22px;letter-spacing:.025em}.switch button{font-size:12px;padding:4px 8px;min-height:28px}.screen{height:auto;aspect-ratio:16/9}.toolbar{gap:5px;align-items:center;flex-wrap:wrap;margin-top:10px}.toolbar p{font-size:13px;line-height:1.7}.toolbar strong{font-size:14px}.cues{margin-left:auto}.tag{top:7px;font-size:10px;padding:3px 7px}.left{left:7px}.right{right:7px}.guide i{width:29px;height:29px}.guide svg{width:18px}#strip{padding:12px 0 14px;grid-template-columns:repeat(10,94px);gap:9px}.thumb span{font-size:11px}.thumb i{margin-right:4px}.controls{grid-template-columns:repeat(2,1fr);gap:14px}.panel{padding:13px;margin-top:10px}.panel .actions,.panel .row{gap:6px}.entry{gap:8px}.entry button{padding:6px 7px;min-width:95px}.entry span{font-size:12px}.entry small{display:block;margin:3px 0 0}.bar button,.bar a.link{padding:6px 10px;font-size:13px}.bar select{width:auto;max-width:142px}.panel .small{font-size:12px}}@media(max-width:390px){.idx{display:none}.brand small{font-size:9px}.mark{display:none}.head h1{font-size:20px}.switch button{padding:4px 6px}.buttons button{padding:7px}.buttons svg{height:16px;width:16px}.buttons button.fill svg{display:none}}`
const controls=String.raw`;(async function main(){
  'use strict'
  const $=id=>document.getElementById(id),put=(id,value)=>{$(id).textContent=value}
  const visible=(id,show)=>{$(id).hidden=!show}
  const btn=(id,fn)=>$(id).addEventListener('click',fn)
  const all=s=>Array.from(document.querySelectorAll(s))
  const on=(el,evt,fn)=>el.addEventListener(evt,fn)
  const objUrls={}
  function url(id,data,type,name){
    if(objUrls[id])URL.revokeObjectURL(objUrls[id])
    const link=URL.createObjectURL(new Blob([data],{type}))
    objUrls[id]=link
    if($(id)){$(id).href=link;$(id).download=name}
    return link
  }
  function alertUser(text){
    $('alerts').querySelector('span').textContent=text
    visible('alerts',true)
  }
  btn('dismiss',()=>visible('alerts',false))
  const data=JSON.parse($('payload').textContent),cards=data.cards,boards={}
  const ids={Source:'原始校门',Enamel:'第一遍上色',Mineral:'新版材质',Roadside:'新版近景'}
  const frame=$('frame'),screen=$('scene'),slider=$('slider')
  let i=0,cut=50,actual=false,chosen=null,request=0,worker=null,job=null
  const pick=(x,n)=>String(x).padStart(n||2,'0')
  function fit(){
    const ratio=$('before').width/$('before').height,w=Math.min(screen.clientWidth,screen.clientHeight*ratio)
    frame.style.width=w+'px';frame.style.height=w/ratio+'px'
  }
  function setCut(x){
    const q=Math.min(100,Math.max(0,Number(x)))
    cut=q;slider.value=String(q)
    slider.setAttribute('aria-valuetext','左图 '+Math.round(q)+'%')
    frame.style.setProperty('--cut',q+'%')
    visible('guide',q>0&&q<100);visible('a',q>15);visible('b',q<85)
    all('[data-cut]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.cut===(q===0?0:q===100?100:50))))
  }
  const tile=(node,k,side,small=false)=>{
    const {image,w,h}=boards[cards[k][3]],y=3+cards[k][4]*(h+3),x=3+side*(w+3)
    if(x+w>image.naturalWidth||y+h>image.naturalHeight)throw Error('照片尺寸失配')
    node.width=small?256:w;node.height=small?160:h
    const width=small?Math.min(w,h*1.6):w
    node.getContext('2d').drawImage(image,x+(w-width)/2,y,width,h,0,0,node.width,node.height)
  }
  const dials=[
    ['yaw','光线方位',-90,90,.5,'°'],
    ['pitch','光线仰角',2,70,.1,'°'],
    ['ev','曝光',-3,1,.01,' EV'],
    ['orbit','绕焦点旋转',-30,30,1,'°'],
    ['zoom','焦距倍率',.8,1.65,.05,'×']
  ]
  for(const [key,label,min,max,step,suffix] of dials){
    const l=document.createElement('label')
    const span=document.createElement('span'),output=document.createElement('output')
    const r=document.createElement('input')
    Object.assign(r,{id:key,type:'range',step:String(step),min:String(min),max:String(max)})
    output.id=key+'Value';output.setAttribute('for',key)
    span.textContent=label;span.append(output)
    l.append(span,r);$('dials').append(l)
    on(r,'input',()=>{output.value=r.value+suffix})
  }
  function initPose(){
    const card=cards[i],pose=card[5]
    for(const [key,,,,,suffix] of dials){
      const value=pose[key]??(key==='zoom'?1:0)
      $(key).value=String(value);$(key+'Value').value=value+suffix
    }
    $('model').value=card[7]
  }
  function reference(v){
    actual=false
    const item=cards[i]
    screen.classList.toggle('wide',item[3]==='Sunlight')
    tile($('before'),i,0);tile($('after'),i,1)
    put('a',ids[item[6]]);put('b',ids[item[7]])
    put('description',item[2]);put('caption',item[1])
    put('lens',item[5].lens+' mm')
    put('explain','用三维模型重新计算光影。首次拍摄需要生成模型，请在电脑上使用。')
    visible('saves',false)
    setCut(v);fit()
  }
  function select(index){
    if(job==='photo')cancel()
    i=(index+cards.length)%cards.length
    if(!boards[cards[i][3]])return
    put('title',i===0?'檐下的金':cards[i][0])
    $('number').firstChild.nodeValue=pick(i+1)+' '
    initPose()
    reference(50)
    const nav=$('strip')
    Array.from(nav.children).forEach((b,j)=>{
      b.setAttribute('aria-current',String(j===i))
      if(i===j){
        const p=b.getBoundingClientRect(),r=nav.getBoundingClientRect()
        if(p.right>r.right||p.left<r.left)nav.scrollLeft+=p.left-r.left-(r.width-p.width)*.5
      }
    })
  }
  all('[data-cut]').forEach(b=>on(b,'click',()=>setCut(+b.dataset.cut)))
  on(slider,'input',()=>setCut(slider.value))
  btn('prev',()=>select(i-1));btn('next',()=>select(i+1))
  on(document,'keydown',event=>{
    if($('downloads').open||$('notes').open||event.altKey||event.ctrlKey||event.metaKey||
        ['SELECT','INPUT','TEXTAREA'].includes(event.target.tagName))return
    if(event.key==='ArrowLeft')select(i-1)
    if(event.key==='ArrowRight')select(i+1)
  })
  visible('expand',!!screen.requestFullscreen&&!!document.fullscreenEnabled)
  btn('expand',()=>screen.requestFullscreen().catch(()=>alertUser('当前浏览器未允许全屏。')))
  btn('leave',()=>{if(document.fullscreenElement)document.exitFullscreen()})
  on(document,'fullscreenchange',()=>requestAnimationFrame(fit));on(window,'resize',fit)
  if(typeof ResizeObserver==='function')new ResizeObserver(fit).observe(screen)
  function panel(open){
    visible('panel',open)
    $('shoot').setAttribute('aria-expanded',String(open))
    if(open&&$('panel').getBoundingClientRect().bottom>window.innerHeight)$('panel').scrollIntoView({block:'nearest'})
  }
  btn('shoot',()=>panel($('panel').hidden))
  btn('closePanel',()=>{if(job==='photo')cancel();panel(false);if(actual)reference(50)})
  btn('reset',()=>{if(job==='photo')cancel();initPose();reference(50)})
  btn('compare',()=>reference(50))
  btn('about',()=>$('notes').showModal())
  btn('open',()=>{
    if(job==='photo'){panel(true);put('photoState','请等待拍摄结束，或停止试拍后再构建文件。');return}
    $('downloads').showModal()
  })
  all('[data-back]').forEach(b=>on(b,'click',()=>$(b.dataset.back).close()))
  const variants=[
    ['Roadside','近景版','新材质，另有路桩、轮胎、轮毂和支架。','61.6 MB'],
    ['Mineral','纯材质版','保留原有几何，分离警示环和轮胎材质。','56.3 MB'],
    ['PBR','引擎贴图包','40 张 PNG、参数清单和说明。','109.1 MB'],
    ['Enamel','第一遍上色','拉丝字面、红漆、黑桩和地面漆。','42.1 MB'],
    ['Source','原始校门','还原仓库中的校门交换件。','4.2 MB']
  ]
  for(const [kind,title,note,amount] of variants){
    const row=document.createElement('div'),copy=document.createElement('div')
    const h=document.createElement('strong'),p=document.createElement('span'),size=document.createElement('small')
    const b=document.createElement('button')
    row.className='entry';h.textContent=title;size.textContent=amount;p.textContent=note
    h.append(size);copy.append(h,p)
    b.textContent=kind==='PBR'?'生成 ZIP':'生成 GLB'
    b.className=kind==='Roadside'?'fill':'rim';b.setAttribute('aria-label',title+' '+b.textContent)
    on(b,'click',()=>start(kind,null))
    row.append(copy,b);$('editions').append(row)
  }
  function lock(state){
    job=state
    all('#editions button,#fire,#model,#level,#dials input').forEach(b=>b.disabled=!!state)
    visible('shootJob',state==='photo')
    visible('abort',state==='file')
  }
  function terminate(){
    if(worker){worker.terminate();worker=null}
    if(objUrls.worker){URL.revokeObjectURL(objUrls.worker);delete objUrls.worker}
  }
  function cancel(){
    const file=job==='file'
    request++;terminate();lock(null)
    if(file)visible('fileJob',false)
  }
  on($('downloads'),'close',()=>{if(job==='file')cancel()})
  btn('abort',cancel);btn('stop',cancel)
  const fail=(error)=>{
    const file=job==='file'
    cancel()
    if(file){visible('fileJob',true);put('fileState',String(error));visible('fileProgress',false)}
    else alertUser(String(error))
  }
  function createWorker(){
    const src=registry.toString()+'\n'+bindHost.toString()+'\nbindHost(self)'
    try{
      const worker=new Worker(url('worker',src,'text/javascript'))
      return worker
    }catch(e){
      let stopped=false
      const w={terminate(){stopped=true},postMessage(data){setTimeout(()=>{if(!stopped)host.onmessage({data})},40)}}
      const host={postMessage(data){if(!stopped)w.onmessage({data})}}
      bindHost(host)
      return w
    }
  }
  function start(kind,settings){
    if(job)return
    const key=++request,slot=settings?'photo':'file'
    visible('alerts',false)
    if(!settings){
      terminate()
      visible('fileJob',true);visible('store',false);visible('fileProgress',true)
      put('stamp','')
      $('fileJob').scrollIntoView({block:'nearest'})
    }
    lock(slot)
    put(slot+'State','准备本地数据…')
    $(slot+'Progress').value=0
    try{
      if(!worker)worker=createWorker()
      worker.onerror=event=>{if(request===key)fail(event.message||'无法运行本地任务，请用新版桌面浏览器打开。')}
      worker.onmessage=async event=>{
        if(request!==key)return
        const r=event.data
        if(r.pct!=null){
          $(slot+'Progress').value=r.pct;put(slot+'State',r.caption)
          return
        }
        if(!r.ok){fail(r.error);return}
        try{
          if(r.photo){
            const image=new Image()
            image.src=url('saveShot',r.bytes,'image/jpeg',r.file)
            await image.decode()
            if(request!==key)return
            url('savePose',JSON.stringify(r.record,null,2),'application/json',r.file.replace('.jpg','.json'))
            const node=$('after')
            node.width=image.naturalWidth;node.height=image.naturalHeight
            node.getContext('2d').drawImage(image,0,0)
            tile($('before'),i,1)
            actual=true
            put('a','参考成片');put('b',ids[r.kind]+' · 试拍')
            put('caption','调光试拍')
            put('lens',Number(r.record.station.lens.toFixed(1))+' mm')
            put('description',r.record.opt.width+' × '+r.record.opt.height+'　'+r.record.opt.samples+' 次采样　'+r.record.opt.ev+' EV')
            put('explain','左边为选中机位的参考成片，右边为新拍摄的画面。改变机位后轮廓会错开。')
            visible('saves',true)
            setCut(0);fit()
          }else{
            terminate()
            url('store',r.bytes,r.kind==='PBR'?'application/zip':'model/gltf-binary',r.file)
            put('fileState','校验通过 · '+(r.bytes.length/1000000).toFixed(1)+' MB')
            put('stamp',r.file+' · SHA-256 '+r.sha)
            visible('store',true);visible('fileProgress',false)
            $('store').focus()
          }
          lock(null)
        }catch(e){fail(e.message)}
      }
      worker.postMessage({kind,shot:settings,source:data.asset})
    }catch(e){fail(e.message)}
  }
  btn('fire',()=>{
    const settings={level:Number($('level').value),station:cards[i][5],wide:cards[i][3]==='Sunlight'}
    for(const [key] of dials)settings[key]=Number($(key).value)
    start($('model').value,settings)
  })
  await Promise.all(Object.entries(data.sheets).map(async ([name,[w,h,b64]])=>{
    const image=new Image()
    image.src='data:image/jpeg;base64,'+b64
    await image.decode()
    boards[name]={image,w,h}
  }))
  for(let j=0;j<cards.length;j++){
    const b=document.createElement('button'),c=document.createElement('canvas'),label=document.createElement('span'),n=document.createElement('i')
    b.className='thumb';c.setAttribute('aria-hidden','true')
    tile(c,j,1,true)
    n.textContent=pick(j+1);label.append(n,cards[j][0]);b.append(c,label)
    on(b,'click',()=>select(j));$('strip').append(b)
  }
  select(0)
})().catch(e=>{
  const n=document.getElementById('alerts')
  n.querySelector('span').textContent='载入失败 · '+e.message
  n.hidden=false
})`
const worker=String.raw`// Session worker. The viewer sends only indices and bounded, numeric
// camera inputs. All geometry and material code is bundled in the file.
function bindHost(port){
  const req=registry(),maker=req('./gatebuild6.cjs')
  const {camera,setup}=req('./gateshade6.cjs')
  const {photography}=req('./gatephoto6.cjs')
  const {jpeg444}=req('./gatejpeg6.cjs')
  const {add,scale}=req('./gatecast6.cjs')
  const tell=(pct,caption)=>port.postMessage({pct,caption})
  const clamp=(x,lo,hi)=>Math.min(hi,Math.max(lo,x))
  let last,scene,model
  function select(kind,source){
    if(kind!==last){
      scene=null
      model=null
      last=null
      model=maker.assemble(kind,source,(pct,text)=>tell(Math.round(pct*.43),text))
      last=kind
    }
    return model
  }
  function take(m,kind,q){
    if(!scene){
      tell(46,'读取模型与切线')
      scene=setup(m.value)
    }
    const {station,level,yaw,pitch,ev,orbit,zoom}=q
    if(![0,1,2].includes(level)||![yaw,pitch,ev,orbit,zoom].every(Number.isFinite)||kind==='PBR')throw Error('机位参数有误')
    const width=[512,960,1920][level]
    const height=q.wide?width*27/64:width*9/16
    const h=Math.floor(height)
    const pose=camera(station,scene.g.m.nodes[0].translation)
    const pivot=add(pose.eye,scale(pose.fwd,station.focus||1))
    const a=clamp(orbit,-30,30)*Math.PI/180,c=Math.cos(a),s=Math.sin(a)
    const eye=add(pivot,scale([c*pose.fwd[0]+s*pose.fwd[2],pose.fwd[1],-s*pose.fwd[0]+c*pose.fwd[2]],-(station.focus||1)))
    const shot={id:station.id,eye,target:pivot,lens:station.lens*clamp(zoom,.8,1.65),focus:station.focus||1}
    const opt={width,height:h,yaw:clamp(yaw,-90,90),pitch:clamp(pitch,2,70),ev:clamp(ev,-3,1),
      samples:[1,4,8][level],raySun:true,grade:true,reflection:[12,24,48][level],spacing:[24,24,32][level],
      horizon:[3,4,5][level],radius:q.wide? .21:.13,spread:.0051,aperture:q.wide?4.5:11}
    const rgb=new Uint8Array(width*h*3),splits=[1,2,4][level]
    let hits
    for(let i=0;i<splits;i++){
      const row0=Math.floor(h*i/splits),row1=Math.floor(h*(i+1)/splits)
      tell(51+Math.floor(i*43/splits),'拍摄画面 '+(i+1)+' / '+splits)
      const frame=photography([scene],shot,{...opt,row0,row1})
      rgb.set(frame.pixels[0],row0*width*3)
      hits=hits?hits.map((v,k)=>v+frame.hits[k]):frame.hits
    }
    if(hits.reduce((a,b)=>a+b,0)!==width*h*opt.samples)throw Error('画幅不完整')
    tell(97,'写入照片')
    const bytes=jpeg444(width,h,rgb,95)
    return {ok:true,kind,photo:true,bytes,file:'G06-'+kind+'-'+station.id+'.jpg',record:{asset:m.file,sha256:m.sha256,station:shot,opt,hits,quality:95}}
  }
  port.onmessage=function(e){
    const {kind,source,shot}=e.data
    try{
      const m=select(kind,source)
      const r=shot?take(m,kind,shot):{ok:true,kind,bytes:m.value,file:m.file,sha:m.sha256}
      if(!shot){scene=null;last=null;model=null}
      port.postMessage(r,[r.bytes.buffer])
    }catch(err){port.postMessage({ok:false,error:err.message||String(err)})}
  }
}
`
function buildPage(read,asset,image){
  if(asset.length!==1823120)throw Error('Input asset')
  const data={cards,asset,sheets:{}}
  for(const [name,[w,h]] of Object.entries(sheets))data.sheets[name]=[w,h,image(name+'.jpg')]
  const script=registrySource(read)+'\n'+worker
  if(/<\/script/i.test(script+controls))throw Error('Embedded script')
  return template.replace('__STYLE__',()=>style)
    .replace('__DATA__',()=>JSON.stringify(data).replace(/</g,'\\u003c'))
    .replace('__BUNDLE__',()=>script)
    .replace('__CONTROLS__',()=>controls)
}
function main(args){
  if(args.length!==1||fs.existsSync(args[0]))throw Error('node gatelab6.cjs NEW_OUTPUT_DIR')
  recover()
  const files=path.resolve(__dirname,'../../../docs/evidence/campus-06')
  const page=fs.readFileSync(path.join(files,'Hankou.html'),'utf8')
  const row=page.split('\n').find(x=>x.startsWith('const DATA='))
  const {asset}=JSON.parse(row.slice(11).trim().replace(/;$/,''))
  const html=buildPage(f=>fs.readFileSync(path.join(__dirname,f),'utf8'),asset,
    f=>fs.readFileSync(path.join(files,f)).toString('base64'))
  fs.mkdirSync(args[0])
  fs.writeFileSync(path.join(args[0],'Hankou-Lab.html'),html,{flag:'wx'})
}
if(require.main===module)main(process.argv.slice(2))
module.exports={buildPage,registrySource}
