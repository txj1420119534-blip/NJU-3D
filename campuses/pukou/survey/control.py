"""Compare the hand-read guide map with geographically located buildings."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer, Proj
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame import dump, load, shapes, HERE, ORIGIN, ANGLE

# Map guide, Sept 2024. Pixel estimates read on the 1182 x 1772 archive copy.
# Marked locations and geometry are kept apart, including obsolete objects.
OBS = [
 (89782174,1006,795,"科学会堂"),(89782158,765,805,"思源图书馆"),
 (89782131,652,591,"田径场"),(89782144,288,739,"校医院"),
 (89782173,301,1019,"第十五食堂"),(89782162,526,544,"左涤江体育馆"),
 (89782178,467,1200,"13 幢"),(89782128,1084,1126,"玉辉楼"),
 (835972451,909,950,"文科综合楼"),(89782183,473,865,"原八食堂（全景识别）"),
 (89782134,456,714,"11 幢"),(89782156,456,755,"10 幢"),
 (89782147,456,794,"9 幢"),(89782142,587,784,"8 幢"),
 (89782148,609,833,"7 幢"),(89782154,585,893,"6 幢"),
 (89782172,574,932,"5 幢"),(89782153,574,970,"4 幢"),
 (89782145,662,883,"3 幢"),(89782180,664,934,"2 幢"),
 (89782125,713,909,"1 幢"),(89782166,555,1200,"12 幢"),
 (89782150,467,1153,"14 幢"),(89782187,467,1102,"15 幢"),
 (89782181,300,1200,"16 幢"),(89782151,300,1148,"17 幢"),
 (89782136,300,1095,"18 幢"),(89782133,300,941,"19 幢"),
 (89782179,300,890,"20 幢"),(89782155,300,840,"21 幢"),
 (89782175,158,941,"22 幢"),(89782169,158,890,"23 幢"),
 (89782159,158,840,"24 幢"),(89782171,158,781,"25 幢"),
 (89782127,476,1013,"原七食堂位置"),(89782149,634,1038,"双亭园"),
 (89782170,875,1124,"教学楼"),(89782241,892,1269,"明湖"),
 (1525414332,333,1285,"星湖"),(89782243,127,722,"云湖"),
 (89782164,686,1265,"艺术楼"),(593198425,466,1262,"实训大棚")]
FIT = 8
GUIDE = "https://dawww.nju.edu.cn/lxbg/dldt.htm"


def fit(vec):
    source = np.array([complex(x,-y) for _,x,y,_ in OBS])
    target = np.array([complex(*vec[i][1].centroid.coords[0]) for i, *_ in OBS])
    M = np.column_stack((source, np.ones_like(source)))
    a,b = np.linalg.lstsq(M[:FIT],target[:FIT],rcond=None)[0]
    predicted = a*source+b
    residuals = abs(predicted-target)
    def stats(v):
        return {"count": len(v), "rms": round(float(np.sqrt(np.mean(v**2))),3),
                "median":round(float(np.median(v)),3),"max":round(float(v.max()),3)}
    return {"url":GUIDE,"m_per_px":round(float(abs(a)),7),
            "degrees_to_grid":round(float(np.degrees(np.angle(a)))+ANGLE,5),
            "fit":stats(residuals[:FIT]), "holdout":stats(residuals[FIT:]),
            "observations":[dict(name=r[-1], osm=r[0], fit=i<FIT, uv=list(r[1:3]),
              measured=[round(t.real,2),round(t.imag,2)], estimated=[round(s.real,2),round(s.imag,2)],
              delta_m=round(float(d),3)) for i,(r,t,s,d) in enumerate(zip(OBS,target,predicted,residuals))]}


def diagram(out,vec,report):
    im=Image.new("RGB",(1580,1430),"#f7f4ea")
    d=ImageDraw.Draw(im)
    def font(size):
        return ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",size,index=2)
    def xy(x,y): return round(1195+1.35*x),round(716-1.35*y)
    for x in range(-800,201,100):
        d.line([xy(x,-480),xy(x,430)],"#e5e1d6")
        d.text(xy(x,434),str(x),fill="#767878",font=font(14),anchor="ms")
    for y in range(-400,401,100):
        d.line([xy(-805,y),xy(200,y)],"#e5e1d6")
        d.text(xy(-816,y),str(y),fill="#767878",font=font(14),anchor="rm")
    site=vec[89782182][1]
    d.polygon([xy(*c) for c in site.exterior.coords],fill="#e6eddb",outline="#63826f",width=3)
    for t,g in vec.values():
        if not g.intersects(site): continue
        if g.geom_type=="Polygon":
            if "building" in t: col="#8e9e96"
            elif "natural" in t: col="#8cbfc8" if t["natural"]=="water" else "#caddb4"
            elif "leisure" in t: col="#b6d096"
            else: continue
            d.polygon([xy(*c) for c in g.exterior.coords],fill=col,outline="#678076")
        elif "highway" in t: d.line([xy(*c) for c in g.coords],fill="#fffdf8",width=6)
    for r in report["observations"]:
        p,q=xy(*r["measured"]),xy(*r["estimated"])
        col="#006754" if r["fit"] else "#b54929"
        d.line([p,q],fill=col,width=3)
        d.ellipse((p[0]-4,p[1]-4,p[0]+4,p[1]+4),fill=col,outline="white")
        d.ellipse((q[0]-4,q[1]-4,q[0]+4,q[1]+4),fill="white",outline=col,width=2)
    d.line([xy(0,0),xy(0,-393)],"#8c4230",width=2)
    for x,y,name in [(0,0,"科学会堂门槛 0,0"),(-185,-20,"思源图书馆"),(-291,162,"田径场"),
                      (-88,-319,"教学楼"),(75,-322,"玉辉楼"),(-659,-415,"南二门"),
                      (-4,-417,"南一门"),(-441,-79,"原八食堂"),(-708,-113,"22–25 幢")]:
        d.text(xy(x,y), name, "#123637", font=font(18),anchor="mm",stroke_width=3,stroke_fill="#f7f4ea")
    d.text((56,28),"浦口校区   /   校图对读",font=font(32),fill="#113f3e")
    d.text((700,42),"实心  OSM 面心       空心  校图估读       绿  拟合       赭  保留       单位  m",font=font(19),fill="#344c4b")
    d.text((54,1374),"© OpenStreetMap contributors · ODbL 1.0    /    2024 年 9 月校图估读    /    工作轴向北偏格网西 1.35°",font=font(17),fill="#455d5e")
    d.line((1250,1362,1385,1362),fill="#183634",width=6)
    d.text((1250,1372),"100 m",font=font(19),fill="#183634")
    im.save(out)


def main(out):
    out.mkdir(parents=True,exist_ok=False)
    vec=shapes()
    boundary=vec[89782182][1]
    assert boundary.is_valid and abs(boundary.area-631244.859)<.1
    local={k:(t,g) for k,(t,g) in vec.items() if boundary.covers(g.representative_point())}
    buildings={k:g for k,(t,g) in local.items() if "building" in t}
    assert all(p.is_valid for p in buildings.values())
    report=fit(vec)
    diagram(out/"control.png",vec,report)
    inverse=Transformer.from_crs(32650,4326,always_xy=True)
    lon,lat=inverse.transform(*ORIGIN)
    convergence=Proj("EPSG:32650").get_factors(lon,lat).meridian_convergence
    report.update(origin_utm=ORIGIN, lonlat=[lon,lat], true_north_west_of_grid_deg=convergence,
                  area_m2=round(boundary.area,2), buildings=len(buildings),
                  footprint_m2=round(unary_union(list(buildings.values())).area,2),
                  roads=sum("highway" in t for t,g in local.values()),
                  source_sha256=sha256((HERE/"pukou.geojson").read_bytes()).hexdigest())
    heights=load(HERE/"elevation.json")
    assert heights["z"][43][61]==0 and heights["samples"]==1586
    assert report["fit"]["rms"] < 5.5 and report["holdout"]["rms"] < 7.5
    dump(out/"control.json",report)
    print({k:v for k,v in report.items() if k not in ("observations","source_sha256")})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    main(parser.parse_args().output)
