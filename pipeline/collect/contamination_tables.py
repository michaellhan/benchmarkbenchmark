"""Extract tables (with captions) from arXiv/ar5iv LaTeXML HTML using only the stdlib.

tables(path) -> list of dicts {id, caption, rows: [[cell text, ...], ...]}; colspans are repeated so rows align.
Run directly to dump every table of one file: python -I contamination_tables.py file.html [filter-substring]
"""
import html
import re
import sys
from html.parser import HTMLParser


class _P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []          # finished tables
        self.fig_stack = []    # [{id, caption, tables:[...]}] for <figure class=ltx_table>
        self.tab_stack = []    # nested tables: {rows, row, cell, span}
        self.in_caption = 0
        self.caption_buf = []
        self.skip = 0          # inside <annotation>/<script>/<style>/<math alttext> handled separately

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "") or ""
        if tag in ("script", "style", "annotation", "annotation-xml"):
            self.skip += 1
            return
        if tag == "figure" and ("ltx_table" in cls or "ltx_figure" in cls):
            self.fig_stack.append({"id": a.get("id", ""), "caption": "", "tables": []})
        if tag == "figcaption" and self.fig_stack:
            self.in_caption += 1
            self.caption_buf = []
        if tag == "table":
            self.tab_stack.append({"rows": [], "row": None, "cell": None, "span": 1, "id": a.get("id", "")})
        elif tag == "tr" and self.tab_stack:
            self.tab_stack[-1]["row"] = []
        elif tag in ("td", "th") and self.tab_stack:
            t = self.tab_stack[-1]
            t["cell"] = []
            try:
                t["span"] = int(a.get("colspan", "1") or 1)
            except ValueError:
                t["span"] = 1
        elif tag == "math":
            # Use the TeX alttext so numbers inside math survive; skip the MathML children.
            alt = a.get("alttext")
            if alt is not None:
                self._text(" " + _clean_tex(alt) + " ")
                self.skip += 1
                self._math_skip = True
                return
        elif tag == "br":
            self._text(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "annotation", "annotation-xml"):
            self.skip = max(0, self.skip - 1)
            return
        if tag == "math":
            if getattr(self, "_math_skip", False):
                self.skip = max(0, self.skip - 1)
                self._math_skip = False
            return
        if tag == "figcaption" and self.in_caption:
            self.in_caption -= 1
            if self.fig_stack:
                self.fig_stack[-1]["caption"] = _norm("".join(self.caption_buf))
        elif tag in ("td", "th") and self.tab_stack:
            t = self.tab_stack[-1]
            if t["cell"] is not None and t["row"] is not None:
                txt = _norm("".join(t["cell"]))
                t["row"].extend([txt] * max(1, t["span"]))
            t["cell"] = None
        elif tag == "tr" and self.tab_stack:
            t = self.tab_stack[-1]
            if t["row"] is not None:
                t["rows"].append(t["row"])
            t["row"] = None
        elif tag == "table" and self.tab_stack:
            t = self.tab_stack.pop()
            rec = {"id": t["id"], "caption": "", "rows": t["rows"]}
            if self.tab_stack and self.tab_stack[-1]["cell"] is not None:
                # nested table inside a cell: flatten its text into the cell, keep it too
                self.tab_stack[-1]["cell"].append(" ".join(" ".join(r) for r in t["rows"]))
            if self.fig_stack:
                self.fig_stack[-1]["tables"].append(rec)
            else:
                self.out.append(rec)
        elif tag == "figure" and self.fig_stack:
            f = self.fig_stack.pop()
            for i, t in enumerate(f["tables"]):
                t["caption"] = f["caption"]
                t["fig_id"] = f["id"]
                t["part"] = i
                self.out.append(t)

    def _text(self, data):
        if self.in_caption:
            self.caption_buf.append(data)
        if self.tab_stack and self.tab_stack[-1]["cell"] is not None:
            self.tab_stack[-1]["cell"].append(data)

    def handle_data(self, data):
        if self.skip:
            return
        self._text(data)


def _clean_tex(s):
    s = html.unescape(s)
    s = re.sub(r"\\(mathbf|textbf|mathrm|text|textit|underline|bm|boldsymbol|mathit|textsc|operatorname)\s*", "", s)
    s = s.replace("\\%", "%").replace("\\pm", "±").replace("\\uparrow", "↑").replace("\\downarrow", "↓")
    s = s.replace("\\times", "×").replace("\\sim", "~").replace("\\approx", "≈").replace("\\dagger", "†")
    s = s.replace("\\checkmark", "✓").replace("\\star", "*").replace("\\ast", "*")
    s = re.sub(r"\\[a-zA-Z]+", " ", s)
    s = s.replace("{", "").replace("}", "").replace("^", "").replace("_", "").replace("$", "")
    return s


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


def tables(path):
    p = _P()
    p.feed(open(path, encoding="utf-8", errors="replace").read())
    return p.out


def num(s):
    """First number in a cell as float (handles '87.3%', '−3.2', '12.5±0.3', '(+4.1)'); None if none."""
    if s is None:
        return None
    s = s.replace("−", "-").replace("–", "-").replace(",", "")
    m = re.search(r"[-+]?\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


if __name__ == "__main__":
    flt = sys.argv[2].lower() if len(sys.argv) > 2 else ""
    for i, t in enumerate(tables(sys.argv[1])):
        if flt and flt not in (t["caption"] + " ".join(" ".join(r) for r in t["rows"])).lower():
            continue
        print(f"=== [{i}] {t.get('fig_id','')} part{t.get('part','')} :: {t['caption'][:300]}")
        for r in t["rows"]:
            print("   | " + " | ".join(r))
