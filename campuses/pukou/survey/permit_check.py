"""南京公开审批文书。离线核对逐幢表、文件合计和工程阶段，不修改现状场景。"""

import argparse
import csv
import hashlib
import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent


def rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def require(ok, note):
    if not ok:
        raise ValueError(note)


def check(catalog=None):
    docs = rows("permissions.csv")
    parts = rows("permit_sizes.csv")
    require(len({r["case"] for r in docs}) == len(docs) == 13, "审批文书编号")
    require(len({r["sha256"] for r in docs}) == len(docs), "文书重复")
    require(len({r["building"] for r in parts}) == len(parts) == 6, "许可分项")
    source = {}
    if catalog:
        with catalog.open(encoding="utf-8") as f:
            for name, digest, url in csv.reader(f, delimiter="\t"):
                if name.startswith("permits/"):
                    source[url] = (catalog.parent / name, digest)
    for r in docs:
        url = r["url"]
        require(re.fullmatch(r"https://ghj\.nanjing\.gov\.cn/ghsppic/\d{6}/\d{8}/[a-f0-9-]{36}\.pdf", url), url)
        require(re.fullmatch(r"[a-f0-9]{64}", r["sha256"]), r["case"])
        date.fromisoformat(r["document_date"])
        if catalog:
            path, expected = source[url]
            with path.open("rb") as f:
                actual = hashlib.file_digest(f, "sha256").hexdigest()
            require(r["sha256"] == expected == actual, r["case"])
    for b in parts:
        require(Decimal(b["above_m2"]) + Decimal(b["below_m2"]) == Decimal(b["total_m2"]), b["label"])
        require((int(b["first"]) < 0) == (Decimal(b["below_m"] or "0") < 0), b["label"])
        require((int(b["last"]) > 0) == (Decimal(b["above_m"]) > 0), b["label"])
    by_type = {b["building"]: b for b in parts}
    require(Decimal("2743.96") + Decimal("1213.01") == Decimal(by_type["hall_extra"]["total_m2"]),
            "会堂扩建会议与展览分项")
    report = {}
    for project in ("A", "C", "P"):
        d = [r for r in docs if r["project"] == project]
        b = [r for r in parts if r["project"] == project]
        dates = [next(r["document_date"] for r in d if r["stage"] == stage)
                 for stage in ("规划条件", "审定", "建筑许可")]
        require(dates == sorted(dates), project)
        permit, = (r for r in d if r["stage"] == "建筑许可")
        for key in ("bottom_m2", "total_m2"):
            require(sum(Decimal(v[key] or "0") for v in b) == Decimal(permit[key]), project + key)
        require(all(v["label"] in permit["scope"] for v in b), project)
        report[project] = {key: permit[key] for key in ("scope", "bottom_m2", "total_m2")}
    line = [r for r in docs if r["stage"] == "验线合格"]
    require(len(line) == 2 and len({r["permit"] for r in line}) == 2, "验线编号")
    covered = {r["permit"]: r["scope"] for r in docs if r["stage"] == "建筑许可"}
    require([r["scope"] for r in line if covered.get(r["permit"]) != r["scope"]]
            == ["玉辉楼、教学楼改造更新"], "预期玉辉、教学楼许可正文待补")
    return dict(documents=len(docs), hashes_verified=len(docs) if catalog else 0,
                individual_rows=len(parts), totals=report, as_built_certificates=0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--catalog", type=Path, help="本地私有三列 TSV 目录，相对文件名、sha256、文书网址")
    print(json.dumps(check(ap.parse_args().catalog), indent=2, ensure_ascii=False))
