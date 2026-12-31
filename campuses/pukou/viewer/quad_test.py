"""Walk the Humanities entries in both directions in an offline Guide."""
from math import dist
from pathlib import Path
import argparse
import sys

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"survey"),str(root/"viewer")]
from frame import C,S
import humanities as h
import smoke


def visit(page,shot,report):
    def record(label):
        shot(label)
        panel=page.locator("#campus")
        data=list(map(float,panel.get_attribute("data-camera").split(",")))
        report["views"][label].update(camera=data,faces=int(panel.get_attribute("data-drawn-faces")))
        return data

    def open_view(key):
        page.locator("#all").select_option(key)
        record(key)

    def start(name):
        open_view(name)
        page.locator("#mode").click()

    def walk(key,condition,label):
        # Read the UI in true east/north. Judge the stored walking pose
        # below in avenue metres. Do not reposition a failing camera.
        script=f"""((x,y)=>{{
          const a=x-({h.X}),b=y-({h.Y});
          const u=a*{h.COS}+b*{h.SIN},v=b*{h.COS}-a*{h.SIN};
          return {condition};
        }})(e*{C}+n*{S},n*{C}-e*{S})"""
        smoke.march(page,key,script,timeout=242000)
        x,y,z=record(label)[:3]
        u,v=h.inverse(x,y)
        top=h.level(x,y,h.GROUND)
        report["views"][label].update(local=[u,v,z-1.66],foot_error_m=z-1.66-top)
        if abs(z-1.66-top)>.015:raise ValueError(("Floor",label,u,v,z,top))
        return u,v,z-1.66

    start("QuadSteps")
    for k,test,name in (("w","v>-7.76","SouthPorch"),("w","v>5.28","SouthHall"),
                        ("w","v>16.281","SouthYard"),("s","v< -11.37","SouthBack")):
        u,v,z=walk(k,test,name)
        if abs(u-h.DOOR_X)>.058:raise ValueError(("South axis",u,v))

    start("QuadApproach")
    for k,test,name in (("w","u<76.71","EastHall"),("w","u<63.4","EastYard"),
                        ("s","u>84.1","EastBack")):
        u,v,z=walk(k,test,name)
        if abs(v-h.DOOR_Y)>.054:raise ValueError(("East axis",u,v))

    start("QuadIncline")
    for k,test,name in (("w","u<50.33","RampSlope"),("w","u<44.27","RampTop"),
                        ("s","u>52.59","RampBack")):
        u,v,z=walk(k,test,name)
        if abs(v-h.RAMP_Y)>.054 or name=="RampSlope" and not h.YARD<z<h.SILL:
            raise ValueError(("Ramp",u,v,z))

    for name in ("QuadFront","QuadBack","QuadEnd","QuadWestWall","QuadTurn","QuadInside"):
        open_view(name)
    for name,query in (("QuadThrough","南门经天井"),("QuadReverse","穿楼至南侧"),
                       ("QuadRampIn","转进院内"),("QuadRear","西停车带")):
        page.locator("#guide").click()
        page.locator("#query").fill(query)
        page.locator(f'#paths [data-key="{name}"]').click()
        page.wait_for_timeout(3560)
        page.keyboard.press("Space")
        pose=record(name+"Pause")
        if query not in report["views"][name+"Pause"]["place"]:raise ValueError(name)
        page.keyboard.press("g")
        if dist(pose,record(name+"Manual"))>1.e-6:raise ValueError(("Handoff",name))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("guide",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    smoke.test(args.guide,args.out,"/usr/bin/chromium",content=True,extra=visit)
