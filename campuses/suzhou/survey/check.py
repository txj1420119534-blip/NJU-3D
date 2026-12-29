"""Recalculate numerical ties and render an original survey sheet from open data."""
from pathlib import Path
import csv
import json
import math
import sys
import cmath
import hashlib
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
from shapely.geometry import Point, LineString, Polygon
from scipy.ndimage import map_coordinates

BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from controls import GUIDE, POINTS, USE, tie, calibrate


def read(name):
    return json.loads((BASE/name).read_text())


def main(out, original=None):
    out.mkdir(parents=True, exist_ok=False)
    roads, ctrl, dem = [read(k+".json") for k in ("roads","fit","height")]
    test = calibrate(roads)
    for k,v in test.items():
        if v != ctrl[k]:
            raise ValueError(f"frozen registration changed: {k}")
    if ctrl["grid"]["validation"]["rms_m"]>20 or ctrl["plan"]["fit"]["rms_m"]>3:
        raise ValueError("control residual exceeded first-pass regression band")
    p = Polygon(roads["ways"]["887836372"]["p"])
    assert p.is_valid and abs(p.area-ctrl["area_m2"])<.01
    origin = complex(ctrl["E0"],ctrl["N0"])
    a = cmath.rect(ctrl["grid"]["scale_m"],math.radians(ctrl["grid"]["rotation"]))
    def place(u,v):
        z = origin+a*(complex(float(u),-float(v))-GUIDE)
        return z.real,z.imag
    assert place(903.3,385.6)==(origin.real,origin.imag)
    back = Transformer.from_crs(32651,4326,always_xy=True)
    records=list(csv.DictReader((BASE/"places.csv").open()))
    assert [int(r["id"]) for r in records]==list(range(1,60))
    collection=[]
    for r in records:
        x,y=place(r["u"],r["v"])
        assert p.distance(Point(x,y)) < (180 if r["kind"] in ("transit","water") else 45)
        prop = {**r, "x_m":round(x-origin.real,2), "y_m":round(y-origin.imag,2)}
        prop.pop("u");prop.pop("v")
        collection.append({"type":"Feature","properties":prop,
                           "geometry":{"type":"Point","coordinates":back.transform(x,y)}})
    (out/"places.geojson").write_text(json.dumps({"type":"FeatureCollection",
        "name":"NJU-SZ · approximate indicators only", "features":collection},ensure_ascii=False,indent=1))
    checks={"original":False,"places":len(collection),"osm_bounds_m2":round(p.area,2),
            "fit":ctrl["grid"]["fit"],"validation":ctrl["grid"]["validation"],"peak":dem["peak"]}
    if original:
        expected="fc148a3c3968a8930c21d2f9e7a700aad6a21fb21f15c7f1dc2bb1e22c359dd3"
        assert hashlib.sha256(original.read_bytes()).hexdigest()==expected
        checks["original"]=True
    (out/"check.json").write_text(json.dumps(checks,indent=2))
    print(checks)
    # Independent map, with projected north up. Residual lines at true scale.
    dim=(2000,1450)
    im=Image.new("RGB",dim,"#F6F4ED")
    d=ImageDraw.Draw(im)
    dx,dy=1050,546
    def pix(x,y):
        return round(dx+(x-origin.real)*0.97),round(dy-(y-origin.imag)*0.97)
    R=(74,160,1730,1360)
    uu,vv=np.meshgrid(np.arange(R[0],R[2]),np.arange(R[1],R[3]))
    h=map_coordinates(np.array(dem["z"]),[((dy-vv)/0.97-dem["y"])/dem["pitch"],
                                             ((uu-dx)/0.97-dem["x"])/dem["pitch"]],order=1)
    palette=np.array([[225,231,213],[198,216,192],[167,196,165],
                      [137,178,150],[105,155,135],[85,141,126],[66,119,103]])
    rgb=palette[np.clip(np.floor(h/7.5).astype(int),0,6)]
    im.paste(Image.fromarray(rgb.astype("uint8")),(R[0],R[1]))
    def txt(x,y,t,s=21,color="#1C3436",anchor="la",bold=False):
        fn="/usr/share/fonts/opentype/noto/NotoSansCJK-"+("Bold" if bold else "Regular")+".ttc"
        d.text((x,y),t,fill=color,font=ImageFont.truetype(fn,s,index=2),anchor=anchor)
    txt(72,28,"庄里山两侧的五处校门与教学组团",49,bold=True)
    txt(76,109,"南京大学苏州校区     /     01  基准观测     /     2026 年 12 月     ·     UTM 51N     ·     格网北向上",22)
    for i,w in roads["ways"].items():
        if i!="887836372":
            d.line([pix(x,y) for x,y in w["p"]],fill="#FFFFFF",width=7,joint="curve")
    d.line([pix(x,y) for x,y in p.exterior.coords],fill="#5C7962",width=2,joint="curve")
    for r in records:
        x,y=pix(*place(r["u"],r["v"]));i=int(r["id"])
        if i in {1,2,3,4,8,9,11,12,14,15,21,27,30,31,32,33,35,44,45,46,47,48,52,53,57,59}:
            if i in (44,45,46,47,48): y-=24
            fill="#1C414D" if i<44 else ("#964129" if i<50 else "#006B8C")
            label=r["name"].replace("科研综合体","科研").replace("运动场","操场").replace("国际学术交流中心","交流中心")
            wid=8+len(label)*18
            d.rounded_rectangle((x-wid/2,y-14,x+wid/2,y+14),radius=4,fill=fill)
            txt(x,y-1,label,17,"white","mm")
        else:
            d.ellipse((x-4,y-4,x+4,y+4),fill="#2F534D")
    for j,(n,u,v,key) in enumerate(POINTS):
        x,y=pix(*place(u,v));z=tie(roads,key);a1,b1=pix(z.real,z.imag)
        c="#036A76" if j in USE else "#BA5A2A"
        d.line((x,y,a1,b1),fill=c,width=3)
        d.ellipse((x-5,y-5,x+5,y+5),fill=c,outline="#F6F4ED",width=1)
        d.ellipse((a1-4,b1-4,a1+4,b1+4),outline=c,width=2)
    d.line((1430,259,1624,259),fill="#254440",width=4)
    for i in [0,1,2]:
        x=1430+97*i;d.line((x,251,x,264),fill="#254440",width=3)
        txt(x,267,str(i*100),17,anchor="ma")
    txt(1642,246,"m",17)
    for j,(title,number,desc) in enumerate([("九处路口拟合","5.54 m","平面均方根误差"),
                    ("九处独立检核","18.83 m","保留点含站台偏差"),
                    ("东区楼角拟合","2.21 m","一层图到校图六点"),
                    ("山体趋势","50.9 m","原始格网相对峰值")]):
        y=224+238*j
        txt(1760,y,title,23,bold=True)
        txt(1758,y+39,number,36,"#036A76" if j!=1 else "#B3562C",bold=True)
        txt(1760,y+106,desc,19)
    txt(1760,1190,"绿色底纹",19,bold=True);txt(1760,1222,"高程分级示意",19)
    txt(1760,1280,"白线",19,bold=True);txt(1760,1312,"OSM 道路原位",19)
    txt(76,1383,"仅作相对定位，不能用于导航。道路及界线 © OpenStreetMap contributors · ODbL 1.0     /     地形 Copernicus WorldDEM-30 · DLR, Airbus, EU & ESA，完整声明见 NOTICE.txt",18)
    im.save(out/"control.png")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    parser.add_argument("--verify-map",type=Path)
    args=parser.parse_args()
    main(args.out,args.verify_map)
