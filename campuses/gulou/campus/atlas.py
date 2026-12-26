"""Offline interactive plan from survey.py's metric.json. No web requests."""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path


def ring(points):
    return 'M'+' '.join(f'{x:.2f},{-y:.2f}' for x,y in points)+'Z'


def land(triangles):
    """Cancel internal triangle seams in each projected surface."""
    edges = Counter()
    for triangle in triangles:
        for i, a in enumerate(triangle):
            b = triangle[i-1]
            edges[tuple(sorted((tuple(a),tuple(b))))] += 1
    adjacent = {}
    for (a,b),count in edges.items():
        if count%2:
            adjacent.setdefault(a,set()).add(b)
            adjacent.setdefault(b,set()).add(a)
    result = []
    while adjacent:
        start = p = next(iter(adjacent))
        points = [p]
        while True:
            q = min(adjacent[p])
            for a,b in ((p,q),(q,p)):
                adjacent[a].remove(b)
                if not adjacent[a]:
                    del adjacent[a]
            if q==start:
                break
            points.append(q)
            p = q
        if len(points)>2:
            result.append(ring(points))
    return ''.join(result)


NAMES = {'north':'北大楼','west':'西大楼','hall':'大礼堂'}
USAGE = {'university':'大学建筑','school':'学校建筑','retail':'零售',
         'dormitory':'宿舍','commercial':'商业','apartments':'公寓','yes':'未标注用途'}


def diagram(data):
    svg = ['<path class="boundary" d="'+ring(data['border'])+'"/>']
    for key in ('lawn','asphalt','parking','walk','pond'):
        path = land(data['ground'][key])
        if path:
            svg.append(f'<path class="{key}" fill-rule="evenodd" d="{path}"/>')
    for _,sport,_,outline in sorted(data['sports'],key=lambda item:item[1]=='soccer'):
        style = 'track' if sport in ('athletics','running') else 'turf' if sport=='soccer' else 'play'
        svg.append(f'<path class="{style}" d="{ring(outline)}"/>')
    for x,y,variant,size in data['trees']:
        svg.append(f'<circle class="tree{int(variant)%3}" cx="{x:.1f}" cy="{-y:.1f}" r="{4.1*size:.1f}"/>')
    for name,x,y in data['report']['gates']:
        svg.append(f'<circle class="gate" cx="{x:.1f}" cy="{-y:.1f}" r="3.7"><title>{escape(name or "出入口")}</title></circle>')
    rows = []
    for i,b in enumerate(data['buildings']):
        coords = b['ring']
        area = abs(sum(x*coords[j-1][1]-y*coords[j-1][0] for j,(x,y) in enumerate(coords)))/2
        x,y,_,w,d = b['frame']
        label = b['label'] or f'未命名建筑 {i+1:03d}'
        row = dict(key=b['asset'],name=label,short=NAMES.get(b['asset'],label),
                   index=i+1,osm=str(b['id']),other=str(b.get('also','')),
                   kind=USAGE.get(b['kind'],b['kind']),levels=b['levels'],height=b['height'],
                   x=round(x,2),y=round(-y,2),area=round(area,1),w=round(w,1),d=round(d,1))
        rows.append(row)
        style = 'focus' if b['asset'] else 'mass'
        svg.append(f'<path data-i="{i}" class="b {style}" d="{ring(coords)}"><title>{escape(label)}</title></path>')
    return ''.join(svg),rows


