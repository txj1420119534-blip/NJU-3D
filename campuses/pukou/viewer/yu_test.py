"""Walk from the western arcade to the grass field in the offline Guide."""
import argparse
from math import cos,dist,sin
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"survey"),str(root/"viewer")]
import smoke
from frame import C,S
import yu
import yu_drive as d


def visit(page,shot,report):
    def record(name):
        shot(name)
        canvas=page.locator("#campus")
        pose=list(map(float,canvas.get_attribute("data-camera").split(",")))
        report["views"][name].update(camera=pose,faces=int(canvas.get_attribute("data-drawn-faces")))
        return pose

    def select(key):
        page.locator("#all").select_option(key)
        record(key)

    def march(key,condition,name,axis,target):
        c,s=cos(yu.ANGLE),sin(yu.ANGLE)
        script=f"""((x,y)=>{{
          const a=x-({yu.X}),b=y-({yu.Y});
          const u=a*{c}+b*({s}),v=b*{c}-a*({s});
          return {condition};
        }})(e*{C}+n*{S},n*{C}-e*{S})"""
        smoke.march(page,key,script,timeout=242000)
        x,y,z=record(name)[:3]
        local=yu.local(x,y)
        error=z-1.66-d.ground(-3.55,x,y)
        report["views"][name].update(local=[*local,z-1.66],foot_error_m=error)
        if abs(error)>.002 or abs(local[axis]-target)>.075:
            raise ValueError((name,local,error))
        return z-1.66

    select("YuSouthRamp")
    page.locator("#mode").click()
    for key,cond,name in (("w","v<-6.26","RampBefore"),("w","v<-12.74","RampHalf"),
                          ("w","v<-18.16","RampAfter"),("w","v<-28.36","LongBays"),
                          ("s","v>-14.43","RampClimb"),("s","v>-7.05","RampReturn")):
        h=march(key,cond,name,0,134.12)
        if name in ("RampHalf","RampClimb") and not d.ROAD<h<d.LIP:
            raise ValueError(("No grade change",name,h))
    select("YuCycleRow")
    page.locator("#mode").click()
    for key,cond,name in (("w","u<155.75","CycleLine"),("w","u<138.62","Turning"),
                          ("s","u>149.44","ShortBays")):
        march(key,cond,name,1,-45.54)
    for key in ("YuSouthWing","YuhuiOrtho","YuhuiNorthOrtho","YuhuiBackOrtho","YuhuiSouthOrtho"):
        select(key)
    for key,query in (("YuPark","停放带至草坪"),("YuParkBack","由南翼沿草坪")):
        page.locator("#guide").click()
        page.locator("#query").fill(query)
        page.locator(f'#paths [data-key="{key}"]').click()
        page.wait_for_timeout(3520)
        page.keyboard.press("Space")
        a=record(key+"Pause")
        if query not in report["views"][key+"Pause"]["place"]:raise ValueError(key)
        page.keyboard.press("g")
        b=record(key+"Manual")
        if dist(a,b)>1.e-6:raise ValueError(("Handoff",key))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("guide",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    smoke.test(args.guide,args.out,"/usr/bin/chromium",content=True,extra=visit)
