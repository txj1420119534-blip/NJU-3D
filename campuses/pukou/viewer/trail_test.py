"""Exercise the western trail in the packed, offline WebGL viewer."""
import argparse
from math import hypot
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke


def trails(page,shot,report):
    def eye(key):
        text=report["views"][key]["coords"].split()
        return tuple(float(text[i]) for i in (1,3,5))
    def go(key):
        page.locator("#all").select_option(key)
        shot(key)
    # Drive from the toe, across the middle of the stairs and onto
    # each crest. Use the reverse direction to return down the same lane.
    for key,mid,east,top in (("TrailFlight",7.2,-513.97,8.66),
                             ("TrailWall",8.1,-532.75,11.11)):
        go(key)
        a,b,k=eye(key)
        page.locator("#mode").click()
        smoke.march(page,"w",f"z>={mid}")
        shot(key+"Mid")
        smoke.march(page,"w",f"e>={east}")
        shot(key+"Up")
        x,y,h=eye(key+"Up")
        if not (abs(top-h)<.175 and 12.9<x-a<19.63 and k<eye(key+"Mid")[2]<h):
            raise ValueError(("Ascent",key,a,b,k,x,y,h))
        smoke.march(page,"s",f"e<={a+.621:.3f}")
        shot(key+"Down")
        x,y,h=eye(key+"Down")
        if not (abs(a-x)<1.94 and abs(b-y)<.49 and abs(k-h)<.214):
            raise ValueError(("Descent",key,a,b,k,x,y,h))
    go("TrailStone")
    page.locator("#mode").click()
    smoke.march(page,"w","e>-545.77")
    shot("TrailGap")
    x,y,h=eye("TrailGap")
    if not (x>-545.8 and -113.78<y<-113.0 and 4.59<h<4.89):
        raise ValueError(("Stones",x,y,h))
    for key in ("Lower","Join","Lookout","Exit","Flag","Bend","Middle",
                "West","North","Rise","Top","Overview","Air"):
        go("Trail"+key)
    for key,word in (("TrailCircuit","竹山南环"),("TrailDown","北梯下行")):
        page.locator("#guide").click()
        page.locator("#query").fill(word)
        page.locator(f'#paths [data-key="{key}"]').click()
        page.wait_for_timeout(3840)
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
    args=parser.parse_args()
    smoke.test(args.file,args.out,"/usr/bin/chromium",content=True,extra=trails)
