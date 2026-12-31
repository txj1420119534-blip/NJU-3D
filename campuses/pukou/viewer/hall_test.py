"""Offline keyboard walk from the glazed service wing. See notes/crown.md."""
import argparse
from math import dist
from pathlib import Path
import sys

sys.path[:0]=[str(Path(__file__).resolve().parent),
              str(Path(__file__).resolve().parents[1]/"survey")]
import crown as g
from frame import C,S
import smoke


def visit(page,shot,report):
    def walk(key,condition):
        smoke.march(page,key,f"((x,y)=>({condition}))(e*{C}+n*{S},n*{C}-e*{S})",
                    timeout=215000)

    def camera(name):
        shot(name)
        canvas=page.locator("#campus")
        v=list(map(float,canvas.get_attribute("data-camera").split(",")))
        report["views"][name].update(camera=v,faces=int(canvas.get_attribute("data-drawn-faces")))
        return v

    def stop(name,x,y,level):
        a,b,z=camera(name)[:3]
        if not (x[0]<=a<=x[1] and y[0]<=b<=y[1] and abs(z-level-1.66)<.008):
            raise ValueError((name,a,b,z))
        report["views"][name]["foot"]=[a,b,z-1.66]

    def select(name):
        page.locator("#all").select_option(name)
        camera(name)

    # These four stops are reached from the same entry, without an
    # intervening menu selection or camera reset.
    select("HallLift")
    page.locator("#mode").click()
    east=(g.EAST+g.ABSCISSA-.03,g.EAST+g.ABSCISSA+.03)
    walk("w","y>35.748")
    stop("BridgeAbove",east,(35.56,38.311),g.PEDESTAL)
    walk("w","y>50.512")
    stop("BridgeBeyond",east,(50.31,53.122),0.)
    walk("s","y<46.384")
    stop("BridgeReverse",east,(43.753,46.579),g.PEDESTAL)
    walk("s","y<31.661")
    stop("BridgeReturn",east,(29.042,31.817),0.)

    select("HallSide")
    page.locator("#mode").click()
    near=(g.DOORS[0]-.031,g.DOORS[0]+.031)
    walk("w","x<35.294")
    stop("DoorReached",(g.EAST+.191,35.471),near,0.)
    walk("w","x<34.073")
    page.keyboard.down("w")
    try:page.wait_for_timeout(1424)
    finally:page.keyboard.up("w")
    stop("DoorClosed",(g.EAST+.192,g.EAST+.768),near,0.)
    walk("s","x>38.584")
    stop("DoorBack",(38.413,41.08),near,g.LOWER)

    for name in ("HallFly","HallBlue","HallRibbon","HallTwo","HallGarden","HallTruck",
                 "HallOrtho","HallEastOrtho","HallBackOrtho","HallWestOrtho"):
        select(name)
    for key,term in (("HallLoop","经东阶"),("HallBanks","下层步道")):
        page.locator("#guide").click()
        page.locator("#query").fill(term)
        page.locator(f'#paths [data-key="{key}"]').click()
        page.wait_for_timeout(3264)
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
