"""Walk both public margins and confirm that the utility yard stays closed."""
import argparse
from math import hypot
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke


def margins(page,shot,report):
    def at(key):
        page.locator("#all").select_option(key)
        shot(key)
    def eye(key):
        coords=report["views"][key]["coords"].split()
        return tuple(float(coords[i]) for i in (1,3,5))
    def walk(key,axis,length):
        at(key)
        page.locator("#mode").click()
        shot(key+"Foot")
        start=eye(key+"Foot")
        smoke.march(page,"w",f"{'en'[axis]} < {start[axis]-length:.3f}")
        shot(key+"End")
        end=eye(key+"End")
        if not (length-.1<=start[axis]-end[axis]<=length+1.8 and
                abs(end[1-axis]-start[1-axis])<.57 and abs(end[2]-start[2])<.17):
            raise ValueError(("Footpath",key,start,end))
    at("XipingLawn")
    at("XipingReturns")
    at("XipingDoor")
    at("XipingShelter")
    walk("XipingRail",1,13.2)
    walk("XipingBranch",0,11.8)
    at("XipingAwn")
    page.locator("#mode").click()
    shot("gate")
    e,n,z=eye("gate")
    smoke.march(page,"w",f"n > {n+.89:.3f}")
    page.keyboard.down("w")
    page.wait_for_timeout(2370)
    page.keyboard.up("w")
    shot("stopped")
    x,y,h=eye("stopped")
    if not (.81<=y-n<=1.48 and abs(x-e)<.31 and abs(h-z)<.15):
        raise ValueError(("Yard boundary",e,n,z,x,y,h))
    for route,word in (("XipingLane","北支路"),("XipingFence","东侧围栏")):
        page.locator("#guide").click()
        page.locator("#query").fill(word)
        page.locator(f'#paths [data-key="{route}"]').click()
        page.wait_for_timeout(2880)
        page.keyboard.press("Space")
        shot(route+"Pause")
        if word not in report["views"][route+"Pause"]["place"]:
            raise ValueError(("Route selection",route))
        page.keyboard.press("g")
        shot(route+"Free")
        a,b,h0=eye(route+"Pause")
        u,v,h1=eye(route+"Free")
        if hypot(a-u,b-v)>.17 or abs(h0-h1)>.18:
            raise ValueError(("Walk transfer",route,a,b,h0,u,v,h1))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    smoke.test(args.file,args.out,"/usr/bin/chromium",extra=margins)
