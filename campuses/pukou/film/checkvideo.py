"""Full video decode, timing check and sampled image review from an actual MP4."""
import argparse
import json
from pathlib import Path
import subprocess as sp

from PIL import Image,ImageDraw,ImageFont,ImageStat
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from render import probe,digest


def audit(movie,pose,out,count):
    out.mkdir(parents=True,exist_ok=False)
    track=json.loads(pose.read_text())
    fps=track["fps"]
    info=probe(movie)
    n=int(info["nb_read_frames"])
    if n!=len(track["frames"]):raise ValueError("Frame count")
    ids=[]
    for cut in track["shots"]:
        ids.extend(cut["first"]+round(i*(cut["count"]-1)/(count-1)) for i in range(count))
    frames=sorted(set(ids))
    expr="select="+"+".join(f"eq(n\\,{i})" for i in frames)
    sp.run(["ffmpeg","-nostdin","-n","-v","error","-xerror","-threads","1","-i",str(movie),
            "-vf",expr,"-filter_threads","1","-fps_mode","passthrough","-c:v","png","-threads","1",
            "-start_number","0",str(out/"sample-%03d.png")],check=True)
    times=sp.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
        "packet=pts_time","-print_format","json",str(movie)],text=True)
    pts=sorted(float(q["pts_time"]) for q in json.loads(times)["packets"])
    if len(pts)!=n:raise ValueError("Packet count")
    largest=max(abs(t-i/fps) for i,t in enumerate(pts))
    if largest>.003:raise ValueError(f"Irregular timing: {largest}")
    cols=5 if len(frames)%5==0 else 6
    rows=(len(frames)+cols-1)//cols
    w,h=288,162
    sheet=Image.new("RGB",((w+6)*cols+6,(h+23)*rows+33),"#f6f3e9")
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",13,index=2)
    levels=[]
    for j,i in enumerate(frames):
        x=(j%cols)*(w+6)+6;y=j//cols*(h+23)+6
        with Image.open(out/f"sample-{j:03}.png") as frame:
            levels.append(round(ImageStat.Stat(frame.convert("L")).stddev[0],2))
            sheet.paste(frame.resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+2,y+h+1),f"{i:04}   ·  {i/fps:.2f} s",font=font,fill="#26483f")
    draw.text((9,sheet.height-26),"浦口校区    /    真实视频抽帧      ·     © OpenStreetMap contributors    ·    Copernicus GLO-30",font=font,fill="#254232")
    sheet.save(out/"review.jpg",quality=91)
    report=dict(info,sha256=digest(movie),frames=frames,maximum_pts_error=largest,luma_deviation=levels)
    with (out/"decode.json").open("x") as f:json.dump(report,f,indent=2)
    print(info,"max pts",largest,"samples",len(levels),"minimum luma deviation",min(levels))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for key in ("movie","route","out"):parser.add_argument(key,type=Path)
    parser.add_argument("--samples",type=int,default=3)
    options=parser.parse_args()
    if options.samples<2:parser.error("Use at least the first and last frames")
    audit(options.movie,options.route,options.out,options.samples)
