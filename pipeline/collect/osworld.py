"""OSWorld leaderboards (os-world.github.io) -> data/normalized/osworld.csv

  static/data/osworld_verified_results.xlsx  OSWorld-Verified (runs checked by the OSWorld team);
                                              one row per run config (max steps, rollouts...)
  static/data/self_reported_results.xlsx     older/self-reported board, sheets per observation type
                                              (Screenshot, A11y_tree, Screenshot_A11y_tree, Set-of-Mark)

Usage: .venv/bin/python -I pipeline/collect/osworld.py [--offline]
"""
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from other_common import fetch, raw_dir, write_scores, write_models, fnum, read_xlsx, excel_date, guess_org  # noqa

SRC = "osworld"
SITE = "https://os-world.github.io/static/data/"
OFFLINE = "--offline" in sys.argv
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def parse_date(v):
    d = excel_date(v)
    if d:
        return d
    s = str(v or "")
    # take the last "Mon DD, YYYY" or "Mon DD–Mon DD, YYYY" end date
    yr = re.findall(r"(20\d\d)", s)
    md = re.findall(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})", s)
    if yr and md:
        mon, day = md[-1]
        mi = MONTHS.get(mon[:3].lower())
        if mi:
            try:
                return datetime(int(yr[-1]), mi, int(day)).date().isoformat()
            except ValueError:
                return ""
    return ""


def main():
    rd = raw_dir(SRC)
    files = ["osworld_verified_results.xlsx", "self_reported_results.xlsx"]
    if not OFFLINE:
        for f in files:
            fetch(SITE + f, rd / f)
    rows, models = [], {}
    # verified
    sheets = read_xlsx(rd / files[0])
    for sname, tab in sheets.items():
        head = [h for h in tab[0]]
        for ri, r in enumerate(tab[1:], start=2):
            rec = {h: (r[i] if i < len(r) else None) for i, h in enumerate(head) if h}
            name = rec.get("Model")
            v = fnum(rec.get("Success rate"))
            if not name or v is None:
                continue
            st = str(rec.get("Success/Total") or "")
            n = re.search(r"/\s*(\d+)", st)
            setting = "; ".join(f"{k}={rec.get(k)}" for k in ["Approach type", "Max steps", "Additional a11y tree used",
                                                             "Additional coding-based action", "Multiple rollout"]
                                if rec.get(k) not in (None, ""))
            date = parse_date(rec.get("Date"))
            rows.append(dict(model_raw=str(name).strip(), model_org=str(rec.get("Institution") or "").strip(),
                             benchmark_raw="OSWorld-Verified", subset="", metric="success_rate", value=v / 100,
                             scale="fraction", stderr=None, n_items=int(n.group(1)) if n else None,
                             setting=setting, eval_date=date, vendor_reported=0,
                             source_url=SITE + files[0],
                             notes=f"sheet={sname} row {ri}; Success/Total={st}; verified by OSWorld team"))
            # per-app breakdown
            for app in ["chrome", "gimp", "libreoffice_calc", "libreoffice_impress", "libreoffice_writer",
                        "multi_apps", "os", "thunderbird", "vlc", "vs_code"]:
                m = re.match(r"\s*([\d.]+)\s*/\s*(\d+)", str(rec.get(app) or ""))
                if m and float(m.group(2)) > 0:
                    rows.append(dict(model_raw=str(name).strip(), model_org=str(rec.get("Institution") or "").strip(),
                                     benchmark_raw="OSWorld-Verified", subset=app, metric="success_rate",
                                     value=float(m.group(1)) / float(m.group(2)), scale="fraction", stderr=None,
                                     n_items=int(m.group(2)), setting=setting, eval_date=date, vendor_reported=0,
                                     source_url=SITE + files[0], notes=f"sheet={sname} row {ri}; {rec.get(app)}"))
            models.setdefault(str(name).strip(), dict(model_raw=str(name).strip(), org=str(rec.get("Institution") or ""),
                                                      url=rec.get("PaperLink") or ""))
    # self-reported / original board
    sheets = read_xlsx(rd / files[1])
    for sname, tab in sheets.items():
        head = tab[0]
        for r in tab[1:]:
            rec = {h: (r[i] if i < len(r) else None) for i, h in enumerate(head) if h}
            name = rec.get("Model")
            v = fnum(rec.get("Score"))
            if not name or v is None:
                continue
            det = str(rec.get("Details") or "")
            rows.append(dict(model_raw=str(name).strip(), model_org=str(rec.get("Institution") or "").strip(),
                             benchmark_raw="OSWorld", subset=sname, metric="success_rate", value=v / 100,
                             scale="fraction", stderr=None, n_items=None, setting=f"observation={sname}; {det[:200]}",
                             eval_date=parse_date(rec.get("Date")), vendor_reported=0, source_url=SITE + files[1],
                             notes=f"self-reported board (not verified by OSWorld team unless stated); date text '{rec.get('Date')}'"))
            models.setdefault(str(name).strip(), dict(model_raw=str(name).strip(), org=str(rec.get("Institution") or ""),
                                                      url=rec.get("PaperLink") or ""))
    write_scores(SRC, rows)
    write_models(SRC, list(models.values()))
    print(SRC, len(rows), "rows", len(models), "models")


if __name__ == "__main__":
    main()
