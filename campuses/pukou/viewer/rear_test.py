"""Open the actual packed viewer offline. Test each kind of stair by keyboard."""
import argparse
from math import hypot
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke


def stairs(page,shot,report):
    def eye(key):
        tokens=report["views"][key]["coords"].split()
        return tuple(float(tokens[i]) for i in (1,3,5))
    def go(key):
        page.locator("#all").select_option(key)
        shot(key)
    for i in (18,19,21):
        key=f"Rear{i}Door"
        go(key)
        org=eye(key)
        page.locator("#mode").click()
        smoke.march(page,"w","z>=5.88")
        # Continue to press the closed leaves. An open wall or a false
        # landing must not allow sliding into the unmodelled interior.
        page.keyboard.down("w")
        page.wait_for_timeout(2120)
        page.keyboard.up("w")
        shot(key+"Stop")
        x,y,h=eye(key+"Stop")
        if not (5.88<=h<=5.92 and 5.29<org[0]-x<7.21 and abs(org[1]-y)<.4):
            raise ValueError(("Landing",i,org,x,y,h))
        smoke.march(page,"s",f"e>{org[0]-.827:.3f}")
        shot(key+"Back")
        x,y,h=eye(key+"Back")
        if not (abs(h-org[2])<.145 and abs(x-org[0])<1.97 and abs(y-org[1])<.41):
            raise ValueError(("Road",i,org,x,y,h))
    go("Rear19Well")
    page.locator("#mode").click()
    page.keyboard.down("w")
    page.wait_for_timeout(3140)
    page.keyboard.up("w")
    shot("Recess")
    x,y,h=eye("Recess")
    a,b,k=eye("Rear19Well")
    if not (abs(x-a)<.38 and -.07<y-b<.419 and abs(h-k)<.143):
        raise ValueError(("Recess entry",a,b,k,x,y,h))
    for key in ("Rear18Turn","RearRim","RearBend","RearNorth","RearAir","RearClinic"):
        go(key)
    for i in range(16,22):
        for side in "EWNS":go(f"Rear{i}{side}Ortho")
    for key,word in (("RearSteps","八级石阶"),("RearTurn","医院东路")):
        page.locator("#guide").click()
        page.locator("#query").fill(word)
        page.locator(f'#paths [data-key="{key}"]').click()
        page.wait_for_timeout(2890)
        page.keyboard.press("Space")
        shot(key+"Pause")
        if word not in report["views"][key+"Pause"]["place"]:
            raise ValueError(("Wrong route",key))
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
    smoke.test(args.file,args.out,"/usr/bin/chromium",extra=stairs)
