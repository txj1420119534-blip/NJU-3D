"""Offline Chromium test of the eastern through route at Hall 15.

Select the published views, issue ordinary walking keys, and read the
result from the settled camera. No scripted changes to the navigation.
"""
import argparse
from math import cos,dist,radians,sin
from pathlib import Path
import sys

sys.path[:0]=[str(Path(__file__).resolve().parent),
              str(Path(__file__).resolve().parents[1]/"survey")]
import smoke
import dining as d
import refectory_east as g


def visit(page,shot,report):
    origin,track,level,*_=d.META
    ca,sa=cos(radians(1.35)),sin(radians(1.35))
    def march(key,condition):
        x=f"(e*{ca}+n*{sa}-({origin}))"
        y=f"(n*{ca}-e*{sa}-({track}))"
        a,b=f"{x}*{d.C}+{y}*{d.S}",f"{y}*{d.C}-{x}*{d.S}"
        # A long, unbroken key press in software WebGL can take more
        # than 100 seconds. Stop on the same observed position.
        smoke.march(page,key,f"((u,v)=>({condition}))({a},{b})",timeout=235000)

    def camera(key):
        shot(key)
        value=page.locator("#campus").get_attribute("data-camera")
        current=list(map(float,value.split(",")))
        report["views"][key]["camera"]=current
        return current

    def sample(key,xs,ys,z=None):
        eye=camera(key)
        a,b=d.meal_local(*eye[:2])
        foot=eye[2]-level-1.66
        if not (xs[0]<=a<=xs[1] and ys[0]<=b<=ys[1]):
            raise ValueError((key,a,b,foot))
        if z is not None and abs(z-foot)>.024:
            raise ValueError((key,"standing height",a,b,foot,z))
        report["views"][key]["meal_foot"]=[a,b,foot]
        return a,b,foot

    def go(key):
        page.locator("#all").select_option(key)
        camera(key)

    def transfer(key,term):
        page.locator("#guide").click()
        page.locator("#query").fill(term)
        page.locator(f'#paths [data-key="{key}"]').click()
        page.wait_for_timeout(3210)
        page.keyboard.press("Space")
        before=camera(key+"Pause")
        if term not in report["views"][key+"Pause"]["place"]:raise ValueError(key)
        page.keyboard.press("g")
        after=camera(key+"Free")
        if dist(before,after)>1.e-6:raise ValueError(("camera",key,before,after))

    # There are no teleports at the two lintels. Use one camera for
    # all nine stops, moving on the same line in both directions.
    go("SupplyRamp")
    page.locator("#mode").click()
    march("w","v<16.86")
    a,b,h=sample("RampRise",(52.89,53.412),(14.,17.125))
    if abs(h-g.local_level(a,b))>.004:raise ValueError("Grade")
    march("w","v<7.86")
    sample("AtNorthPost",(52.61,53.129),(5.3,8.07),g.LEVEL)
    march("w","v<-.118")
    sample("CourtCentre",(52.378,52.996),(-2.8,.12),g.LEVEL)
    march("w","v<-8.418")
    sample("OverSteps",(52.193,52.716),(-11.05,-8.135))
    march("w","v<-13.42")
    sample("CourtSouth",(51.961,52.613),(-15.96,-13.302),g.ROAD)
    march("s","v>-8.407")
    sample("BackOnDeck",(52.116,52.752),(-8.55,-5.87),g.LEVEL)
    march("s","v>4.75")
    sample("BackAtPost",(52.344,53.207),(4.54,7.179),g.LEVEL)
    march("s","v>21.866")
    a,b,h=sample("BackAtRamp",(53.072,53.728),(21.66,24.561),g.ROAD)

    # Walk to the closed double door. A held key must not enter the
    # inferred service rooms. Descend the wide flight to the apron.
    go("SupplyTruck")
    page.locator("#mode").click()
    march("w","v>-30.609")
    page.keyboard.down("w")
    try:page.wait_for_timeout(2724)
    finally:page.keyboard.up("w")
    sample("TruckDoor",(39.343,39.697),(-29.891,-29.522),g.TRUCK[-1])
    march("s","v<-35.786")
    sample("TruckDown",(39.291,39.679),(-38.391,-35.619),g.ROAD)

    for key in ("SupplyPlan","SupplyRed","SupplyUpper","SupplyCurve","SupplySouthDoor",
                "SupplyCable","SupplyGrille","SupplyRise","SupplyReturn","SupplyPass",
                "DiningOrtho","DiningRearOrtho","DiningSouthOrtho","DiningNorthOrtho"):
        go(key)
    for pair in (("SupplyThrough","穿过东廊下南梯"),("SupplyReturn","登廊梯下北坡"),
                 ("SupplyNiche","北侧窄梯上行"),("SupplyLoop","经公寓东路环行")):
        transfer(*pair)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("guide",type=Path)
    ap.add_argument("out",type=Path)
    args=ap.parse_args()
    smoke.test(args.guide,args.out,"/usr/bin/chromium",content=True,extra=visit)
