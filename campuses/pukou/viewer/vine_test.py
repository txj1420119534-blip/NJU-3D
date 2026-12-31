"""Offline end-to-end movement under the clinic's garden trellis."""
import argparse
from math import cos, hypot, radians, sin
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke


def garden(page,shot,report):
    # The HUD shows metric easting and northing. Test the garden in
    # avenue axes, with the campus rotation undone on each reading.
    co,si=cos(radians(1.35)),sin(radians(1.35))
    def march(key,condition):
        smoke.march(page,key,f"((x,y)=>({condition}))(e*{co}+n*{si},n*{co}-e*{si})")
    def eye(key):
        text=report["views"][key]["coords"].split()
        e,n,z=(float(text[i]) for i in (1,3,5))
        return e*co+n*si,n*co-e*si,z
    def go(key):
        page.locator("#all").select_option(key)
        shot(key)
    def find(key,term,listing):
        page.locator("#guide").click()
        page.locator("#query").fill(term)
        page.locator(f'#{listing} [data-key="{key}"]').click()

    # Walk up from the verge, enter from the south and retrace the run.
    find("vineWalk","廊架","buildings")
    shot("VineFirst")
    a,b,k=eye("VineFirst")
    if abs(a+569.017)>.1 or abs(b-57.24)>.1:raise ValueError(("South gate",a,b))
    page.locator("#mode").click()
    march("w","x>-563.59")
    shot("VineIn")
    x,y,h=eye("VineIn")
    if not (5.4<x-a<8.31 and abs(y-b)<.31 and abs(h-4.358)<.09):
        raise ValueError(("South aisle",a,b,x,y,h))
    march("s",f"x<{a+.582:.3f}")
    shot("VineOut")
    x,y,h=eye("VineOut")
    if hypot(x-a,y-b)>1.54 or abs(h-k)>.149:raise ValueError(("Return",x,y,h))

    # Test the other end from inside. The northern bench is on the left.
    go("VineBack")
    a,b,k=eye("VineBack")
    page.locator("#mode").click()
    march("w","x>-560.39")
    shot("VineNorth")
    x,y,h=eye("VineNorth")
    if not (2.79<x-a<5.9 and abs(y-b)<.18 and abs(h-4.358)<.09):
        raise ValueError(("North aisle",a,b,x,y,h))

    # Approach the southern seat obliquely. Movement may slide along
    # the edge but must not carry a visitor over the stone slab.
    go("VineSeat")
    page.locator("#mode").click()
    march("w","y<56.92")
    page.keyboard.down("w")
    try:page.wait_for_timeout(4100)
    finally:page.keyboard.up("w")
    shot("VineStop")
    x,y,h=eye("VineStop")
    if not (-568.01<x<-562.52 and 56.42<y<56.94 and abs(h-4.358)<.09):
        raise ValueError(("Seat",x,y,h))
    find("vineCourt","北侧两段棚","buildings")
    shot("VineOpen")
    x,y,h=eye("VineOpen")
    if abs(x+566.821)>.1 or abs(y-98.837)>.1:raise ValueError(("Court",x,y,h))
    go("VineRisers")
    a,b,k=eye("VineRisers")
    page.locator("#mode").click()
    march("w","z>4.86")
    shot("VineUp")
    x,y,h=eye("VineUp")
    if not (96.04<y<97.21 and abs(a-x)<.09 and .55<h-k<.61):
        raise ValueError(("Porch",x,y,h))
    march("s","y<93.425")
    shot("VineGround")
    x,y,h=eye("VineGround")
    if not (91.2<y<93.43 and abs(a-x)<.09 and abs(h-k)<.04):
        raise ValueError(("Ground",x,y,h))
    for key in ("Shed","Link","Over","Under","Flower","Yard","Side","Above","Roof",
                "EastBay","Porch"):
        go("Vine"+key)

    for key,word in (("Vine21","绕过北弯"),("VineBack","由北向南穿过座凳"),
                     ("VineBed","花池与廊架"),("VineDown","下行回院内")):
        find(key,word,"paths")
        page.wait_for_timeout(3690)
        page.keyboard.press("Space")
        shot(key+"Pause")
        if word not in report["views"][key+"Pause"]["place"]:raise ValueError(key)
        page.keyboard.press("g")
        shot(key+"Free")
        a,b,k=eye(key+"Pause")
        x,y,h=eye(key+"Free")
        if hypot(a-x,b-y)>.178 or abs(k-h)>.222:
            raise ValueError(("Transfer",key,a,b,k,x,y,h))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    parser.add_argument("out",type=Path)
    a=parser.parse_args()
    smoke.test(a.file,a.out,"/usr/bin/chromium",content=True,extra=garden)
