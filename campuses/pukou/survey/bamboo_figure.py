"""Plot public numeric readings on our paired renders, not on the source photos."""
import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bamboo_register as b
import court_register as c

# A common camera is more important here than equal image heights.
ROWS=[("eastGate","16、17 幢临街檐角"),("eastNorth","21 幢东北角与校医院"),
      ("eastG19","第十五食堂与 19 幢"),("Westacross","22 至 24 幢瓦面")]
PAPER="#F3F3EC"
INK="#182E30"
PIN="#FFCB45"


def open_views(root):
    obj=json.loads((root/"views.json").read_bytes())
    return {row["name"]:row for row in obj["frames"]}


def panel(root,row,width):
    name=row["name"]
    key=name.removeprefix("east").lower()
    module=b if name.startswith("east") else c
    index,_,x,y,_,_,zoom=module.VIEWS[key]
    scale=row["side"]/b.yun.VIEWS[index][2]
    left,top,w,h=row["window"]
    image=Image.open(root/(name+".jpg")).convert("RGB")
    if abs(image.width/image.height-w/h)>.006:raise ValueError(row)
    image=image.resize((width,round(width*h/w)),Image.Resampling.LANCZOS)
    draw=ImageDraw.Draw(image)
    # Distinct corners only. The future rear landings are not common points.
    for _,tag,u,v in module.READINGS[key][1]:
        if len(tag)==1:continue
        a=round(((u/zoom+x)*scale-left)*image.width/w)
        t=round(((v/zoom+y)*scale-top)*image.height/h)
        if not 0<=a<image.width or not 0<=t<image.height:raise ValueError((key,a,t))
        for size,line in [(3,INK),(1,PIN)]:
            draw.ellipse((a-6,t-6,a+6,t+6),outline=line,width=size)
            for j in (-1,1):
                draw.line((a+j*4,t,a+j*10,t),fill=line,width=size)
                draw.line((a,t+j*4,a,t+j*10),fill=line,width=size)
    return image


def compare(before,after,output,font):
    if (before/"rig.pkv").read_bytes()!=(after/"rig.pkv").read_bytes():
        raise ValueError("Use the same camera rig for both passes")
    roots=[before,after]
    turns=list(map(open_views,roots))
    def face(size):
        return ImageFont.truetype(str(font),size)
    width,pad,gap=510,18,6
    rows=[]
    for name,title in ROWS:
        pair=[panel(path,frame[name],width) for path,frame in zip(roots,turns)]
        rows.append((turns[0][name]["face"],title,*pair))
    height=101+sum(43+row[2].height for row in rows)+pad
    page=Image.new("RGB",(2*pad+width*2+gap,height),PAPER)
    draw=ImageDraw.Draw(page)
    draw.text((pad,11),"浦口校区   /   金陵大道两侧",fill=INK,font=face(26))
    draw.text((page.width-pad,20),"金色标记表示从校方全景读取的檐角位置",anchor="ra",fill=INK,font=face(17))
    for i,caption in enumerate(["P57    旧楼位","P58    联合校准后"]):
        x=pad+(width+gap)*i
        draw.rectangle((x,62,x+width-1,99),fill=("#3E4C56","#16584F")[i])
        draw.text((x+width//2,79),caption,anchor="mm",fill="white",font=face(18))
    y=101
    for sensor,title,a,b0 in rows:
        draw.text((pad,y+19),sensor+"     "+title,anchor="lm",fill=INK,font=face(18))
        y+=43
        page.paste(a,(pad,y))
        page.paste(b0,(pad+width+gap,y))
        y+=a.height
    with output.open("xb") as out:page.save(out,format="JPEG",quality=79,optimize=True,subsampling=2)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    for field in ("before","after","output"):ap.add_argument(field,type=Path)
    ap.add_argument("--font",default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    args=ap.parse_args()
    compare(args.before,args.after,args.output,args.font)
