"""Open the actual packed viewer offline. Test each kind of stair by keyboard."""
import argparse
from math import hypot
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke


def inlet(page,shot,report,label):
    """Walk up to the barrier. A fixed timer alone can stop short on software GL."""
    def eye():
        words=page.locator("#coords").inner_text().split()
        return tuple(float(words[i]) for i in (1,3,5))
    a,b,k=eye()
    page.locator("#mode").click()
    smoke.march(page,"w",f"n>{b+.198:.4f}")
    page.keyboard.down("w")
    try:
        # Require both a minimum forward impulse and several actual updates.
        page.evaluate("""() => new Promise(done => {
          const start=performance.now();
          let updates=0;
          function check(t){
            if(++updates<5||t-start<1100)requestAnimationFrame(check);
            else done();
          }
          requestAnimationFrame(check);
        })""")
    finally:
        page.keyboard.up("w")
    shot(label)
    x,y,h=eye()
    # Recess starts .738 m north of the view. Collision padding brings
    # the first blocked location to .471 m. One step is <=.17 m and the
    # two on-screen readings together can be off by .1 m.
    if not (abs(x-a)<.23 and .194<y-b<.581 and abs(h-k)<.141):
        raise ValueError(("Recess entry",a,b,k,x,y,h))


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
    inlet(page,shot,report,"Recess")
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
