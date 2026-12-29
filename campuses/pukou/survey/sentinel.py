"""Repeatable 10 m change checks. Never turn these pixels into façades.

Contains modified Copernicus Sentinel data 2024–2026. Only scene identifiers,
array checksums and sampling windows are needed in the repo. Keep raw image
subsets in the local research area. No credentials are used.
"""
import argparse
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from frame import avenue

SERIES=json.loads((HERE/"sentinel-series.json").read_text())
BANDS=dict(red="B04",nir="B08",visual="TCI",scl="SCL")
EXTRA=dict(green="B03",swir="B11")
# Central windows in local metres. The sensitivity check shifts each window
# half a 10 m pixel in both dimensions, including diagonal shifts.
WINDOWS={
    "gym":(-411,-377,221,278),
    "north":(-414,-361,345,379),
    "track_infield":(-320,-262,170,257),
    "basketball":(-478,-433,151,255),
    "south_courts":(-285,-199,74,95),
    "siyuan":(-221,-157,4,52),
    "teaching":(-157,-54,-305,-204),
    "teaching_stairs":(-91,-48,-289,-254),
    "yuhui":(36,106,-269,-205),
    "hall":(-10,27,6,74),
    "avenue":(-6,12,-140,-93),
    "home19":(-613,-561,-91,-77),
    "dining15":(-610,-566,-161,-133),
    "art":(-297,-205,-380,-334),
    "nursery":(-477,-429,-373,-340),
    "bamboo":(-554,-513,-62,145),
    "west":(-748,-685,-317,-191),
    "east_hill":(61,133,-142,-66),
    "south_gate":(-26,25,-411,-376),
}
WEST={
    "xiping":(-744,-680,-269,-191),
    "shed":(-747,-724,-251,-222),
    "drying":(-748,-679,-313,-279),
    "green":(-748,-676,-193,-131),
    "south2":(-673,-637,-435,-391),
    "baseball":(-751,-681,-396,-342),
}


def url(scene,band):
    if not re.fullmatch("S2[ABC]_50SPA_20[0-9]{6}_[0-9]_L2A",scene):
        raise ValueError("Unexpected Sentinel item")
    day=scene.split("_")[2]
    return ("https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/"
            f"50/S/PA/{day[:4]}/{int(day[4:6])}/{scene}/{(BANDS|EXTRA)[band]}.tif")


def fetch_range(target,start,end):
    if not 0<end-start<=16*1024*1024:raise ValueError("COG tile size")
    data=subprocess.check_output(["curl","-fsS","--retry","2","--max-time","90",
        "--range",f"{start}-{end-1}","--max-filesize",str(end-start),target])
    if len(data)!=end-start:raise ValueError(f"Short HTTPS range for {target}")
    return data


