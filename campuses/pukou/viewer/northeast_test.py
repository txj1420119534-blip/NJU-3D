"""Exercise free walk and handoff inside the NE gate. No network required."""
import argparse
from math import dist, hypot
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"survey"),str(root/"viewer")]
from frame import C,S
import northeast as g
import smoke


def visit(page,shot,report):
    def walk(key,condition):
        smoke.march(page,key,f"((x,y)=>({condition}))(e*{C}+n*{S},n*{C}-e*{S})",
                    timeout=282000)

    def camera(name):
        shot(name)
        canvas=page.locator("#campus")
        pos=list(map(float,canvas.get_attribute("data-camera").split(",")))
        report["views"][name].update(camera=pos,faces=int(canvas.get_attribute("data-drawn-faces")))
        return pos

    def select(name):
        page.locator("#all").select_option(name)
        return camera(name)

    def foot(name):
        x,y,z=camera(name)[:3]
        report["views"][name]["foot"]=[x,y,z-1.66]
        return x,y,z-1.66

    select("RiseGateAxis")
    page.locator("#mode").click()
    walk("w","y>96.105")
    page.keyboard.down("w")
    try:page.wait_for_timeout(2610)
    finally:page.keyboard.up("w")
    x,y,z=foot("RiseShut")
    u,v=g.GATE_X,g.centre(g.GATE_X)
    if not (.42<hypot(x-u,y-v)<.71 and y<v and abs(z+2.69-g.TRACK)<.009):
        raise ValueError(("Door stop",x,y,z))
    walk("s","y<93.605")
    x,y,z=foot("RiseBack")
    if not (41.018<x<41.902 and 91.518<y<93.811 and abs(z+2.69-g.TRACK)<.009):
        raise ValueError(("Door reverse",x,y,z))

    select("RiseAisle")
    page.locator("#mode").click()
    walk("w","y>53.406")
    x,y,z=foot("RiseBeyond")
    if not (59.19<x<60.011 and 53.23<y<56.17 and abs(z+2.35-g.ASPHALT)<.009):
        raise ValueError(("Passed conifers",x,y,z))
    walk("s","y<45.729")
    x,y,z=foot("RiseReverse")
    if not (58.71<x<59.245 and 43.04<y<45.928 and abs(z+2.35-g.ASPHALT)<.017):
        raise ValueError(("Conifers reverse",x,y,z))

    for name in ("RiseAlong","RiseGrass","RiseMusic","RiseFrame",
                 "HallCornerEye","HallOrtho","HallBackOrtho","HallEastOrtho","HallWestOrtho"):
        select(name)
    for key,term in (("RiseLane","林缘弯道"),("RiseNorth","东北门内"),("RiseReturn","沿楼返回")):
        page.locator("#guide").click()
        page.locator("#query").fill(term)
        page.locator(f'#paths [data-key="{key}"]').click()
        page.wait_for_timeout(3460)
        page.keyboard.press("Space")
        before=camera(key+"Pause")
        if term not in report["views"][key+"Pause"]["place"]:raise ValueError(key)
        page.keyboard.press("g")
        if dist(before,camera(key+"Free"))>1.e-6:raise ValueError("Changed camera on "+key)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("guide",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    smoke.test(args.guide,args.out,"/usr/bin/chromium",content=True,extra=visit)
