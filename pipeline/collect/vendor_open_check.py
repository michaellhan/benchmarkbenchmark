"""Spot-check helper: sample normalized rows and print the source table header + matching row next to them.

Run: .venv/bin/python -I pipeline/collect/vendor_open_check.py <org> [n] [seed]
"""
import csv
import pathlib
import random
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vendor_open_common import RAW, ROOT  # noqa: E402
from vendor_open_tables import all_tables  # noqa: E402


def main(org, n=20, seed=1):
    rows = list(csv.DictReader(open(ROOT / "data" / "normalized" / f"vendor_{org}.csv", encoding="utf-8")))
    random.Random(seed).shuffle(rows)
    pages = RAW / f"vendor_{org}" / "pages"
    cache = {}
    for r in rows[:n]:
        m = re.search(r"(GitHub README|HF model card(?: \(rendered page\))?|arXiv HTML|Vendor blog \(markdown source on GitHub\)) (\S+), (md|html) table at line (\d+)",
                      r["notes"])
        print("=" * 100)
        print(f"{r['model_raw']} | {r['benchmark_raw']} | subset={r['subset']} | {r['metric']} | value={r['value']} "
              f"({r['scale']}) | setting={r['setting']} | vr={r['vendor_reported']}")
        print(r["source_url"])
        if not m:
            print("  (manual row)")
            continue
        where, rid, kind, line = m.group(1), m.group(2), m.group(3), int(m.group(4))
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", rid)
        if where.startswith("GitHub"):
            f = pages / ("gh__" + safe + ".md")
        elif where.startswith("Vendor blog"):
            f = pages / ("blog__" + rid.split(":")[1] + ".md")
        elif where.startswith("arXiv"):
            f = pages / ("arxiv__" + rid.split(":")[1] + ".html")
        elif "rendered" in where:
            f = pages / ("hfpage__" + safe + ".html")
        else:
            f = pages / ("hf__" + safe + ".md")
        if f not in cache:
            cache[f] = all_tables(f.read_text(errors="replace"), rendered=f.name.startswith("hfpage__"))
        t = [x for x in cache[f] if x["start_line"] == line and x["kind"] == kind]
        if not t:
            print("  table not found")
            continue
        t = t[0]
        for h in t["rows"][:max(t["header_rows"], 2)]:
            print("  H:", " | ".join(h)[:400])
        label = r["notes"].split("benchmark label as printed: ")[-1].split(";")[0] if "label as printed" in \
            r["notes"] else r["benchmark_raw"]
        hits = [row for row in t["rows"] if any(label.split(" (")[0] in c for c in row)]
        for row in hits[:3]:
            print("  R:", " | ".join(row)[:400])
        if not hits:
            print("  (benchmark is a column header; model rows:)")
            for row in t["rows"]:
                if row and r["model_raw"].split(" ")[0] in row[0]:
                    print("  R:", " | ".join(row)[:400])
                    break


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], int(a[1]) if len(a) > 1 else 20, int(a[2]) if len(a) > 2 else 1)
