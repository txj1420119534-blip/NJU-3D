"""Cross-check public notices against the later planning schedules, offline."""
import argparse
from datetime import date
from decimal import Decimal as D
import hashlib
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

sys.path.insert(0,str(Path(__file__).resolve().parent))
from permit_check import rows,require


# F0/F1 PDF p.5 and F2/F3 p.4. Separate underground garage in the C permit.
BIDS={"C":("F0","F2",17,"93.2","47564.02","8148.45","55712.47"),
      "P":("F1","F3",11,"50.7","50166.98","10750.02","60917.00")}


def check(files):
    documents=rows("notices_2026.csv")
    by_id={r["id"]:r for r in documents}
    ids={key+str(i) for key,n in zip("LRUDBF",(8,6,3,1,4,4)) for i in range(n)}
    hashes={r["sha256"] for r in documents}
    require(set(by_id)==ids and len(documents)==len(hashes)==len(ids),"Notices")
    for k,r in by_id.items():
        date.fromisoformat(r["date"])
        url=urlparse(r["source"])
        host="njggzy.nanjing.gov.cn" if k[0] in "BF" else "jjc.nju.edu.cn"
        require(url.scheme=="https" and url.netloc==host,k)
        require(re.fullmatch("[0-9a-f]{64}",r["sha256"]),k)
        if k[0]=="B":
            pdf=by_id["F"+k[1]]
            require(pdf["case"]==r["case"] and pdf["date"]==r["date"],k)
    if files:
        digests=set()
        for path in files:
            with path.open("rb") as stream:
                digests.add(hashlib.file_digest(stream,"sha256").hexdigest())
        require(hashes<=digests,"Missing or different "+str(sorted(
            k for k,r in by_id.items() if r["sha256"] not in digests)))
    for sequence in ("L0 L6","L1 L7","R2 R3","U2 R0","U1 U0 R1"):
        chain=[by_id[k] for k in sequence.split()]
        require(len({r["case"] for r in chain})==1,sequence)
        require(all(a["date"]<b["date"] for a,b in zip(chain,chain[1:])),sequence)
    for project,(bid,supervision,top,h,above,below,total) in BIDS.items():
        parts=[r for r in rows("permit_sizes.csv") if r["project"]==project]
        doc,=(r for r in rows("permissions.csv")
              if r["stage"]=="建筑许可" and r["project"]==project)
        require(max(by_id[i]["date"] for i in (bid,supervision))<doc["document_date"],project)
        require(max(int(p["last"]) for p in parts)==top and D(above)+D(below)==D(total),bid)
        dh=max(D(p["above_m"]) for p in parts)-D(h)
        area=D(doc["total_m2"])-D(total)
        require(sum(D(p["below_m2"]) for p in parts)==D(below),bid)
        require(sum(D(p["above_m2"]) for p in parts)-D(above)==area,bid)
        print(project,"permit minus tender",dh,"m",area,"m²")
    print(len(by_id),"records","including local hash check" if files else "metadata only")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("files",type=Path,nargs="*",help="Optional copies of all HTML and PDF files")
    check(parser.parse_args().files)
