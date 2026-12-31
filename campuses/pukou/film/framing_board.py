"""Compare two named perspective rigs on one unchanged campus.

Both coverage directories must have used --geometry pointing to the same
model, the same daylight and the same sampling. Each pair below changes
the camera alone. Keep all the geometry in view, including trees.
"""
import argparse
import json
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont


PAIRS=(
    ("Gym","左涤江运动馆","草坪上正看拱顶与门楣"),
    ("EndSlip","云湖南岸","沿北侧横路望交叉口"),
    ("Dorm16","16 幢","弧形楼端和门厅顶"),
    ("D7NSouth","原七食堂","北翼与折角附房"),
    ("TeachingRearC","北教学楼","林带与背面窗列"),
    ("GymSquare","运动区","器材与球场的分界"),
    ("ArtNorth","艺术楼","从孔子路上空回看后墙"),
    ("GableCross","三舍至六舍间","挑窗和空调外机"),
)


def read(folder,key):
    rows=json.loads((folder/"rig.json").read_text())
    i=next(i for i,row in enumerate(rows) if row[0]==key)
    with Image.open(folder/f"v{i:02}.jpg") as im:
        if im.width*9!=im.height*16 or im.width<384:
            raise ValueError("Input size")
        return rows[i],im.resize((384,216),Image.Resampling.LANCZOS)


def board(left,right,path,font):
    pad=26
    width=384
    side=2*width+4
    step=side+pad
    ink="#163536"
    cream="#F6F6EE"
    page=Image.new("RGB",(pad+2*step,134+262*4+pad),cream)
    canvas=ImageDraw.Draw(page)
    faces={sz:ImageFont.truetype(font,sz,index=2) for sz in (16,18,20,28)}

    def draw(x,y,txt,sz=18,color=ink,anchor="lm"):
        canvas.text((x,y),txt,font=faces[sz],fill=color,anchor=anchor)

    draw(pad,43,"浦口校区   /   固定视点的遮挡复查",28)
    draw(page.width-pad,45,"同一整校模型  ·  保留树木、路灯和全部前景  ·  仅调整相机",18,ink,"rm")
    for col in range(2):
        for j,(title,bg) in enumerate((("原机位","#535F68"),("调整后","#086358"))):
            x=pad+col*step+j*(width+4)
            canvas.rectangle((x,84,x+width-1,124),fill=bg)
            draw(x+width//2,103,title,18,"white","mm")
    for i,(key,title,desc) in enumerate(PAIRS):
        x=pad+step*(i%2)
        y=134+262*(i//2)
        draw(x,y+21,f"{i+1:02}   {title}   /   {desc}",20)
        draw(x+side,y+21,key,16,"#536562","rm")
        pose,a=read(left,key)
        alt,b=read(right,key)
        if pose[2:]==alt[2:]:raise ValueError("Same pose for "+key)
        page.paste(a,(x,y+46))
        page.paste(b,(x+width+4,y+46))
    with path.open("xb") as stream:page.save(stream,"JPEG",quality=83,optimize=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for key in ("before","after","output"):parser.add_argument(key,type=Path)
    parser.add_argument("--font",default="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    args=parser.parse_args()
    board(args.before,args.after,args.output,args.font)
