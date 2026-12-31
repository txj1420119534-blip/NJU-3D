"""Verify WebGL instancing at the dorms, clinic, lecture room and garden."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import smoke
from rear_test import inlet


def check(page,shot,report,legacy=False):
    errors=[]
    canvas=page.locator("#campus")
    def select(key,prefix,minimum=1,name=None):
        canvas.evaluate("(e, prefix) => {e.dataset.probe = prefix}",prefix)
        page.locator("#all").select_option(key)
        if name=="WellFront":
            shot("RecessStart")
            inlet(page,shot,report,name)
        label=name or key
        if name!="WellFront":shot(label)
        current=report["views"][label]
        count=canvas.get_attribute("data-drawn-probe")
        current.update(prefix=prefix,submitted=int(count) if count is not None else None,
                       triangles=int(canvas.get_attribute("data-drawn-faces")))
        print(label,prefix,count,current["triangles"],flush=True)
        if not legacy and (count is None or int(count)<minimum):
            errors.append((label,current,minimum))
    select("Rear19Well","home19_condenser",1,"WellFront")
    select("Rear19Side","home19_condenser")
    select("Rear19SOrtho","home19_condenser",180)
    select("ClinicEntry","clinic_sash")
    select("LixingLawn","lixing_")
    select("LectureSeats","room109_chair")
    select("LecturePodium","room109_chair")
    select("Rear18Turn","home18_condenser")
    select("RearNorth","home21_condenser")
    if errors:raise RuntimeError(errors)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("file",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--legacy",action="store_true")
    args=parser.parse_args()
    smoke.test(args.file,args.out,"/usr/bin/chromium",extra=lambda *q:check(*q,args.legacy))
