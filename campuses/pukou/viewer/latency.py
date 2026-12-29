"""Time the offline file through a visible frame in software Chromium.

Images and full timing data belong to a new build directory. The first load
includes copying and expanding the embedded scene, then compiling shaders.
Run on a quiet machine and compare the same model and Chromium version.
"""
import argparse
import json
from pathlib import Path
from time import perf_counter
from hashlib import sha256

from playwright.sync_api import sync_playwright


def measure(source,out,chromium,content=True):
    out.mkdir(exist_ok=False)
    data=source.read_bytes()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=chromium,headless=True,args=[
            "--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader",
            "--disable-dev-shm-usage","--disable-background-networking",
            "--renderer-process-limit=1","--disable-extensions"])
        page=browser.new_context(viewport={"width":960,"height":540},offline=True).new_page()
        page.set_default_timeout(420000)
        report=dict(browser=browser.version,bytes=len(data),sha256=sha256(data).hexdigest(),
                    load="set_content" if content else "file",
                    shots={},errors=[])
        page.on("pageerror",lambda e:report["errors"].append(str(e)))
        def ready(key,begin):
            page.wait_for_selector('#campus[data-pending="0"]')
            page.screenshot(path=str(out/(key+".png")))
            elapsed=round(perf_counter()-begin,3)
            place=page.locator("#place").inner_text()
            canvas=page.locator("#campus")
            faces=canvas.get_attribute("data-drawn-faces")
            shadow=canvas.get_attribute("data-shadow-faces")
            if key=="Whole":
                report["in_page_ms"]={k:canvas.get_attribute("data-"+k+"-ms") for k in ("decode","setup","first")}
            report["shots"][key]=dict(seconds=elapsed,place=place,faces=faces,shadow=shadow)
            report["shots"][key]["draws"]=canvas.get_attribute("data-drawn-draws")
            print(key,elapsed,place,faces,shadow,flush=True)
        begin=perf_counter()
        if content:page.set_content(data.decode(),wait_until="load")
        else:page.goto(source.resolve().as_uri(),wait_until="load")
        page.wait_for_selector('#loading',state="hidden")
        report["initialized_s"]=round(perf_counter()-begin,3)
        ready("Whole",begin)
        begin=perf_counter()
        page.keyboard.press("/")
        page.locator("#query").fill("星湖")
        page.locator('#buildings [data-key="xinghu"]').click()
        ready("XinghuAir",begin)
        if "星湖" not in report["shots"]["XinghuAir"]["place"]:raise RuntimeError("Missing lake")
        for key in ("XinghuSteps","South","Hall"):
            begin=perf_counter()
            page.locator("#all").select_option(key)
            ready(key,begin)
        browser.close()
        (out/"latency.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
        if report["errors"]:raise RuntimeError("Browser reported errors")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--chromium",default="/usr/bin/chromium")
    p.add_argument("--local-file",action="store_true",help="Use a file URL on systems that support it")
    opts=p.parse_args()
    measure(opts.file,opts.out,opts.chromium,not opts.local_file)