def read_tile(scene,band,folder):
    """Use the native-resolution compressed COG tile, never a web screenshot."""
    from PIL import Image
    import rasterio
    from rasterio.windows import from_bounds
    src=url(scene,band)
    header=fetch_range(src,0,65536)
    # Metadata only. PIL does not decode an entire 10980 pixel ESA image.
    old=Image.MAX_IMAGE_PIXELS
    try:
        Image.MAX_IMAGE_PIXELS=121000000
        with Image.open(BytesIO(header)) as im:
            t=im.tag_v2
            step=t[33550][0]
            if step!=(20 if band in ("scl","swir") else 10) or t[33922][3:5]!=(600000.,3600000.):
                raise ValueError("Grid changed")
            def tile(e,n):
                return int((3600000-n)/step/t[323])*((im.width+t[322]-1)//t[322])+int((e-600000)/step/t[322])
            x0,y0,x1,y1=SERIES["bbox"]
            idx=tile(x0,y0)
            if idx!=tile(x1-1,y1-1):raise ValueError("Expected one compressed tile")
            offset=t[324][idx]
            block=fetch_range(src,offset,offset+t[325][idx])
    finally:Image.MAX_IMAGE_PIXELS=old
    with TemporaryDirectory(dir=folder) as tmp:
        tif=Path(tmp)/"window.tif"
        with tif.open("xb") as f:
            f.write(header)
            f.seek(offset)
            f.write(block)
        with rasterio.open(tif) as f:
            if f.crs.to_epsg()!=32650:raise ValueError("CRS changed")
            return f.read(window=from_bounds(*SERIES["bbox"],f.transform))


def read_band(item,band,folder,retrieve):
    path=folder/(item["id"]+"_"+band+".npy")
    if path.is_file():a=np.load(path,allow_pickle=False)
    elif retrieve:a=read_tile(item["id"],band,folder)
    else:raise FileNotFoundError(path)
    shape=(1,54,63) if band in ("scl","swir") else (3 if band=="visual" else 1,108,126)
    if a.shape!=shape or sha256(a.tobytes()).hexdigest()!=item["sha256"][band]:
        raise ValueError(f"Review changed image data separately: {path.name}")
    if not path.exists():
        with path.open("xb") as f:np.save(f,a,allow_pickle=False)
    return a.astype(float)


def measure(item,source,retrieve,windows=WINDOWS):
    if item["offset_applied"] is not True:raise ValueError("BOA offset needs review")
    red,nir,rgb,scl=(read_band(item,k,source,retrieve) for k in BANDS)
    # Earth Search records earthsearch:boa_offset_applied=true in the selected
    # items. No double subtraction of 1000. Compare against TCI red as a
    # cross-check on the intercept. Omit saturated display pixels.
    usable=(rgb[0]>0)&(rgb[0]<230)
    slope,intercept=np.polyfit(rgb[0,usable],red[0,usable],1)
    if abs(intercept)>75 or not 9<slope<11:raise ValueError("Red channel offset review")
    red,nir=red[0],nir[0]
    classification=np.repeat(np.repeat(scl[0],2,axis=0),2,axis=1)
    valid=np.isin(classification,[4,5,6])&(nir>0)&(red>0)
    y,x=np.indices(red.shape)
    east,north=SERIES["bbox"][0]+5+x*10,SERIES["bbox"][3]-5-y*10
    x,y=avenue(east,north)
    ndvi=(nir-red)/np.maximum(1,nir+red)
    values={}
    for key,(a,b,c,d) in windows.items():
        def mask(u,v):
            return valid&(x>=a+u)&(x<b+u)&(y>=c+v)&(y<d+v)
        def point(where):
            if not where.any():return None
            col=np.median(rgb[:,where],axis=1)
            return dict(n=int(where.sum()),ndvi=round(float(np.median(ndvi[where])),3),
                        red_dn=round(float(np.median(red[where])),1),
                        rgb=col.tolist(),red_minus_blue=round(float(np.median((rgb[0]-rgb[2])[where])),1))
        centre=point(mask(0,0))
        if centre is None:continue
        shifted=[point(mask(u,v)) for u in (-5,0,5) for v in (-5,0,5)]
        for field in ("ndvi","red_minus_blue","red_dn"):
            s=[w[field] for w in shifted if w is not None]
            centre[field+"_shift"]=[min(s),max(s)]
        values[key]=centre
    return dict(id=item["id"],utc=item["utc"],red_intercept_dn=round(float(intercept),2),
                clear_fraction=round(float(valid.mean()),4),windows=values)


def table(rows,path,windows=WINDOWS):
    """Preserve masked observations as blank cells, never substitute zero."""
    with path.open("x",newline="",encoding="utf8") as out:
        w=csv.writer(out,lineterminator="\n")
        w.writerow(["utc","window","n","red_dn","red_dn_lo","red_dn_hi","r_minus_b","ndvi","ndvi_lo","ndvi_hi"])
        for r in rows:
            for k in windows:
                v=r["windows"].get(k)
                values=[0]+[""]*7 if not v else [v["n"],v["red_dn"],*v["red_dn_shift"],
                    v["red_minus_blue"],v["ndvi"],*v["ndvi_shift"]]
                w.writerow([r["utc"],k,*values])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path,help="Local research folder for NPY windows")
    parser.add_argument("out",type=Path)
    parser.add_argument("--csv",type=Path,help="Also write an offline summary")
    parser.add_argument("--retrieve",action="store_true",help="Fetch missing COG windows from open S3")
    parser.add_argument("--west",action="store_true",help="Separate Xiping from the open ground to its south")
    opt=parser.parse_args()
    if opt.retrieve:opt.source.mkdir(exist_ok=True,parents=True)
    windows=WEST if opt.west else WINDOWS
    rows=[measure(item,opt.source,opt.retrieve,windows) for item in SERIES["items"]]
    with opt.out.open("x",encoding="utf8") as f:
        json.dump(dict(credit=SERIES["credit"],windows_m=windows,scenes=rows),f,indent=2,ensure_ascii=False)
    if opt.csv:table(rows,opt.csv,windows)
    name="baseball" if opt.west else "gym"
    for row in rows:
        area=row["windows"].get(name,{})
        print(row["id"],row["clear_fraction"],name,area.get("n"),
              area.get("red_dn"),area.get("red_minus_blue"),area.get("red_dn_shift"))
