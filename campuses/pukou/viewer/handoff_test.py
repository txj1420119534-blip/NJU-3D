"""Read the settled WebGL camera on both sides of a handover."""
import argparse
from math import dist,hypot
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke


def handoff(page,shot,report):
    def snap(name):
        shot(name)
        lens=page.locator("#campus").get_attribute("data-camera")
        value=list(map(float,lens.split(",")))
        if len(value)!=7 or abs(hypot(*value[3:6])-1.)>2e-7:raise ValueError(value)
        report["views"][name]["camera"]=value
        return value

    for key,term,button in (("VineDown","下行回院内","g"),
                            ("SevenLanterns","天窗下绕二层","g"),
                            ("Vine21","绕过北弯","g"),
                            ("TrailCircuit","竹山南环","ArrowUp")):
        page.locator("#guide").click()
        page.locator("#query").fill(term)
        page.locator(f'#paths [data-key="{key}"]').click()
        page.wait_for_timeout(2730)
        page.keyboard.press("Space")
        old=snap(key+"Paused")
        if term not in report["views"][key+"Paused"]["place"]:raise ValueError(key)
        page.keyboard.press(button)
        new=snap(key+"Walk")
        if page.locator("#mode").get_attribute("aria-pressed")!="true":
            raise ValueError(("Failed to enter walk",key,button))
        if dist(old[3:6],new[3:6])>2e-7 or abs(new[6]-old[6])>1e-7:
            raise ValueError(("Angle or focal length",key,old,new))
        if button=="g" and dist(old[:3],new[:3])>1e-7:
            raise ValueError(("Position",key,old,new))
        if button!="g":
            advance=sum((new[j]-old[j])*old[j+3] for j in range(2))
            if not 0.<advance<3.:raise ValueError(("Did not move forward",old,new))
        print(key,old,new,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    smoke.test(a.file,a.out,"/usr/bin/chromium",content=True,extra=handoff)
