"""Plot the measured roof series and season-matched site checks as an SVG."""
from datetime import date
from pathlib import Path
import argparse
import json

BG="#f8f7f2"
INK="#152f34"
GREY="#4c6166"
TEAL="#0b7268"
CLAY="#b55532"
LINE="#d6deda"


def draw(data,out):
    rows={r["utc"][:10]:r["windows"] for r in data["scenes"]}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1376" height="760" viewBox="0 0 1376 760">',
         '<title>浦口校区　运动馆屋面观测与盛夏覆盖变化</title>',
         '<desc>有可用像素的运动馆窗口历次红光观测和九种位置的范围，及五个分区在三年八月的植被指数。</desc>',
         '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif">']
    def text(x,y,v,size=17,fill=INK,anchor="start",weight=400):
        svg.append(f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{v}</text>')
    def line(x,y,u,v,c=LINE,w=1):
        svg.append(f'<path d="M{x:.1f} {y:.1f} L{u:.1f} {v:.1f}" fill="none" stroke="{c}" stroke-width="{w}"/>')
    def box(x,y,w,h,c):
        svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{c}"/>')
    def dot(x,y,r,c):
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="{BG}" stroke-width="1"/>')
    box(0,0,1376,760,BG)
    box(0,0,1376,128,INK)
    text(49,59,"浦口校区    /    运动馆屋面与盛夏地表变化",33,"#ffffff",weight=700)
    text(51,99,"Sentinel-2    ·    2024 年 8 月至 2026 年 12 月    ·    10 米像素    ·    观测窗口按大道坐标定位",18,"#b5d5d2")
    text(1325,59,"NJU–3D    /    P20",21,"#d6e5e1","end",700)
    text(50,180,"左涤江运动馆屋面在 2025 年夏季变亮",24,weight=700)
    text(51,215,"红光波段反射率中位数。细线表示窗口平移 5 米后九种位置的范围。",16,GREY)
    x0,x1=109,759
    origin=date(2024,8,1)
    def x(d):return x0+(x1-x0)*(date.fromisoformat(d)-origin).days/(date(2027,1,1)-origin).days
    def y(v):return 525-v/8000*250
    a=x("2025-05-30")
    b=x("2025-08-18")
    box(a,269,b-a,256,"#f6e3d1")
    for v in (0,2000,4000,6000,8000):
        line(x0,y(v),x1,y(v))
        text(x0-15,y(v)+6,f"{v/10000:.1f}",15,GREY,"end")
    for day in ("2024-09-01","2025-01-01","2025-07-01","2026-01-01","2026-07-01","2026-12-01"):
        u=x(day)
        line(u,525,u,532,GREY)
        text(u,554,day[:7].replace("-","."),15,GREY,"middle")
    text((a+b)/2,258,"5 月末至 8 月",15,CLAY,"middle",600)
    for day,w in rows.items():
        if "gym" not in w:continue
        for k,c,r in (("hall",GREY,3.9),("gym",TEAL,5.5)):
            if k not in w:continue
            point=w[k]
            u=x(day)
            lo,hi=point["red_dn_shift"]
            line(u,y(lo),u,y(hi),c,2.1)
            dot(u,y(point["red_dn"]),r,c)
    dot(72,598,6,TEAL)
    text(88,604,"运动馆",18,TEAL,weight=700)
    dot(198,598,5,GREY)
    text(214,604,"科学会堂（对照）",17,GREY)
    n=sum("gym" in w for w in rows.values())
    text(759,604,f"运动馆有效观测 {n} / {len(rows)} 期",17,GREY,"end")
    line(814,158,814,623)
    text(862,180,"同季节植被指数对照",24,weight=700)
    text(863,215,"NDVI 中位数，数值较高的区域通常植被较密。",16,GREY)
    dates=("2024-08-23","2025-08-18","2026-08-03")
    for i,d in enumerate(dates):
        text(1081+i*101,274,d.replace("-","."),15,GREY,"middle")
    for j,(key,label) in enumerate((("nursery","实训大棚地段"),("west","西侧后勤区"),("south_gate","南一门"),("bamboo","竹山"),("east_hill","东侧山地"))):
        yp=320+j*59
        text(863,yp,label,17,INK,weight=600)
        for i,d in enumerate(dates):
            val=rows[d][key]["ndvi"]
            u=1081+i*101
            text(u,yp,f"{val:.3f}",18,INK,"middle")
            box(u-36,yp+10,72,5,"#e5e6de")
            box(u-36,yp+10,max(0,val)*72,5,TEAL if val>.3 else CLAY)
    text(863,611,"对照仅提示地表变化，季节和施工阶段也会影响结果。",16,GREY)
    line(50,657,1326,657)
    text(50,697,"屋面颜色为估算。卫星观测无法判定饰面材料、精确工程边界或竣工日期。",19,INK,weight=600)
    text(50,732,"Contains modified Copernicus Sentinel data 2024–2026    ·    Earth Search / AWS Open Data    ·    EPSG 32650    ·    survey/sentinel.py",15,GREY)
    svg.append("</g></svg>")
    with out.open("x",encoding="utf8") as f:f.write("\n".join(svg)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("out",type=Path)
    options=p.parse_args()
    draw(json.loads(options.data.read_text()),options.out)
