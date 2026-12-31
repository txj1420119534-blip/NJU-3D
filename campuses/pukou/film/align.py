"""Reference camera **estimates**, in metres. Square krpano cube faces have
90 degrees horizontal and vertical field of view. Heading and centre inferred
from the entrance, column spacings, horizon and skyline in each image.
"""
import argparse
from math import radians, sin, cos
from pathlib import Path
import json
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'survey'))
from lecture_site import world as in109
from dining import campus
from rear import EYE
from PIL import Image,ImageDraw,ImageFont,ImageOps

# Legacy P16 reference rig kept for continuity. Use section.py for newer
# views with calibrated roll. Source, place, eye, aim, lens (36 mm square).
# References are read locally only. Do not commit the resulting mixed sheet.
def hill_station():
    x,s,z,h,p,_=campus(EYE["2-11"])
    h,p=radians(h),radians(p)
    return (x,-s,z),(x+20*cos(p)*sin(h),-s+20*cos(p)*cos(h),z+20*sin(p))


CUBES=[
 ("1-01_f","校门 · 学府路",(0,-440,-3.37),(0,-397,-3.37),18),
 ("1-12_f","南一门 · 近景",(0,-416,-3.54),(0,-394,-3.54),18),
 ("1-03_f","星雕塑 · 草坪",(.1,-115,-1.51),(0,-71,-1.51),18),
 ("1-15_f","大平台 · 向西",(-27,-272,-1.88),(-75,-272,-1.88),18),
 ("1-18_f","科学会堂 · 南侧",(0,-29,-1.14),(2.4,0,-1.14),18),
 ("1-19_f","思源图书馆",(-177,-35,-1.29),(-177,0,-1.29),18),
 ("1-02_f","教学楼内院",(-94,-272,-1.72),(-163,-272,-1.72),18),
 ("2-03_f","第十五食堂",(-656,-147,4.33),(-615,-147,4.33),18),
 ("3-03_f","左涤江体育馆",(-387,164,1.19),(-397,213,1.19),18),
 ("3-04_l","学生公寓间连廊",(-647,-61,13.27),(-686,-61,13.27),18),
 ("2-11_f","竹山西坡 · 18 幢对面",*hill_station(),18),
 ("3-03_f","体育馆 · 向南侧铺地移位",(-400.3,171,1.03),(-399.4,218,1.03),18),
 ("1-02_f","教学楼内院 · 前移至草坪边",(-104,-272,-1.72),(-163,-272,-1.72),18),
 ("1-19_f","图书馆 · 横移至引导线",(-174,-35,-1.19),(-174,0,-1.19),18),
 ("1-23_f","实验大楼 · 架空入口",(-.58,-229.64,-1.76),(31,-229.64,-1.76),18),
 ("1-22_f","109 报告厅 · 观众席",in109(.175,-3.278,1.171),in109(.175,7.,1.171),18),
 ("1-22_b","109 报告厅 · 讲台",in109(.175,-3.278,1.171),in109(.175,-9.,1.171),18),
 ("1-09_f","思源图书馆 · 附楼",(-138,-33,9.43),(-140,14,9.43),18),
 ("3-03_f","体育馆 · 绿岛转角",(-381,165.8,.953),(-404.4,214.9,.953),18),
 ("1-19_f","图书馆 · 柱间与深廊",(-177.55,-32.74,-1.204),(-178.13,7.06,-1.204),18),
]
# Same station for all four cube faces. See survey/art.py for the fit.
for direction,angle,title in [("f",0,"艺术沙龙"),("b",180,"双层连廊"),("l",-90,"办公区月洞门"),("r",90,"南侧门楼")]:
    az=radians(126.981+angle)
    x,y,z=-241.294,-354.993,-.327
    CUBES.append(("2-15_"+direction,title,(x,y,z),(x+sin(az)*25,y+cos(az)*25,z),18))



def write_cases(source,target,rig,roll=None,*,compact=False):
    """Write poses alone for --rig, or a legacy self-contained scene."""
    if not 0<len(rig)<=500000 or roll is not None and len(roll)!=len(rig):
        raise ValueError("Need cameras with one optional roll per camera")
    with source.open("rb") as f,target.open("xb") as out:
        magic,nm,nf,parts=struct.unpack("<4sIII",f.read(16))
        if magic!=b"PKE2":raise ValueError("Need a PKE2 scene")
        if compact:
            out.write(struct.pack("<4sII",b"PKV1",len(rig),int(roll is not None)))
        else:
            out.write(struct.pack("<4sIII",magic if roll is None else b"PKER",nm,len(rig),parts))
            out.write(f.read(nm*4));f.seek(nf*28,1)
        for _,_,eye,aim,lens in rig:out.write(struct.pack("<7f",*eye,*aim,lens))
        if roll is not None:
            out.write(struct.pack(f"<{len(rig)}f",*roll))
        if not compact:
            for block in iter(lambda:f.read(2**20),b""):out.write(block)


def sheet(public,views,out):
    def font(n):
        return ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",n,index=2)
    w,h=554,389
    for k in range((len(CUBES)+2)//3):
        rows=CUBES[3*k:3*k+3]
        img=Image.new("RGB",(w*2+102,157+(h+72)*len(rows)),"#f9f5ec")
        d=ImageDraw.Draw(img)
        d.text((35,24),"浦口校区    /    实景机位复核",font=font(28),fill="#143e39")
        d.text((35,72),"校方公开全景，采集日期未核      ·      近似机位        /        可见面及二次反射由三维网格计算",font=font(16),fill="#556c62")
        for j,(name,label,eye,aim,lens) in enumerate(rows):
            y=119+j*(h+72)
            d.text((35,y),f"{name}     {label}",font=font(21),fill="#17433d")
            d.text((w+67,y),"模型     /     工作坐标 "+str(eye)+" m",font=font(17),fill="#17433d")
            for col,src in enumerate((public/(name+".jpg"),views/f'v{k*3+j:02d}.png')):
                with Image.open(src) as im:
                    crop=ImageOps.fit(im.convert("RGB"),(w,h),method=Image.Resampling.LANCZOS,centering=(.5,.5))
                    img.paste(crop,(35+col*(w+32),y+42))
        d.text((35,img.height-32),"vr.nju.edu.cn    /    本地研究对读，未获照片再分发许可   ·   © OpenStreetMap contributors   ·   Copernicus GLO-30",font=font(15),fill="#546257")
        img.save(out/f"comparison-{k+1:02}.jpg",quality=91)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--images",type=Path)
    ap.add_argument("--compact",action="store_true")
    ap.add_argument("--sheet",type=Path,help="New private destination for image comparisons")
    a=ap.parse_args()
    if a.images:
        if not a.sheet:ap.error("Specify a private --sheet directory for mixed reference plates")
        a.sheet.mkdir(parents=True,exist_ok=False)
        sheet(a.images,a.out,a.sheet)
    else:
        a.out.mkdir(parents=True,exist_ok=False)
        write_cases(a.source,a.out/("rig.pkv" if a.compact else "rig.pk4"),CUBES,compact=a.compact)
