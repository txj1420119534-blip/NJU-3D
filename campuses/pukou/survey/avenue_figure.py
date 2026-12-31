"""Pair our same-pose gate renders and nadir views with the gully readings."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image,ImageDraw,ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
from avenue_register import DRAINS

PAPER="#F3F3EC"
INK="#182E30"
PIN="#FFCC40"


def require_match(pair):
    if (pair[0]/"rig.pkv").read_bytes()!=(pair[1]/"rig.pkv").read_bytes():
        raise ValueError("Rig mismatch")


def gate(folder,width):
    rows=json.loads((folder/"rig.json").read_text())
    i=next(i for i,row in enumerate(rows) if row[0] in ("SouthTwoEdge","Clip1"))
    cam=rows[i]
    if abs(cam[2][0]+638.09057)>.001 or abs(cam[4]-25.)>.0001:raise ValueError(cam)
    with Image.open(folder/f"v{i:02}.jpg") as im:
        return im.resize((width,round(width*im.height/im.width)),Image.Resampling.LANCZOS)


def overhead(folder,width):
    frame=next(row for row in json.loads((folder/"views.json").read_text())["frames"]
               if row["name"]=="Point04")
    w=frame["side"]
    if frame["window"]!=[0,0,w,w]:raise ValueError(frame)
    with Image.open(folder/"Point04.jpg") as im:
        tile=im.resize((width,width),Image.Resampling.LANCZOS)
    draw=ImageDraw.Draw(tile)
    for i in (0,2):
        x,y=[sum(row[k] for row in DRAINS[i:i+2])*width/2112 for k in (0,1)]
        for line,colour in ((5,INK),(3,PIN)):
            draw.ellipse((x-16,y-20,x+16,y+20),outline=colour,width=line)
    return tile.crop((0,round(width*.105),width,round(width*.898)))


def compose(road,deck,out,font):
    require_match(road)
    require_match(deck)
    w,pad,gap=584,23,9
    width=2*(w+pad)+gap
    rows=[("01    南二门内侧    /    路板下的落差与修复后的路肩",[gate(p,w) for p in road]),
          ("02    金陵大道    /    3-04 下视，两对雨水箅的测读位置用金圈标记",
           [overhead(p,w) for p in deck])]
    page=Image.new("RGB",(width,127+sum(frame[0].height+53 for _,frame in rows)+pad),PAPER)
    draw=ImageDraw.Draw(page)
    def label(x,y,text,size,colour=INK,anchor="lm"):
        draw.text((x,y),text,fill=colour,anchor=anchor,font=ImageFont.truetype(font,size))
    label(pad,36,"浦口校区  /  南二门至金陵大道",29)
    label(width-pad,38,"P58     校准前后使用同一镜头",18,anchor="rm")
    for i,t in enumerate(("I    原路轴和岸坡","O    校正后的路基与街面")):
        x=pad+(w+gap)*i
        draw.rectangle((x,76,x+w-1,120),fill=("#3E4C56","#16584F")[i])
        label(x+w//2,97,t,21,"white","mm")
    y=127
    for text,(left,right) in rows:
        if left.size!=right.size:raise ValueError(text)
        label(pad,y+25,text,20)
        y+=53
        page.paste(left,(pad,y))
        page.paste(right,(pad+w+gap,y))
        y+=left.height
    with out.open("xb") as fp:page.save(fp,format="JPEG",quality=84,optimize=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for name in ["old_gate","new_gate","old_deck","new_deck","output"]:
        ap.add_argument(name,type=Path)
    ap.add_argument("--font",default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    args=ap.parse_args()
    compose([args.old_gate,args.new_gate],[args.old_deck,args.new_deck],args.output,args.font)
