"""Inspect the live WebGL scene around the tree-lined Hall 15 crossing."""
import argparse
from math import hypot
from pathlib import Path
import sys
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke


def lettering(folder):
    """Count green ink intruding into the gaps on the public guide.

    The close camera and 960 × 540 test viewport are fixed. A thin green
    line genuinely crosses each region. A misplaced backing triangle
    can turn almost the entire cream background green.
    """
    with Image.open(folder/"JinNotice.png") as im:
        if im.size!=(960,540):raise ValueError("Recheck fixed test crop")
        ratios=[]
        for rect in ((521,230,546,268),(584,271,610,280)):
            sample=im.crop(rect).convert("RGB")
            green=sum(g-r>=25 for r,g,_ in sample.getdata())
            ratios.append(round(green/(sample.width*sample.height),4))
    print("Poster ink fractions",ratios)
    if max(ratios)>.23:raise ValueError("Check depth precision at poster")


def crossing(page,shot,report):
    def at(key):
        page.locator("#all").select_option(key)
        shot(key)
    def eye(key):
        s=report["views"][key]["coords"].split()
        return [float(s[i]) for i in (1,3,5)]
    at("JinGrove")
    at("JinNorth")
    at("JinSouth")
    at("DinnerGate")
    at("JinNotice")
    page.locator("#mode").click()
    shot("foot")
    e,n,z=eye("foot")
    smoke.march(page,"w",f"e < {e-1.12:.3f}")
    shot("close")
    x,y,h=eye("close")
    if not (1.1<e-x<2.4 and abs(y-n)<.5 and abs(h-z)<.16):
        raise ValueError(("Check approach to sign",[x,y,h]))
    page.locator("#guide").click()
    page.locator("#query").fill("林下公告栏")
    page.locator('#paths [data-key="ResidenceNotice"]').click()
    page.wait_for_timeout(2590)
    page.keyboard.press("Space")
    shot("pause")
    if "公告栏" not in report["views"]["pause"]["place"]:
        raise ValueError("Incorrect walk")
    page.keyboard.press("g")
    shot("takeover")
    a,b,h1=eye("pause")
    u,v,h2=eye("takeover")
    if hypot(a-u,b-v)>.16 or abs(h1-h2)>.13:
        raise ValueError(("Discontinuous transfer",a,b,h1,u,v,h2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    smoke.test(args.file,args.out,"/usr/bin/chromium",extra=crossing)
    lettering(args.out)
