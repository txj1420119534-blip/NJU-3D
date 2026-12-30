"""Compare two locally ray-traced sections with matching camera records.

Takes only programme-generated images v00.png etc. With --cylinder
both folders must contain the native panorama.py rig and view.png.
"""
import argparse
from pathlib import Path
import json
import math

from PIL import Image,ImageDraw,ImageFont

BG="#f3f2ee"
INK="#122f38"
DIM="#364e55"
ACCENT="#c2d8d1"
FONTS=Path("/usr/share/fonts/opentype/noto")


def labels(canvas,font_dir):
    pen=ImageDraw.Draw(canvas)
    def put(pos,text,size,available,colour=INK,weight="Regular",anchor="lm"):
        while True:
            face=ImageFont.truetype(str(font_dir/("NotoSansCJK-"+weight+".ttc")),size,index=2)
            if pen.textlength(text,font=face)<=available:break
            size-=1
            if size<11:raise ValueError("Caption too wide")
        pen.text(pos,text,font=face,anchor=anchor,fill=colour)
    return put


def cycles_rig(a):
    """The model holds the camera poses. Use the render reports for size."""
    if a.cylinder or a.indices or not a.views or len(a.views)!=len(a.labels):
        raise ValueError("Specify the named Cycles views in caption order")
    rigs=[]
    for model,folder in zip(a.models,(a.before,a.after)):
        cameras=json.loads((model/"scene.json").read_text())["cameras"]
        images=json.loads((folder/"render.json").read_text())
        report={v["camera"]:v for v in images}
        rig=[]
        for key in a.views:
            if not key.isalnum():raise ValueError("Invalid viewpoint name")
            shot=report[key]
            params=[shot[k] for k in ("width","height","samples","elevation_layer")]
            rig.append((key,cameras[key],params))
        rigs.append(rig)
    if rigs[0]!=rigs[1]:raise ValueError("Please match the two Cycles renders")
    size=rig[0][2][:2]
    if any(q[2][:2]!=size for q in rig):raise ValueError("Match all image sizes")
    return dict(size=size,cameras=rig)


def binary_rig(a):
    rig=(a.before/"rig.pkv").read_bytes()
    old=json.loads((a.before/"rig.json").read_text())
    new=json.loads((a.after/"rig.json").read_text())
    if a.cylinder:
        # Additional check features (lobby foot, etc.) can change as
        # geometry is revised. Test the fitted parameters, not just the
        # binary rig which does not store the cylindrical projection.
        if old["fit"]["values"]!=new["fit"]["values"]:
            raise ValueError("Different cylinder solutions")
        for data in (old,new):
            if data["max_ray_delta"]>3.e-6:raise ValueError("Check the cylinder rig")
            data.pop("fit")
            data["cameras"]=[data.pop("camera")]
        if a.indices:raise ValueError("One image per cylinder")
    if (a.after/"rig.pkv").read_bytes()!=rig or old!=new:
        raise ValueError("Two identical camera records are required")
    if not rig:raise ValueError("Empty rig")
    if isinstance(old,list):
        # coverage.py saves the ordered names and poses. It does not
        # prescribe a frame size. Check both renders against the first.
        with Image.open(a.before/"v00.png") as sample:
            old=dict(size=list(sample.size),cameras=old)
    return old


def pair(a):
    src=[a.before,a.after]
    if a.views and not a.models:raise ValueError("Supply both source model directories")
    old=cycles_rig(a) if a.models else binary_rig(a)
    e=old["size"]
    ids=a.indices if a.indices else list(range(len(old["cameras"])))
    if len(a.labels)!=len(ids) or any(i<0 or i>=len(old["cameras"]) for i in ids):
        raise ValueError("Supply one caption per view")
    cols=len(ids)
    if cols<1 or cols>5:raise ValueError("Use between one and five viewpoints")
    width=a.width
    gutter=16
    cell=(width-gutter*(cols+1))//cols
    h=round(cell*e[1]/e[0]) if a.cylinder else round(cell*9/16)
    if e[0]<cell:raise ValueError("Render at a larger width before assembling")
    body=116
    row=h+55
    footer=body+2*row
    board=Image.new("RGB",(width,footer+68),BG)
    draw=ImageDraw.Draw(board)
    draw.rectangle((0,0,width,body-15),fill=INK)
    put=labels(board,a.fonts)
    put((24,34),"浦口  /  "+a.title,32,width-48,"white","Bold")
    put((25,76),a.note,21,width-48,ACCENT)
    for j,(folder,stage) in enumerate(zip(src,a.stages)):
        for k,(i,caption) in enumerate(zip(ids,a.labels)):
            x=gutter+k*(cell+gutter)
            y=body+j*row
            filename=a.views[i]+".png" if a.models else "view.png" if a.cylinder else f"v{i:02}.png"
            with Image.open(folder/filename) as im:
                if list(im.size)!=e:raise ValueError("Render size differs from camera record")
                dh=im.height if a.cylinder else round(im.width*h/cell)
                if dh>im.height+1:raise ValueError("Aspect ratio wider than 16:9")
                cut=math.floor(max(0,im.height-dh)*a.top)
                view=im.crop((0,cut,im.width,min(cut+dh,im.height))).convert("RGB")
                board.paste(view.resize((cell,h),Image.Resampling.LANCZOS),(x,y))
            put((x+cell//2,y+h+22),stage+"   /   "+caption,21,cell-6,DIM,anchor="mm")
    draw.rectangle((0,footer,width,board.height),fill="#e5e4de")
    put((22,footer+20),"NJU-3D   /   PUKOU   ·   © OpenStreetMap contributors   ·   ODbL 1.0   ·   openstreetmap.org/copyright",16,width-44,DIM)
    put((22,footer+44),"Terrain derived from Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018   ·   European Union and ESA   /   see survey/NOTICE.txt",16,width-44,DIM)
    with a.output.open("xb") as f:board.save(f,"JPEG",quality=91,optimize=True)
    print(a.output,board.size,a.output.stat().st_size)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for name in ("before","after","output"):ap.add_argument(name,type=Path)
    ap.add_argument("--stages",nargs=2,required=True)
    ap.add_argument("--title",required=True)
    ap.add_argument("--note",required=True)
    ap.add_argument("--labels",nargs="+",required=True)
    ap.add_argument("--indices",type=int,nargs="+")
    ap.add_argument("--models",type=Path,nargs=2,help="Before and after Cycles model directories")
    ap.add_argument("--views",nargs="+",help="Named Cycles views in display order")
    ap.add_argument("--cylinder",action="store_true")
    ap.add_argument("--width",type=int,default=1664)
    ap.add_argument("--fonts",type=Path,default=FONTS)
    ap.add_argument("--top",type=float,default=.55,help="Fraction of cropped height above the view")
    args=ap.parse_args()
    if not 0<=args.top<=1:ap.error("--top must be between 0 and 1")
    pair(args)