# All names from the OSM extract are text nodes, including in dynamic labels.
PAGE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<title>南京大学 · 鼓楼校区建筑总图</title>
<style>
:root{--ink:#1d3835;--red:#9c4227;--green:#214d46;--muted:#566c66;--paper:#fbfaf5;--hair:#d5dbd0}
*{box-sizing:border-box}
body{margin:0;height:100vh;height:100dvh;display:flex;flex-direction:column;overflow:hidden;font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif;color:var(--ink);background:var(--paper);font-size:14px}
button,input{font:inherit;color:inherit}
button{cursor:pointer;background:none;border:0;padding:0}
button:focus-visible,input:focus-visible,[tabindex]:focus-visible{outline:2px solid #c3743d;outline-offset:-3px}
button:hover{color:var(--red)}
header{display:flex;align-items:center;gap:19px;background:#163e39;color:#fff7e7;padding:18px 29px;border-bottom:3px solid #cf995d;flex:none}
.mark{width:83px;height:49px;color:#ebc695;flex:none}
h1,h2{margin:0;font-family:"Noto Serif CJK SC","Songti SC",serif;font-weight:600;letter-spacing:.04em}
h1{font-size:23px;line-height:1.35}
.en{font-size:10px;color:#d3c7ab;letter-spacing:.23em;margin-top:5px}
.stats{margin-left:auto;display:flex;gap:30px;text-align:right;color:#d6e1d7;font-size:12px}
.stats strong{display:block;font:24px Georgia,serif;color:#fff5e0;margin-bottom:2px}
.stats small{font-size:14px}
main{display:grid;grid-template-columns:clamp(290px,25vw,351px) 1fr;flex:1;min-height:0}
aside{display:flex;flex-direction:column;min-height:0;border-right:1px solid #c5c9bf;overflow:hidden;background:#fffef9;z-index:3}
.filters{padding:22px 20px 13px;border-bottom:1px solid var(--hair)}
.caption{display:flex;justify-content:space-between;align-items:center;gap:10px}
.caption span{color:var(--muted);font-size:12px}
h2{font-size:19px}
#query{width:100%;height:42px;padding:0 12px;border:1px solid #c8d0c7;background:#f8f8f3;border-radius:4px;margin:16px 0 11px;font-size:13px}
.tabs{display:flex;gap:6px}
.tabs button{flex:1;border:1px solid #cad3cc;border-radius:4px;font-size:13px;height:32px}
.tabs [aria-pressed=true]{background:var(--green);color:white;border-color:var(--green)}
#details{padding:13px 20px 16px;background:#f5eee2;border-bottom:1px solid #e4d4bd;overflow:auto;flex:none;max-height:43%}
#details h2{font-size:17px;color:#803c2a;overflow-wrap:anywhere}
#close{flex:none;font-size:21px;width:25px}
.meta{font-size:12px;line-height:1.75;color:#354b44;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
#scope{border-top:1px solid #dfd3c3;margin-top:7px;padding-top:7px;font-size:12px;color:#795338}
#list{flex:1;min-height:0;overflow:auto;scrollbar-width:thin;scrollbar-color:#afbeb7 transparent}
.row{display:grid;grid-template-columns:32px minmax(0,1fr) 10px;width:100%;gap:8px;padding:13px 18px;text-align:left;align-items:center;border-bottom:1px solid #e7e9df}
.row:hover{background:#f0f3ea}
.row[aria-current=true]{background:#f3e5d1;box-shadow:inset 4px 0 var(--red)}
.number{font:14px Georgia,serif;color:#68847b}
.row b{font-size:14px;font-weight:500;overflow-wrap:anywhere}
.row small{display:block;color:var(--muted);font-size:11px;margin-top:3px}
.row.core .number,.row.core small{color:var(--red)}
.row.core b{font-weight:700}
.arrow{color:#83948c;font-size:18px}
#empty{margin:24px;font-size:14px;line-height:1.8}
#map{position:relative;overflow:hidden;isolation:isolate;background:#f3f1e8}
#plan{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab;user-select:none;outline-offset:-4px}
#plan.drag{cursor:grabbing}
.boundary{fill:#dde6d2;stroke:#809e88;stroke-width:1.45}
.asphalt{fill:#fcfbf7;stroke:#ced2c5;stroke-width:.53}
.parking{fill:#c8d2cd}
.walk{fill:#fffdf8}
.lawn{fill:#b6d0aa}
.pond{fill:#88c1ca;stroke:#397d85;stroke-width:.85}
.track,.play{fill:#dcb399;stroke:#fff8ec;stroke-width:.98}
.turf{fill:#8eae85;stroke:#f9fff1;stroke-width:.9}
.tree0{fill:#6e9c78;opacity:.60}
.tree1{fill:#80a977;opacity:.73}
.tree2{fill:#90ae81;opacity:.7}
.gate{fill:#fff8e6;stroke:#40594a;stroke-width:1.8}
.b{stroke-width:1.05;cursor:pointer;stroke-linejoin:round}
.mass{fill:#66847c;stroke:#345a53}
.focus{fill:#bc5a3d;stroke:#8a341e;stroke-width:1.85}
.b.off{opacity:.16;pointer-events:none}
.b.active,.b:not(.off):hover{fill:#e3a541;stroke:#733c1d;stroke-width:2}
#names text,#leaders text{font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif}
#names{pointer-events:none}
#names text{paint-order:stroke;stroke:#f6f5eb;stroke-width:3.6;stroke-linejoin:round;fill:#233f39;font-size:12px;font-weight:500}
#names text.key{fill:#89371e;font-size:14px;font-weight:bold}
#leaders .leader{cursor:pointer}
#leaders text{font-weight:600;fill:white;font-size:13px;pointer-events:none}
#leaders path{fill:none;stroke:#9c4227;stroke-width:1.3;pointer-events:none}
#compass{position:absolute;right:22px;top:20px;width:39px;pointer-events:none}
.actions{position:absolute;bottom:21px;right:21px;display:grid;gap:5px}
.actions button{width:40px;height:39px;border:1px solid #bdc8bf;background:#fffdf6;border-radius:4px;font-size:23px;line-height:1;box-shadow:0 2px 4px #1233}
.actions button:last-child{font-size:12px;font-weight:bold}
#legend{position:absolute;left:24px;bottom:22px;pointer-events:none;background:#f9f8f1ed;border:1px solid #d4d7ca;padding:14px 17px;font-size:12px;line-height:1.75}
#legend strong{font:600 14px "Noto Serif CJK SC",serif}
.keys{display:grid;grid-template-columns:repeat(2,auto);gap:3px 17px;margin:8px 0 10px}
.keys span:before{content:"";display:inline-block;background:var(--swatch);width:12px;height:10px;margin-right:6px;border:1px solid #16463a25}
#bar{border:solid var(--ink);height:6px;border-width:0 2px 2px;position:relative}
#distance{font:13px Georgia,serif;color:var(--ink)}
#scale{display:flex;align-items:center;gap:8px}
#hint{position:absolute;left:17px;top:9px;color:#65756d;font-size:12px;pointer-events:none}
footer{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 15px;font-size:11px;color:#405952;padding:10px 22px;background:#f3f2eb;border-top:1px solid #cdd6ce}
footer a{color:inherit}
@media(max-width:930px){.stats{gap:14px}.stats strong{font-size:18px}.stats div:first-child{display:none}#hint{display:none}#legend{left:12px;bottom:10px;padding:9px 12px}.keys{gap:1px 8px}.actions{right:12px;bottom:10px}}
@media(max-width:720px){
header{gap:10px;padding:9px 13px}.mark{width:51px;height:34px}h1{font-size:clamp(16px,4.5vw,21px);letter-spacing:0}.en{font-size:9px;letter-spacing:.1em;margin-top:2px}.stats{display:none}
main{display:flex;flex-direction:column-reverse}
#map{flex:1;min-height:0}
aside{height:39%;border-right:none;border-top:1px solid var(--hair)}
.filters{padding:8px 12px;display:grid;grid-template-columns:1fr auto;gap:6px;align-items:center}
.filters .caption{grid-column:1/-1}
.filters h2{font-size:15px}
#query{margin:0;height:33px;min-width:0;font-size:13px;padding:0 7px}
.tabs{gap:4px}.tabs button{flex:none;width:auto;min-width:34px;padding:0 5px;font-size:11px}
.row{padding:8px 13px}.row small{display:none}#details{padding:7px 12px;max-height:61%}
#details h2{font-size:15px}.meta{line-height:1.6}#scope{margin-top:2px;padding-top:2px}
#legend{font-size:10px;line-height:1.23;padding:5px;left:6px;bottom:7px}
#legend strong{display:none}.keys{display:flex;flex-direction:column;gap:2px;margin:0 0 4px}
.keys span:before{height:7px;width:8px;margin-right:3px}.keys span:nth-child(n+3){display:none}
#compass{width:24px;top:8px;right:10px}.actions{gap:4px;right:7px}
.actions button{width:33px;height:32px}.actions button:last-child{font-size:11px}
#distance{font-size:10px}footer{font-size:9px;padding:5px 8px;line-height:1.45;gap:1px}
}
</style>
</head>
<body>
<header>
<svg class="mark" viewBox="0 0 96 54" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
<path d="M0 51H96M6 50V39L3 37Q17 37 27 28H35M90 50V39L93 37Q79 37 69 28H61M35 50V22L29 18Q40 17 44 6H52Q56 17 67 18L61 22V50M30 16Q37 16 41 4H55Q59 16 66 16M34 22H62M32 28H64M7 39H35M61 39H89M40 23V28M48 23V28M56 23V28M43 50V42A5 5 0 0 1 53 42V50M13 43V48M20 43V48M27 43V48M69 43V48M76 43V48M83 43V48M40 32H56"/>
</svg>
<div><h1>南京大学 · 鼓楼校区建筑总图</h1><div class="en">NJU–3D　 /　 GULOU CAMPUS　 /　 01</div></div>
<div class="stats">@@STATS@@</div>
</header>
<main>
<aside>
<div class="filters">
<div class="caption"><h2>建筑索引</h2><span id="count" aria-live="polite"></span></div>
<input id="query" type="search" placeholder="搜索名称或编号" aria-label="搜索名称、编号或 OSM 编号">
<div class="tabs" aria-label="按建模进度筛选"><button data-filter="all" aria-pressed="true">全部</button><button data-filter="detail" aria-pressed="false">详模</button><button data-filter="mass" aria-pressed="false">概化</button></div>
</div>
<div id="details" hidden><div class="caption"><h2 id="name"></h2><button id="close" aria-label="关闭建筑详情">×</button></div>
<div class="meta" id="metadata"></div><div id="scope"></div></div>
<div id="list" aria-label="筛选结果"></div>
</aside>
<section id="map" aria-label="交互式校区平面">
<svg id="plan" tabindex="0" aria-label="拖动平移，滚轮缩放。键盘可用方向键、加减键或 Home。">
<defs><pattern id="grid" patternUnits="userSpaceOnUse" width="80" height="80"><path d="M80 0H0V80" stroke="#d4d7cf" stroke-width="1" fill="none"/><circle r="1.6" fill="#c6c9be"/></pattern></defs>
<rect width="100%" height="100%" fill="url(#grid)"/>
<g id="site">@@PATHS@@</g><g id="names"></g><g id="leaders"></g>
</svg>
<div id="hint">滚轮缩放　 /　 拖动平移　 /　 点击建筑查看详情</div>
<svg id="compass" viewBox="0 0 46 99" fill="#1e423b" aria-label="投影北向上">
<text x="23" y="15" text-anchor="middle" font-size="17" font-family="Georgia">N</text>
<circle cx="23" cy="48" r="19" stroke="#466159" fill="none" stroke-width="1"/>
<path d="M23 20L12 71L23 59L34 71Z" stroke="#1e423b"/><path d="M23 23V57L33 68Z" fill="#f3f1e8"/>
<text x="23" y="90" text-anchor="middle" font-size="12">网格北</text></svg>
<div class="actions"><button id="plus" title="放大" aria-label="放大">+</button><button id="minus" title="缩小" aria-label="缩小">−</button><button id="reset" title="回到全图">复位</button></div>
<div id="legend"><strong>图例</strong><div class="keys">
<span style="--swatch:#bc5a3d">重点详模</span><span style="--swatch:#66847c">概化体量</span>
<span style="--swatch:#dcb399">运动场地</span><span style="--swatch:#88c1ca">水面</span>
<span style="--swatch:#80a977">示意植被</span><span style="--swatch:#fcfbf7">道路步道</span>
</div>
<div id="scale"><div id="bar"></div><span id="distance"></span></div></div>
</section>
</main>
<footer><span>北大楼为局部原点 · EPSG:@@EPSG@@ · OSM 轮廓与推定植被，未经现场测绘</span>
<span>© OpenStreetMap contributors　 /　 ODbL 1.0　 ·　 www.openstreetmap.org/copyright</span></footer>
<script>
'use strict';
const buildings=@@DATA@@, box=@@BOUNDS@@;
const $=id=>document.getElementById(id), plan=$('plan'), map=$('map'), path=[...document.querySelectorAll('.b')];
const ids=buildings.map((b,i)=>i).sort((i,j)=>rank(i)-rank(j));
function rank(i){const b=buildings[i];return b.key?['north','west','hall'].indexOf(b.key):10+i}
const number=i=>String(buildings[i].index).padStart(3,'0');
const tabs=[...document.querySelectorAll('[data-filter]')];
let filter='all', selected=-1, visible=ids, width=1,height=1, scale=1, fit=1, cx=0,cy=0;
const clamp=(value,lo,hi)=>Math.max(lo,Math.min(hi,value));
const mx=x=>width/2+(x-cx)*scale,my=y=>height/2+(y-cy)*scale;
function node(parent,tag,attrs,content){
 const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
 for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
 if(content!==undefined)el.textContent=content;
 parent.append(el);return el;
}
const important=['中美文化交流中心','科学楼','文科楼','化学楼','东大楼','南京大学图书馆（鼓楼）','南园教学楼','南苑宾馆','拉贝故居','体育馆','南秀村1幢','声学楼','费彝民楼','教工食堂','南京大学医院'];
function labels(){
 const labels=$('names'),lines=$('leaders');labels.replaceChildren();lines.replaceChildren();
 const taken=[];
 const mobile=width<610;
 const reserve=(left,top,right,bottom)=>taken.push([left,top,right,bottom]);
 const free=(x,y,w,h)=>x>=3&&y>=5&&x+w<width-3&&y+h<height-6&&!taken.some(([a,b,c,d])=>x<c&&x+w>a&&y<d&&y+h>b);
 reserve(width-64,0,width,115);reserve(width-62,height-162,width,height);
 reserve(0,height-$('legend').offsetHeight-28,$('legend').offsetWidth+36,height);
 const candidates=[...new Set([selected,...ids.filter(i=>buildings[i].key),...important.map(s=>buildings.findIndex(o=>o.name===s)),...ids])];
 for(const i of candidates){
  if(i<0||!visible.includes(i)) continue;
  const b=buildings[i],x=mx(b.x),y=my(b.y);
  if(x<0||y<0||x>width||y>height) continue;
  if(b.key&&scale/fit<2.1&&visible.length>1){
   const j=rank(i), tx=Math.min(width-(mobile?61:94),mx(192));
   const ty=my(54)+(j-1)*Math.max(31,scale*66);
   const w=mobile?56:77;
   if(tx>x+14&&ty>16&&ty<height-18&&free(tx,ty-13,w,26)){
    const g=node(lines,'g',{class:'leader','data-i':i});
    node(g,'path',{d:'M'+x+','+y+' L'+(tx-12)+','+ty+' H'+tx});
    node(g,'circle',{cx:x,cy:y,r:3,fill:'#fff7db',stroke:'#853920','pointer-events':'none'});
    node(g,'rect',{x:tx,y:ty-12,width:w,height:24,rx:3,fill:selected===i?'#754728':'#9d442d'});
    node(g,'text',{x:tx+w/2,y:ty+5,'text-anchor':'middle'},b.short);
    reserve(tx-6,ty-14,tx+w+6,ty+14);continue;
   }
  }
  if(i!==selected&&!b.key&&((scale/fit<2&&!important.includes(b.name))||mobile&&scale/fit<1.55||
      (scale/fit<3&&b.name.startsWith('未命名'))))continue;
  const name=b.short.replace('南京大学图书馆（鼓楼）','图书馆'),w=name.length*(b.key?15:12)+8;
  const tx=x-w/2,ty=y-11;
  if(!free(tx,ty,w,22)&&i!==selected)continue;
  node(labels,'text',{class:b.key?'key':'',x:x,y:y+4,'text-anchor':'middle'},name);
  reserve(tx-5,ty-2,tx+w+5,ty+22);
 }
}
function draw(){
 cx=clamp(cx,box[0]-width/scale*.16,box[2]+width/scale*.16);
 cy=clamp(cy,box[1]-height/scale*.16,box[3]+height/scale*.16);
 $('site').setAttribute('transform','translate('+mx(0)+' '+my(0)+') scale('+scale+')');
 const size=100*scale;
 $('grid').setAttribute('patternTransform','translate('+mx(0)+' '+my(0)+') scale('+(size/80)+')');
 const m=[1,2,5,10,20,25,50,100,200,500].filter(v=>v*scale<=(width<600?52:115)).pop()||1;
 $('bar').style.width=m*scale+'px';$('distance').textContent=m+' m';
 labels();
}
function frame(){
 cx=(box[0]+box[2])/2;cy=(box[1]+box[3])/2;
 scale=fit;draw();
}
function resize(){
 const zoom=scale/fit; width=map.clientWidth;height=map.clientHeight;
 fit=Math.max(.025,Math.min((width-36)/(box[2]-box[0]),(height-52)/(box[3]-box[1])));
 scale=fit*zoom;
 if(zoom<1.01)frame();else draw();
}
function zoom(factor,x=width/2,y=height/2){
 const prev=scale;
 scale=clamp(scale*factor,fit,fit*20);
 cx+=(x-width/2)*(1/prev-1/scale);cy+=(y-height/2)*(1/prev-1/scale);
 draw();
}
function clearSelection(){
 if(selected>=0)path[selected].classList.remove('active');
 for(const el of $('list').querySelectorAll('[aria-current]'))el.removeAttribute('aria-current');
 selected=-1;$('details').hidden=true;
}
function pick(i,move){
 if(!visible.includes(i))return;
 clearSelection();selected=i;const b=buildings[i];
 path[i].classList.add('active');$('details').hidden=false;$('name').textContent=b.name;
 $('metadata').replaceChildren();
 const facts=['OSM '+b.osm+(b.other?' / '+b.other:'')+'　·　'+b.kind,
  '平面投影约 '+b.area.toLocaleString('zh-CN')+' m²',
  '外接框 '+b.w+' × '+b.d+' m',
  '框心东移 '+b.x.toFixed(1)+' m　北移 '+(-b.y).toFixed(1)+' m'];
 if(b.levels)facts.push('标注层数 '+b.levels);
 if(b.height)facts.push('OSM 高度字段 '+b.height);
 for(const fact of facts){const line=document.createElement('div');line.textContent=fact;$('metadata').append(line)}
 $('scope').textContent=({north:'重点详模 · 外立面、门厅与双侧楼梯',west:'重点详模 · 西大楼首稿',hall:'重点详模 · 观众席、舞台与门厅'})[b.key]||'概化体量 · 建筑高度和外观有待实测';
 const choice=$('list').querySelector('[data-i="'+i+'"]');
 if(choice){choice.setAttribute('aria-current','true');if(!move)choice.scrollIntoView({block:'nearest'})}
 if(move){cx=b.x;cy=b.y;scale=clamp(Math.min(width,height)*.41/Math.max(b.w,b.d),fit*2.3,fit*12)}
 draw();
}
function update(){
 clearSelection();const q=$('query').value.trim().toLowerCase();
 visible=ids.filter(i=>{const b=buildings[i];
  return (filter==='all'||!!b.key===(filter==='detail'))&&
  (b.name+' '+b.kind+' '+number(i)+' '+b.osm+' '+b.other).toLowerCase().includes(q)});
 $('count').textContent=visible.length+' / '+ids.length+' 栋';
 path.forEach((p,i)=>p.classList.toggle('off',!visible.includes(i)));
 const list=$('list');list.replaceChildren();list.scrollTop=0;
 for(const i of visible){
  const b=buildings[i],button=document.createElement('button');
  button.className='row'+(b.key?' core':'');button.dataset.i=i;
  const n=document.createElement('span');n.className='number';n.textContent=number(i);
  const text=document.createElement('span'),title=document.createElement('b'),sub=document.createElement('small');
  title.textContent=b.name;sub.textContent=(b.key?'重点详模':'概化体量')+'　/　'+b.kind;
  text.append(title,sub);const arrow=document.createElement('span');arrow.className='arrow';arrow.textContent='›';
  button.append(n,text,arrow);button.onclick=()=>pick(i,true);list.append(button);
 }
 if(!visible.length){const e=document.createElement('p');e.id='empty';e.textContent='没有匹配的建筑，请调整名称或筛选条件。';list.append(e)}
 tabs.forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.filter===filter)));
 frame();
}
$('query').addEventListener('input',update);
$('query').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing&&visible.length)pick(visible[0],true)});
tabs.forEach(el=>el.onclick=()=>{filter=el.dataset.filter;update()});
$('close').onclick=()=>{clearSelection();draw()};
$('reset').onclick=()=>{filter='all';$('query').value='';update()};
$('plus').onclick=()=>zoom(1.55);$('minus').onclick=()=>zoom(1/1.55);
plan.addEventListener('wheel',e=>{e.preventDefault();const r=plan.getBoundingClientRect();
 zoom(Math.exp(-clamp(e.deltaY,-350,350)*.0022),e.clientX-r.left,e.clientY-r.top)},{passive:false});
plan.addEventListener('keydown',e=>{
 const p=56/scale;
 switch(e.key){
  case 'ArrowUp':cy-=p;break;case 'ArrowDown':cy+=p;break;
  case 'ArrowLeft':cx-=p;break;case 'ArrowRight':cx+=p;break;
  case '+':case '=':zoom(1.45);break;case '-':zoom(1/1.45);break;
  case 'Home':frame();break;case 'Escape':clearSelection();break;default:return;
 }e.preventDefault();draw()
});
const pointers=new Map();let press=null;
function state(){
 const [a,b]=[...pointers.values()];
 return b?[(a[0]+b[0])/2,(a[1]+b[1])/2,Math.max(1,Math.hypot(a[0]-b[0],a[1]-b[1]))]:[...a,1];
}
plan.onpointerdown=e=>{
 if(e.button!==0)return;
 plan.setPointerCapture(e.pointerId);plan.classList.add('drag');
 pointers.set(e.pointerId,[e.clientX,e.clientY]);
 press=pointers.size===1?[e.clientX,e.clientY,e.target.closest('[data-i]')]:null;
};
plan.onpointermove=e=>{
 if(!pointers.has(e.pointerId))return;
 const [a,b,k]=state();pointers.set(e.pointerId,[e.clientX,e.clientY]);const [x,y,t]=state();
 if(press&&Math.hypot(x-press[0],y-press[1])>5)press=null;
 cx-=(x-a)/scale;cy-=(y-b)/scale;
 const r=plan.getBoundingClientRect();zoom(t/k,x-r.left,y-r.top);
};
plan.onpointerup=plan.onpointercancel=e=>{
 pointers.delete(e.pointerId);
 if(!pointers.size)plan.classList.remove('drag');
 if(press&&e.type==='pointerup'){
  if(press[2])pick(Number(press[2].dataset.i),false);
  else{clearSelection();draw()}
 }press=null;
};
resize();update();new ResizeObserver(resize).observe(map);
</script>
</body></html>"""


def compose(data):
    report = data['report']
    shapes,rows = diagram(data)
    if len(rows)!=report['bodies']:
        raise ValueError('Survey body count mismatch')
    x,y = zip(*data['border'])
    bounds = [min(x),-max(y),max(x),-min(y)]
    stats = (('校区边界面积',f"{report['area_m2']/10000:.2f} <small>ha</small>"),
             ('OSM 建筑记录',report['source_buildings']),('建筑主体',len(rows)),
             ('重点详模',sum(1 for b in rows if b['key'])))
    header = ''.join(f'<div><strong>{value}</strong>{title}</div>' for title,value in stats)
    payload = json.dumps(rows,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    return (PAGE.replace('@@EPSG@@',str(int(report['epsg']))).replace('@@STATS@@',header)
            .replace('@@BOUNDS@@',json.dumps(bounds)).replace('@@PATHS@@',shapes).replace('@@DATA@@',payload))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metric',type=Path)
    parser.add_argument('atlas',type=Path)
    args = parser.parse_args()
    result=compose(json.loads(args.metric.read_text(encoding='utf-8')))
    args.atlas.parent.mkdir(parents=True,exist_ok=True)
    with args.atlas.open('x',encoding='utf-8') as stream:
        stream.write(result)
